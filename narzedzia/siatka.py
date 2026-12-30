"""Zapis siatek z Blendera dla Unity (Edytor/Dodatki.cs): <nazwa>.json z listą części i <nazwa>.bin.

Część = jeden materiał jednego obiektu ruchomego. Układ części jest już układem Unity: przód modelu (w Blenderze −Y) to +z,
góra y, prawa strona modelu +x; początek w osi obiektu (np. w zawiasie maski)."""
import json
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


def material(nazwa):
    return bpy.data.materials.get(nazwa) or bpy.data.materials.new(nazwa)


# ---------- proste bryły: każda trafia na listę nowe z nazwą części, UV w metrach
nowe = []


def rzut(me):
    """UV w metrach z rzutu na najbliższą płaszczyznę osiową; dłuższy bok idzie wzdłuż v (słój desek)"""
    l = me.uv_layers.new(name="uv")
    wym = [max(v.co[i] for v in me.vertices) - min(v.co[i] for v in me.vertices) for i in range(3)]
    for p in me.polygons:
        n = max(range(3), key=lambda i: abs(p.normal[i]))
        a, b = sorted((i for i in range(3) if i != n), key=lambda i: wym[i])
        for q in p.loop_indices:
            c = me.vertices[me.loops[q].vertex_index].co
            l.data[q].uv = (c[a], c[b])


def dodaj(me, mat, czesc="kadlub", gladko=True):
    o = bpy.data.objects.new(czesc, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.clear()
    me.materials.append(material(mat))
    if gladko:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(35))
    if not me.uv_layers:
        rzut(me)
    o["czesc"] = czesc
    nowe.append(o)
    return o


def pudelko(srodek, wym, mat, faza=0.006, czesc="kadlub", obrot=0.0):
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1, matrix=Matrix.Translation(srodek) @ Matrix.Rotation(obrot, 4, "Z") @ Matrix.Diagonal((*wym, 1)))
    if faza:
        bmesh.ops.bevel(b, geom=b.edges[:], offset=min(faza, min(wym) * 0.4), segments=2, profile=0.6, affect="EDGES")
    me = bpy.data.meshes.new("p")
    b.to_mesh(me)
    b.free()
    return dodaj(me, mat, czesc)


def walec(a, b_, r, mat, r2=None, n=20, czesc="kadlub"):
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    b = bmesh.new()
    bmesh.ops.create_cone(b, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=d.length,
                          matrix=Matrix.Translation((a + b_) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4())
    bmesh.ops.bevel(b, geom=[e for e in b.edges if e.calc_face_angle(0) > 1], offset=min(r * 0.18, 0.004), segments=2, affect="EDGES")
    me = bpy.data.meshes.new("w")
    b.to_mesh(me)
    b.free()
    return dodaj(me, mat, czesc)


def waz(punkty, r, mat, czesc="kadlub"):
    c = bpy.data.curves.new("waz", "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.resolution_u = "3D", r, 3, 8
    s = c.splines.new("NURBS")
    s.points.add(len(punkty) - 1)
    for q, x in zip(s.points, punkty):
        q.co = (*x, 1)
    s.use_endpoint_u, s.order_u = True, 3
    o = bpy.data.objects.new("waz", c)
    bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    return dodaj(me, mat, czesc)


def polkula(n, ziarno=1):
    """n kierunków z rozkładem cosinusowym wokół +Z (Hammersley)"""
    r = random.Random(ziarno).random()
    wy = []
    for i in range(n):
        u, v = (i + 0.5) / n, (i * 0.6180339887 + r) % 1
        s = math.sqrt(u)
        wy.append((s * math.cos(2 * math.pi * v), s * math.sin(2 * math.pi * v), math.sqrt(1 - u)))
    return wy


def zaslony(obiekty, podloga=None):
    """Drzewo do promieni ze wszystkich podanych obiektów (w układzie świata), opcjonalnie z podłogą na wysokości podloga"""
    w, t = [], []
    for o in obiekty:
        o.data.calc_loop_triangles()
        b = len(w)
        w += [o.matrix_world @ v.co for v in o.data.vertices]
        t += [tuple(b + i for i in x.vertices) for x in o.data.loop_triangles]
    if podloga is not None:
        b = len(w)
        w += [Vector((x, y, podloga)) for x, y in ((-20, -20), (20, -20), (20, 20), (-20, 20))]
        t += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
    return BVHTree.FromPolygons(w, t, all_triangles=True)


def ao(drzewo, p, n, kierunki, zasieg, odsun=0.004):
    x = n.orthogonal().normalized()
    y = n.cross(x)
    p = p + n * odsun
    suma = 0.0
    for a, b, c in kierunki:
        d = x * a + y * b + n * c
        h = drzewo.ray_cast(p, d, zasieg)
        suma += 1.0 if h[0] is None else min(1.0, (h[3] / zasieg)) ** 1.5
    return suma / len(kierunki)


def zapisz(sciezka, czesci, drzewo=None, promieni=40, zasieg=1.2):
    """czesci: [(nazwa ruchomej grupy, środek obrotu, [obiekty])]; ao liczy się raz na wierzchołek i normalną"""
    kier = polkula(promieni)
    spis, dane = [], bytearray()
    for nazwa, os_, obiekty in czesci:
        grupy = {}
        for o in obiekty:
            me = o.data
            me.calc_loop_triangles()
            m, nm = o.matrix_world, o.matrix_world.to_3x3().inverted().transposed()
            uv = me.uv_layers.active.data if me.uv_layers.active else None
            normy = me.corner_normals
            lustro = m.determinant() < 0
            for t in me.loop_triangles:
                mat = me.materials[t.material_index].name if me.materials else "brak"
                w, ind, spis_w = grupy.setdefault(mat, ([], [], {}))
                kolejnosc = t.loops if not lustro else (t.loops[0], t.loops[2], t.loops[1])
                for l in kolejnosc:
                    p = m @ me.vertices[me.loops[l].vertex_index].co
                    n = (nm @ Vector(normy[l].vector)).normalized()
                    u = tuple(uv[l].uv) if uv else (0.0, 0.0)
                    k = (round(p.x, 5), round(p.y, 5), round(p.z, 5), round(n.x, 2), round(n.y, 2), round(n.z, 2), round(u[0], 4), round(u[1], 4))
                    i = spis_w.get(k)
                    if i is None:
                        i = spis_w[k] = len(w)
                        w.append((p, n, u))
                    ind.append(i)
        pamiec = {}
        for mat, (w, ind, _) in grupy.items():
            def zaslonieta(p, n):
                if drzewo is None:
                    return 1.0
                k = (round(p.x, 3), round(p.y, 3), round(p.z, 3), round(n.x, 1), round(n.y, 1), round(n.z, 1))
                if k not in pamiec:
                    # siatka bywa odwrócona na lewą stronę: liczy się strona bardziej odsłonięta
                    pamiec[k] = max(ao(drzewo, p, n, kier, zasieg), ao(drzewo, p, -n, kier[::4], zasieg) if "Pintura" not in mat else 0)
                return pamiec[k]
            a = np.array([zaslonieta(p, n) for p, n, _ in w], np.float32)
            poz = np.array([(-(p.x - os_[0]), p.z - os_[2], -(p.y - os_[1])) for p, _, _ in w], np.float32)
            nor = np.array([(-n.x, n.z, -n.y) for _, n, _ in w], np.float32)
            uvs = np.array([u for _, _, u in w], np.float32)
            spis.append(dict(czesc=nazwa, material=mat, os=[-os_[0], os_[2], -os_[1]], wierzcholkow=len(w), indeksow=len(ind), od=len(dane)))
            for x in (poz, nor, uvs, a, np.array(ind, np.int32)):
                dane += x.tobytes()
    open(sciezka + ".bin", "wb").write(dane)
    json.dump(dict(czesci=spis), open(sciezka + ".json", "w"), indent=1)
    print("[siatka]", sciezka, sum(s["indeksow"] for s in spis) // 3, "trójkątów,", len(spis), "części,", len(dane) // 1024, "kB")
