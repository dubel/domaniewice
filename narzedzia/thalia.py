"""Renault Thalia (model Ddiaz Design ze Sketchfab, CC-BY-NC-SA, docs/CREDITS.md) dla wersji Unity.

    CZAS=600 narzedzia/lim.sh blender -b --python narzedzia/thalia.py -- <Thalia.glb>

Skaluje do 4,26 m (prawdziwe 4,17 ustawia Edytor/DodatkiAuto.cs, bo komora silnika jest wymierzona w tej skali), wydziela otwieraną maskę, klapę bagażnika i koła, dorabia komorę silnika z cewką zapłonową, bagażnik z zawartością, żarniki lamp, ramki i tablice rejestracyjne,
liczy zasłonięcie na wierzchołkach i cień pod autem. Wynik w build/thalia/ (poza gitem), wczytuje go Edytor/Dodatki.cs."""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import siatka  # noqa: E402
from siatka import dodaj, material, nowe, pudelko, walec, waz  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CEL = os.path.join(REPO, "build/thalia")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[-1])

# ---------- skala: 4,26 m długości, koła na zerze, przód w −Y
ob = [o for o in bpy.data.objects if o.type == "MESH"]
p = np.array([o.matrix_world @ v.co for o in ob for v in o.data.vertices])
lo, hi = p.min(0), p.max(0)
k = 4.26 / (hi[1] - lo[1])
M = Matrix.Scale(k, 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))
for o in ob:
    w = o.matrix_world.copy()
    o.parent = None
    o.data = o.data.copy()
    o.data.transform(M @ w)
    if (M @ w).determinant() < 0:
        o.data.flip_normals()
    o.matrix_world = Matrix.Identity(4)
for i in bpy.data.images:
    if i.size[0]:
        i.filepath_raw = os.path.join(CEL, i.name.split(".")[0] + ".png")
        i.file_format = "PNG"
        i.save()


def usun(o):
    ob.remove(o)
    bpy.data.objects.remove(o)


for o in list(ob):
    if o.name.startswith(("polySurface97", "polySurface98")) or not len(o.data.polygons):
        usun(o)  # zaślepki zasłaniają wnęki zegarów
        continue
    if "Lanterna" in (o.data.materials[0].name if o.data.materials else "") and o.data.vertices[0].co.y < 0:
        o.data.materials[0] = material("klosz")  # klosze przednie są bezbarwne, tekstura należy do tylnych
    elif o.name.startswith(("Mesh40_Carro_Metal_V", "Mesh77_Carro_Metal_V", "Mesh42_Carro_Metal_V", "Mesh79_Carro_Metal_V")):
        o.data.materials[0] = material("lampa_stop")  # wkłady świateł hamowania za czerwonym kloszem
    elif "Vermelho" in o.name and "Vermelho_1" not in o.name:
        o.data.materials[0] = material("lampa_tyl")

# ---------- maska: blacha dostaje grubość i żebra od spodu
maska = next(o for o in ob if o.name.startswith("Mesh6_Carro_Pintura"))
ob.remove(maska)
maska["czesc"] = "maska"
nowe.append(maska)
ZAWIAS = (0.0, -1.06, 0.93)
spod = maska.data.copy()
for v in spod.vertices:
    c = v.co
    c.z -= 0.022
    c.x *= 0.955
    c.y = -1.54 + (c.y + 1.54) * 0.95
dodaj(spod, "mata", "maska", False)

# ---------- klapa bagażnika: blacha, znaczek i chromowana listwa, od spodu wykładzina
ZAWIAS_TYL = (0.0, 1.61, 1.03)
klapa = next(o for o in ob if o.name.startswith("Mesh10_Carro_Pintura"))
listwa = next(o for o in ob if o.name.startswith("Mesh11_Carro_Cromado"))
b = bmesh.new()
b.from_mesh(listwa.data)
tyl = b.copy()
bmesh.ops.delete(tyl, geom=[f for f in tyl.faces if f.calc_center_median().y < 1.5], context="FACES")
bmesh.ops.delete(b, geom=[f for f in b.faces if f.calc_center_median().y > 1.5], context="FACES")
me = listwa.data.copy()
tyl.to_mesh(me)
b.to_mesh(listwa.data)
tyl.free()
b.free()
na_klapie = [bpy.data.objects.new("listwa_tyl", me)]
bpy.context.scene.collection.objects.link(na_klapie[0])
for o in list(ob):
    if o is klapa or o.name.startswith(("Mesh20_Carro_Plastico", "pCube1", "polySurface115", "polySurface116", "polySurface117")):
        ob.remove(o)
        na_klapie.append(o)
for o in na_klapie:
    o["czesc"] = "klapa"
    nowe.append(o)
spod = klapa.data.copy()
for v in spod.vertices:
    c = v.co
    c.x *= 0.955
    c.y -= 0.026
    c.z = 0.83 + (c.z - 0.83) * 0.94 - 0.012
dodaj(spod, "mata", "klapa", False)

# ---------- bagażnik: wykładzina, nadkola, koło zapasowe pod podłogą i to, co wozi się latami
BY0, BY1, BZ = 1.02, 1.93, 0.40
pudelko((0, (BY0 + BY1) / 2, BZ - 0.01), (1.16, BY1 - BY0, 0.02), "wykladzina", 0)
pudelko((0, BY0, 0.70), (1.16, 0.02, 0.62), "wykladzina", 0)
pudelko((0, BY1 + 0.005, 0.52), (1.16, 0.03, 0.24), "plastik", 0.004)
for s in (-1, 1):
    pudelko((s * 0.58, (BY0 + BY1) / 2, 0.66), (0.02, BY1 - BY0, 0.54), "wykladzina", 0)
    walec((s * 0.60, 1.13, 0.36), (s * 0.44, 1.13, 0.36), 0.30, "wykladzina", n=32)  # nadkole
    waz([(s * 0.50, 1.60, 0.99), (s * 0.50, 1.50, 0.97), (s * 0.50, 1.35, 0.86)], 0.008, "czarny")  # ramię zawiasu
pudelko((0, 1.945, 0.655), (0.10, 0.02, 0.035), "alu", 0.004)  # rygiel zamka
# trójkąt ostrzegawczy w pudełku, lewarek, linka holownicza z hakami, kanister
pudelko((-0.02, 1.87, BZ + 0.025), (0.46, 0.055, 0.05), "czerwony", 0.008)
pudelko((0.36, 1.50, BZ + 0.055), (0.10, 0.30, 0.11), "zeliwo", 0.01)
walec((0.36, 1.37, BZ + 0.12), (0.36, 1.66, BZ + 0.12), 0.012, "alu")
zwoj = []
for i in range(64):
    a = i * 0.62
    zwoj.append((0.12 + (0.115 + 0.012 * math.sin(i * 1.7)) * math.cos(a), 1.62 + (0.09 + 0.010 * math.cos(i * 2.3)) * math.sin(a), BZ + 0.012 + 0.030 * i / 63 + 0.006 * math.sin(i * 0.9)))
waz(zwoj, 0.0075, "linka", "linka")
for s in (0, 1):  # haki
    x, y = 0.10 + 0.16 * s, 1.74 + 0.03 * s
    waz([(x, y, BZ + 0.03), (x + 0.03, y + 0.01, BZ + 0.035), (x + 0.055, y, BZ + 0.035), (x + 0.05, y - 0.035, BZ + 0.035), (x + 0.02, y - 0.035, BZ + 0.035)], 0.007, "alu", "linka")
pudelko((-0.35, 1.52, BZ + 0.15), (0.15, 0.31, 0.29), "kanister", 0.03, "kanister")
for d in (-0.05, 0.05):
    pudelko((-0.35 + d * 0.8, 1.50, BZ + 0.315), (0.014, 0.16, 0.03), "kanister", 0.006, "kanister")
walec((-0.35, 1.635, BZ + 0.29), (-0.35, 1.665, BZ + 0.325), 0.026, "plastik", czesc="kanister")
pudelko((0.02, 1.20, BZ + 0.10), (0.34, 0.20, 0.20), "karton", 0.004, "karton")  # karton z drobiazgami

# ---------- koła: osobne części, żeby się kręciły i skręcały
def ma(o, *n):
    return o.data.materials and o.data.materials[0].name in n


gumy = np.array([o.matrix_world @ v.co for o in ob if ma(o, "Carro_Pneu") for v in o.data.vertices])
kola = {}
for nazwa, sx, sy in (("kolo_pl", 1, -1), ("kolo_pp", -1, -1), ("kolo_tl", 1, 1), ("kolo_tp", -1, 1)):  # przód to −Y, a lewa strona kierowcy +X
    q = gumy[(gumy[:, 0] * sx > 0) & (gumy[:, 1] * sy > 0)]
    srodek, promien = (q.min(0) + q.max(0)) / 2, (q[:, 2].max() - q[:, 2].min()) / 2
    kola[nazwa] = (srodek, [])
    for o in [o for o in ob if ma(o, "Carro_Pneu", "Carro_Roda", "Carro_Roda_1")]:
        b = bmesh.new()
        b.from_mesh(o.data)
        swoje = [f for f in b.faces if np.hypot(*(np.array(f.calc_center_median()) - srodek)[1:]) < promien * 1.02 and f.calc_center_median().x * sx > 0]
        if swoje:
            czesc = b.copy()
            nr = {f.index for f in swoje}
            bmesh.ops.delete(czesc, geom=[f for f in czesc.faces if f.index not in nr], context="FACES")
            me = o.data.copy()
            czesc.to_mesh(me)
            czesc.free()
            kolo = bpy.data.objects.new(nazwa, me)
            bpy.context.scene.collection.objects.link(kolo)
            kola[nazwa][1].append(kolo)
            bmesh.ops.delete(b, geom=swoje, context="FACES")
            b.to_mesh(o.data)
        b.free()
    print("[thalia]", nazwa, srodek.round(3), round(promien, 3), len(kola[nazwa][1]))

# ---------- komora silnika (K4J 1.4 16V): pojemnik, silnik, osprzęt
X, Y0, Y1, DNO = 0.60, -1.80, -1.20, 0.40
pudelko((0, -1.5, DNO - 0.02), (1.3, 0.62, 0.02), "komora", 0)
pudelko((0, Y1 + 0.02, 0.62), (1.34, 0.02, 0.46), "komora", 0)
for s in (-1, 1):
    pudelko((s * 0.645, -1.5, 0.60), (0.02, 0.62, 0.38), "komora", 0)
    walec((s * 0.55, -1.36, 0.62), (s * 0.55, -1.36, 0.80), 0.075, "komora")  # kielich amortyzatora
    walec((s * 0.55, -1.36, 0.80), (s * 0.55, -1.36, 0.815), 0.045, "guma")
pudelko((0, -1.80, 0.70), (1.16, 0.05, 0.05), "komora", 0.01)  # pas przedni
pudelko((0, -1.755, 0.56), (0.66, 0.03, 0.34), "alu_ciemne", 0.004)  # chłodnica
for i in range(16):
    pudelko((-0.31 + i * 0.0413, -1.738, 0.56), (0.004, 0.006, 0.31), "alu_ciemne", 0)
S = (-0.06, -1.50)  # środek silnika (poprzecznie)
pudelko((S[0], S[1], 0.54), (0.50, 0.25, 0.24), "zeliwo", 0.02)
pudelko((S[0], S[1], 0.685), (0.50, 0.24, 0.07), "alu", 0.012)
pudelko((S[0], S[1] + 0.005, 0.745), (0.49, 0.21, 0.06), "alu", 0.018)  # pokrywa rozrządu
for i in range(7):
    pudelko((S[0] - 0.21 + i * 0.07, S[1] + 0.075, 0.778), (0.012, 0.05, 0.012), "alu", 0.003)
for i in range(10):
    walec((S[0] - 0.225 + (i % 5) * 0.1125, S[1] + (0.098 if i < 5 else -0.088), 0.77), (S[0] - 0.225 + (i % 5) * 0.1125, S[1] + (0.098 if i < 5 else -0.088), 0.783), 0.007, "zeliwo", n=6)
walec((S[0] + 0.16, S[1] - 0.03, 0.77), (S[0] + 0.16, S[1] - 0.03, 0.80), 0.033, "plastik")  # korek oleju
walec((S[0] + 0.16, S[1] - 0.03, 0.80), (S[0] + 0.16, S[1] - 0.03, 0.806), 0.024, "zolty")
walec((S[0] + 0.20, S[1] - 0.125, 0.66), (S[0] + 0.20, S[1] - 0.13, 0.80), 0.004, "zolty")  # bagnet
walec((S[0] + 0.20, S[1] - 0.13, 0.80), (S[0] + 0.20, S[1] - 0.13, 0.825), 0.012, "zolty")
# cztery świece w rowku: na trzech cewki, przy czwartej pusty otwór i wisząca wtyczka
SWIECE = [(S[0] - 0.165 + i * 0.11, S[1] + 0.005, 0.776) for i in range(4)]


def cewka(p0, czesc):
    x, y, z = p0
    walec((x, y, z - 0.055), (x, y, z), 0.011, "guma", czesc=czesc)
    pudelko((x, y, z + 0.016), (0.034, 0.046, 0.032), "plastik", 0.005, czesc)
    pudelko((x, y + 0.034, z + 0.014), (0.022, 0.028, 0.018), "plastik_szary", 0.003, czesc)
    pudelko((x, y - 0.03, z + 0.006), (0.018, 0.022, 0.008), "alu", 0.002, czesc)
    pudelko((x, y, z + 0.0325), (0.022, 0.03, 0.0015), "etykieta", 0, czesc)


for i, q in enumerate(SWIECE):
    walec((q[0], q[1], q[2] - 0.004), (q[0], q[1], q[2] + 0.002), 0.017, "czarny")
    if i != 2:
        cewka(q, "kadlub")
    waz([(q[0], q[1] + 0.05, q[2] + 0.016), (q[0] + 0.005, q[1] + 0.085, q[2] + 0.03), (q[0] + 0.02, q[1] + 0.115, q[2] + 0.005)], 0.0045, "guma")
cewka((0, 0, 0), "cewka")
waz([(SWIECE[2][0], S[1] + 0.09, 0.79), (SWIECE[2][0] + 0.02, S[1] + 0.05, 0.835), (SWIECE[2][0] + 0.045, S[1] + 0.02, 0.80)], 0.0045, "guma")
pudelko((SWIECE[2][0] + 0.047, S[1] + 0.012, 0.795), (0.02, 0.026, 0.017), "plastik_szary", 0.003, obrot=0.4)
waz([(S[0] - 0.24, S[1] + 0.12, 0.785), (S[0], S[1] + 0.118, 0.79), (S[0] + 0.24, S[1] + 0.12, 0.785), (S[0] + 0.34, S[1] + 0.1, 0.74)], 0.009, "guma")
# filtr powietrza i dolot
pudelko((S[0] - 0.02, S[1] + 0.175, 0.725), (0.42, 0.12, 0.10), "plastik", 0.02)
waz([(S[0] + 0.20, S[1] + 0.175, 0.73), (S[0] + 0.33, S[1] + 0.15, 0.74), (S[0] + 0.40, S[1] - 0.02, 0.70), (S[0] + 0.40, S[1] - 0.2, 0.68)], 0.032, "plastik")
for i in range(9):
    t = i / 8
    pudelko((S[0] + 0.33 + 0.07 * math.sin(t * 1.5), S[1] + 0.13 - t * 0.28, 0.725 - 0.03 * t), (0.075, 0.006, 0.075), "plastik", 0.002, obrot=0.5 - 0.5 * t)
# akumulator po lewej, bezpieczniki, zbiorniczki
pudelko((0.47, -1.60, 0.62), (0.175, 0.23, 0.175), "plastik", 0.006)
pudelko((0.47, -1.60, 0.713), (0.17, 0.225, 0.014), "plastik_szary", 0.004)
pudelko((0.47, -1.655, 0.7215), (0.12, 0.08, 0.002), "etykieta", 0)
for y, mat in ((-1.53, "czerwony"), (-1.69, "plastik")):
    walec((0.52, y, 0.715), (0.52, y, 0.735), 0.011, "alu")
    pudelko((0.52, y, 0.738), (0.036, 0.045, 0.02), mat, 0.005)
waz([(0.52, -1.53, 0.74), (0.45, -1.45, 0.77), (0.35, -1.42, 0.72), (0.25, -1.40, 0.62)], 0.007, "czerwony")
waz([(0.52, -1.69, 0.74), (0.57, -1.70, 0.74), (0.61, -1.66, 0.65)], 0.007, "guma")
pudelko((0.50, -1.30, 0.80), (0.15, 0.10, 0.06), "plastik", 0.008)
pudelko((-0.50, -1.60, 0.70), (0.15, 0.17, 0.15), "zbiorniczek", 0.03)  # płyn chłodniczy
pudelko((-0.50, -1.60, 0.665), (0.14, 0.16, 0.075), "plyn", 0.02)
walec((-0.50, -1.60, 0.775), (-0.50, -1.60, 0.805), 0.027, "plastik")
waz([(-0.44, -1.64, 0.66), (-0.36, -1.70, 0.68), (-0.28, -1.72, 0.68)], 0.012, "guma")
waz([(S[0] - 0.22, S[1] - 0.1, 0.70), (S[0] - 0.24, S[1] - 0.18, 0.74), (S[0] - 0.12, S[1] - 0.22, 0.72), (S[0] - 0.06, S[1] - 0.25, 0.70)], 0.019, "guma")
pudelko((0.36, -1.27, 0.80), (0.09, 0.07, 0.055), "zbiorniczek", 0.012)  # płyn hamulcowy
walec((0.36, -1.27, 0.828), (0.36, -1.27, 0.85), 0.022, "zolty")
walec((-0.52, -1.42, 0.79), (-0.52, -1.42, 0.83), 0.022, "niebieski")  # spryskiwacz
walec((-0.36, S[1] + 0.02, 0.50), (-0.31, S[1] + 0.02, 0.50), 0.075, "zeliwo", n=28)  # koło pasowe
walec((-0.37, S[1] - 0.10, 0.60), (-0.32, S[1] - 0.10, 0.60), 0.045, "zeliwo", n=24)
walec((-0.36, S[1] - 0.12, 0.60), (-0.22, S[1] - 0.12, 0.60), 0.06, "alu", n=24)  # alternator
walec((0.50, -1.785, 0.735), (-0.30, -1.785, 0.735), 0.0045, "plastik")  # podpórka leży na pasie
# podpórka w pozycji podniesionej, pokazuje się razem z otwartą maską
walec((0.50, -1.785, 0.735), (0.44, -1.62, 1.37), 0.0045, "plastik", czesc="podporka")

# ---------- żarniki: jasne krążki za kloszem, w miejscu odbłyśnika
przody = siatka.zaslony([o for o in ob if ma(o, "Carro_Metal_Farol") or o.data.materials[0].name == "klosz"])
for s in (-1, 1):
    for x, z, r in ((0.655, 0.70, 0.052), (0.535, 0.675, 0.040)):
        h = przody.ray_cast(Vector((s * x, -3, z)), Vector((0, 1, 0)))[0]
        y = (h.y if h else -1.80) - 0.012
        print("[thalia] żarnik", s * x, round(y, 3), z)
        walec((s * x, y, z), (s * x, y - 0.006, z), r, "lampa_przod", n=28)

# ---------- tablice: ramka, blacha, przetłoczenie daje tekstura
drzewo = siatka.zaslony([o for o in ob if "Vidro" not in o.data.materials[0].name])


def tablica(z, strona, czesc):
    """strona −1 przód, 1 tył; blacha leży na zderzaku pod kątem, pod jakim stoi ten zderzak"""
    pkt = []
    for dz in (-0.045, 0.045):
        najdalej = max((abs(h[0].y) for x in (-0.2, 0, 0.2) for h in [drzewo.ray_cast(Vector((x, strona * 3, z + dz)), Vector((0, -strona, 0)))] if h[0]), default=2.1)
        pkt.append(Vector((0, strona * (najdalej + 0.010), z + dz)))
    g = (pkt[1] - pkt[0]).normalized()
    n = Vector((0, strona, 0))
    n = (n - g * n.dot(g)).normalized()
    x = g.cross(n)  # w prawo dla patrzącego na tablicę
    s = (pkt[0] + pkt[1]) / 2
    print("[thalia] tablica", czesc, [round(v, 3) for v in s], "pochylenie", round(math.degrees(math.atan2(g.y, g.z)), 1))
    O = Matrix((x, g, n)).transposed().to_4x4()

    def plyta(w, h, od, gr, mat, uv=False, promien=0.006):
        b = bmesh.new()
        bmesh.ops.create_cube(b, size=1, matrix=Matrix.Translation(s) @ O @ Matrix.Translation((0, 0, od)) @ Matrix.Diagonal((w, h, gr, 1)))
        bmesh.ops.bevel(b, geom=b.edges[:], offset=min(promien, gr * 0.45), segments=2, affect="EDGES")
        me = bpy.data.meshes.new("t")
        b.to_mesh(me)
        b.free()
        if uv:
            l = me.uv_layers.new(name="uv")
            for q in me.loops:
                d = me.vertices[q.vertex_index].co - s
                l.data[q.index].uv = (0.5 + d.dot(x) / w, 0.5 + d.dot(g) / h)
        dodaj(me, mat)
    plyta(0.535, 0.128, 0.0, 0.010, "plastik")
    plyta(0.520, 0.114, 0.0065, 0.0025, "tablica", True)


tablica(0.47, -1, "przód")
tablica(0.42, 1, "tył")

# ---------- zapis
kadlub = [o for o in ob if len(o.data.polygons)] + [o for o in nowe if o["czesc"] == "kadlub"]
pelne = [o for o in kadlub + [maska] + na_klapie + [k for _, l in kola.values() for k in l] if not any(x in o.data.materials[0].name for x in ("Vidro", "zbiorniczek"))]
bez_maski = siatka.zaslony([o for o in pelne if o is not maska and o not in na_klapie], 0.0)
wszystko = siatka.zaslony(pelne, 0.0)
# Pod zamkniętą maską i klapą i tak nic nie widać, więc komora i bagażnik liczą się przy otwartych
siatka.zapisz(os.path.join(CEL, "thalia"), [
    ("kadlub", (0, 0, 0), kadlub),
    ("maska", ZAWIAS, [o for o in nowe if o["czesc"] == "maska"]),
    ("klapa", ZAWIAS_TYL, [o for o in nowe if o["czesc"] == "klapa"]),
    *[(n, (0, 0, 0), [o for o in nowe if o["czesc"] == n]) for n in ("linka", "kanister", "karton")],
    ("podporka", (0, 0, 0), [o for o in nowe if o["czesc"] == "podporka"]),
    *((n, tuple(float(x) for x in s), l) for n, (s, l) in kola.items()),
], bez_maski, 36)
siatka.zapisz(os.path.join(CEL, "cewka"), [("cewka", (0, 0, 0), [o for o in nowe if o["czesc"] == "cewka"])], siatka.zaslony([o for o in nowe if o["czesc"] == "cewka"]), 32, 0.05)
print("[thalia] gniazdo cewki", [-SWIECE[2][0], SWIECE[2][2], -SWIECE[2][1]])

# Cień pod autem: ile nieba widzi grunt (3,2 × 6 m); mnoży wypalone światło podjazdu
W, H = 96, 176
kier = siatka.polkula(96)
obraz = np.zeros((H, W), np.float32)
gora = Vector((0, 0, 1))
for j in range(H):
    for i in range(W):
        q = Vector((-(-1.6 + (i + 0.5) * 3.2 / W), -(-3.0 + (j + 0.5) * 6.0 / H), 0.0))  # układ Unity auta
        obraz[j, i] = sum(wszystko.ray_cast(q + gora * 0.003, Vector(d), 6)[0] is None for d in kier) / len(kier)
for os_ in (0, 1):  # rozmycie szumu promieni; dalej wygładza filtr tekstury
    q = np.pad(obraz, [(1, 1) if x == os_ else (0, 0) for x in (0, 1)], "edge")
    obraz = (np.take(q, range(0, q.shape[os_] - 2), os_) + 2 * np.take(q, range(1, q.shape[os_] - 1), os_) + np.take(q, range(2, q.shape[os_]), os_)) / 4
im = bpy.data.images.new("cien", W, H)
im.pixels = np.dstack([obraz] * 3 + [np.ones_like(obraz)]).ravel()
im.filepath_raw, im.file_format = os.path.join(CEL, "cien.png"), "PNG"
im.save()
