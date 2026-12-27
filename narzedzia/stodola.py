"""Stodoła ze skanu (Sketchfab, CC BY, docs/CREDITS.md; 1 mln trójkątów, tekstury 8K) w lekkiej postaci: bez pasa gruntu,
ściany równo z osiami, ok. 14 tys. trójkątów, jedna tekstura koloru i normalnych przepieczona ze skanu.

build/modele/old_wooden_barn_asbestos_roof.glb -> build/modele/stodola.npz, build/tekstury/stodola_{kolor,normal}
CZAS=1800 narzedzia/lim.sh blender -b --factory-startup --python narzedzia/stodola.py"""
import math
import os

import bpy
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); TEX = ROOT + '/build/tekstury/'
KAT, SX, SY, ILE = math.radians(-86.79), (.0638, -.1724), .50, 14000      # obrót ścian i środek rzutu (min. prostokąt przekroju), poziom gruntu w skanie
POL = (4.19, 3.42)                                                       # połowa długości i szerokości ścian

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=ROOT + '/build/modele/old_wooden_barn_asbestos_roof.glb')
sc = bpy.context.scene; siatki = [o for o in bpy.data.objects if o.type == 'MESH']
for o in siatki: o.data.transform(o.matrix_world); o.parent = None; o.matrix_world.identity()
bpy.ops.object.select_all(action='DESELECT')
for o in siatki: o.select_set(True)
bpy.context.view_layer.objects.active = siatki[0]; bpy.ops.object.join(); wys = bpy.context.object; me = wys.data
for o in [o for o in bpy.data.objects if o is not wys]: bpy.data.objects.remove(o)
v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
c, s = math.cos(KAT), math.sin(KAT); xy = (v[:, :2] - SX) @ np.array([[c, s], [-s, c]]).T; v = np.column_stack([xy, v[:, 2] - SY])
me.vertices.foreach_set('co', v.ravel()); me.update()
# pas gruntu: wszystko nisko i poza obrysem ścian (ściany są lekko wygięte, stąd zapas zależny od wysokości)
poza = np.maximum(np.abs(v[:, 0]) - POL[0], np.abs(v[:, 1]) - POL[1]); wn = np.minimum(POL[0] - np.abs(v[:, 0]), POL[1] - np.abs(v[:, 1]))
zle = ((v[:, 2] < .16) & (poza > .02)) | (v[:, 2] < -.02) | ((v[:, 2] < .10) & (wn > .22))
me.attributes.new('zle', 'BOOLEAN', 'POINT').data.foreach_set('value', zle)
import bmesh
b = bmesh.new(); b.from_mesh(me); w = b.verts.layers.bool['zle']; bmesh.ops.delete(b, geom=[x for x in b.verts if x[w]], context='VERTS')
b.to_mesh(me); b.free(); print('po cięciu', len(me.polygons))

nis = wys.copy(); nis.data = me.copy(); sc.collection.objects.link(nis); bpy.ops.object.select_all(action='DESELECT'); nis.select_set(True); bpy.context.view_layer.objects.active = nis
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=.002); bpy.ops.object.mode_set(mode='OBJECT')
# drobne wyspy (źdźbła, odpryski skanu)
b = bmesh.new(); b.from_mesh(nis.data); byly = set(); kasuj = []
for f in b.faces:
    if f.index in byly: continue
    st, wy = [f], []; byly.add(f.index)
    while st:
        q = st.pop(); wy.append(q)
        for e in q.edges:
            for h in e.link_faces:
                if h.index not in byly: byly.add(h.index); st.append(h)
    if sum(x.calc_area() for x in wy) < .05: kasuj += wy
bmesh.ops.delete(b, geom=kasuj, context='FACES'); b.to_mesh(nis.data); b.free()
m = nis.modifiers.new('d', 'DECIMATE'); m.ratio = ILE / len(nis.data.polygons); bpy.ops.object.modifier_apply(modifier='d')
nis.data.validate(); print('po decymacji', len(nis.data.polygons))
# otwarte dolne krawędzie w dół, żeby ściany wchodziły w grunt
b = bmesh.new(); b.from_mesh(nis.data)
for x in b.verts:
    if x.is_boundary and x.co.z < .35: x.co.z = -.12
b.to_mesh(nis.data); b.free()
for l in list(nis.data.uv_layers): nis.data.uv_layers.remove(l)
nis.data.uv_layers.new(name='UVMap'); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.0015, area_weight=.3, correct_aspect=False, scale_to_bounds=False); bpy.ops.uv.pack_islands(margin=.0015); bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))

for mt in {x for x in wys.data.materials if x}:     # kolor skanu jako emisja: bez światła, bez szumu
    t = mt.node_tree; n = next(x for x in t.nodes if x.type == 'TEX_IMAGE' and x.image and x.image.colorspace_settings.name == 'sRGB'); e = t.nodes.new('ShaderNodeEmission'); t.links.new(n.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], next(x for x in t.nodes if x.type == 'OUTPUT_MATERIAL').inputs[0])
mat = bpy.data.materials.new('nis'); mat.use_nodes = True; nis.data.materials.clear(); nis.data.materials.append(mat); t = mat.node_tree; wezel = t.nodes.new('ShaderNodeTexImage'); t.nodes.active = wezel
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 4; sc.render.bake.use_selected_to_active = True; sc.render.bake.cage_extrusion = .05; sc.render.bake.max_ray_distance = .12; sc.render.bake.margin = 8
bpy.ops.object.select_all(action='DESELECT'); wys.select_set(True); nis.select_set(True); bpy.context.view_layer.objects.active = nis
for typ, naz, bok in (('EMIT', 'kolor', 4096), ('NORMAL', 'normal', 2048)):
    im = bpy.data.images.new(naz, bok, bok, alpha=False); im.colorspace_settings.name = 'sRGB' if typ == 'EMIT' else 'Non-Color'; wezel.image = im
    bpy.ops.object.bake(type=typ); im.filepath_raw = f'{ROOT}/build/modele/stodola_{naz}.png'; im.file_format = 'PNG'; im.save(); print('upieczone', naz)
me = nis.data; me.calc_loop_triangles(); L = len(me.loops); g = lambda k, a, n: (lambda q: (k.foreach_get(a, q), q)[1])(np.empty(len(k) * n)).reshape(-1, n)
V = g(me.vertices, 'co', 3); li = g(me.loops, 'vertex_index', 1).astype(int)[:, 0]; N = g(me.corner_normals, 'vector', 3); U = g(me.uv_layers[0].data, 'uv', 2); F = g(me.loop_triangles, 'loops', 3).astype(int)
q = np.column_stack([li, np.round(N, 3), np.round(U, 6)]); _, i, inv = np.unique(q, axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
np.savez(ROOT + '/build/modele/stodola.npz', c_V=V[li[i]], c_N=N[i], c_U=U[i], c_F=inv[F]); print('GOTOWE', len(F), len(i), V.min(0), V.max(0))
