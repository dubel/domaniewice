# Składa części z postac.py w jedną siatkę z atlasem i wypala mapy robocze (kolor źródłowy, normalna, położenie, AO, maska części).
#   blender.sh zloz.py --wariant zombie|zywy --atlas 4096   → build/zombie/<wariant>_siatka.blend, build/zombie/wypal/<wariant>_*.npy
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from wspolne import args, wyj, tri, PRE  # noqa: E402

A = args()
WAR = A.get("wariant", "zombie")
N = int(A.get("atlas", 2048))
bpy.ops.wm.open_mainfile(filepath=wyj(WAR + "_surowy.blend"))
S = bpy.context.scene
rig = bpy.data.objects["Szkielet"]
KOSCI = {b.name for b in rig.data.bones}
ob = {o.name.split(".")[-1]: o for o in bpy.data.objects if o.type == "MESH"}
cialo, suit, buty, wlosy = ob["Human"], ob["male_casualsuit05"], ob["shoes01"], ob["short02"]
brwi, rzesy, oczy, zeby, jezyk = ob["eyebrow002"], ob["eyelashes02"], ob["low-poly"], ob["teeth_base"], ob["tongue01"]
# numery części w masce
CZ = dict(skora=1, kurtka=2, buty=3, oczy=4, zeby=5, wlosy=6, brwi=7, zegarek=8)


def zastosuj(o):
    """kształt z kluczy na stałe, bez masek; zostają same wagi kości"""
    dg = bpy.context.evaluated_depsgraph_get()
    for m in o.modifiers:
        m.show_viewport = False
    dg.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    me.transform(o.matrix_world)
    o.modifiers.clear()
    if o.data.shape_keys:
        o.shape_key_clear()
    o.parent = None
    o.matrix_world = Matrix()
    o.data = me


for o in ob.values():
    zastosuj(o)


def B(n):
    b = rig.data.bones[PRE + n]
    return b.head_local.copy(), b.tail_local.copy()


def bm_z(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    return bm


def oddaj(bm, o):
    bm.to_mesh(o.data)
    bm.free()


# ---- skóra: głowa, szyja, dekolt, dłonie z nadgarstkiem ----
pomoc = {g.index for g in cialo.vertex_groups if g.name not in KOSCI}
nazwy = {g.index: g.name for g in cialo.vertex_groups}
helper = {g.index for g in cialo.vertex_groups if g.name == "HelperGeometry" or g.name.startswith("helper") or g.name.startswith("joint")}
PRZED = 0.55 if WAR == "zombie" else 0.05  # od którego miejsca przedramienia zostaje skóra pod rękawem


def ulamek(p, n):
    a, b = B(n + "ForeArm")[0], B(n + "Hand")[0]
    return (p - a).dot(b - a) / (b - a).length_squared


zost = []
for v in cialo.data.vertices:
    g = {x.group: x.weight for x in v.groups}
    if any(g.get(h, 0) > .01 for h in helper):
        zost.append(False)
        continue
    dom = max(((w, i) for i, w in g.items() if i not in pomoc), default=(0, None))[1]
    n = nazwy.get(dom, "").split(":")[-1]
    p = v.co
    ok = n in ("Head", "Neck") or (p.z > 1.27 and abs(p.x) < .13)
    if "Hand" in n or "ForeArm" in n:
        ok = ulamek(p, "Left" if n.startswith("Left") else "Right") > PRZED
    zost.append(ok)
bm = bm_z(cialo)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if not all(zost[v.index] for v in f.verts)], context="FACES")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
oddaj(bm, cialo)


# ---- rękawy podciągnięte, lewy mocniej (zegarek) ----
def podciagnij(o, n, ile, od=0.45):
    a, b = B(n + "ForeArm")[0], B(n + "Hand")[0]
    os_ = (b - a).normalized()
    zn = 1 if n == "Left" else -1
    for v in o.data.vertices:
        if v.co.x * zn < .3:
            continue
        t = (v.co - a).dot(b - a) / (b - a).length_squared
        if t > od and (v.co - a - os_ * (v.co - a).dot(os_)).length < .12:
            w = (t - od) / (1 - od)
            v.co -= os_ * ile * w
            # materiał marszczy się i poszerza przy mankiecie
            c = a + os_ * (v.co - a).dot(os_)
            v.co = c + (v.co - c) * (1 + .07 * w + .035 * w * math.sin(t * 38 + v.co.z * 9))


podciagnij(suit, "Left", .052)
podciagnij(suit, "Right", .018)

# ---- skóra zakryta ubraniem usunięta ----
drzewo = BVHTree.FromPolygons([tuple(v.co) for v in suit.data.vertices], [tuple(p.vertices) for p in suit.data.polygons])
bm = bm_z(cialo)
bm.normal_update()
zakryte = {v for v in bm.verts if v.co.z < 1.50 and drzewo.ray_cast(v.co + v.normal * .001, v.normal, .06)[0] is not None}
for _ in range(2 if WAR == "zombie" else 3):
    zakryte = {v for v in zakryte if all(e.other_vert(v) in zakryte for e in v.link_edges)}
bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v in zakryte for v in f.verts)], context="FACES")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
oddaj(bm, cialo)

# ---- skarpety zakryte nogawką ----
bm = bm_z(buty)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if min(v.co.z for v in f.verts) > .13], context="FACES")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
oddaj(bm, buty)


def rzedy_od_brzegu(bm, ile, filtr=lambda v: True):
    s = {v for v in bm.verts if v.is_boundary and filtr(v)}
    for _ in range(ile):
        s |= {e.other_vert(v) for v in s for e in v.link_edges}
    return s


def podszewka(o, grub=.0035, rzedy=2):
    """przy brzegach (mankiety, dół, poły, nogawki, kołnierz) druga, odwrócona warstwa: grubość materiału widoczna od środka"""
    bm = bm_z(o)
    bm.normal_update()
    bm.faces.ensure_lookup_table()
    # małe wyspy (kieszenie, klapki) podszewki nie potrzebują
    duze, widz = set(), set()
    for f0_ in bm.faces:
        if f0_ in widz:
            continue
        st, w = [f0_], []
        widz.add(f0_)
        while st:
            f = st.pop()
            w.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g not in widz:
                        widz.add(g)
                        st.append(g)
        if len(w) > 60:
            duze |= {v for f in w for v in f.verts}
    blisko = rzedy_od_brzegu(bm, rzedy, lambda v: v in duze)
    f0 = [f for f in bm.faces if all(v in blisko for v in f.verts)]
    brzeg = [e for e in bm.edges if e.is_boundary]
    dup = bmesh.ops.duplicate(bm, geom=f0)
    mapa = dup["vert_map"]
    nowe = [g for g in dup["geom"] if isinstance(g, bmesh.types.BMFace)]
    for v in {v for f in nowe for v in f.verts}:
        v.co -= v.normal * grub
    bmesh.ops.reverse_faces(bm, faces=nowe)
    uv = bm.loops.layers.uv.active
    for e in brzeg:
        a, b = e.verts
        if a not in mapa or b not in mapa:
            continue
        f = e.link_faces[0]
        la = {l.vert: l for l in f.loops}
        # kolejność zgodna z sąsiednią ścianą
        l = next(l for l in f.loops if l.edge == e)
        a, b = l.vert, l.link_loop_next.vert
        try:
            n = bm.faces.new((b, a, mapa[a], mapa[b]))
        except ValueError:
            continue
        n.smooth = True
        for lp, src in zip(n.loops, (b, a, a, b)):
            lp[uv].uv = la[src][uv].uv
    oddaj(bm, o)


podszewka(suit, rzedy=1)


def ogranicz(o, ile, chron=None):
    """redukcja do `ile` trójkątów; chron(p) = miejsca zostawione w pełnej gęstości"""
    t = tri(o)
    if t <= ile:
        return
    m = o.modifiers.new("D", "DECIMATE")
    m.ratio = ile / t
    m.use_collapse_triangulate = True
    if chron:
        g = o.vertex_groups.new(name="_red")
        g.add([v.index for v in o.data.vertices if not chron(v.co)], 1, "REPLACE")
        m.vertex_group = "_red"
        m.vertex_group_factor = 10
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier="D")
    if chron:
        o.vertex_groups.remove(o.vertex_groups["_red"])


# usta: z zębów zostaje to, co widać przez uchylone usta
if WAR == "zombie":
    c = sum((v.co for v in zeby.data.vertices), Vector()) / len(zeby.data.vertices)
    bm = bm_z(zeby)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y > c.y + .004], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    oddaj(bm, zeby)
print("PRZED REDUKCJĄ", {k: tri(o) for k, o in ob.items()})


# ---- zegarek na lewym nadgarstku, z cyferblatem 16:10 ----
def zegarek():
    a, b = B("LeftForeArm")[0], B("LeftHand")[0]
    os_ = (b - a).normalized()
    sk = BVHTree.FromPolygons([tuple(v.co) for v in cialo.data.vertices], [tuple(p.vertices) for p in cialo.data.polygons])
    sr = b - os_ * .016
    k1, k2 = B("LeftHandIndex1")[0], B("LeftHandPinky1")[0]
    pal = (B("LeftHandMiddle1")[0] - b).normalized()
    grzbiet = -(pal.cross(k1 - k2)).normalized()
    grzbiet = (grzbiet - os_ * grzbiet.dot(os_)).normalized()
    bok = os_.cross(grzbiet)
    M = 28
    # środek przekroju z promieni
    pr = []
    for i in range(M):
        k = 2 * math.pi * i / M
        d = grzbiet * math.cos(k) + bok * math.sin(k)
        hit = sk.ray_cast(sr + d * .08, -d, .08)
        pr.append((hit[0] - sr).length if hit[0] is not None else .026)
    pr = [min(max(x, .018), .036) for x in pr]
    pr = [(pr[i - 1] + 2 * pr[i] + pr[(i + 1) % M]) / 4 for i in range(M)]
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    # pasek: 4 rzędy (dół-brzeg, wierzch, wierzch, dół-brzeg)
    prof = [(-.0095, .0002), (-.009, .0022), (.009, .0022), (.0095, .0002)]
    V = [[bm.verts.new(sr + os_ * o_ + (grzbiet * math.cos(2 * math.pi * i / M) + bok * math.sin(2 * math.pi * i / M)) * (pr[i] + h)) for o_, h in prof] for i in range(M)]
    for i in range(M):
        j = (i + 1) % M
        for q in range(3):
            f = bm.faces.new((V[i][q], V[i][q + 1], V[j][q + 1], V[j][q]))
            for lp, (x, y) in zip(f.loops, ((q, i), (q + 1, i), (q + 1, i + 1), (q, i + 1))):
                lp[uv].uv = (.02 + .05 * x + .02 * (x > 1), .02 + .96 * y / M)
    # koperta: walec z fazą, tarcza osobno
    R, C = .0185, 28
    baza = sr + grzbiet * (pr[0] - .001)
    pier = []
    for rr, h in ((R * .94, 0), (R, .0015), (R, .0068), (R * .9, .0086), (R * .86, .0078)):
        pier.append([bm.verts.new(baza + grzbiet * h + (os_ * math.cos(2 * math.pi * i / C) + bok * math.sin(2 * math.pi * i / C)) * rr) for i in range(C)])
    for q in range(len(pier) - 1):
        for i in range(C):
            j = (i + 1) % C
            f = bm.faces.new((pier[q][i], pier[q][j], pier[q + 1][j], pier[q + 1][i]))
            for lp, (x, y) in zip(f.loops, ((q, i), (q, i + 1), (q + 1, i + 1), (q + 1, i))):
                lp[uv].uv = (.25 + .04 * x, .02 + .96 * y / C)
    f = bm.faces.new(pier[-1])
    for lp, i in zip(f.loops, range(C)):
        lp[uv].uv = (.72 + .24 * math.cos(2 * math.pi * i / C), .5 - .24 * math.sin(2 * math.pi * i / C))
    # koronka
    kor = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=.0024, radius2=.0024, depth=.004)["verts"]
    q = grzbiet.cross(os_)
    obr = Matrix((q, grzbiet, os_)).transposed().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(baza + os_ * (R + .0015) + grzbiet * .004) @ obr, verts=kor)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.smooth = len(f.verts) == 4
    me = bpy.data.meshes.new("zegarek")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("zegarek", me)
    S.collection.objects.link(o)
    g = o.vertex_groups.new(name=PRE + "LeftForeArm")
    g.add(range(len(me.vertices)), .6, "REPLACE")
    g = o.vertex_groups.new(name=PRE + "LeftHand")
    g.add(range(len(me.vertices)), .4, "REPLACE")
    return o


zeg = zegarek()


# ---- włosy: kępki kart na skalpie zamiast „hełmu” z MakeHuman (z niego tylko zasięg owłosienia) ----
OCZY_Z = sum(v.co.z for v in oczy.data.vertices) / len(oczy.data.vertices)


def karty(ile=400, ziarno=5):
    from mathutils import noise
    import random
    g = random.Random(ziarno)
    sk = BVHTree.FromPolygons([tuple(v.co) for v in cialo.data.vertices], [tuple(p.vertices) for p in cialo.data.polygons])
    wlosy.data.calc_loop_triangles()
    trojk = [(t.area, [wlosy.data.vertices[i].co.copy() for i in t.vertices]) for t in wlosy.data.loop_triangles]
    sumy, suma = [], 0
    for t in trojk:
        suma += t[0]
        sumy.append(suma)
    zmax = max(v.co.z for v in cialo.data.vertices)
    zmin = min(v.co.z for v in wlosy.data.vertices)
    srod = Vector((0, .02, zmax - .10))
    czub = Vector((.012, .045, zmax))
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    nl = bm.verts.layers.float_vector.new("n_wl")
    n_ = 0
    prob = 0
    while n_ < ile and prob < 20000:
        prob += 1
        _, (a, b, c) = g.choices(trojk, cum_weights=sumy)[0]
        r1, r2 = math.sqrt(g.random()), g.random()
        p = a * (1 - r1) + b * r1 * (1 - r2) + c * r1 * r2
        hit = sk.ray_cast(p + (p - srod).normalized() * .06, -(p - srod).normalized(), .12)
        if hit[0] is None:
            continue
        k, n = hit[0], hit[1]
        # linia włosów: czoło wolne, skronie i kark niżej (ta sama w tekstury.py)
        if k.z < OCZY_Z + .070 - .85 * (k.y + .10) + .014 * noise.noise(k * 60) or (k.y < -.02 and k.z < OCZY_Z + .028):
            continue
        # łysiejące miejsca
        if noise.noise(k * 28) + .35 * noise.noise(k * 70) < g.uniform(-.65, -.10):
            continue
        d = k - czub
        d.y -= .035 if k.y < 0 else 0
        d = d - n * d.dot(n)
        if d.length < 1e-3:
            continue
        d.normalize()
        w = n.cross(d)
        q = g.gauss(0, .30)
        d = (d * math.cos(q) + w * math.sin(q)).normalized()
        w = n.cross(d).normalized()
        L = g.uniform(.026, .046)
        if k.z < zmin + .035:
            L *= .55
        S_ = g.uniform(.008, .013)
        lift = g.uniform(.12, .34)
        pk = [k - n * .0015, k + d * L * .5 + n * L * lift, k + d * L + n * L * lift * .9]
        for i in (1, 2):
            loc, nn, _, dd = sk.find_nearest(pk[i])
            if (pk[i] - loc).dot(nn) < .002:
                pk[i] = loc + nn * .0025
        pole = g.randrange(4)
        lustro = g.random() < .5
        rz = []
        for i, pp in enumerate(pk):
            t = i / 2
            para = []
            for zn in (-1, 1):
                v = bm.verts.new(pp + w * zn * S_ * (1 - .25 * t))
                v[nl] = (n * .85 + w * zn * .45 + d * .25 * t).normalized()
                para.append(v)
            rz.append(para)
        for i in range(2):
            f = bm.faces.new((rz[i][1], rz[i][0], rz[i + 1][0], rz[i + 1][1]))
            for lp, (uu, vv) in zip(f.loops, ((1, i / 2), (0, i / 2), (0, i / 2 + .5), (1, i / 2 + .5))):
                uu = 1 - uu if lustro else uu
                lp[uv].uv = ((pole + .01 + .98 * uu) / 4, vv)
        n_ += 1
    me = bpy.data.meshes.new("karty")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("karty", me)
    S.collection.objects.link(o)
    o.vertex_groups.new(name=PRE + "Head").add(range(len(me.vertices)), 1, "REPLACE")
    print("karty włosów", n_)
    return o


if WAR == "zombie":
    k_ = karty()
    bpy.data.objects.remove(wlosy)
    wlosy = k_


# ---- redukcja do budżetu ----
def rozdziel(o, kryt):
    """odcina ściany spełniające kryt do nowego obiektu"""
    bm = bm_z(o)
    out = bm.copy()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if kryt(f.calc_center_median())], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.delete(out, geom=[f for f in out.faces if not kryt(f.calc_center_median())], context="FACES")
    bmesh.ops.delete(out, geom=[v for v in out.verts if not v.link_faces], context="VERTS")
    n = o.copy()
    n.data = o.data.copy()
    S.collection.objects.link(n)
    oddaj(out, n)
    oddaj(bm, o)
    return n


rece = rozdziel(cialo, lambda c: abs(c.x) > .3)
if WAR == "zombie":
    ogranicz(rece, 2900)
    ogranicz(cialo, 5700, lambda p: p.y < -.095 and OCZY_Z - .10 < p.z < OCZY_Z + .025 and abs(p.x) < .055)
    ogranicz(suit, 6700)
    ogranicz(buty, 1300)
    ogranicz(zeby, 480)
    ogranicz(jezyk, 100)
CZESCI = [(cialo, "skora"), (rece, "skora"), (suit, "kurtka"), (buty, "buty"), (oczy, "oczy"), (zeby, "zeby"), (jezyk, "zeby"),
          (wlosy, "wlosy"), (brwi, "brwi"), (rzesy, "brwi"), (zeg, "zegarek")]
print("TRÓJKĄTY", [(o.name, tri(o)) for o, _ in CZESCI], sum(tri(o) for o, _ in CZESCI))


# ---- materiały do wypalania: tekstura źródłowa po starym UV ----
def obraz(o, slowo):
    for m in o.data.materials:
        for n in (m.node_tree.nodes if m and m.use_nodes else ()):
            if n.type == "TEX_IMAGE" and n.image and slowo in n.image.name.lower():
                return n.image
    return None


UDANE = os.path.join(wyj("blender"), "extensions", ".user", "blender_org", "mpfb", "data")


def wczytaj(*p, dane=False):
    im = bpy.data.images.load(os.path.join(UDANE, *p))
    if dane:
        im.colorspace_settings.name = "Non-Color"
    return im


TEX = {
    "skora": (wczytaj("skins", "old_caucasian_male", "old_lightskinned_male_diffuse.png"), None),
    "kurtka": (wczytaj("clothes", "male_casualsuit05", "male_casualsuit05_diffuse.png"), wczytaj("clothes", "male_casualsuit05", "male_casualsuit05_normal.png", dane=True)),
    "buty": (wczytaj("clothes", "shoes01", "shoes01_diffuse.png"), wczytaj("clothes", "shoes01", "shoes01_normal.png", dane=True)),
    "wlosy": (bpy.data.images.load(wyj("wypal", "karty.png")), None),
    "zegarek": (bpy.data.images.load(wyj("wypal", "zegarek.png")), None),
}
nowe = []
for o, cz in CZESCI:
    kol, nrm = TEX.get(cz) or (obraz(o, ""), None)
    m = bpy.data.materials.new(f"w_{o.name}")
    m.use_nodes = True
    m["czesc"] = CZ[cz]
    nt = m.node_tree
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "zrodlo"
    t = nt.nodes.new("ShaderNodeTexImage")
    t.name = "KOLOR"
    t.image = kol
    nt.links.new(uv.outputs[0], t.inputs[0])
    if nrm:
        t2 = nt.nodes.new("ShaderNodeTexImage")
        t2.image = nrm
        nt.links.new(uv.outputs[0], t2.inputs[0])
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.uv_map = "zrodlo"
        nm.inputs["Strength"].default_value = 1.0
        nt.links.new(t2.outputs[0], nm.inputs["Color"])
        nt.links.new(nm.outputs[0], next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED").inputs["Normal"])
    nowe.append(m)
    o.data.materials.clear()
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.material_index = 0
    uvl = o.data.uv_layers
    akt = uvl.active or uvl[0]
    for u in [u.name for u in uvl if u.name != akt.name]:
        uvl.remove(uvl[u])
    uvl[0].name = "zrodlo"
    uvl.new(name="UVMap", do_init=True)
    for g in list(o.vertex_groups):
        if g.name not in KOSCI:
            o.vertex_groups.remove(g)
    for ca in list(o.data.color_attributes):
        o.data.color_attributes.remove(ca)

# ---- wyspy UV: gęstość względem powierzchni razy waga części, pakowanie ----
GEST = {"skora": 1.0, "kurtka": .80, "buty": .8, "oczy": 1.6, "zeby": 1.0, "wlosy": .9, "brwi": .9, "zegarek": 1.8}
if WAR != "zombie":
    GEST = dict.fromkeys(GEST, 1.0) | {"zegarek": 1.6}
bpy.ops.object.select_all(action="DESELECT")
if WAR != "zombie":
    for o, _ in CZESCI:
        if o not in (rece, suit, zeg):
            bpy.data.objects.remove(o)
    # z ubrania zostają rękawy, z rąk przedramiona z dłońmi
    bm = bm_z(suit)

    def poza(c):
        n = "Left" if c.x > 0 else "Right"
        a, b = B(n + "ForeArm")[0], B(n + "Hand")[0]
        os_ = (b - a).normalized()
        return not (abs(c.x) > .3 and (c - a).dot(os_) > -.03 and (c - a - os_ * (c - a).dot(os_)).length < .16)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if poza(f.calc_center_median())], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    oddaj(bm, suit)
    m = suit.modifiers.new("S", "SUBSURF")
    m.levels = 1
    bpy.context.view_layer.objects.active = suit
    bpy.ops.object.modifier_apply(modifier="S")
    CZESCI = [(rece, "skora"), (suit, "kurtka"), (zeg, "zegarek")]


def skala_wysp(o, waga, twarz, nr):
    """każda wyspa: pole UV = pole 3D × waga²; twarz i dłonie gęściej"""
    bm = bm_z(o)
    uv = bm.loops.layers.uv["UVMap"]
    widz, wysp = set(), []
    for f0 in bm.faces:
        if f0 in widz:
            continue
        st, w = [f0], []
        widz.add(f0)
        while st:
            f = st.pop()
            w.append(f)
            for l in f.loops:
                for l2 in l.edge.link_loops:
                    g = l2.face
                    if g in widz:
                        continue
                    a1, b1 = l[uv].uv, l.link_loop_next[uv].uv
                    a2, b2 = l2[uv].uv, l2.link_loop_next[uv].uv
                    if ((a1 - b2).length < 1e-5 and (b1 - a2).length < 1e-5) or ((a1 - a2).length < 1e-5 and (b1 - b2).length < 1e-5):
                        widz.add(g)
                        st.append(g)
        wysp.append(w)
    naj = max(wysp, key=len)
    for w in wysp:
        p3 = sum(f.calc_area() for f in w)
        p2 = 0
        for f in w:
            u = [l[uv].uv for l in f.loops]
            p2 += abs(sum(u[i].x * u[(i + 1) % len(u)].y - u[(i + 1) % len(u)].x * u[i].y for i in range(len(u)))) / 2
        k = waga * math.sqrt(p3 / max(p2, 1e-9))
        if twarz:
            k *= twarz if w is naj or not o.name == "Human" else .55
        k = min(k * .2, 8)
        c = sum((l[uv].uv for f in w for l in f.loops), Vector((0, 0))) / sum(len(f.loops) for f in w)
        for f in w:
            for l in f.loops:
                l[uv].uv = c + (l[uv].uv - c) * k
    for f in bm.faces:
        for l in f.loops:
            l[uv].uv.x += 12 * nr
    oddaj(bm, o)
    return len(wysp)


for nr, (o, cz) in enumerate(CZESCI):
    if o.name == "karty":
        # kępki dzielą cztery pola tekstury: jedna wspólna wyspa 7 × 7 cm odpowiednika
        for l in o.data.uv_layers["UVMap"].data:
            l.uv = (l.uv.x * .022 * 4 + 12 * nr, l.uv.y * .04 * 1.6)
        continue
    n = skala_wysp(o, GEST[cz], {cialo: 1.9, rece: 1.45}.get(o, 1) if WAR == "zombie" else 1.25 if o is rece else 1, nr)
    print("wyspy", o.name, n)
for o, _ in CZESCI:
    o.data.uv_layers.active = o.data.uv_layers["UVMap"]
    o.data.uv_layers["UVMap"].active_render = True
    o.select_set(True)
gl = CZESCI[0][0]
bpy.context.view_layer.objects.active = gl
bpy.ops.object.join()
gl.name = gl.data.name = "Zombie" if WAR == "zombie" else "Rece"
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.select_all(action="SELECT")
bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=.0022, shape_method="CONCAVE", merge_overlap=True)
bpy.ops.object.mode_set(mode="OBJECT")
u = np.empty(len(gl.data.uv_layers["UVMap"].data) * 2, np.float32)
gl.data.uv_layers["UVMap"].data.foreach_get("uv", u)
print("UV zakres", u.min(), u.max())

# ---- wagi: max 4, znormalizowane ----
bpy.context.view_layer.objects.active = gl
bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
bpy.ops.object.vertex_group_clean(group_select_mode="ALL", limit=.01)
bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
bez = [v.index for v in gl.data.vertices if not v.groups]
print("wierzchołki bez wag:", len(bez), "| max wag:", max(len(v.groups) for v in gl.data.vertices))
# karty włosów cieniowane jak czaszka pod nimi
at = gl.data.attributes.get("n_wl")
if at:
    nn = np.empty(len(gl.data.vertices) * 3, np.float32)
    at.data.foreach_get("vector", nn)
    nn = nn.reshape(-1, 3)
    vn = np.empty(len(gl.data.vertices) * 3, np.float32)
    gl.data.vertices.foreach_get("normal", vn)
    vn = vn.reshape(-1, 3)
    m = np.linalg.norm(nn, axis=1) > .1
    vn[m] = nn[m]
    for p in gl.data.polygons:
        p.use_smooth = True
    gl.data.normals_split_custom_set_from_vertices(vn.tolist())
    gl.data.attributes.remove(at)
gl.parent = rig
m = gl.modifiers.new("Armature", "ARMATURE")
m.object = rig
for p in gl.data.polygons:
    p.use_smooth = True
print("RAZEM TRÓJKĄTÓW", tri(gl), "wierzchołków", len(gl.data.vertices))
bpy.ops.wm.save_as_mainfile(filepath=wyj(WAR + "_siatka.blend"))

# ---- wypalanie map roboczych ----
if A.get("bez_wypalania"):
    sys.exit(0)
S.render.engine = "CYCLES"
S.cycles.device = "CPU"
S.render.bake.use_selected_to_active = False
S.render.bake.margin = 0
S.render.bake.target = "IMAGE_TEXTURES"
for o in bpy.data.objects:
    o.select_set(o is gl)
bpy.context.view_layer.objects.active = gl
MAT = list(gl.data.materials)


def wypal(nazwa, typ, zrob=None, probki=1, kanaly=3):
    im = bpy.data.images.new(nazwa, N, N, alpha=True, float_buffer=True)
    im.colorspace_settings.name = "Non-Color"
    im.generated_color = (0, 0, 0, 0)
    sprz = []
    for m in MAT:
        nt = m.node_tree
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = im
        wy = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        e = None
        if zrob:
            e = nt.nodes.new("ShaderNodeEmission")
            zrob(m, nt, e)
            nt.links.new(e.outputs[0], wy.inputs[0])
        for n in nt.nodes:
            n.select = False
        t.select = True
        nt.nodes.active = t
        sprz.append((nt, t, e, wy, bs))
    bpy.context.view_layer.update()
    S.cycles.samples = probki
    bpy.ops.object.bake(type=typ, margin=0, use_clear=True)
    a = np.empty(N * N * 4, np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(N, N, 4)[::-1]
    np.save(wyj("wypal", f"{WAR}_{nazwa}.npy"), a[..., :kanaly].astype(np.float32 if nazwa == "poz" else np.float16))
    for nt, t, e, wy, bs in sprz:
        nt.nodes.remove(t)
        if e:
            nt.nodes.remove(e)
            nt.links.new(bs.outputs[0], wy.inputs[0])
    bpy.data.images.remove(im)
    print("WYPALONO", nazwa)


def z_koloru(m, nt, e):
    nt.links.new(nt.nodes["KOLOR"].outputs["Color"], e.inputs[0])


def z_alfy(m, nt, e):
    k = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(nt.nodes["KOLOR"].outputs["Alpha"], k.inputs[0])
    k.inputs[1].default_value = m["czesc"] / 10
    k.inputs[2].default_value = 1
    nt.links.new(k.outputs[0], e.inputs[0])


def z_pola(pole):
    def f(m, nt, e):
        g = nt.nodes.new("ShaderNodeNewGeometry")
        nt.links.new(g.outputs[pole], e.inputs[0])
    return f


def z_uv(m, nt, e):
    u = nt.nodes.new("ShaderNodeUVMap")
    u.uv_map = "zrodlo"
    nt.links.new(u.outputs[0], e.inputs[0])


wypal("kolor", "EMIT", z_koloru)
wypal("uvz", "EMIT", z_uv, kanaly=2)
wypal("maska", "EMIT", z_alfy)
wypal("poz", "EMIT", z_pola("Position"))
wypal("nrmw", "EMIT", z_pola("Normal"))
wypal("nrm", "NORMAL", probki=4)
wypal("ao", "AO", probki=int(A.get("ao", 24)), kanaly=1)
