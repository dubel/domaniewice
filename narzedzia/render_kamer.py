"""Render odtworzonych kamer (build/kamery.json) w Blenderze. blender -b scena.blend --python narzedzia/render_kamer.py -- katalog [workbench|eevee] [k1,k2] [skala%]"""
import json, os, sys, bpy
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT = os.path.abspath(a[0]); ENG = a[1] if len(a) > 1 else 'workbench'; ONLY = a[2].split(',') if len(a) > 2 and a[2] else None; SK = int(a[3]) if len(a) > 3 else 50
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); K = json.load(open(ROOT + '/build/kamery.json')); os.makedirs(OUT, exist_ok=True); sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, SK; sc.world = sc.world or bpy.data.worlds.new('w'); sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
if ENG == 'workbench':
    sc.render.engine = 'BLENDER_WORKBENCH'; s = sc.display.shading; s.light = 'STUDIO'; s.color_type = 'TEXTURE'; s.show_backface_culling = True; s.background_type = 'WORLD'; sc.world.color = (.8, .85, .9); s.show_cavity = True; sc.view_settings.view_transform = 'Standard'
else:
    sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 24; sc.eevee.use_raytracing = True; w = sc.world; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.9, .95, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.1
cd = bpy.data.cameras.new('k'); cam = bpy.data.objects.new('k', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.sensor_width = 36; cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = .03; cd.clip_end = 400
for n, c in K.items():
    if ONLY and n not in ONLY: continue
    p, g = Vector(c['przod']), Vector(c['gora']); R = Matrix((p.cross(g), g, -p)).transposed(); cam.matrix_world = Matrix.Translation(c['poz']) @ R.to_4x4(); cd.lens = c['f'] * 36 / 1920; sc.render.filepath = f'{OUT}/{n}.jpg'; bpy.ops.render.render(write_still=True)
