"""Renault Thalia (model Ddiaz Design ze Sketchfab, CC-BY-NC-SA, docs/CREDITS.md) dla wersji Unity.

    CZAS=600 narzedzia/lim.sh blender -b --python narzedzia/thalia.py -- <Thalia.glb>

Skaluje do prawdziwych 4,26 m, wydziela otwieraną maskę, dorabia komorę silnika z cewką zapłonową, ramki i tablice rejestracyjne,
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


def material(nazwa):
    return bpy.data.materials.get(nazwa) or bpy.data.materials.new(nazwa)


def usun(o):
    ob.remove(o)
    bpy.data.objects.remove(o)


for o in list(ob):
    if o.name.startswith(("polySurface97", "polySurface98")) or not len(o.data.polygons):
        usun(o)  # zaślepki zasłaniają wnęki zegarów
        continue
    if "Lanterna" in (o.data.materials[0].name if o.data.materials else "") and o.data.vertices[0].co.y < 0:
        o.data.materials[0] = material("klosz")  # klosze przednie są bezbarwne, tekstura należy do tylnych

nowe = []


def dodaj(me, mat, czesc="kadlub", gladko=True):
    o = bpy.data.objects.new(czesc, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.clear()
    me.materials.append(material(mat))
    if gladko:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(35))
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
kadlub = ob + [o for o in nowe if o["czesc"] == "kadlub"]
pelne = [o for o in kadlub + [maska] if not any(x in o.data.materials[0].name for x in ("Vidro", "zbiorniczek"))]
bez_maski = siatka.zaslony([o for o in pelne if o is not maska], 0.0)
wszystko = siatka.zaslony(pelne, 0.0)
# Pod zamkniętą maską i tak nic nie widać, więc komora liczy się przy otwartej
siatka.zapisz(os.path.join(CEL, "thalia"), [
    ("kadlub", (0, 0, 0), kadlub),
    ("maska", ZAWIAS, [o for o in nowe if o["czesc"] == "maska"]),
    ("podporka", (0, 0, 0), [o for o in nowe if o["czesc"] == "podporka"]),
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
