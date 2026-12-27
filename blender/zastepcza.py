# Scena zastępcza domu (szare bryły) do sprawdzenia potoku glTF -> gi-baker -> three.js.
# Uruchomienie:
#   blender -b --factory-startup --python blender/zastepcza.py -- build/scena/dom.gltf
#
# Osie projektu (Blender): +X wschód, +Y północ, +Z góra; początek = narożnik płd.-zach. domu na gruncie.
# Po eksporcie glTF (+Y up) w three.js: +X wschód, +Y góra, -Z północ.
#
# Wymiary (m):
#   dom          x 0..5,5, y 0..8, ściany 0,15 (zewnętrzne licują z obrysem), kalenica wzdłuż Y na x=2,75, wys. 4,6
#   przybudówka  x 5,5..8,5, y 0..8, dach pulpitowy przedłużający tylną (wsch.) połać, okap przy x=8,5 na ~1,9
#   podłogi      wierzch z=0,12 (dom i sień); sufit nad domem: spód 2,45
#   ściany wewn. y=4 (kuchnia y<4, pokój y>4), x=5,5 (dom | przybudówka / sień)
#   otwory       drzwi zewn. w ścianie płd. przybudówki x 6,2..7,0; drzwi x=5,5 przy y 1..1,85 (sień -> kuchnia);
#                drzwi y=4 przy x 4..4,85 (kuchnia -> pokój); wszystkie od progu 0,12 do 1,95;
#                trzy okna w ścianie x=0: y 1,9..3,0 / 4,0..5,0 / 6,1..7,0, parapet 0,8, góra 2,35 (szyba "szyba")
#
# Niespójność w założeniach: ściany 2,4 i sufit 2,45 nie mieszczą się pod połacią opartą na 2,4.
# Rozwiązanie: wierzch połaci przechodzi przez z=2,6 nad licem ściany, więc spód połaci przy licu wypada
# na ~2,45 (z zewnątrz widać ścianę ~2,4), a ściany sięgają 2,5 i chowają się w połaci.
import math
import os
import sys

import bmesh
import bpy

out = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'build/scena/dom.gltf'
out = os.path.abspath(out)
os.makedirs(os.path.dirname(out), exist_ok=True)

T = 0.15            # grubość ścian
FLOOR = 0.12        # wierzch podłogi
WALL_TOP = 2.5      # wierzch ścian domu (schowany w połaci / suficie)
CEIL = 2.45         # spód sufitu
RIDGE_X, RIDGE_Z = 2.75, 4.6
EAVE_Z = 2.6        # wierzch połaci nad licem ściany x=0 i x=5,5
SLOPE = (RIDGE_Z - EAVE_Z) / RIDGE_X
ROOF_T = 0.12       # grubość połaci (prostopadle)
ROOF_TV = ROOF_T * math.sqrt(1 + SLOPE ** 2)
ANNEX_TOP_END = 1.9 + ROOF_T * 1.02   # wierzch połaci nad licem x=8,5 (spód ~1,9)
ASLOPE = (EAVE_Z - ANNEX_TOP_END) / 3.0
ATV = ROOF_T * math.sqrt(1 + ASLOPE ** 2)
OVER_EAVE, OVER_GABLE = 0.4, 0.3
DOOR_TOP = 1.95
SILL, WIN_TOP = 0.8, 2.35


def roof_top(x):
    if x <= 5.5:
        return RIDGE_Z - SLOPE * abs(x - RIDGE_X)
    return EAVE_Z - ASLOPE * (x - 5.5)


def roof_under(x):
    return roof_top(x) - (ROOF_TV if x <= 5.5 else ATV)


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def material(name, rgb, rough=0.9, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*rgb, 1.0)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = 0.0
    m.use_backface_culling = alpha >= 1.0   # jednostronne: baker bierze półsferę z nawinięcia, podgląd lightmapę
    if alpha < 1.0:
        p.inputs['Alpha'].default_value = alpha
        m.surface_render_method = 'BLENDED'
    return m


MATS = {
    'sciana_zewn': material('sciana_zewn', (0.42, 0.42, 0.41)),
    'sciana_wewn': material('sciana_wewn', (0.62, 0.62, 0.60)),
    'sufit': material('sufit', (0.70, 0.70, 0.68)),
    'podloga': material('podloga', (0.32, 0.19, 0.10), rough=0.8),
    'dach': material('dach', (0.18, 0.18, 0.19)),
    'grunt': material('grunt', (0.24, 0.25, 0.22)),
    'podjazd': material('podjazd', (0.36, 0.35, 0.33)),
    'szyba': material('szyba', (0.8, 0.85, 0.9), rough=0.05, alpha=0.12),
}
bms = {k: bmesh.new() for k in MATS}


def prism(mat, poly, plane, a0, a1):
    """Bryła: wielokąt wypukły `poly` (pary współrzędnych w płaszczyźnie) wyciągnięty od a0 do a1.
    plane 'xz': poly=(x,z), wyciągnięcie wzdłuż y; 'yz': poly=(y,z), wzdłuż x; 'xy': poly=(x,y), wzdłuż z."""
    bm = bms[mat]

    def v3(u, w, a):
        return {'xz': (u, a, w), 'yz': (a, u, w), 'xy': (u, w, a)}[plane]

    lo = [bm.verts.new(v3(u, w, a0)) for u, w in poly]
    hi = [bm.verts.new(v3(u, w, a1)) for u, w in poly]
    faces = [bm.faces.new(lo), bm.faces.new(hi[::-1])]
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        faces.append(bm.faces.new((lo[i], lo[j], hi[j], hi[i])))
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def box(mat, x0, x1, y0, y1, z0, z1):
    prism(mat, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 'xy', z0, z1)


def profile(u0, u1, z0, top, ridge=None):
    """Wielokąt pionowego kawałka ściany od z0 do linii top(u); `ridge` dodaje wierzchołek załamania."""
    pts = [(u0, z0), (u1, z0), (u1, top(u1))]
    if ridge is not None and u0 < ridge < u1:
        pts.append((ridge, top(ridge)))
    pts.append((u0, top(u0)))
    return pts


def wall(mat, plane, u0, u1, a0, a1, top, openings=(), ridge=None):
    """Ściana wzdłuż u (x dla 'xz', y dla 'yz') o grubości a0..a1, od z=0 do top(u),
    z otworami (u0, u1, dół, góra) wyciętymi przez podział na kawałki."""
    cur = u0
    for ou0, ou1, oz0, oz1 in sorted(openings):
        if ou0 > cur:
            prism(mat, profile(cur, ou0, 0.0, top, ridge), plane, a0, a1)
        if oz0 > 0:
            prism(mat, [(ou0, 0.0), (ou1, 0.0), (ou1, oz0), (ou0, oz0)], plane, a0, a1)
        prism(mat, profile(ou0, ou1, oz1, top, ridge), plane, a0, a1)
        cur = ou1
    if u1 > cur:
        prism(mat, profile(cur, u1, 0.0, top, ridge), plane, a0, a1)


flat = lambda h: (lambda u: h)
gable_top = lambda x: roof_under(x) + 0.05           # ściana szczytowa chowa się 5 cm w połaci
annex_top = lambda x: roof_under(x) + 0.05

def ground(mat, x0, x1, y0, y1, z, holes=()):
    """Płaszczyzna jednostronna (normalna +Z) od x0..x1, y0..y1 z prostokątnymi dziurami (x0, x1, y0, y1):
    podział na siatkę wg krawędzi dziur, komórki w dziurach pomijane. Bez spodu i bez ukrytych kawałków
    pod domem, więc nie zajmuje miejsca w atlasie lightmapy."""
    xs = sorted({x0, x1, *[h[0] for h in holes], *[h[1] for h in holes]})
    ys = sorted({y0, y1, *[h[2] for h in holes], *[h[3] for h in holes]})
    bm = bms[mat]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            cx, cy = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
            if any(h[0] < cx < h[1] and h[2] < cy < h[3] for h in holes):
                continue
            bm.faces.new([bm.verts.new((xs[a], ys[b], z)) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))])


# Grunt 60 x 60 m ze środkiem w (4, 4) i podjazd od południa; obie płaszczyzny bez części zasłoniętych.
DRIVE = (5.4, 8.6, -14.0, 0.0)
ground('grunt', 4 - 30, 4 + 30, 4 - 30, 4 + 30, 0.0, holes=[(0.0, 8.5, 0.0, 8.0), DRIVE])
ground('podjazd', *DRIVE, 0.02)

# Podłogi (wierzch 0,12).
box('podloga', T, 5.425, T, 8 - T, 0.0, FLOOR)
box('podloga', 5.575, 8.5 - T, T, 8 - T, 0.0, FLOOR)

# Ściany zewnętrzne domu.
windows = [(1.9, 3.0, SILL, WIN_TOP), (4.0, 5.0, SILL, WIN_TOP), (6.1, 7.0, SILL, WIN_TOP)]
wall('sciana_zewn', 'yz', T, 8 - T, 0.0, T, flat(WALL_TOP), windows)                     # zach. x=0
wall('sciana_zewn', 'xz', 0.0, 5.5, 0.0, T, gable_top, ridge=RIDGE_X)                    # płd. szczyt
wall('sciana_zewn', 'xz', 0.0, 5.5, 8 - T, 8.0, gable_top, ridge=RIDGE_X)                # płn. szczyt
# Przybudówka: ściany płd./płn. pod połacią pulpitową, wsch. pod okapem.
wall('sciana_zewn', 'xz', 5.5, 8.5, 0.0, T, annex_top, [(6.2, 7.0, FLOOR, DOOR_TOP)])    # płd. z drzwiami
wall('sciana_zewn', 'xz', 5.5, 8.5, 8 - T, 8.0, annex_top)                               # płn.
wall('sciana_zewn', 'yz', T, 8 - T, 8.5 - T, 8.5, flat(annex_top(8.5 - T)))              # wsch.
# Ściana x=5,5 między domem a sienią (do wierzchu ścian, chowa się w połaciach).
wall('sciana_wewn', 'yz', T, 8 - T, 5.425, 5.575, flat(2.55), [(1.0, 1.85, FLOOR, DOOR_TOP)])
# Ściana działowa y=4 (kuchnia | pokój), do sufitu.
wall('sciana_wewn', 'xz', T, 5.425, 3.925, 4.075, flat(2.48), [(4.0, 4.85, FLOOR, DOOR_TOP)])

# Szyby w połowie grubości ściany x=0.
for y0, y1, z0, z1 in windows:
    box('szyba', 0.07, 0.08, y0, y1, z0, z1)

# Sufit nad domem (spód 2,45), wchodzi w ściany.
box('sufit', T - 0.01, 5.45, T - 0.01, 8 - T + 0.01, CEIL, WALL_TOP)

# Dach: dwie połacie domu (zach. z okapem, wsch. kończy się nad ścianą x=5,5) i pulpit przybudówki.
y0, y1 = -OVER_GABLE, 8 + OVER_GABLE
xw = -OVER_EAVE
prism('dach', [(xw, roof_top(xw) - ROOF_TV), (RIDGE_X, RIDGE_Z - ROOF_TV), (RIDGE_X, RIDGE_Z), (xw, roof_top(xw))], 'xz', y0, y1)
prism('dach', [(RIDGE_X, RIDGE_Z - ROOF_TV), (5.5, roof_top(5.5) - ROOF_TV), (5.5, roof_top(5.5)), (RIDGE_X, RIDGE_Z)], 'xz', y0, y1)
xa0, xa1 = 5.35, 8.5 + OVER_EAVE
za0 = EAVE_Z + ASLOPE * (5.5 - xa0)
prism('dach', [(xa0, za0 - ATV), (xa1, roof_top(xa1) - ATV), (xa1, roof_top(xa1)), (xa0, za0)], 'xz', y0, y1)

# Obiekty: jeden na materiał.
for name, bm in bms.items():
    if not bm.verts:
        continue
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MATS[name])
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)

bpy.ops.export_scene.gltf(
    filepath=out,
    export_format='GLTF_SEPARATE',
    export_yup=True,
    export_apply=True,
    export_materials='EXPORT',
    export_cameras=False,
    export_lights=False,
)
print('zapisano', out)
