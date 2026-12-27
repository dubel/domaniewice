"""Renderuje odtworzone kamery (build/kamery/wynik.json) w Blenderze z pliku .blend sceny.

blender -b build/dom/dom.blend --python narzedzia/porownaj_render.py -- build/porownania/szary [workbench|eevee|cycles] [kadr1,kadr2]
Wynik: <katalog>/<kadr>_render.png (1920×1080, kamera pinhole bez dystorsji).
"""
import json, math, os, sys
import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(argv[0])
ENGINE = argv[1] if len(argv) > 1 else 'workbench'
ONLY = argv[2].split(',') if len(argv) > 2 else None
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(ROOT, 'narzedzia', 'kamery'))
cams = json.load(open(os.path.join(ROOT, 'build', 'kamery', 'wynik.json')))['kamery']
skala = 1.0
try:
    sys.path.insert(0, os.path.join(ROOT, 'blender'))
    import wymiary
    skala = wymiary.SKALA
except Exception:
    pass

os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.render.resolution_percentage = 100
for o in bpy.data.objects:
    if o.name.startswith('_ciecie'):
        o.hide_render = True
if ENGINE == 'workbench':
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
    sh.show_cavity = True; sh.show_object_outline = True
else:
    sc.render.engine = 'BLENDER_EEVEE' if ENGINE == 'eevee' else 'CYCLES'
    if ENGINE == 'cycles':
        sc.cycles.samples = 64; sc.cycles.use_denoising = True
    w = bpy.data.worlds.new('niebo') if not sc.world else sc.world
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.85, 0.88, 0.92, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0

cd = bpy.data.cameras.new('kam')
cam = bpy.data.objects.new('kam', cd)
sc.collection.objects.link(cam)
sc.camera = cam
cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0
cd.clip_start = 0.05; cd.clip_end = 300
flip = Matrix(((1, 0, 0), (0, -1, 0), (0, 0, -1)))
for name, c in cams.items():
    if ONLY and name not in ONLY: continue
    rv = Vector(c['rvec'])
    ang = rv.length
    R = Matrix.Rotation(ang, 3, rv.normalized()) if ang > 1e-12 else Matrix.Identity(3)
    Rw = R.transposed() @ flip
    C = Vector(c['C']) * skala
    cam.matrix_world = Matrix.Translation(C) @ Rw.to_4x4()
    cd.lens = c['f'] * 36.0 / 1920.0
    sc.render.filepath = os.path.join(OUT, f'{name}_render.png')
    bpy.ops.render.render(write_still=True)
    print('render', name)
