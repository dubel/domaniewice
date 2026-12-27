"""Materiały: nazwa → tekstura w build/tekstury, kafel [m] (dla UV 'swiat'/'drewno'), kolor/szorstkość bez tekstury."""
import os

import bpy
from lib import TEXDIR

# nazwa: (tekstura | None, kafel m, (kolor liniowy), szorstkość, metal, opcje)
M = {
    'orto_front': ('orto_front', 1, None, .92, 0, ''), 'orto_szczyt': ('orto_szczyt', 1, None, .92, 0, ''), 'orto_wejscie': ('orto_wejscie', 1, None, .92, 0, ''), 'orto_tyl': ('orto_tyl', 1, None, .92, 0, ''),
    'orto_dach_tyl': ('orto_dach_tyl', 1, None, .95, 0, ''), 'papa': ('papa', 2.6, None, .9, 0, ''), 'papa_tyl': ('papa_tyl', 2.6, None, .92, 0, ''), 'sciolka': ('sciolka', 1.8, None, .95, 0, ''),
    'mech': (None, 1, (.115, .165, .030), .95, 0, ''), 'ciemne': (None, 1, (.018, .016, .014), 1, 0, ''), 'rdzen': ('deski', 1.7, None, .95, 0, ''),
    'deski': ('deski', 1.7, None, .9, 0, ''), 'cegla': ('cegla_pojed', .5, None, .92, 0, ''), 'cegla_komin': ('cegla_komin', .5, None, .95, 0, ''), 'zaprawa': (None, 1, (.10, .095, .09), .95, 0, ''),
    'wapno': ('wapno', 1.7, None, .92, 0, ''), 'farba_biala': ('farba_biala', .7, None, .65, 0, ''), 'turkus': ('turkus', 1.0, None, .7, 0, ''), 'drabina': ('drabina', 1.2, None, .85, 0, ''), 'drabina_bok': ('drabina_bok', 1.2, None, .85, 0, ''),
    'szyba': (None, 1, (.75, .82, .80), .06, 0, 'szyba'), 'firanka_W1': ('firanka_W1', 1, None, .9, 0, 'alfa'), 'firanka_W2': ('firanka_W2', 1, None, .9, 0, 'alfa'), 'firanka': ('firanka', 1, None, .9, 0, 'alfa'), 'zaslona': (None, 1, (.70, .72, .70), .9, 0, 'dwie'),
    'folia': (None, 1, (.55, .57, .58), .25, 0, 'dwie'), 'rdza': (None, 1, (.075, .038, .026), .8, .3, ''), 'guma': (None, 1, (.022, .022, .023), .85, 0, ''),
    'beton': ('beton', 2.2, None, .9, 0, ''), 'ziemia': ('ziemia', 2.4, None, .95, 0, ''), 'trawa': ('trawa', 2.4, None, .95, 0, ''),
    'pnacza': ('pnacza', .5, None, .85, 0, ''), 'pnacza_karta': ('pnacza_karta', 1, None, .9, 0, 'alfa'),
}


def zarejestruj(d): M.update(d)


_MAT = {}


def _img(path, noncolor=False):
    if not os.path.exists(path): return None
    im = bpy.data.images.load(path, check_existing=True)
    if noncolor: im.colorspace_settings.name = 'Non-Color'
    return im


def mat(name):
    if name in _MAT: return _MAT[name]
    tex, _, kol, ro, me, op = M[name]; m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    m.use_backface_culling = not any(k in op for k in ('dwie', 'alfa', 'szyba')); b.inputs['Roughness'].default_value = ro; b.inputs['Metallic'].default_value = me
    if kol: b.inputs['Base Color'].default_value = (*kol, 1)
    if tex:
        base = os.path.join(TEXDIR, tex); ic = _img(base + '_kolor.png') or _img(base + '_kolor.jpg')
        if ic is None: raise FileNotFoundError(base)
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = ic; nt.links.new(n.outputs['Color'], b.inputs['Base Color'])
        if 'alfa' in op: nt.links.new(n.outputs['Alpha'], b.inputs['Alpha']); m.surface_render_method = 'BLENDED'
        # normalne i szorstkość kafli; ortofoto dostaje mikrodetal w przeglądarce (web/materialy.js)
        i2 = _img(base + '_normal.jpg', True)
        if i2: n = nt.nodes.new('ShaderNodeTexImage'); n.image = i2; q = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(n.outputs['Color'], q.inputs['Color']); nt.links.new(q.outputs['Normal'], b.inputs['Normal'])
        i3 = _img(base + '_mr.jpg', True)
        if i3: n = nt.nodes.new('ShaderNodeTexImage'); n.image = i3; q = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(n.outputs['Color'], q.inputs['Color']); nt.links.new(q.outputs['Green'], b.inputs['Roughness']); nt.links.new(q.outputs['Blue'], b.inputs['Metallic'])
    if 'szyba' in op: b.inputs['Alpha'].default_value = .12; m.surface_render_method = 'BLENDED'
    _MAT[name] = m; return m
