"""Wnętrza sąsiadów do trybu fabularnego: izba z meblościanką i garaż z warsztatem, własne modele z teksturami z build/tekstury.

    narzedzia/lim.sh blender -b --python narzedzia/wnetrza.py      -> build/fabula/wnetrze_{izba,garaz}.{json,bin}, podglad_wnetrza.png

Pokój ma 4,4 x 4,2 m, środek podłogi w zerze, okno w północnej ścianie, drzwi w południowej (układ Unity). Okno musi stać tam, gdzie liczy
je swiatloPokoju w Shadery/Swiatlo.hlsl. Rysuje się tu wprost w układzie Unity (x, z w głąb, y w górę); przelicza funkcja U."""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import siatka  # noqa: E402

KAT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build/fabula")
bpy.ops.wm.read_factory_settings(use_empty=True)
SX, SZ, H = 2.2, 2.1, 2.42
OKNO = (0.60, 0.95, 2.05)  # pół szerokości, dół, góra
U = lambda x, z, y: (-x, -z, y)
czesc = "izba"


def P(x, z, y, w, g, h, mat, faza=0.006, obrot=0.0):
    """Pudełko: środek podstawy (x, z), wysokość dołu y; szerokość, głębokość, wysokość"""
    return siatka.pudelko(U(x, z, y + h / 2), (w, g, h), mat, faza, czesc, math.radians(obrot))


def W(a, b, r, mat, r2=None, n=16):
    return siatka.walec(U(*a), U(*b), r, mat, r2, n, czesc)


def T(x, z, y, profil, mat, n=28, przechyl=None):
    b = bmesh.new()
    pier = [[b.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), h)) for i in range(n)] for r, h in profil]
    for p, q in zip(pier, pier[1:]):
        for i in range(n):
            b.faces.new((p[i], p[(i + 1) % n], q[(i + 1) % n], q[i]))
    b.transform(Matrix.Translation(U(x, z, y)) @ (przechyl or Matrix.Identity(4)))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    me = bpy.data.meshes.new("t")
    b.to_mesh(me)
    b.free()
    return siatka.dodaj(me, mat, czesc)


def plat(rog, a, b_, mat, gestosc=0.22, dziura=None, fala=0.0):
    """Ściana, podłoga albo tkanina: róg i dwa boki w układzie Unity (x, z, y), gęsta siatka dla wypalonego zasłonięcia"""
    A, B = Vector(U(*a)), Vector(U(*b_))
    na, nb = max(2, round(A.length / gestosc)), max(2, round(B.length / gestosc))
    b = bmesh.new()
    uv = b.loops.layers.uv.new("uv")
    os_a, os_b = [i / na for i in range(na + 1)], [i / nb for i in range(nb + 1)]
    if dziura:
        os_a = sorted({x for x in os_a if not dziura[0] - 0.03 < x < dziura[1] + 0.03} | {dziura[0], dziura[1]})
        os_b = sorted({x for x in os_b if not dziura[2] - 0.03 < x < dziura[3] + 0.03} | {dziura[2], dziura[3]})
    n = A.cross(B).normalized()
    s = [[b.verts.new(Vector(U(*rog)) + A * u + B * v + n * fala * math.sin(u * A.length * 42) * (0.4 + 0.6 * v)) for v in os_b] for u in os_a]
    for i in range(len(os_a) - 1):
        for j in range(len(os_b) - 1):
            u, v = (os_a[i] + os_a[i + 1]) / 2, (os_b[j] + os_b[j + 1]) / 2
            if dziura and dziura[0] < u < dziura[1] and dziura[2] < v < dziura[3]:
                continue
            f = b.faces.new((s[i][j], s[i + 1][j], s[i + 1][j + 1], s[i][j + 1]))
            for l, (x, y) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                l[uv].uv = (os_a[x] * A.length, os_b[y] * B.length)
    me = bpy.data.meshes.new("plat")
    b.to_mesh(me)
    b.free()
    return siatka.dodaj(me, mat, czesc)


def pokoj(sciana, podloga, sufit, listwa, rama, szyba):
    plat((-SX, -SZ, 0), (0, 2 * SZ, 0), (2 * SX, 0, 0), podloga)
    plat((-SX, -SZ, H), (2 * SX, 0, 0), (0, 2 * SZ, 0), sufit)
    plat((-SX, -SZ, 0), (0, 0, H), (0, 2 * SZ, 0), sciana)
    plat((SX, -SZ, 0), (0, 2 * SZ, 0), (0, 0, H), sciana)
    plat((-SX, -SZ, 0), (2 * SX, 0, 0), (0, 0, H), sciana)
    o = OKNO
    plat((SX, SZ, 0), (-2 * SX, 0, 0), (0, 0, H), sciana, dziura=((SX - o[0]) / (2 * SX), (SX + o[0]) / (2 * SX), o[1] / H, o[2] / H))
    plat((o[0], SZ + 0.13, o[1]), (-2 * o[0], 0, 0), (0, 0, o[2] - o[1]), szyba)
    for x in (-o[0], o[0]):
        P(x, SZ + 0.09, o[1], 0.09, 0.07, o[2] - o[1], rama)
        plat((x, SZ, o[1]), (0, 0.2, 0), (0, 0, o[2] - o[1]), rama)
    P(0, SZ + 0.09, o[1], 0.10, 0.07, o[2] - o[1], rama)
    for y in (o[1], o[2] - 0.07, o[1] + 0.72):
        P(0, SZ + 0.09, y, 2 * o[0], 0.06, 0.07, rama)
    P(0, SZ - 0.02, o[1] - 0.04, 2 * o[0] + 0.24, 0.30, 0.04, rama)
    if listwa:
        for x in (-SX, SX):
            P(x * 0.995, 0, 0, 0.02, 2 * SZ, 0.07, listwa)
        P(0, SZ * 0.995, 0, 2 * SX, 0.02, 0.07, listwa)


def krzeslo(x, z, kat):
    m = Matrix.Translation(U(x, z, 0)) @ Matrix.Rotation(math.radians(kat), 4, "Z")
    od = len(siatka.nowe)
    P(0, 0, 0.43, 0.40, 0.40, 0.035, "orzech", 0.012)
    for a in (-0.17, 0.17):
        W((a, 0.17, 0), (a, 0.17, 0.43), 0.017, "orzech")
        W((a, -0.17, 0), (a, -0.21, 0.92), 0.017, "orzech")
    for y in (0.62, 0.74, 0.86):
        P(0, -0.195, y, 0.34, 0.018, 0.05, "orzech")
    for o in siatka.nowe[od:]:
        o.data.transform(m)


# ---------- izba: ktoś przed chwilą jadł
pokoj("tapeta", "podloga", "sufit", "orzech", "biala", "szyba")
P(0.55, -SZ + 0.02, 0, 0.98, 0.06, 2.06, "drzwi", 0.01)
P(0.17, -SZ + 0.08, 1.02, 0.03, 0.07, 0.02, "mosiadz")
plat((-1.05, -0.9, 0.012), (0, 1.8, 0), (2.1, 0, 0), "kilim")
# stół pod oknem
P(-0.1, 0.55, 0.72, 1.15, 0.75, 0.03, "cerata", 0.012)
plat((-0.68, 0.17, 0.75), (0, 0, -0.17), (1.16, 0, 0), "cerata", 0.05, fala=0.004)
plat((-0.68, 0.93, 0.75), (1.16, 0, 0), (0, 0, -0.17), "cerata", 0.05, fala=0.004)
for x in (-0.6, 0.4):
    for z in (0.23, 0.87):
        P(x, z, 0, 0.05, 0.05, 0.72, "orzech")
krzeslo(-0.35, 0.02, 180)
krzeslo(0.78, 0.60, 95)
T(-0.35, 0.36, 0.752, [(0.0001, 0.004), (0.07, 0.004), (0.085, 0.012), (0.115, 0.022), (0.117, 0.025), (0.085, 0.017), (0.0001, 0.010)], "porcelana")
T(-0.35, 0.36, 0.7705, [(0.0001, 0.0), (0.098, 0.0)], "zupa")
T(0.22, 0.62, 0.752, [(0.0001, 0.004), (0.07, 0.004), (0.085, 0.012), (0.115, 0.022), (0.117, 0.025), (0.085, 0.017), (0.0001, 0.010)], "porcelana")
P(-0.19, 0.36, 0.754, 0.022, 0.19, 0.003, "stal", 0.001, 4)
P(-0.02, 0.72, 0.752, 0.24, 0.13, 0.11, "chleb", 0.05, 24)
P(0.02, 0.50, 0.754, 0.025, 0.28, 0.003, "stal", 0.001, 60)
T(0.30, 0.36, 0.752, [(0.033, 0), (0.035, 0.09), (0.032, 0.09), (0.031, 0.006), (0.0001, 0.006)], "szklo_")
T(0.30, 0.36, 0.758, [(0.0001, 0), (0.030, 0), (0.0315, 0.062), (0.0001, 0.062)], "herbata")
# meblościanka na zachodniej ścianie
P(-1.96, 0.35, 0.06, 0.46, 2.9, 0.62, "orzech", 0.008)
P(-2.04, 0.35, 0.68, 0.30, 2.9, 1.42, "tyl", 0.004)
for z in (-1.10, -0.40, 0.35, 1.10, 1.80):
    P(-1.99, z, 0.68, 0.40, 0.025, 1.42, "orzech", 0.003)
for y in (0.68, 1.12, 1.62, 2.08):
    P(-1.99, 0.35, y, 0.40, 2.9, 0.024, "orzech", 0.003)
for z in (-0.72, 0.0, 0.72, 1.44):
    P(-1.725, z, 0.10, 0.018, 0.68, 0.55, "orzech_drzwi", 0.006)
    P(-1.705, z + 0.27, 0.36, 0.018, 0.02, 0.09, "mosiadz", 0.004)
for i, (z, h, g) in enumerate((z, 0.20 + 0.05 * math.sin(i * 2.7), 0.028 + 0.012 * (i * 37 % 5) / 5) for i, z in enumerate([-0.98 + 0.042 * k for k in range(12)])):
    P(-1.93, z, 1.144, 0.15, g, h, ("ksiazka_a", "ksiazka_b", "ksiazka_c")[i * 7 % 3], 0.003, 1.5 * math.sin(i * 5))
for z in (-0.2, -0.05, 0.10, 0.22):
    T(-1.92, z, 1.144, [(0.0001, 0), (0.026, 0), (0.004, 0.008), (0.004, 0.06), (0.030, 0.09), (0.034, 0.135), (0.031, 0.135), (0.027, 0.092), (0.0001, 0.066)], "szklo_", 18)
P(-1.93, 0.72, 0.704, 0.24, 0.44, 0.22, "radio", 0.01)
P(-1.805, 0.65, 0.76, 0.012, 0.24, 0.13, "glosnik", 0.002)
W((-1.80, 0.86, 0.85), (-1.78, 0.86, 0.85), 0.022, "mosiadz")
T(-1.93, 1.45, 1.144, [(0.05, 0), (0.075, 0.05), (0.08, 0.13), (0.045, 0.20), (0.055, 0.24), (0.05, 0.24)], "wazon")
# wersalka na wschodniej
P(1.76, 0.45, 0.10, 0.80, 1.95, 0.30, "narzuta", 0.05)
P(2.04, 0.45, 0.36, 0.24, 1.95, 0.42, "narzuta", 0.07)
for z in (-0.46, 1.36):
    P(1.78, z, 0.08, 0.78, 0.10, 0.46, "orzech", 0.03)
P(1.86, 1.02, 0.40, 0.14, 0.42, 0.40, "poduszka", 0.06, 12)
P(-0.0, -SZ + 0.015, 1.30, 0.0, 0.0, 0.0, "biala", 0)
P(-0.55, -SZ + 0.012, 1.35, 0.30, 0.008, 0.40, "kalendarz", 0)
P(1.0, -1.72, 0, 0.0, 0.0, 0.0, "biala", 0)
# szafka przy drzwiach: tu leży to, po co się przyszło
P(1.62, -1.86, 0.0, 0.92, 0.42, 0.80, "orzech", 0.01)
for x in (1.40, 1.85):
    P(x, -1.64, 0.06, 0.42, 0.02, 0.70, "orzech_drzwi", 0.006)
# lampa i zasłony
W((0, 0.2, 1.98), (0, 0.2, H), 0.005, "czarny")
T(0, 0.2, 1.80, [(0.17, 0), (0.15, 0.10), (0.05, 0.17), (0.02, 0.19)], "klosz")
W((-1.05, SZ - 0.10, 2.20), (1.05, SZ - 0.10, 2.20), 0.011, "mosiadz")
for x in (-1.02, 0.62):
    plat((x, SZ - 0.10, 0.62), (0.40, 0, 0), (0, 0, 1.58), "zaslona", 0.025, fala=0.028)

# ---------- garaż: warsztat, opony, rower
czesc = "garaz"
pokoj("silikat", "beton", "deski", None, "deski", "szyba")
for i in range(18):
    P(-0.95 + 0.112 * i, -SZ + 0.02, 0.02, 0.108, 0.035, 2.08, "deski", 0.003)
for y in (0.35, 1.65):
    P(0, -SZ + 0.05, y, 1.95, 0.03, 0.12, "deski", 0.004)
P(0, -SZ + 0.08, 1.0, 0.5, 0.03, 0.05, "rdza", 0.004)
P(-1.82, 0.35, 0.80, 0.70, 2.6, 0.06, "blat", 0.008)
for z in (-0.85, 0.35, 1.55):
    P(-1.55, z, 0, 0.08, 0.08, 0.80, "blat")
P(-1.85, 0.35, 0.22, 0.60, 2.5, 0.03, "blat", 0.004)
P(-1.60, -0.55, 0.86, 0.10, 0.13, 0.10, "imadlo", 0.012)
P(-1.50, -0.55, 0.90, 0.06, 0.15, 0.09, "imadlo", 0.008)
P(-1.66, -0.55, 0.90, 0.06, 0.15, 0.09, "imadlo", 0.008)
W((-1.47, -0.55, 0.915), (-1.28, -0.55, 0.915), 0.012, "stal")
W((-1.29, -0.66, 0.915), (-1.29, -0.44, 0.915), 0.006, "stal")
P(-2.17, 0.45, 1.15, 0.02, 1.7, 0.85, "deski", 0.003)
for i, (z, dl) in enumerate(((-0.25, 0.26), (-0.10, 0.22), (0.03, 0.19), (0.14, 0.16), (0.24, 0.14))):
    W((-2.145, z, 1.85), (-2.145, z, 1.85 - dl), 0.007, "stal")
    T(-2.145, z, 1.835, [(0.011, 0), (0.017, 0), (0.017, 0.008), (0.011, 0.008), (0.011, 0)], "stal", 6, Matrix.Rotation(math.pi / 2, 4, "Y"))
P(-2.14, 0.55, 1.42, 0.022, 0.045, 0.36, "trzonek", 0.008)
P(-2.13, 0.55, 1.76, 0.035, 0.16, 0.045, "stal", 0.006)
P(-2.145, 0.95, 1.40, 0.004, 0.13, 0.42, "stal", 0.001, 0)
P(-2.14, 0.95, 1.82, 0.022, 0.12, 0.10, "trzonek", 0.02)
for i in range(7):
    T(-2.0 + 0.02 * (i % 3), 0.95 + 0.115 * i, 0.862, [(0.0001, 0), (0.042, 0), (0.042, 0.10), (0.039, 0.10), (0.0001, 0.097)], ("puszka_a", "puszka_b", "puszka_c")[i * 5 % 3])
P(-1.86, 0.15, 0.86, 0.26, 0.44, 0.17, "czerwony", 0.012, 6)
W((-1.86, 0.02, 1.05), (-1.86, 0.28, 1.05), 0.010, "stal")
OPONA = [(0.17, 0.015), (0.20, 0.0), (0.27, 0.0), (0.30, 0.03), (0.302, 0.06), (0.302, 0.12), (0.30, 0.15), (0.27, 0.18), (0.20, 0.18), (0.17, 0.165), (0.17, 0.015)]
for i in range(3):
    T(1.72 + 0.02 * math.sin(i * 3), 1.55 + 0.02 * math.cos(i * 2), 0.185 * i, OPONA, "guma", 36)
T(1.84, 0.62, 0.30, OPONA, "guma", 36, Matrix.Rotation(math.radians(80), 4, "Y"))
# rower oparty o wschodnią ścianę
RP = Matrix.Rotation(math.radians(90 - 9), 4, "Y")
od = len(siatka.nowe)
for z in (-1.25, -0.20):
    T(0, z, 0.34, [(0.315, -0.014), (0.335, -0.012), (0.342, 0), (0.335, 0.012), (0.315, 0.014), (0.315, -0.014)], "guma", 40, Matrix.Rotation(math.pi / 2, 4, "Y"))
    T(0, z, 0.34, [(0.300, -0.010), (0.316, -0.012), (0.316, 0.012), (0.300, 0.010), (0.300, -0.010)], "stal", 40, Matrix.Rotation(math.pi / 2, 4, "Y"))
    W((-0.05, z, 0.34), (0.05, z, 0.34), 0.012, "stal")
    for k in range(18):
        a = 2 * math.pi * k / 18
        W((0.012 * (-1) ** k, z, 0.34), (0, z + 0.305 * math.cos(a), 0.34 + 0.305 * math.sin(a)), 0.0012, "stal", n=5)
RAMA = [((0, -0.86, 0.30), (0, -0.98, 0.80)), ((0, -0.86, 0.30), (0, -0.42, 0.76)), ((0, -0.96, 0.74), (0, -0.40, 0.84)), ((0, -0.86, 0.30), (0, -1.25, 0.34)), ((0, -0.95, 0.72), (0, -1.25, 0.34)), ((0, -0.38, 0.92), (0, -0.30, 0.62)), ((0, -0.30, 0.62), (0, -0.20, 0.34))]
for a, b_ in RAMA:
    W(a, b_, 0.015, "rama_roweru")
P(0, -1.0, 0.84, 0.15, 0.25, 0.055, "czarny", 0.025)
W((0, -0.98, 0.78), (0, -0.99, 0.86), 0.012, "stal")
W((-0.27, -0.44, 1.0), (0.27, -0.44, 1.0), 0.011, "stal")
W((0, -0.39, 0.9), (0, -0.44, 1.0), 0.011, "stal")
for x in (-0.24, 0.24):
    W((x - 0.05, -0.44, 1.0), (x + 0.05, -0.44, 1.0), 0.016, "czarny")
for o in siatka.nowe[od:]:
    o.data.transform(Matrix.Translation(U(1.92, 0, 0)) @ Matrix.Rotation(math.radians(9), 4, "Y"))
P(1.75, -1.72, 0, 0.55, 0.42, 0.34, "deski", 0.006, 5)
P(0.62, 1.82, 0, 0.60, 0.42, 0.66, "blat", 0.008)  # na tym stoi akumulator
P(0.62, 1.82, 0.66, 0.64, 0.46, 0.025, "blat", 0.004)
W((-1.2, 0, H - 0.09), (-1.2, 0.0, H), 0.004, "czarny")

siatka.nowe[:] = [o for o in siatka.nowe if max(o.dimensions) > 1e-4]
lista = {}
for o in siatka.nowe:
    lista.setdefault(o["czesc"], []).append(o)
for n, l in lista.items():
    siatka.zapisz(f"{KAT}/wnetrze_{n}", [(n, (0, 0, 0), l)], siatka.zaslony(l), 40, 0.9)

BARWY = dict(tapeta=(0.6, 0.5, 0.36), podloga=(0.35, 0.2, 0.1), orzech=(0.22, 0.1, 0.05), orzech_drzwi=(0.28, 0.13, 0.06), narzuta=(0.4, 0.12, 0.08), cerata=(0.5, 0.6, 0.6), silikat=(0.6, 0.6, 0.56), beton=(0.35, 0.35, 0.33), deski=(0.3, 0.2, 0.12), blat=(0.35, 0.25, 0.15), guma=(0.03, 0.03, 0.03), szyba=(0.8, 0.9, 1), zaslona=(0.5, 0.3, 0.1), kilim=(0.4, 0.1, 0.1), rama_roweru=(0.1, 0.3, 0.15))
for m in bpy.data.materials:
    m.diffuse_color = (*BARWY.get(m.name, (0.6, 0.6, 0.6)), 1)
for n, l in lista.items():
    for o in l:
        o.location = (0, 0, 0) if n == "izba" else (20, 0, 0)
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.color_type, sc.display.shading.show_cavity, sc.display.shading.show_backface_culling = "MATERIAL", True, False
sc.render.resolution_x, sc.render.resolution_y = 1000, 640
kam = bpy.data.objects.new("k", bpy.data.cameras.new("k"))
sc.collection.objects.link(kam)
kam.data.angle, kam.data.clip_start = 1.6, 0.05
sc.camera = kam
for i, (p, na, dx) in enumerate((((1.2, -1.7, 1.6), (-0.8, 1.2, 0.9), 0), ((-1.2, 1.7, 1.6), (1.2, -1.2, 0.8), 0), ((1.5, -1.8, 1.6), (-1.2, 1.0, 0.9), 20), ((-1.0, 1.8, 1.6), (1.6, -0.8, 0.6), 20))):
    a, c = Vector(U(*p)) + Vector((dx, 0, 0)), Vector(U(*na)) + Vector((dx, 0, 0))
    kam.location, kam.rotation_euler = a, (c - a).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = f"{KAT}/podglad_wnetrza{i}.png"
    bpy.ops.render.render(write_still=True)
