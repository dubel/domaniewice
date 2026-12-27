"""Sylwetki drzew na horyzont: rzuty z boku pobranych modeli (brzozy, klony, wiązy, sosny) z alfą, w rozproszonym świetle.

build/modele/*.glb, pine_sapling_medium -> build/las/<gatunek>_<n>.png (512 px wysokości, podstawa pnia przy dolnej krawędzi)
CZAS=1500 narzedzia/lim.sh blender -b --factory-startup --python narzedzia/las_sylwetki.py -- <brzoza|klon|wiaz|sosna>"""
import math
import os
import re
import sys

import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); OUT = ROOT + '/build/las'; os.makedirs(OUT, exist_ok=True)
PLIKI = {'brzoza': 'five_birch_trees_pack_lowpoly_lods.glb', 'klon': 'maple_trees_pack_lowpoly_game_ready_lods.glb', 'wiaz': 'high_detail_elm_tree_collection.glb', 'sosna': 'pine_sapling_medium/pine_sapling_medium.gltf'}
kto = sys.argv[-1]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f'{ROOT}/build/modele/{PLIKI[kto]}')
sc = bpy.context.scene; siatki = [o for o in bpy.data.objects if o.type == 'MESH']; gr = {}
def srodek(o): c = [o.matrix_world @ Vector(b) for b in o.bound_box]; return [f(v[i] for v in c) for f in (min, max) for i in range(3)]
for o in siatki:
    n = o.parent.name + o.name if o.parent else o.name
    if re.search(r'Billboard|LOD[123]|Ground|Checker|Sapling|small', n): o.hide_render = True; continue
    b = srodek(o); x, y = (b[0] + b[3]) / 2, (b[1] + b[4]) / 2
    k = next((k for k in gr if math.hypot(k[0] - x, k[1] - y) < (1.5 if kto == 'sosna' else 3.2)), (x, y)); gr.setdefault(k, []).append(o)   # pień i liście jednego drzewa mają wspólny środek
print(kto, len(gr), [len(v) for v in gr.values()])
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 24; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 4; sc.cycles.transparent_max_bounces = 24; sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.color_mode = 'RGBA'
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.clip_end = 1000
for i, (k, obs) in enumerate(list(gr.items())[:7]):
    for o in siatki: o.hide_render = o not in obs
    b = [srodek(o) for o in obs]; lo = [min(q[j] for q in b) for j in range(3)]; hi = [max(q[j] for q in b) for j in range(3, 6)]; H = hi[2] - lo[2]
    for a in (0, 1):
        s = max(hi[a] - lo[a], .01); sc.render.resolution_y = 512; sc.render.resolution_x = max(64, int(512 * s / H)); cam.data.ortho_scale = max(H, s); m = Vector([(lo[j] + hi[j]) / 2 for j in range(3)])
        cam.location = m + (Vector((0, -200, 0)) if a == 0 else Vector((200, 0, 0))); cam.rotation_euler = (m - cam.location).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = f'{OUT}/{kto}_{i}{a}.png'; bpy.ops.render.render(write_still=True)
