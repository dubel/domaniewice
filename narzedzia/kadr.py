"""Podgląd dowolnych kadrów w Workbenchu. blender -b scena.blend --python narzedzia/kadr.py -- katalog nazwa:x,y,z:x,y,z:fov ... (osie Blendera, cel jako punkt; prefiks 'st' = układ stacji)"""
import math, os, sys
import bpy
from mathutils import Vector
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, ROOT + '/blender'); import bryla as B
a = sys.argv[sys.argv.index('--') + 1:]; sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; s = sc.display.shading; s.light = 'STUDIO'; s.color_type = 'TEXTURE'; s.show_backface_culling = True; s.background_type = 'WORLD'; s.show_cavity = True
sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.color = (.8, .85, .9); sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x, sc.render.resolution_y = 1280, 800; sc.render.image_settings.file_format = 'JPEG'
cd = bpy.data.cameras.new('k'); cam = bpy.data.objects.new('k', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start, cd.clip_end = .05, 1500
def punkt(t):
    p = [float(q) for q in t.removeprefix('st').split(',')]
    if t.startswith('st'): p = [B.ST_O[0] + p[0] * B.ST_S[0] - p[1] * B.ST_S[1], B.ST_O[1] + p[0] * B.ST_S[1] + p[1] * B.ST_S[0], B.ST_O[2] + p[2]]
    return Vector(p)
for k in a[1:]:
    n, p, c, f = k.split(':'); p, c = punkt(p), punkt(c); cam.location = p; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = (c - p).to_track_quat('-Z', 'Y'); cd.angle = math.radians(float(f)); sc.render.filepath = f'{os.path.abspath(a[0])}/{n}.jpg'; bpy.ops.render.render(write_still=True)
