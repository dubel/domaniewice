"""Buduje dom (bryła, otwory, okna, dach, wnętrza) z blender/wymiary.py i eksportuje glTF.

Uruchomienie:
  blender -b --factory-startup --python blender/dom.py -- build/scena/dom.gltf [--blend build/scena/dom.blend]

Osie: Blender +X wschód, +Y północ, +Z góra (umowne). glTF/three: +X wschód, +Y góra, −Z północ.
"""
import importlib.util
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wymiary as W  # noqa: E402
import elewacje as EL  # noqa: E402
import pnacza  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else 'build/scena/dom.gltf')
BLEND = os.path.abspath(argv[argv.index('--blend') + 1]) if '--blend' in argv else None

# ---------------------------------------------------------------- narzędzia

MATS = {}
COLORS = {  # kolor bazowy (liniowy), szorstkość; tekstury dochodzą w blender/materialy.py
    'deski_zewn': ((0.105, 0.085, 0.075), 0.9), 'deski_szczyt': ((0.11, 0.09, 0.08), 0.9),
    'podwalina': ((0.13, 0.11, 0.095), 0.95), 'kamien': ((0.32, 0.31, 0.29), 0.9),
    'papa': ((0.035, 0.035, 0.037), 0.85), 'papa_mech': ((0.06, 0.08, 0.04), 0.9),
    'cegla': ((0.25, 0.09, 0.06), 0.9), 'opaska': ((0.62, 0.62, 0.58), 0.7),
    'rama_okna': ((0.68, 0.68, 0.64), 0.6), 'szyba': ((0.8, 0.85, 0.85), 0.05),
    'tapeta_kuchnia': ((0.12, 0.33, 0.36), 0.85), 'tapeta_pokoj': ((0.55, 0.48, 0.24), 0.85),
    'deski_sien': ((0.12, 0.33, 0.3), 0.8), 'podloga_pokoj': ((0.22, 0.07, 0.04), 0.6),
    'podloga': ((0.09, 0.07, 0.06), 0.8), 'sufit': ((0.7, 0.69, 0.65), 0.9),
    'belka': ((0.6, 0.58, 0.54), 0.9), 'kafle_biale': ((0.75, 0.75, 0.72), 0.2),
    'kafle_brazowe': ((0.45, 0.22, 0.12), 0.3), 'zeliwo': ((0.03, 0.03, 0.03), 0.5),
    'drzwi_biale': ((0.72, 0.72, 0.69), 0.5), 'drzwi_turkus': ((0.10, 0.32, 0.30), 0.7),
    'deski_przyb': ((0.16, 0.17, 0.10), 0.95), 'deski_obora': ((0.40, 0.38, 0.33), 0.9),
    'grunt': ((0.10, 0.09, 0.06), 1.0), 'trawa': ((0.08, 0.16, 0.03), 1.0), 'beton': ((0.33, 0.32, 0.30), 0.9),
    'ciemne': ((0.02, 0.02, 0.02), 1.0), 'pnacza': ((0.19, 0.155, 0.135), 0.9), 'boazeria': ((0.25, 0.12, 0.05), 0.5),
}


TEXDIR = os.path.abspath(os.path.join(HERE, '..', 'build', 'tekstury'))
# materiał → (tekstura w build/tekstury, rozmiar kafla w m dla rzutu UV w osiach świata; None = UV z generatora)
TEX = {
    'deski_zewn': ('deski', None), 'deski_szczyt': ('deski', None), 'podwalina': ('podwalina', 1.2),
    'kamien': ('kamien', 1.4), 'papa': ('papa', 2.0), 'papa_mech': ('przyb', 1.5), 'cegla': ('cegla', 0.9),
    'opaska': ('farba_biala', 0.7), 'rama_okna': ('farba_biala', 0.6), 'tapeta_kuchnia': ('tapeta_kuchnia', 0.5),
    'tapeta_pokoj': ('tapeta_pokoj', 0.5), 'deski_sien': ('sien', 1.4), 'podloga_pokoj': ('podloga_pokoj', 1.6),
    'podloga': ('podloga', 1.6), 'sufit': ('sufit', 2.0), 'belka': ('sufit', 1.0), 'drzwi_biale': ('drzwi_biale', 1.0),
    'drzwi_turkus': ('sien', 1.2), 'deski_przyb': ('przyb', 1.4), 'deski_obora': ('deski_obora', 1.4),
    'grunt': ('ziemia', 3.0), 'trawa': ('trawa', 3.0), 'beton': ('beton', 3.0), 'kora': ('kora', 1.5),
    'kafle_biale': ('kafle_biale', 1.0), 'kafle_brazowe': ('kafle_brazowe', 1.0), 'rdzen': ('podwalina', 1.5),
    'pnacza_karta': ('pnacza_karta', None), 'kilim': ('kilim', None), 'narzuta': ('narzuta', None), 'chodnik': ('chodnik', None), 'firanka': ('firanka', None),
}


def img(path, noncolor=False):
    if not os.path.exists(path):
        return None
    im = bpy.data.images.load(path, check_existing=True)
    if noncolor:
        im.colorspace_settings.name = 'Non-Color'
    return im


def mat(name):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    col, rough = COLORS.get(name, ((0.5, 0.5, 0.5), 0.8))
    bsdf.inputs['Base Color'].default_value = (*col, 1)
    bsdf.inputs['Roughness'].default_value = rough
    t = TEX.get(name)
    if t:
        base = os.path.join(TEXDIR, t[0])
        ic = img(base + '_kolor.png') or img(base + '_kolor.jpg')
        if ic:
            n = nt.nodes.new('ShaderNodeTexImage'); n.image = ic
            nt.links.new(n.outputs['Color'], bsdf.inputs['Base Color'])
            if ic.filepath.endswith('.png'):
                nt.links.new(n.outputs['Alpha'], bsdf.inputs['Alpha'])
                m.blend_method = 'CLIP' if hasattr(m, 'blend_method') else None
        inn = img(base + '_normal.jpg', True)
        if inn:
            n = nt.nodes.new('ShaderNodeTexImage'); n.image = inn
            nm = nt.nodes.new('ShaderNodeNormalMap')
            nt.links.new(n.outputs['Color'], nm.inputs['Color'])
            nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
        imr = img(base + '_mr.jpg', True)
        if imr:
            n = nt.nodes.new('ShaderNodeTexImage'); n.image = imr
            sp = nt.nodes.new('ShaderNodeSeparateColor')
            nt.links.new(n.outputs['Color'], sp.inputs['Color'])
            nt.links.new(sp.outputs['Green'], bsdf.inputs['Roughness'])
            nt.links.new(sp.outputs['Blue'], bsdf.inputs['Metallic'])
    if name == 'szyba':
        bsdf.inputs['Alpha'].default_value = 0.25
        m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
    MATS[name] = m
    return m


COLL = {}


def coll(name):
    if name not in COLL:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
        COLL[name] = c
    return COLL[name]


def mesh_obj(name, bm, material, collection='dom'):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat(material))
    ob = bpy.data.objects.new(name, me)
    coll(collection).objects.link(ob)
    return ob


def box(name, lo, hi, material, collection='dom'):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector([lo[i] + (v.co[i] + 0.5) * (hi[i] - lo[i]) for i in range(3)])
    return mesh_obj(name, bm, material, collection)


def prism(name, poly2d, plane, d0, d1, material, collection='dom'):
    """Graniastosłup z wielokąta 2D. plane='xz' (wyciągnięty wzdłuż y od d0 do d1) lub 'yz' (wzdłuż x)."""
    bm = bmesh.new()

    def P(u, v, d):
        return Vector((d, u, v)) if plane == 'yz' else Vector((u, d, v))
    a = [bm.verts.new(P(u, v, d0)) for u, v in poly2d]
    b = [bm.verts.new(P(u, v, d1)) for u, v in poly2d]
    bm.faces.new(a[::-1]); bm.faces.new(b)
    n = len(a)
    for i in range(n):
        bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, material, collection)


CUTTERS = []


def cut(ob, lo, hi):
    c = box('_ciecie', lo, hi, 'ciemne', 'pomoc')
    c.hide_render = True
    m = ob.modifiers.new('otwor', 'BOOLEAN')
    m.operation = 'DIFFERENCE'
    m.solver = 'EXACT'
    m.object = c
    CUTTERS.append(c)


def apply_all():
    bpy.ops.object.select_all(action='DESELECT')
    for ob in list(bpy.data.objects):
        if ob.type == 'MESH' and ob.modifiers:
            bpy.context.view_layer.objects.active = ob
            for m in list(ob.modifiers):
                bpy.ops.object.modifier_apply(modifier=m.name)
    for c in CUTTERS:
        bpy.data.objects.remove(c, do_unlink=True)


# ---------------------------------------------------------------- wymiary

L, D, A, T, TI = W.L, W.D, W.A, W.T, W.TI
SLOPE = (W.KALENICA - W.OKAP) / (D / 2 + W.WYS_OKAPU)    # spadek połaci głównej (tg)
XR = D / 2


def roof_under(x):
    """Spód połaci głównej nad punktem x (dla ścian szczytowych)."""
    return W.KALENICA - W.DACH_GR * math.sqrt(1 + SLOPE ** 2) - abs(x - XR) * SLOPE


def openings_front():
    ops = []
    for k, (yn, ys, zb, zt) in W.OKNA.items():
        o = W.OPASKA
        ops.append((k, ys + o, yn - o, zb + o, zt - o))
    return ops


# ---------------------------------------------------------------- ściany

def walls():
    # część mieszkalna: front (x 0..T), tył (D-T..D), szczyty płd./płn. (y 0..T, L-T..L)
    top = W.SCIANA
    front = box('sciana_front', (0, 0, W.POD), (T, L, top), 'rdzen')
    back = box('sciana_tyl', (D - T, T, W.POD), (D, L - T, top), 'deski_zewn')
    south = box('sciana_pld', (T, 0, W.POD), (D - T, T, top), 'rdzen')
    north = box('sciana_pln', (T, L - T, W.POD), (D - T, L, top), 'rdzen')
    for _, y0, y1, z0, z1 in openings_front():
        cut(front, (-0.1, y0, z0), (T + 0.1, y1, z1))
    y0, y1, h = W.DRZWI_SIEN_KUCHNIA
    cut(back, (D - T - 0.1, y0, W.PODLOGA - 0.02), (D + 0.1, y1, W.PODLOGA + h))
    # podwalina
    p = W.POD
    box('podwalina_front', (-0.02, -0.02, 0), (T + 0.02, L + 0.02, p), 'podwalina')
    box('podwalina_tyl', (D - T - 0.02, -0.02, 0), (D + 0.02, L + 0.02, p), 'podwalina')
    box('podwalina_pld', (-0.02, -0.02, 0), (D + 0.02, T + 0.02, p), 'podwalina')
    box('podwalina_pln', (-0.02, L - T - 0.02, 0), (D + 0.02, L + 0.02, p), 'podwalina')
    # kamienie pod podwaliną (pas; kształt kamieni w szczegółach)
    g = W.GRUNT
    box('kamienie_front', (-0.04, -0.04, g - 0.05), (T + 0.03, L + 0.04, 0), 'kamien')
    box('kamienie_pld', (-0.04, -0.04, g - 0.05), (D + A + 0.03, T + 0.03, 0), 'kamien')
    box('kamienie_pln', (-0.04, L - T - 0.03, g - 0.05), (D + 0.04, L + 0.04, 0), 'kamien')
    # szczyty (trójkąty) nad ścianami szczytowymi, deski pionowe
    tri = [(-0.0, top), (D, top), (XR, roof_under(XR) - 0.02)]
    tri = [(0, top), (D, top), (D, roof_under(D)), (XR, roof_under(XR)), (0, roof_under(0))]
    prism('szczyt_pld', tri, 'xz', 0.0, T, 'rdzen')
    prism('szczyt_pln', tri, 'xz', L - T, L, 'rdzen')
    # wykończenie wnętrza: tapety (warstwa 0,015 m na wewnętrznym licu)
    e = 0.015
    yk0, yk1 = T, W.Y_DZIAL - TI / 2
    yp0, yp1 = W.Y_DZIAL + TI / 2, W.Y_POKOJ_PLN
    f0, f1 = W.PODLOGA, W.SUFIT
    for nm, y0, y1, m in (('kuchnia', yk0, yk1, 'tapeta_kuchnia'), ('pokoj', yp0, yp1, 'tapeta_pokoj')):
        fw = box(f'tapeta_{nm}_front', (T, y0, f0), (T + e, y1, f1), m)
        for _, a0, a1, z0, z1 in openings_front():
            cut(fw, (T - 0.1, a0, z0), (T + 0.1, a1, z1))
        bw = box(f'tapeta_{nm}_tyl', (D - T - e, y0, f0), (D - T, y1, f1), m)
        if nm == 'kuchnia':
            a0, a1, h = W.DRZWI_SIEN_KUCHNIA
            cut(bw, (D - T - 0.1, a0, f0 - 0.1), (D, a1, f0 + h))
        box(f'tapeta_{nm}_pld', (T + e, y0, f0), (D - T - e, y0 + e, f1), m)
        nw = box(f'tapeta_{nm}_pln', (T + e, y1 - e, f0), (D - T - e, y1, f1), m)
        if nm == 'kuchnia':
            x0, x1, h = W.DRZWI_KUCHNIA_POKOJ
            cut(nw, (x0, y1 - 0.1, f0 - 0.1), (x1, y1 + 0.1, f0 + h))
    # ściana działowa kuchnia | pokój
    dz = box('sciana_dzialowa', (T, W.Y_DZIAL - TI / 2, W.PODLOGA - 0.05), (D - T, W.Y_DZIAL + TI / 2, W.SUFIT), 'tapeta_pokoj')
    x0, x1, h = W.DRZWI_KUCHNIA_POKOJ
    cut(dz, (x0, W.Y_DZIAL - 0.2, W.PODLOGA - 0.02), (x1, W.Y_DZIAL + 0.2, W.PODLOGA + h))
    # pokój krótszy od frontu: pogrubiona ściana płn. (wypełnienie)
    if W.Y_POKOJ_PLN < L - T - 0.01:
        box('sciana_pln_wewn', (T, W.Y_POKOJ_PLN, W.PODLOGA - 0.05), (D - T, L - T, W.SUFIT), 'tapeta_pokoj')


def deskowania():
    """Deski elewacji i łątki (geometria), z UV z generatora."""
    def obj(name, material, build):
        bm = bmesh.new()
        uvl = bm.loops.layers.uv.new('UVMap')
        build(bm, uvl)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        ob = mesh_obj(name, bm, material)
        ob['uv_gotowe'] = True
        return ob
    X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    top = W.SCIANA
    pw = 0.12
    # front: otwory = zewnętrzne krawędzie opasek; łątki przy oknach i w narożnikach
    holes, posts = [], [(0.0, 0.15), (L - 0.15, L)]
    for k, (yn, ys, zb, zt) in W.OKNA.items():
        holes.append((ys - 0.02, yn + 0.02, zb - 0.01, zt + 0.035))
        posts += [(ys - 0.02 - pw, ys - 0.02), (yn + 0.02, yn + 0.02 + pw)]
    posts.append((W.Y_DZIAL - pw / 2, W.Y_DZIAL + pw / 2))
    posts.append((0.95, 1.07))
    posts = sorted(posts)
    obj('deski_front', 'deski_zewn', lambda bm, uvl: EL.deskowanie(
        bm, uvl, Vector((0, 0, 0)), Y, Z, -X, (0.0, L), (W.POD, top), holes, posts, seed=11, w=(0.0, 0.028)))
    # szczyt płd. i płn.: dół deski poziome, trójkąt deski pionowe
    for nm, y, n, sd in (('pld', 0.0, -Y, 21), ('pln', L, Y, 31)):
        O = Vector((0, y, 0))
        obj(f'deski_{nm}', 'deski_zewn', lambda bm, uvl, O=O, n=n, sd=sd: EL.deskowanie(
            bm, uvl, O, X, Z, n, (0.0, D), (W.POD, top), (), [(0.0, 0.15), (D - 0.15, D), (XR - 0.06, XR + 0.06)], seed=sd))
        obj(f'deski_szczyt_{nm}', 'deski_szczyt', lambda bm, uvl, O=O, n=n, sd=sd: EL.deskowanie(
            bm, uvl, O + Vector((0, 0, 0)), X, Z, n, (-0.02, D + 0.02), (top - 0.03, W.KALENICA), vertical=True,
            h_range=(0.14, 0.22), seed=sd + 1, clip=lambda u: roof_under(u) + 0.02))


def floors_ceilings():
    box('podloga_kuchnia', (T, T, W.PODLOGA - 0.05), (D - T, W.Y_DZIAL, W.PODLOGA), 'podloga')
    box('podloga_pokoj', (T, W.Y_DZIAL, W.PODLOGA - 0.05), (D - T, L - T, W.PODLOGA), 'podloga_pokoj')
    box('sufit', (T, T, W.SUFIT), (D - T, L - T, W.SUFIT + 0.04), 'sufit')
    # belki stropowe w poprzek (wzdłuż X), co ok. 1 m
    n = 7
    for i in range(n):
        y = T + 0.5 + i * (L - 2 * T - 1.0) / (n - 1)
        box(f'belka_{i}', (T, y - 0.08, W.SUFIT - 0.14), (D - T, y + 0.08, W.SUFIT), 'belka')


def window(key, yn, ys, zb, zt):
    o = W.OPASKA
    y0, y1, z0, z1 = ys + o, yn - o, zb + o, zt - o
    c = 'okna'
    # opaska na licu zewnętrznym (x < 0)
    d0, d = -0.026, -0.052   # deski kończą się na −0,028; opaska na nich
    box(f'{key}_opaska_g', (d - 0.01, ys - 0.03, z1), (d0, yn + 0.03, zt), 'opaska', c)          # nadproże szersze
    box(f'{key}_opaska_gk', (d - 0.03, ys - 0.045, zt), (d0, yn + 0.045, zt + 0.035), 'opaska', c)  # gzymsik
    box(f'{key}_opaska_d', (d - 0.045, ys - 0.02, zb - 0.01), (d0, yn + 0.02, z0), 'opaska', c)   # parapet zewn.
    box(f'{key}_opaska_l', (d, y1, z0), (d0, yn, z1), 'opaska', c)
    box(f'{key}_opaska_p', (d, ys, z0), (d0, y0, z1), 'opaska', c)
    # ościeżnica + skrzydła w płaszczyźnie x ≈ 0,05
    xa, xb = 0.03, 0.09
    f = 0.055
    box(f'{key}_rama_g', (xa, y0, z1 - f), (xb, y1, z1), 'rama_okna', c)
    box(f'{key}_rama_d', (xa, y0, z0), (xb, y1, z0 + f), 'rama_okna', c)
    box(f'{key}_rama_l', (xa, y1 - f, z0), (xb, y1, z1), 'rama_okna', c)
    box(f'{key}_rama_p', (xa, y0, z0), (xb, y0 + f, z1), 'rama_okna', c)
    zt_ = z1 - 0.30 * (z1 - z0)  # nadświetle (górne ~30 %)
    box(f'{key}_powiak', (xa, y0, zt_ - f / 2), (xb, y1, zt_ + f / 2), 'rama_okna', c)
    ym = (y0 + y1) / 2
    box(f'{key}_slupek', (xa, ym - f * 0.6, z0), (xb, ym + f * 0.6, zt_), 'rama_okna', c)
    box(f'{key}_szyba', (0.058, y0 + f, z0 + f), (0.062, y1 - f, z1 - f), 'szyba', c)
    # parapet wewnętrzny
    box(f'{key}_parapet', (T - 0.02, y0 - 0.05, z0 - 0.03), (T + 0.12, y1 + 0.05, z0), 'rama_okna', c)


def roof():
    s = SLOPE
    gr = W.DACH_GR * math.sqrt(1 + s ** 2)
    y0, y1 = -W.WYS_SZCZYT, L + W.WYS_SZCZYT
    xe = -W.WYS_OKAPU
    ze = W.OKAP  # spód okapu na krawędzi
    # połać przednia: od okapu do kalenicy (przekrój w płaszczyźnie xz)
    zr = W.KALENICA
    front = [(xe, ze), (XR, zr - gr), (XR, zr), (xe, ze + gr)]
    prism('dach_przod', [(u, v) for u, v in front], 'xz', y0, y1, 'papa')
    # połać tylna: od kalenicy do okapu nad przybudówką
    xb = D + 0.15
    zb = zr - (xb - XR) * s
    back = [(XR, zr - gr), (xb, zb - gr), (xb, zb), (XR, zr)]
    prism('dach_tyl', back, 'xz', y0, y1, 'papa')
    # deska czołowa okapu frontu
    box('okap_deska', (xe - 0.03, y0, ze - 0.12), (xe, y1, ze + gr), 'deski_szczyt')
    # przybudówka: dach pulpitowy pod okapem tylnym
    x0 = D - 0.05
    z0 = zb - gr - 0.03
    x1 = D + A + 0.30
    z1 = W.OKAP_PRZYB
    lean = [(x0, z0 - gr), (x1, z1), (x1, z1 + gr), (x0, z0)]
    prism('dach_przybudowki', lean, 'xz', -0.18, L + 0.05, 'papa_mech')
    return z0, z1, x1


def chimney():
    cx, cy, w, d, top = W.KOMIN
    box('komin', (cx - d / 2, cy - w / 2, W.SUFIT), (cx + d / 2, cy + w / 2, top), 'cegla')
    box('komin_czapa', (cx - d / 2 - 0.03, cy - w / 2 - 0.03, top - 0.06), (cx + d / 2 + 0.03, cy + w / 2 + 0.03, top), 'beton')


def stoves():
    f = W.PODLOGA
    yd = W.Y_DZIAL
    # kuchnia kaflowa (biała) przy ścianie działowej, od strony kuchni, obok drzwi do sieni
    box('kuchnia_kaflowa', (1.55, yd - TI / 2 - 0.62, f), (2.50, yd - TI / 2, f + 0.78), 'kafle_biale')
    box('kuchnia_plyta', (1.57, yd - TI / 2 - 0.60, f + 0.78), (2.48, yd - TI / 2 - 0.02, f + 0.80), 'zeliwo')
    box('kuchnia_nadstawka', (1.55, yd - TI / 2 - 0.25, f + 0.80), (2.50, yd - TI / 2, f + 1.55), 'kafle_biale')
    # piec kaflowy (brązowopomarańczowy) w pokoju przy drzwiach
    box('piec_pokoj', (1.60, yd + TI / 2, f), (2.50, yd + TI / 2 + 0.55, f + 1.95), 'kafle_brazowe')


def annex(z_wall_in, z_wall_out):
    """Przybudówka: sień (płd.), komórka, obora (płn.). Ściany z desek, grubość 0,10."""
    t = 0.10
    x0, x1 = D, D + A
    top_out = W.OKAP_PRZYB + 0.03
    top_in = z_wall_in
    wall_e = prism('przyb_sciana_wsch', [(0, W.GRUNT), (L, W.GRUNT), (L, top_out), (0, top_out)], 'yz', x1 - t, x1, 'deski_przyb')
    prof = [(x0, W.GRUNT), (x1, W.GRUNT), (x1, top_out), (x0, top_in)]
    south = prism('przyb_sciana_pld', prof, 'xz', 0.0, t, 'deski_przyb')
    prism('przyb_sciana_pln', prof, 'xz', L - t, L, 'deski_przyb')
    a, b, h = W.DRZWI_ZEWN
    cut(south, (a, -0.1, W.PODLOGA_SIEN - 0.02), (b, t + 0.1, W.PODLOGA_SIEN + h))
    # ściany poprzeczne
    for nm, y in (('sien', W.Y_SIEN), ('obora', W.Y_OBORA)):
        prism(f'przyb_dzial_{nm}', prof, 'xz', y - t / 2, y + t / 2, 'deski_sien' if nm == 'sien' else 'deski_przyb')
    # otwory w ścianie wsch.: komórka (ciemny otwór), obora (drzwi z okienkiem — zamknięte)
    cut(wall_e, (x1 - 0.2, W.Y_SIEN + 0.25, W.GRUNT), (x1 + 0.1, W.Y_OBORA - 0.35, 1.55))
    box('obora_drzwi', (x1 - 0.02, W.Y_OBORA + 0.4, W.GRUNT), (x1 + 0.03, W.Y_OBORA + 1.3, 1.5), 'deski_obora')
    # sień: podłoga, turkusowe deski od środka (wykładzina na ścianach wewnętrznych sieni)
    box('sien_podloga', (x0, t, W.PODLOGA_SIEN - 0.06), (x1 - t, W.Y_SIEN - t / 2, W.PODLOGA_SIEN), 'podloga')
    box('sien_sciana_wsch_wewn', (x1 - t - 0.015, t, W.PODLOGA_SIEN), (x1 - t, W.Y_SIEN - t / 2, top_out - 0.05), 'deski_sien')
    box('komorka_podloga', (x0, W.Y_SIEN, W.GRUNT), (x1 - t, W.Y_OBORA, W.GRUNT + 0.02), 'grunt')
    box('obora_podloga', (x0, W.Y_OBORA, W.GRUNT), (x1 - t, L - t, W.GRUNT + 0.02), 'grunt')
    # wycięcie w drzwiach zewnętrznych ściany tylnej części mieszkalnej już jest (sień → kuchnia);
    # turkusowe drzwi otwarte do środka sieni
    box('drzwi_zewn', (a + 0.02, t, W.PODLOGA_SIEN), (a + 0.06, t + (b - a) - 0.04, W.PODLOGA_SIEN + h - 0.02), 'drzwi_turkus')
    # próg
    box('prog_zewn', (a, -0.05, W.GRUNT), (b, t, W.PODLOGA_SIEN), 'podwalina')


def doors():
    f = W.PODLOGA
    # sień → kuchnia: białe drzwi otwarte do sieni
    y0, y1, h = W.DRZWI_SIEN_KUCHNIA
    box('drzwi_sien_kuchnia', (D + 0.02, y1 - 0.04, f), (D + (y1 - y0) - 0.02, y1, f + h - 0.02), 'drzwi_biale')
    box('prog_sien_kuchnia', (D - T, y0, W.PODLOGA_SIEN), (D + 0.02, y1, f), 'podwalina')
    # kuchnia → pokój: otwarte do pokoju
    x0, x1, h = W.DRZWI_KUCHNIA_POKOJ
    yd = W.Y_DZIAL + TI / 2
    box('drzwi_kuchnia_pokoj', (x1 - 0.04, yd, f), (x1, yd + (x1 - x0) - 0.04, f + h - 0.02), 'drzwi_biale')


def ground():
    g = W.GRUNT
    # grunt jako siatka 70×70 m z lekkim spadkiem (później z LiDAR-u)
    bm = bmesh.new()
    n = 28
    S = 70.0
    vs = []
    for j in range(n + 1):
        row = []
        for i in range(n + 1):
            x = -30 + S * i / n
            y = -30 + S * j / n
            row.append(bm.verts.new((x, y, g - 0.02)))
        vs.append(row)
    for j in range(n):
        for i in range(n):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    mesh_obj('grunt', bm, 'trawa', 'otoczenie')
    # betonowy podjazd wzdłuż szczytu płd. (od drogi na wschód, auto stało przy narożniku płd.-wsch.)
    box('podjazd', (-1.0, -3.6, g - 0.02), (16.0, -0.6, g + 0.03), 'beton', 'otoczenie')
    # ścieżka wzdłuż frontu do studni
    box('sciezka_front', (-1.6, -3.6, g - 0.02), (-0.6, 2.0, g + 0.025), 'beton', 'otoczenie')
    # ziemia pod ścianami (pas bez trawy)
    box('ziemia_front', (-2.5, -0.6, g - 0.015), (-0.02, L + 1.5, g + 0.005), 'grunt', 'otoczenie')


def uv_world():
    """Rzut UV w osiach świata (dominująca oś normalnej) dla obiektów bez UV z generatora."""
    for ob in bpy.data.objects:
        if ob.type != 'MESH' or ob.get('uv_gotowe'):
            continue
        me = ob.data
        mname = me.materials[0].name if me.materials else ''
        tile = (TEX.get(mname) or (None, 1.5))[1] or 1.5
        if not me.uv_layers:
            me.uv_layers.new(name='UVMap')
        uvl = me.uv_layers.active.data
        mw = ob.matrix_world
        seed = (hash(ob.name) % 997) / 997.0
        for poly in me.polygons:
            n = (mw.to_3x3() @ poly.normal)
            ax = max(range(3), key=lambda i: abs(n[i]))
            for li in poly.loop_indices:
                p = mw @ me.vertices[me.loops[li].vertex_index].co
                if ax == 0: u, v = p.y, p.z
                elif ax == 1: u, v = p.x, p.z
                else: u, v = p.x, p.y
                uvl[li].uv = (u / tile + seed * 3.1, v / tile + seed * 1.7)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    walls()
    deskowania()
    floors_ceilings()
    for k, v in W.OKNA.items():
        window(k, *v)
    z_in, z_out, x_out = roof()
    gr = W.DACH_GR * math.sqrt(1 + SLOPE ** 2)
    def roof_top(x, y):
        if x <= XR:
            return W.OKAP + gr + (x + W.WYS_OKAPU) * SLOPE
        return W.KALENICA - (x - XR) * SLOPE
    pnacza.build(W, mat('pnacza'), coll('dom'), roof_top)
    pnacza.cards(W, mat('pnacza_karta'), coll('dom'))
    chimney()
    stoves()
    annex(z_in, z_out)
    doors()
    ground()
    apply_all()
    uv_world()
    if W.SKALA != 1.0:
        for ob in bpy.data.objects:
            ob.scale = (W.SKALA,) * 3
            ob.location *= W.SKALA
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    if BLEND:
        bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLTF_SEPARATE', export_apply=True,
                              export_yup=True, use_selection=False)
    tris = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
    print(f'zapisano {OUT}: {len(bpy.data.objects)} obiektów, {tris} wielokątów')


main()
