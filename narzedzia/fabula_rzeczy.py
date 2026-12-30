"""Przedmioty trybu fabularnego (docs/FABULA.md), własne modele: krzyż, klucz do świec, pudełko świec, młotek z gwoździami, łopata, deska, kartka, latarka, drobiazgi i latarnia uliczna.

    narzedzia/lim.sh blender -b --python narzedzia/fabula_rzeczy.py      -> build/fabula/rzeczy.{json,bin}

Każdy przedmiot to jedna część w osi, za którą się go trzyma albo kładzie; rysuje się w metrach, góra z, przód −y."""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import siatka  # noqa: E402
from siatka import dodaj, nowe, pudelko, walec, waz  # noqa: E402

CEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build/fabula/rzeczy")
bpy.ops.wm.read_factory_settings(use_empty=True)
L = random.Random(1610)


def toczony(profil, mat, czesc, n=24, os_="Z", gdzie=(0, 0, 0)):
    """Bryła obrotowa z profilu [(promień, wysokość)]"""
    b = bmesh.new()
    pierscienie = [[b.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z)) for i in range(n)] for r, z in profil]
    for p, q in zip(pierscienie, pierscienie[1:]):
        for i in range(n):
            b.faces.new((p[i], p[(i + 1) % n], q[(i + 1) % n], q[i]))
    b.faces.new(pierscienie[0][::-1])
    b.faces.new(pierscienie[-1])
    b.transform(Matrix.Translation(gdzie) @ (Matrix.Rotation(math.pi / 2, 4, os_) if os_ != "Z" else Matrix.Identity(4)))
    me = bpy.data.meshes.new("t")
    b.to_mesh(me)
    b.free()
    return dodaj(me, mat, czesc)


def zuzyj(o, ile, skala=60):
    """Nierówności ręcznej roboty i zużycia"""
    for v in o.data.vertices:
        v.co += Vector(noise.noise_vector(v.co * skala)) * ile
    return o


# ---------- krzyż: ciemny dąb, mosiężne okucia i gwoździe; chwyt poniżej poprzeczki
def belka(srodek, wym, os_, czesc="krzyz"):
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1, matrix=Matrix.Translation(srodek) @ Matrix.Diagonal((*wym, 1)))
    d = [e for e in b.edges if abs((e.verts[0].co - e.verts[1].co)[os_]) > 1e-4]
    bmesh.ops.subdivide_edges(b, edges=d, cuts=14)
    bmesh.ops.bevel(b, geom=[e for e in b.edges if e.calc_face_angle(0) > 1], offset=0.0035, segments=2, affect="EDGES")
    me = bpy.data.meshes.new("b")
    b.to_mesh(me)
    b.free()
    return zuzyj(dodaj(me, "dab", czesc), 0.0008)


belka((0, 0, 0.05), (0.034, 0.020, 0.36), 2)
belka((0, -0.001, 0.125), (0.205, 0.019, 0.032), 0)
for x, z, w, h in ((0, 0.224, 0.040, 0.018), (0, -0.124, 0.040, 0.018)):
    pudelko((x, 0, z), (w, 0.026, h), "mosiadz", 0.003, "krzyz")
for s in (-1, 1):
    pudelko((s * 0.097, -0.001, 0.125), (0.018, 0.025, 0.038), "mosiadz", 0.003, "krzyz")
toczony([(0.0001, -0.0045), (0.020, -0.003), (0.024, 0.0), (0.020, 0.003), (0.0001, 0.0045)], "mosiadz", "krzyz", 28, "X", (0, -0.0125, 0.125))
for i in range(12):
    a = 2 * math.pi * i / 12
    walec((0.026 * math.cos(a), -0.0105, 0.125 + 0.026 * math.sin(a)), ((0.044 if i % 3 == 0 else 0.037) * math.cos(a), -0.0105, 0.125 + (0.044 if i % 3 == 0 else 0.037) * math.sin(a)), 0.0016, "mosiadz", 0.0004, 8, "krzyz")
for z in (0.01, -0.05, 0.19):
    walec((0, -0.0095, z), (0, -0.0125, z), 0.0036, "mosiadz", 0.002, 10, "krzyz")

# ---------- klucz do świec: rura z sześciokątną końcówką i pokrętłem
walec((0, 0, 0.0105), (0.20, 0, 0.0105), 0.0095, "stal", n=24, czesc="klucz")
walec((-0.045, 0, 0.0125), (0.005, 0, 0.0125), 0.0125, "stal", n=6, czesc="klucz")
walec((0.185, -0.075, 0.0105), (0.185, 0.085, 0.0105), 0.0048, "stal", n=16, czesc="klucz")
for y in (-0.077, 0.087):
    walec((0.185, y - 0.003, 0.0105), (0.185, y + 0.003, 0.0105), 0.007, "stal", n=16, czesc="klucz")

# ---------- świece: otwarte pudełko, trzy w środku, jedna obok
pudelko((0, 0, 0.0125), (0.095, 0.052, 0.025), "pudelko", 0.0015, "swiece")
pudelko((0, 0.026, 0.045), (0.095, 0.0012, 0.042), "pudelko", 0, "swiece")


def swieca(p, kierunek, czesc="swiece"):
    p, d = Vector(p), Vector(kierunek).normalized()
    q = lambda t: p + d * t
    walec(q(0), q(0.018), 0.0065, "stal", n=16, czesc=czesc)
    walec(q(0.018), q(0.027), 0.0098, "stal", n=6, czesc=czesc)
    walec(q(0.027), q(0.054), 0.0062, "porcelana", 0.0050, 16, czesc)
    walec(q(0.054), q(0.062), 0.0030, "stal", n=12, czesc=czesc)
    waz([q(-0.001), q(-0.005) + Vector((0, 0, 0.004)), q(-0.006) + Vector((0, 0, 0.0005))], 0.001, "stal", czesc)


for i in range(3):
    swieca((-0.030 + i * 0.026, -0.018, 0.029), (0, 1, 0.12))
swieca((-0.03, -0.042, 0.0098), (1, 0.15, 0))

# ---------- młotek i garść gwoździ
walec((-0.17, 0, 0.016), (0.12, 0, 0.016), 0.0135, "trzonek", 0.0105, 18, "mlotek")
pudelko((0.13, 0, 0.017), (0.026, 0.055, 0.026), "stal", 0.004, "mlotek")
walec((0.13, 0.026, 0.017), (0.13, 0.055, 0.017), 0.014, "stal", n=20, czesc="mlotek")
b = pudelko((0.13, -0.045, 0.017), (0.024, 0.045, 0.008), "stal", 0.002, "mlotek")
for i in range(16):
    a, r = L.random() * 6.28, 0.03 + 0.05 * L.random()
    x, y, k = 0.0 + r * math.cos(a), 0.11 + 0.5 * r * math.sin(a), L.random() * 6.28
    walec((x, y, 0.0025), (x + 0.075 * math.cos(k), y + 0.075 * math.sin(k), 0.0025), 0.0016, "stal", 0.0004, 8, "mlotek")
    walec((x, y, 0.0025), (x - 0.002 * math.cos(k), y - 0.002 * math.sin(k), 0.0025), 0.0036, "stal", n=8, czesc="mlotek")

# ---------- łopata: chwyt w środku trzonka, ostrze do góry (tak trzyma się ją do ciosu)
trzon = toczony([(0.0155, -0.62), (0.017, -0.60), (0.0165, -0.2), (0.0175, 0.2), (0.0165, 0.55), (0.0145, 0.62)], "trzonek", "lopata", 20)
zuzyj(trzon, 0.0012, 25)
b = bmesh.new()
W, H = 14, 18
siatka_ = []
for j in range(H + 1):
    t = j / H
    pol = 0.112 * (1 - 0.10 * t) * (1 - max(0, (t - 0.72) / 0.28) ** 2.2 * 0.78)
    rzad = []
    for i in range(W + 1):
        u = -1 + 2 * i / W
        x = u * pol
        y = 0.020 * (1 - u * u) - 0.045 * t * t + 0.012 * math.exp(-(u * 5) ** 2) * (1 - t)
        rzad.append(b.verts.new((x, -y, 0.60 + 0.29 * t)))
    siatka_.append(rzad)
for j in range(H):
    for i in range(W):
        b.faces.new((siatka_[j][i], siatka_[j][i + 1], siatka_[j + 1][i + 1], siatka_[j + 1][i]))
bmesh.ops.solidify(b, geom=b.faces[:], thickness=0.0022)
me = bpy.data.meshes.new("ostrze")
b.to_mesh(me)
b.free()
dodaj(me, "ostrze", "lopata")
walec((0, 0, 0.52), (0, -0.006, 0.66), 0.0205, "ostrze", 0.017, 20, "lopata")
for z in (0.55, 0.58):
    walec((-0.022, 0, z), (0.022, 0, z), 0.003, "stal", n=10, czesc="lopata")
waz([(-0.0, 0, -0.62), (-0.05, 0, -0.655), (-0.05, 0, -0.70), (0, 0, -0.715), (0.05, 0, -0.70), (0.05, 0, -0.655), (0, 0, -0.62)], 0.011, "trzonek", "lopata")

# ---------- deska 1,3 m z gwoździami na końcach (oś w środku, przód −y)
for wariant in range(3):
    n = f"deska{wariant + 1}"
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1, matrix=Matrix.Diagonal((1.30, 0.026, 0.135 + 0.012 * wariant, 1)))
    bmesh.ops.subdivide_edges(b, edges=[e for e in b.edges if abs((e.verts[0].co - e.verts[1].co).x) > 0.5], cuts=24)
    bmesh.ops.bevel(b, geom=[e for e in b.edges if e.calc_face_angle(0) > 1], offset=0.003, segments=1, affect="EDGES")
    for v in b.verts:
        v.co += Vector(noise.noise_vector(Vector((v.co.x * 6 + wariant * 9, v.co.y * 8, v.co.z * 9)))) * 0.004
        if abs(v.co.x) > 0.62:  # postrzępione końce
            v.co.x += 0.022 * noise.noise(Vector((v.co.z * 60, v.co.y * 60, wariant * 3 + v.co.x)))
    me = bpy.data.meshes.new(n)
    b.to_mesh(me)
    b.free()
    dodaj(me, "deska", n)
    for s in (-1, 1):
        for z in (-0.035, 0.03):
            x = s * (0.55 + 0.04 * L.random())
            walec((x, -0.012, z), (x, -0.0165, z), 0.0042, "stal", n=10, czesc=n)

# ---------- kartka: wyrwana z zeszytu, lekko pogięta
b = bmesh.new()
bmesh.ops.create_grid(b, x_segments=14, y_segments=18, size=0.5, matrix=Matrix.Diagonal((0.148, 0.205, 1, 1)))
for v in b.verts:
    v.co.z += 0.004 + 0.006 * noise.noise(v.co * 14) + 0.010 * max(0, v.co.x / 0.074 - 0.5) ** 2
me = bpy.data.meshes.new("kartka")
b.to_mesh(me)
b.free()
l = me.uv_layers.new(name="uv")
for q in me.loops:
    c = me.vertices[q.vertex_index].co
    l.data[q.index].uv = (c.x / 0.148 + 0.5, c.y / 0.205 + 0.5)
dodaj(me, "kartka", "kartka")

# ---------- latarka (leży w schowku i na blacie, świeci osobny kod)
walec((0, 0.06, 0.016), (0, -0.06, 0.016), 0.0145, "czarny", n=24, czesc="latarka")
walec((0, -0.06, 0.016), (0, -0.095, 0.016), 0.0145, "czarny", 0.0205, 24, "latarka")
walec((0, -0.095, 0.016), (0, -0.099, 0.016), 0.0195, "szklo", n=24, czesc="latarka")

# ---------- pęk kluczy: kółko, trzy klucze, blaszka z numerem
import numpy as np  # noqa: E402

waz([(0.017 * math.cos(a), 0.017 * math.sin(a), 0.004) for a in np.linspace(0, 6.4, 22)], 0.0013, "stal", "klucze")
for i, (a, dl) in enumerate(((0.2, 0.058), (0.75, 0.066), (-0.35, 0.050))):
    k = lambda r, b=0.0: (0.017 + r * math.cos(a) - b * math.sin(a), r * math.sin(a) + b * math.cos(a), 0.003 + 0.0022 * i)
    toczony([(0.0001, -0.0012), (0.012, -0.0012), (0.012, 0.0012), (0.0001, 0.0012)], "mosiadz" if i == 1 else "stal", "klucze", 20, gdzie=k(0.010))
    walec(k(0.018), k(0.018 + dl), 0.0030 if i != 1 else 0.0024, "mosiadz" if i == 1 else "stal", n=10, czesc="klucze")
    for t in (0.75, 0.88, 0.97):
        pudelko(k(0.018 + dl * t, 0.004), (0.0045, 0.0045, 0.002), "mosiadz" if i == 1 else "stal", 0, "klucze", a)
pudelko((-0.030, 0.006, 0.003), (0.034, 0.020, 0.0014), "czerwony", 0.0006, "klucze", 0.3)

# ---------- paczka papierosów z wysuniętymi dwoma, obok zapalniczka
pudelko((0, 0, 0.0115), (0.055, 0.086, 0.023), "paczka", 0.001, "papierosy", 0.2)
pudelko((0.0012, -0.0195, 0.0118), (0.0556, 0.0445, 0.0236), "bialy", 0.001, "papierosy", 0.2)
for x, d in ((-0.012, 0.018), (0.002, 0.009)):
    walec((x + 0.008, 0.03, 0.013), (x + 0.008 - 0.2 * d, 0.043 + d, 0.013), 0.0040, "bialy", n=12, czesc="papierosy")
pudelko((0.062, -0.01, 0.006), (0.023, 0.062, 0.012), "zapalniczka", 0.004, "papierosy", -0.4)
pudelko((0.0755, 0.021, 0.006), (0.021, 0.014, 0.011), "stal", 0.002, "papierosy", -0.4)

# ---------- gazeta: złożona na pół, brzegi się nie schodzą
for i in range(5):
    b = bmesh.new()
    bmesh.ops.create_grid(b, x_segments=16, y_segments=16, size=0.5, matrix=Matrix.Diagonal((0.29, 0.205, 1, 1)))
    for v in b.verts:
        v.co.z += 0.0016 * i + 0.001 + 0.004 * max(0, noise.noise(v.co * 11 + Vector((0, 0, 0.1 * i)))) + (0.012 + 0.003 * i) * max(0, v.co.y / 0.10 - 0.55) ** 2
    me = bpy.data.meshes.new("gazeta")
    b.to_mesh(me)
    b.free()
    l = me.uv_layers.new(name="uv")
    for q in me.loops:
        c = me.vertices[q.vertex_index].co
        l.data[q.index].uv = (c.x / 0.29 + 0.5, c.y / 0.205 + 0.5)
    o = dodaj(me, "gazeta" if i == 4 else "papier", "gazeta")
    o.data.transform(Matrix.Translation((0.002 * i, -0.0015 * i, 0)) @ Matrix.Rotation(0.012 * (i - 2), 4, "Z"))

# ---------- kiełbasa w papierze śniadaniowym
waz([(-0.10, 0.015, 0.017), (-0.06, -0.006, 0.019), (0, -0.016, 0.019), (0.06, -0.006, 0.019), (0.10, 0.015, 0.017)], 0.0165, "kielbasa", "kielbasa")
for s in (-1, 1):
    walec((s * 0.100, 0.015, 0.017), (s * 0.112, 0.020, 0.016), 0.010, "kielbasa", 0.003, 14, "kielbasa")
b = bmesh.new()
bmesh.ops.create_grid(b, x_segments=20, y_segments=14, size=0.5, matrix=Matrix.Diagonal((0.25, 0.15, 1, 1)))
for v in b.verts:
    v.co.z = 0.001 + 0.012 * abs(noise.noise(v.co * 28)) * (0.3 + 5 * max(0, abs(v.co.y) - 0.035) / 0.04)
me = bpy.data.meshes.new("papier")
b.to_mesh(me)
b.free()
dodaj(me, "papier", "kielbasa")

# ---------- termos w kratę z kubkiem
toczony([(0.043, 0), (0.046, 0.004), (0.046, 0.205), (0.040, 0.222), (0.031, 0.228)], "krata", "termos", 32)
toczony([(0.031, 0.226), (0.038, 0.232), (0.036, 0.285), (0.031, 0.290), (0.0001, 0.291)], "czerwony", "termos", 32)
toczony([(0.0465, 0.196), (0.0475, 0.199), (0.0475, 0.206), (0.0465, 0.209)], "alu", "termos", 32)

# ---------- akumulator: skrzynka, bieguny, uchwyt
pudelko((0, 0, 0.083), (0.242, 0.175, 0.166), "czarny", 0.004, "akumulator")
pudelko((0, 0, 0.175), (0.246, 0.179, 0.022), "czarny", 0.004, "akumulator")
pudelko((0, -0.0885, 0.095), (0.15, 0.002, 0.075), "etykieta", 0, "akumulator")
for x, m_ in ((-0.095, "stal"), (0.095, "stal")):
    walec((x, 0.055, 0.186), (x, 0.055, 0.204), 0.0095, m_, 0.0085, 16, "akumulator")
pudelko((0.095, 0.055, 0.1875), (0.034, 0.034, 0.004), "czerwony", 0.001, "akumulator")
waz([(-0.10, -0.02, 0.186), (-0.09, -0.02, 0.215), (0.09, -0.02, 0.215), (0.10, -0.02, 0.186)], 0.0035, "stal", "akumulator")

# ---------- apteczka
pudelko((0, 0, 0.055), (0.26, 0.17, 0.11), "bialy", 0.008, "apteczka")
pudelko((0, 0, 0.1105), (0.085, 0.026, 0.002), "czerwony", 0, "apteczka")
pudelko((0, 0, 0.1105), (0.026, 0.085, 0.002), "czerwony", 0, "apteczka")
waz([(-0.05, -0.086, 0.06), (-0.045, -0.108, 0.06), (0.045, -0.108, 0.06), (0.05, -0.086, 0.06)], 0.004, "stal", "apteczka")

# ---------- latarnia: betonowy słup z wysięgnikiem i starą oprawą rtęciową
b = bmesh.new()
bmesh.ops.create_cone(b, cap_ends=True, segments=8, radius1=0.155, radius2=0.095, depth=7.6, matrix=Matrix.Translation((0, 0, 3.6)) @ Matrix.Rotation(math.pi / 8, 4, "Z"))
bmesh.ops.subdivide_edges(b, edges=[e for e in b.edges if abs((e.verts[0].co - e.verts[1].co).z) > 1], cuts=30)
me = bpy.data.meshes.new("slup")
b.to_mesh(me)
b.free()
zuzyj(dodaj(me, "beton", "latarnia"), 0.004, 9)
waz([(0, 0, 7.15), (0, -0.25, 7.42), (0, -0.75, 7.62), (0, -1.30, 7.66)], 0.026, "stal", "latarnia")
for z in (7.0, 7.3):
    toczony([(0.112, z), (0.116, z), (0.116, z + 0.05), (0.112, z + 0.05)], "stal", "latarnia", 16)
pudelko((0, -1.52, 7.69), (0.27, 0.56, 0.12), "oprawa", 0.04, "latarnia")
toczony([(0.0001, 0), (0.05, 0.006), (0.09, 0.03), (0.115, 0.07), (0.118, 0.10)], "zarnik", "latarnia", 20, gdzie=(0, -1.56, 7.55))
pudelko((0, -0.13, 1.55), (0.20, 0.10, 0.34), "stal", 0.008, "latarnia")

czesci = {}
for o in nowe:
    czesci.setdefault(o["czesc"], []).append(o)
lista = [(n, (0, 0, 0), l) for n, l in czesci.items()]
for i, (n, _, l) in enumerate(lista):  # każdy zasłania sam siebie
    siatka.zapisz(f"{CEL}_{n}", [(n, (0, 0, 0), l)], siatka.zaslony(l), 28, 0.12)
for o in czesci["latarnia"]:
    o.hide_render = True

# Podgląd
for i, (n, _, l) in enumerate(lista):
    for o in l:
        o.location = (0.35 * (i % 4), 0, -0.45 * (i // 4)) if n not in ("lopata", "latarnia") and not n.startswith("deska") else (2, 0, -0.5 * i)
        if n in ("klucz", "swiece", "mlotek", "kartka", "latarka", "klucze", "papierosy", "gazeta", "kielbasa"):
            o.rotation_euler = (1.0, 0, 0)
BARWY = dict(dab=(0.10, 0.05, 0.025), mosiadz=(0.6, 0.42, 0.14), stal=(0.45, 0.45, 0.46), pudelko=(0.7, 0.5, 0.05), porcelana=(0.9, 0.9, 0.88), trzonek=(0.42, 0.27, 0.14), ostrze=(0.25, 0.2, 0.17), deska=(0.36, 0.25, 0.15), kartka=(0.85, 0.82, 0.72), czarny=(0.04, 0.04, 0.04), czerwony=(0.5, 0.03, 0.03), kielbasa=(0.3, 0.08, 0.05), krata=(0.4, 0.05, 0.05), beton=(0.4, 0.4, 0.38))
for m in bpy.data.materials:
    m.diffuse_color = (*BARWY.get(m.name, (0.5, 0.5, 0.5)), 1)
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.color_type, sc.display.shading.show_cavity = "MATERIAL", True
sc.render.resolution_x, sc.render.resolution_y = 1500, 900
kam = bpy.data.objects.new("k", bpy.data.cameras.new("k"))
sc.collection.objects.link(kam)
kam.data.type, kam.data.ortho_scale = "ORTHO", 3.6
kam.location, kam.rotation_euler = (1.2, -4, -0.6), (math.pi / 2, 0, 0)
sc.camera = kam
sc.render.filepath = os.path.join(os.path.dirname(CEL), "podglad_rzeczy.png")
bpy.ops.render.render(write_still=True)
