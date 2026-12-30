# Wspólne funkcje skryptów „zombie”: argumenty, ścieżki, rendery kontrolne.
import math
import os
import sys

import bpy
from mathutils import Vector

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(REPO, "build", "zombie")
DOM = os.path.expanduser("~")
PRE = "mixamorig:"


def args():
    """argumenty po `--` jako słownik: --co x --faza 3"""
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out, i = {}, 0
    while i < len(a):
        k = a[i].lstrip("-")
        if i + 1 < len(a) and not a[i + 1].startswith("--"):
            out[k] = a[i + 1]
            i += 2
        else:
            out[k] = True
            i += 1
    return out


def wyj(*p):
    return os.path.join(OUT, *p)


def tri(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def swiatlo(typ, loc, cel, moc, kolor=(1, 1, 1), rozmiar=0.3, stozek=60):
    d = bpy.data.lights.new("L", typ)
    d.energy = moc
    d.color = kolor
    if typ == "AREA":
        d.size = rozmiar
    elif typ == "SPOT":
        d.spot_size = math.radians(stozek)
        d.spot_blend = 0.6
        d.shadow_soft_size = 0.03
    o = bpy.data.objects.new("L", d)
    o.location = loc
    o.rotation_euler = (Vector(cel) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)
    return o


def scena(tlo=(0.05, 0.055, 0.065), sila=1.0, silnik="CYCLES", probki=24):
    s = bpy.context.scene
    s.render.engine = silnik
    if silnik == "CYCLES":
        s.cycles.device = "CPU"
        s.cycles.samples = probki
        s.cycles.use_denoising = True
        s.cycles.max_bounces = 4
    s.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    b = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
    b.inputs[0].default_value = (*tlo, 1)
    b.inputs[1].default_value = sila
    return s


def kamera(loc, cel, mm=70):
    c = bpy.data.objects.get("KAM")
    if c is None:
        c = bpy.data.objects.new("KAM", bpy.data.cameras.new("KAM"))
        bpy.context.scene.collection.objects.link(c)
        c.data.clip_start = 0.01
    c.data.lens = mm
    c.location = loc
    c.rotation_euler = (Vector(cel) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = c
    return c


def zdjecie(plik, w=700, h=700):
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.resolution_percentage = 100
    s.render.filepath = plik
    s.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
