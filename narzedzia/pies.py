"""Bezpański kundel z modelu Fox (Khronos glTF Sample Assets, licencje w docs/CREDITS.md): inne proporcje, gęstsza siatka, sierść z kart, własna tekstura.

    narzedzia/lim.sh blender -b --python narzedzia/pies.py -- build/pies/zrodlo/Fox.glb      -> build/pies/pies.fbx, pies_kolor.png, pies_siersc.png

Szkielet, tułów i klipy Survey, Walk i Run zostają. Lisia głowa odpada: psia jest wyrzeźbiona z brył (pole odległości zamienione na siatkę),
z kufą, wargami, brwiami, osadzonymi oczami i stojącymi uszami. Przód psa to −Y, wysokość w kłębie ok. 0,55 m."""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CEL = os.path.join(ROOT, "build/pies")
L = random.Random(77)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[-1])
sk = next(o for o in bpy.data.objects if o.type == "ARMATURE")
lis = next(o for o in bpy.data.objects if o.type == "MESH" and o.find_armature())
for o in list(bpy.data.objects):
    if o.type == "MESH" and o is not lis:
        bpy.data.objects.remove(o)

# ---------- układ: w glTF lis patrzy w +Z, po imporcie w −Y; jednostki to centymetry
me = lis.data
V = np.array([lis.matrix_world @ v.co for v in me.vertices])
print("[pies] zakres", V.min(0).round(1), V.max(0).round(1))
bpy.context.view_layer.objects.active = lis
bpy.ops.object.select_all(action="DESELECT")
lis.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=0.05)
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode="OBJECT")

grupy = {g.index: g.name for g in lis.vertex_groups}


def waga(v, *nazwy):
    return sum(g.weight for g in v.groups if any(n in grupy[g.group] for n in nazwy))


kosci = {b.name: (sk.matrix_world @ b.head_local, sk.matrix_world @ b.tail_local) for b in sk.data.bones}
M, Mi = lis.matrix_world.copy(), lis.matrix_world.inverted()
glowa = next(v[0] for k, v in kosci.items() if "Head" in k)
for v in me.vertices:
    p = M @ v.co
    h, ogon, nogi, tulow = waga(v, "Head"), waga(v, "Tail"), waga(v, "Arm", "Hand", "Leg", "Foot"), waga(v, "Spine", "Hip", "Neck")
    if ogon > 0.4:      # kita → zwykły ogon
        o = min((a + (b - a) * max(0, min(1, (p - a).dot(b - a) / max((b - a).length_squared, 1e-6))) for n, (a, b) in kosci.items() if "Tail" in n), key=lambda q: (q - p).length)
        p = o + (p - o) * (1 - 0.45 * ogon)
    if nogi > 0.6:      # grubsze łapy
        o = min((a + (b - a) * max(0, min(1, (p - a).dot(b - a) / max((b - a).length_squared, 1e-6))) for n, (a, b) in kosci.items() if any(x in n for x in ("Arm", "Hand", "Leg", "Foot"))), key=lambda q: (q - p).length)
        d = p - o
        p = o + Vector((d.x * 1.30, d.y * 1.22, d.z))
    if tulow > 0.5:
        p.x *= 1.14
    v.co = Mi @ p

m = lis.modifiers.new("gestosc", "SUBSURF")
m.levels = m.render_levels = 2
bpy.ops.object.modifier_move_to_index(modifier=m.name, index=0)
bpy.ops.object.modifier_apply(modifier=m.name)
me = lis.data


# ---------- głowa: pole odległości z brył o miękkich stykach, w centymetrach od stawu szyi
def leb(p):
    """Odległość ze znakiem od powierzchni psiej głowy; p: (..., 3), symetria w x"""
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]

    def elips(c, r):
        q = np.stack([x - c[0], y - c[1], z - c[2]], -1) / np.array(r)
        k = np.sqrt((q ** 2).sum(-1))
        return k * (k - 1) / np.maximum(np.sqrt(((q / np.array(r)) ** 2).sum(-1)), 1e-6)

    def stozek(a, b, ra, rb, sx=1.0, sz=1.0):
        a, b = np.array(a, float), np.array(b, float)
        q = np.stack([x - a[0], y - a[1], z - a[2]], -1)
        t = np.clip((q @ (b - a)) / ((b - a) ** 2).sum(), 0, 1)
        d = q - t[..., None] * (b - a)
        return (np.sqrt((d[..., 0] / sx) ** 2 + d[..., 1] ** 2 + (d[..., 2] / sz) ** 2) - (ra + (rb - ra) * t)) * min(sx, sz)

    def suma(a, b, k):
        h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
        return b + (a - b) * h - k * h * (1 - h)

    def bez(a, b, k):
        return -suma(-a, b, k)

    d = elips((0, -8.2, 3.6), (6.5, 8.6, 6.0))                                     # czaszka
    d = suma(d, elips((3.9, -8.6, -.4), (3.4, 5.6, 4.6)), 2.6)                     # policzki, mięśnie żuchwy
    d = suma(d, stozek((0, -12.5, .6), (0, -24.0, -1.0), 4.4, 3.05, .95, .88), 2.8)     # kufa
    d = suma(d, elips((1.65, -21.4, -2.5), (2.05, 4.2, 1.85)), 1.0)                  # fafle
    d = suma(d, elips((2.7, -13.6, 5.7), (2.1, 2.3, 1.15)), 1.4)                    # łuki brwiowe
    zuchwa = stozek((0, -9.5, -4.0), (0, -22.2, -4.15), 2.9, 1.65, 1.05, .8)
    d = suma(d, zuchwa, .55)
    szpara = np.maximum(np.abs(z + 3.45 + .09 * (y + 23)) - .16, np.maximum(y + 13.2, 1.35 - np.sqrt(np.maximum(d + 1.6, 0)) * 0 - 9))
    d = bez(d, np.maximum(szpara, -(d + .75)), .22)                                # szczelina pyska, płytka
    d = suma(d, elips((0, -26.2, .25), (1.7, 1.25, 1.3)), .35)                    # nos
    d = bez(d, elips((.75, -27.45, .15), (.42, .6, .38)), .18)                      # nozdrza
    d = bez(d, elips((3.55, -15.2, 3.75), (1.35, 1.5, 1.0)), .9)                    # oczodoły
    d = suma(d, stozek((0, -5, .5), (0, 7, -5.5), 8.1, 10.4), 4.0)                   # szyja
    # Ucho: spłaszczony stożek z wybraną małżowiną, lekko na zewnątrz, czubek opada do przodu
    os_ = np.clip((z - 6.5) / 9.6, 0, 1)
    cx, cy = 4.3 + 2.9 * os_, -5.4 - 1.0 * os_ - 3.4 * np.maximum(0, os_ - .55) ** 1.3
    sz = np.sqrt(np.maximum(1 - os_ ** 1.35, 0))
    ucho = (np.sqrt(((x - cx) / 3.3) ** 2 + ((y - cy) / 1.25) ** 2) - sz) * 1.2
    ucho = np.maximum(ucho, np.maximum(6.5 - z, z - 16))
    maz = (np.sqrt(((x - cx) / 2.5) ** 2 + ((y - cy + 1.15) / 1.3) ** 2) - sz * .92) * 1.2
    ucho = bez(ucho, np.maximum(maz, 8.3 - z), .35)
    return suma(d, ucho, 1.3)


def siatka(f, lo, hi, h):
    """Powierzchnia zerowa pola jako czworokąty: jeden wierzchołek na komórkę, w średniej z przecięć jej krawędzi"""
    osie = [np.arange(a, b, h) for a, b in zip(lo, hi)]
    G = f(np.stack(np.meshgrid(*osie, indexing="ij"), -1))
    n = np.array(G.shape) - 1
    suma_, ile = np.zeros((*n, 3)), np.zeros(n)
    rogi = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    W_ = {r: G[r[0]:r[0] + n[0], r[1]:r[1] + n[1], r[2]:r[2] + n[2]] for r in rogi}
    for a in rogi:
        for o in range(3):
            if a[o]:
                continue
            b = tuple(1 if q == o else a[q] for q in range(3))
            u, v = W_[a], W_[b]
            m = (u < 0) != (v < 0)
            t = np.where(m, u / np.where(m, u - v, 1), 0)
            for q in range(3):
                suma_[..., q] += m * (a[q] + (t if q == o else 0))
            ile += m
    jest = ile > 0
    nr = -np.ones(n, int)
    nr[jest] = np.arange(jest.sum())
    kom = np.argwhere(jest)
    wierz_ = (kom + suma_[jest] / ile[jest][:, None]) * h + np.array(lo)
    scian_ = []
    for o in range(3):
        a, b = (o + 1) % 3, (o + 2) % 3
        sl = [slice(1, n[q]) for q in range(3)]
        s0, s1 = list(sl), list(sl)
        s0[o], s1[o] = slice(0, n[o]), slice(1, n[o] + 1)
        u, v = G[tuple(s0)], G[tuple(s1)]
        for c in np.argwhere((u < 0) != (v < 0)):
            c0 = c + np.array([0 if q == o else 1 for q in range(3)])
            ea, eb = np.eye(3, dtype=int)[a], np.eye(3, dtype=int)[b]
            f_ = [nr[tuple(c0 - ea - eb)], nr[tuple(c0 - eb)], nr[tuple(c0)], nr[tuple(c0 - ea)]]
            scian_.append(f_ if G[tuple(c0)] < 0 else f_[::-1])
    return wierz_, scian_


import bmesh

bm = bmesh.new()
bm.from_mesh(me)
wg = bm.verts.layers.deform.active
nr_glowy = next(i for i, n in grupy.items() if "Head" in n)
nr_szyi = next(i for i, n in grupy.items() if "Neck" in n)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v[wg].get(nr_glowy, 0) > .55 and (M @ v.co - glowa).y < -1.0], context="VERTS")
uvw = bm.loops.layers.uv.active
Gw, Gs = siatka(leb, (-11.5, -30, -15), (11.5, 11, 20), .5)
nowe = [bm.verts.new(Mi @ (glowa + Vector(p))) for p in Gw]
for v, p in zip(nowe, Gw):
    k = float(np.clip((3.5 - p[1]) / 8, 0, 1))
    v[wg][nr_glowy] = k
    if k < 1:
        v[wg][nr_szyi] = 1 - k
GLOWA = len(me.materials)
for f_ in Gs:
    q = bm.faces.new([nowe[i] for i in f_])
    q.material_index = GLOWA
    q.smooth = True
    # rozwinięcie: rzut z tej strony, w którą patrzy ściana (boki, góra, dół, przód, tył), każdy w swoim polu tekstury
    q.normal_update()
    n_ = q.normal
    o = max(range(3), key=lambda i: abs(n_[i]))
    if o == 2 and n_[2] < 0 and Gw[f_[0]][2] > 1:
        o = 1      # górna powieka patrzy w dół, ale jej miejsce jest na pysku, nie na podgardlu
    pole = {(0, 0): 0, (0, 1): 1, (2, 1): 2, (2, 0): 3, (1, 0): 4, (1, 1): 5}[(o, int(n_[o] > 0))]
    a_, b_ = ((1, 2), (0, 2), (0, 1))[o]
    for l, i in zip(q.loops, f_):
        d = Gw[i]
        l[uvw].uv = ((pole % 3 + .02 + .96 * (d[a_] - (-30, -15.5)[a_ == 0]) / (41, 31)[a_ == 0]) / 3, (pole // 3 + .02 + .96 * (d[b_] - (-15, -30)[b_ == 1]) / (35, 41)[b_ == 1]) / 2)
bm.to_mesh(me)
bm.free()
me.update()
me.shade_smooth()
print("[pies] głowa:", len(Gw), "wierzchołków")

# ---------- tekstura: kundel podpalany, siodło czarne, pierś i łapy jasne
R = 1024
uv = np.empty(len(me.loops) * 2)
me.uv_layers[0].data.foreach_get("uv", uv)
uv = uv.reshape(-1, 2)
P = np.array([lis.matrix_world @ v.co for v in me.vertices])
Nn = np.array([(lis.matrix_world.to_3x3() @ v.normal).normalized() for v in me.vertices])
lo, hi = P.min(0), P.max(0)
gdzie_glowa = np.array(glowa)
W = np.array([[waga(v, "Head"), waga(v, "Tail"), waga(v, "Arm", "Hand", "Leg", "Foot"), waga(v, "Hand", "Foot")] for v in me.vertices])


def barwa(p, n, w):
    """Barwa sierści (sRGB 0..1) w punkcie ciała"""
    s = noise.noise(Vector(p) * 0.09) * 0.5 + noise.noise(Vector(p) * 0.3) * 0.3
    h = (p[2] - lo[2]) / (hi[2] - lo[2])
    ruda, czarna, jasna = np.array((0.47, 0.32, 0.19)), np.array((0.115, 0.095, 0.085)), np.array((0.70, 0.60, 0.47))
    k = ruda * (1 + 0.25 * s)
    grzbiet = np.clip((n[2] - 0.05 + 0.5 * s) * 2.2, 0, 1) * (1 - w[2] * 0.8) * (1 - 0.6 * w[0])
    k = k * (1 - grzbiet) + czarna * grzbiet
    spod = np.clip((-n[2] - 0.15 + 0.4 * s) * 2.5, 0, 1) * (1 - w[1])
    k = k * (1 - spod) + jasna * spod
    lapy = np.clip((w[3] - 0.35) * 2, 0, 1)
    k = k * (1 - lapy) + jasna * 0.85 * lapy
    d = np.array(p) - gdzie_glowa
    if w[0] > 0.5 and d[1] < 3:
        x = abs(d[0])
        rob = lambda a, b, t: float(np.clip((t - a) / (b - a), 0, 1))
        k = ruda * (.95 + .25 * s)
        k = k + (jasna - k) * rob(-1.5, -4.5, d[2] + 1.2 * s) * .8      # podgardle
        k = k + (jasna * .9 - k) * rob(3.2, 5.2, x) * rob(-8, -12, d[1]) * rob(4, 0, d[2]) * .45      # policzki
        k = k + (czarna - k) * rob(4.5, 7.5, d[2] + 1.5 * s) * rob(-15.5, -12.5, d[1]) * .55      # czoło
        k = k + (czarna - k) * rob(-15.5, -21, d[1] + 1.8 * s) * .82      # ciemna kufa
        k = k + (czarna * .7 - k) * rob(9, 12, d[2]) * rob(-1, 1, d[1] + 6.2)      # tył uszu
        k = k + (np.array((.42, .30, .26)) - k) * rob(8.5, 10, d[2]) * rob(-6.0, -6.8, d[1]) * .8      # małżowina
        oko = math.hypot((x - 3.65) / 1.25, (d[2] - 3.75) / .95)
        k = k + (czarna * .42 - k) * rob(1.5, 1.05, oko) * rob(-10, -12, d[1])      # powieki
        if math.hypot(x / 1.7, (d[1] + 26.4) / 1.6, (d[2] - .25) / 1.4) < 1.06:
            k = np.array((.045, .042, .045))      # nos
        elif d[1] < -13 and abs(d[2] + 3.45 + .09 * (d[1] + 23)) < .34 and x > .3:
            k = czarna * .45      # wargi
    return np.clip(k, 0, 1)


obrazy = [np.full((R, R, 3), (0.40, 0.28, 0.18)), np.full((R, R, 3), (0.30, 0.21, 0.14))]      # tułów, głowa
me.calc_loop_triangles()
B = np.array([barwa(P[i], Nn[i], W[i]) for i in range(len(P))])
for t in me.loop_triangles:
    im = obrazy[t.material_index]
    a = uv[list(t.loops)] * R
    i = list(t.vertices)
    x0, y0 = np.floor(a.min(0)).astype(int) - 1
    x1, y1 = np.ceil(a.max(0)).astype(int) + 1
    X, Y = np.meshgrid(np.arange(max(x0, 0), min(x1, R)), np.arange(max(y0, 0), min(y1, R)))
    if not X.size:
        continue
    d = (a[1, 1] - a[2, 1]) * (a[0, 0] - a[2, 0]) + (a[2, 0] - a[1, 0]) * (a[0, 1] - a[2, 1])
    if abs(d) < 1e-9:
        continue
    q0 = ((a[1, 1] - a[2, 1]) * (X + .5 - a[2, 0]) + (a[2, 0] - a[1, 0]) * (Y + .5 - a[2, 1])) / d
    q1 = ((a[2, 1] - a[0, 1]) * (X + .5 - a[2, 0]) + (a[0, 0] - a[2, 0]) * (Y + .5 - a[2, 1])) / d
    q2 = 1 - q0 - q1
    w = (q0 > -.35) & (q1 > -.35) & (q2 > -.35)
    im[Y[w], X[w]] = q0[w, None] * B[i[0]] + q1[w, None] * B[i[1]] + q2[w, None] * B[i[2]]
g = np.random.default_rng(5)
for im in obrazy:
    im *= 1 + 0.16 * (g.random((R, R, 1)) - .5) + 0.10 * (np.repeat(g.random((R // 4, R, 1)), 4, 0) - .5)


def zapisz(tab, nazwa, alfa=None):
    h, w = tab.shape[:2]
    o = bpy.data.images.new(nazwa, w, h, alpha=alfa is not None)
    px = np.ones((h, w, 4))
    px[..., :3] = np.clip(tab, 0, 1)
    if alfa is not None:
        px[..., 3] = alfa
    o.pixels = px.ravel().tolist()
    o.filepath_raw = os.path.join(CEL, nazwa + ".png")
    o.file_format = "PNG"
    o.save()


zapisz(obrazy[0], "pies_kolor")
zapisz(obrazy[1], "pies_glowa")

# ---------- sierść: pęk włosów na karcie, cztery barwy w czterech kolumnach
KOL = np.array(((0.115, 0.095, 0.085), (0.30, 0.20, 0.13), (0.47, 0.32, 0.19), (0.70, 0.60, 0.47)))
S = 512
kar, alf = np.zeros((S, S, 3)), np.zeros((S, S))
for c in range(4):
    kar[:, c * S // 4:(c + 1) * S // 4] = KOL[c]
    for _ in range(46):
        x, skret, dl, gr, j = g.uniform(.12, .88), g.uniform(-.22, .22), g.uniform(.55, 1), g.uniform(1.1, 2.4), g.uniform(.65, 1.3)
        for y in range(int(dl * S)):
            t = y / (dl * S)
            sx = (c + np.clip(x + skret * t * t, .03, .97)) * S / 4
            r = gr * (1 - t) ** .6 + .3
            a, b = int(sx - r), int(sx + r) + 1
            kar[y, a:b] = KOL[c] * j * (.75 + .5 * t)
            alf[y, a:b] = 1
zapisz(kar, "pies_siersc", alf)

n0 = len(me.vertices)
pola = np.array([p.area * (4.2 if p.material_index == GLOWA else 1) for p in me.polygons])      # na głowie sierść jest krótsza, więc gęstsza
los = np.random.default_rng(9)
ile = 8200
ktore = los.choice(len(pola), ile, p=pola / pola.sum())
skala = 1.0 / lis.matrix_world.to_scale()[0]
wierz, scian, uvy, wagi = [], [], [], []
for f in ktore:
    p = me.polygons[f]
    q = los.dirichlet(np.ones(len(p.vertices)))
    vi = list(p.vertices)
    c = sum((me.vertices[i].co * float(a) for i, a in zip(vi, q)), Vector())
    sw = lis.matrix_world @ c
    wv = (W[vi] * q[:, None]).sum(0)
    n = p.normal
    d = np.array(sw) - gdzie_glowa
    glowy = wv[0] > .5 and d[1] < 3
    if glowy:
        x_ = abs(d[0])
        if d[1] < -24.9 or math.hypot(x_ - 3.65, d[2] - 3.75) < 2.0 and d[1] < -10 or d[1] < -13 and abs(d[2] + 3.6) < .8 and x_ > .4 or d[2] > 9 and d[1] < -6.2 and n.y < 0:
            continue      # nos, oczy, wargi i małżowina są gładkie
        ucho_ = d[2] > 9.5
        dl = (1.3 if ucho_ else 1.0 + .10 * max(0, d[1] + 23) + (1.6 if d[2] < 1 and d[1] > -12 else 0) + .55 * max(0, d[1] + 5)) * L.uniform(.75, 1.3) * skala
        kier_ = Vector((0, .35, 1)) if ucho_ else Vector((.35 * np.sign(d[0]) * min(1, x_ / 4), 1, -.25 if d[2] < 2 else .1))
    else:
        dl = (4.6 if wv[0] > .3 else 7.0 if wv[1] > .4 else 2.6 if wv[2] > .6 else 5.2) * L.uniform(.7, 1.25) * skala
        kier_ = Vector((0, 1, -0.45 if wv[2] < .6 else -1.6))
    tyl = (Mi.to_3x3() @ kier_).normalized()      # z włosem: do tyłu i w dół
    kier = (tyl - n * tyl.dot(n)).normalized() * .94 + n * (.24 if glowy else .34) + Vector((L.uniform(-.2, .2), L.uniform(-.2, .2), L.uniform(-.2, .2))) * (.6 if glowy else 1)
    kier.normalize()
    bok = kier.cross(n).normalized() * dl * .30
    k = barwa(np.array(sw), np.array((lis.matrix_world.to_3x3() @ n).normalized()), wv)
    kol = int(np.argmin(((KOL - k) ** 2).sum(1)))
    s = n0 + len(wierz)
    z = c - n * .25 * skala
    wierz += [z - bok, z + bok, z + bok * .8 + kier * dl, z - bok * .8 + kier * dl]
    scian.append((s, s + 1, s + 2, s + 3))
    uvy += [(kol / 4 + .005, .0), (kol / 4 + .245, .0), (kol / 4 + .245, .98), (kol / 4 + .005, .98)]
    w = {}
    for i, a in zip(vi, q):
        for gr_ in me.vertices[i].groups:
            w[gr_.group] = w.get(gr_.group, 0) + gr_.weight * float(a)
    wagi += [(w, tuple(n))] * 4
print("[pies]", n0, "wierzchołków ciała,", len(scian), "kart")
nm = bpy.data.meshes.new("siersc")
nm.from_pydata(wierz, [], [tuple(i - n0 for i in s) for s in scian])
nm.uv_layers.new(name=me.uv_layers[0].name).data.foreach_set("uv", np.array(uvy).ravel())
nm.normals_split_custom_set_from_vertices([n for _, n in wagi])
sier = bpy.data.objects.new("siersc", nm)
bpy.context.scene.collection.objects.link(sier)
sier.parent, sier.matrix_world = lis.parent, lis.matrix_world.copy()
for gi in range(len(lis.vertex_groups)):
    sier.vertex_groups.new(name=grupy[gi])
for i, (w, _) in enumerate(wagi):
    for gi, a in w.items():
        sier.vertex_groups[gi].add([i], a, "REPLACE")
oczy = []
drzewo = BVHTree.FromPolygons([v.co[:] for v in me.vertices], [tuple(q.vertices) for q in me.polygons])
for x in (3.5, -3.5):      # osadzone w oczodole tak, że powieki zakrywają większą część gałki
    gdzie, n_, _, _ = drzewo.ray_cast(Mi @ (glowa + Vector((x, -60, 3.7))), (Mi.to_3x3() @ Vector((0, 1, 0))).normalized())
    sr, r, sk_ = M @ gdzie + Vector((0, .40, 0)), 1.12, (1, 1, .9)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, location=(0, 0, 0))
    o = bpy.context.object
    o.data.transform(Mi @ Matrix.Translation(sr) @ Matrix.Diagonal((r * sk_[0], r * sk_[1], r * sk_[2], 1)))
    o.data.shade_smooth()
    o.data.uv_layers[0].name = me.uv_layers[0].name
    o.data.materials.append(bpy.data.materials.get("pies_oko") or bpy.data.materials.new("pies_oko"))
    o.parent, o.matrix_world = lis.parent, lis.matrix_world.copy()
    for gi in range(len(lis.vertex_groups)):
        o.vertex_groups.new(name=grupy[gi])
    o.vertex_groups[next(n for n in grupy.values() if "Head" in n)].add(list(range(len(o.data.vertices))), 1, "REPLACE")
    oczy.append(o)
for i, n in enumerate(("pies_cialo", "pies_glowa")):
    if i < len(me.materials):
        me.materials[i] = bpy.data.materials.new(n)
    else:
        me.materials.append(bpy.data.materials.new(n))
nm.materials.append(bpy.data.materials.new("pies_siersc"))
bpy.ops.object.select_all(action="DESELECT")
for o in oczy:
    o.select_set(True)
sier.select_set(True)
lis.select_set(True)
bpy.context.view_layer.objects.active = lis
bpy.ops.object.join()
lis.name = "pies"

# ---------- skala i klipy
bpy.context.view_layer.update()
wys = max((lis.matrix_world @ v.co).z for v in lis.data.vertices) - min((lis.matrix_world @ v.co).z for v in lis.data.vertices)
gora = sk
while gora.parent:
    gora = gora.parent
gora.scale *= 0.74 / wys
bpy.context.view_layer.update()
print("[pies] wysokość", wys, "klipy", [a.name for a in bpy.data.actions])
bpy.context.scene.render.fps = 30
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.fbx(filepath=os.path.join(CEL, "pies.fbx"), use_selection=True, add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False, bake_anim_simplify_factor=0.2, mesh_smooth_type="OFF", axis_forward="-Z", axis_up="Y", apply_scale_options="FBX_SCALE_ALL", path_mode="STRIP")

# ---------- podgląd
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in sc.render.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
for nazwa, plik, alfa in (("pies_cialo", "pies_kolor", False), ("pies_glowa", "pies_glowa", False), ("pies_siersc", "pies_siersc", True)):
    mt = bpy.data.materials[nazwa]
    mt.use_nodes = True
    t = mt.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(os.path.join(CEL, plik + ".png"))
    b = mt.node_tree.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = .8
    mt.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if alfa:
        mt.node_tree.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
ok_ = bpy.data.materials["pies_oko"]
ok_.use_nodes = True
ok_.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.01, .007, .005, 1)
ok_.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .15
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (.7, .8, 1, 1)
sl = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN"))
sl.data.energy = 2.5
sl.rotation_euler = (.7, .3, .4)
sc.collection.objects.link(sl)
kam = bpy.data.objects.new("k", bpy.data.cameras.new("k"))
sc.collection.objects.link(kam)
sc.camera = kam
sc.render.resolution_x, sc.render.resolution_y = 800, 560
klip = {a.name.split("|")[-1].split("_")[0]: a for a in bpy.data.actions}
for i, (kl, kad, x, y, z) in enumerate((("Survey", 1, .75, -1.2, .75), ("Walk", 8, 1.7, 0, .5), ("Run", 6, 1.3, .9, .7), ("Survey", 40, .15, -1.3, .62), ("Survey", 1, .55, -.78, .66), ("Survey", 1, .95, -.32, .62))):
    a = next((v for k, v in klip.items() if kl in k), None)
    if a:
        sk.animation_data_create()
        sk.animation_data.action = a
        if hasattr(sk.animation_data, "action_slot") and a.slots:
            sk.animation_data.action_slot = a.slots[0]
    sc.frame_set(kad)
    kam.location = (x, y, z)
    kam.rotation_euler = ((Vector((0, 0, .36)) if i < 4 else (sk.matrix_world @ next(b for b in sk.pose.bones if "Head" in b.name).head) + Vector((0, -.08, .02))) - kam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(CEL, f"podglad{i}.png")
    bpy.ops.render.render(write_still=True)
