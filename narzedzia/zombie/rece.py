# Ręce pierwszoosobowe: chwyt trzonka 3,5 cm policzony na kościach dłoni żywego wariantu, dwie statyczne siatki → rece.fbx
#   blender.sh rece.py [--render]
# Układ siatki w Unity: zero = środek chwytu, +Y = oś trzonka (kciuk u góry), przedramię w −Z.
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from wspolne import args, wyj, tri, scena, kamera, swiatlo, zdjecie, PRE  # noqa: E402

A = args()
bpy.ops.wm.open_mainfile(filepath=wyj("zywy_siatka.blend"))
S = bpy.context.scene
rig, ob = bpy.data.objects["Szkielet"], bpy.data.objects["Rece"]
R = .0175            # promień trzonka
SK_PAL = .0088       # od osi kości palca do skóry
SK_DLON = .0125      # od stawów śródręcza do skóry wnętrza dłoni
BN = rig.data.bones
SEG = ("Index", "Middle", "Ring", "Pinky")


def G(n):
    return BN[PRE + n].head_local.copy()


def K(n):
    return BN[PRE + n].tail_local.copy()


def odl(p, C, os_):
    v = p - C
    return (v - os_ * v.dot(os_)).length


def min_odl(a, b, C, os_, n=9):
    return min(odl(a.lerp(b, i / n), C, os_) for i in range(1, n + 1))


OBROT = {}  # kość → obrót świata względem spoczynku
RAMKI = {}
for s in ("Left", "Right"):
    dl = s + "Hand"
    d = (G(dl + "Middle1") - G(dl)).normalized()
    a = G(dl + "Index1") - G(dl + "Pinky1")
    a = (a - d * a.dot(d)).normalized()
    n = d.cross(a) * (1 if s == "Left" else -1)
    os_ = (a * math.cos(math.radians(13)) + d * math.sin(math.radians(13))).normalized()
    C = (G(dl + "Middle1") + G(dl + "Ring1")) / 2 - d * .010 + n * (SK_DLON + R)
    zaw = d.cross(n).normalized()
    D = R + SK_PAL
    wys = {}
    for f in SEG:
        q = Quaternion()
        baza = G(f"{dl}{f}1")
        for j in (1, 2, 3):
            k = f"{dl}{f}{j}"
            v = (G(f"{dl}{f}{j + 1}") if j < 3 else K(k)) - G(k)
            if j == 3:
                v = v * .85
            naj = q
            for st in range(-12, 118):
                q1 = Quaternion(zaw, math.radians(st)) @ q
                if st > 0 and min_odl(baza, baza + q1 @ v, C, os_) < D - (.001 if j == 3 else 0):
                    break
                naj = q1
                if j > 1 and st > 95:
                    break
            q = naj
            OBROT[k] = q.copy()
            baza = baza + q @ v
        wys[f] = (baza - C).dot(os_)
    # kciuk: owija trzonek nad palcem wskazującym; szukanie losowe z malejącym krokiem
    h = max((G(f"{dl}Index{j}") - C).dot(os_) for j in (1,)) + .010
    cel3 = C + os_ * (h + .004) + (R + .0105) * (-d * .72 + n * .70).normalized()
    cel4 = C + os_ * (h - .004) + (R + .0095) * (n + d * .38).normalized()
    g = random.Random(3)
    t1, t2, t3, t4 = G(dl + "Thumb1"), G(dl + "Thumb2"), G(dl + "Thumb3"), K(dl + "Thumb3")

    def licz(p):
        q1 = Quaternion(Vector(p[:3]).normalized(), Vector(p[:3]).length) if Vector(p[:3]).length > 1e-6 else Quaternion()
        q2 = q1 @ (Quaternion(Vector(p[3:6]).normalized(), Vector(p[3:6]).length) if Vector(p[3:6]).length > 1e-6 else Quaternion())
        q3 = q2 @ (Quaternion(Vector(p[6:9]).normalized(), Vector(p[6:9]).length) if Vector(p[6:9]).length > 1e-6 else Quaternion())
        p2 = t1 + q1 @ (t2 - t1)
        p3 = p2 + q2 @ (t3 - t2)
        p4 = p3 + q3 @ ((t4 - t3) * .85)
        kara = sum(max(0, D + .002 - min_odl(x, y, C, os_, 5)) * 6 for x, y in ((p2, p3), (p3, p4)))
        return (p3 - cel3).length + 1.3 * (p4 - cel4).length + kara + .0035 * sum(x * x for x in p[:3]) + .006 * sum(x * x for x in p[3:]), (q1, q2, q3)
    p = [0.0] * 9
    b = licz(p)[0]
    krok = .5
    for i in range(9000):
        q = [x + g.gauss(0, krok) * (g.random() < .5) for x in p]
        c = licz(q)[0]
        if c < b:
            p, b = q, c
        krok = max(.01, krok * .9993)
    for j, q in enumerate(licz(p)[1]):
        OBROT[f"{dl}Thumb{j + 1}"] = q
    print(s, "koszt kciuka", round(b, 4), "wysokości palców", {k: round(v, 3) for k, v in wys.items()})
    # układ chwytu → układ siatki: os_ = +z, palce w −y
    z = os_
    y = -(d - z * d.dot(z)).normalized()
    M = Matrix((y.cross(z), y, z)).to_4x4()
    RAMKI[s] = M @ Matrix.Translation(-C)

# poza
for pb in rig.pose.bones:
    pb.rotation_mode = "QUATERNION"
for s in ("Left", "Right"):
    for f in SEG + ("Thumb",):
        rodz = Quaternion()
        for j in (1, 2, 3):
            k = f"{s}Hand{f}{j}"
            rb = BN[PRE + k].matrix_local.to_quaternion()
            L = rodz.inverted() @ OBROT[k]
            rig.pose.bones[PRE + k].rotation_quaternion = rb.inverted() @ L @ rb
            rodz = OBROT[k]
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
if "zrodlo" in me.uv_layers:
    me.uv_layers.remove(me.uv_layers["zrodlo"])

mat = bpy.data.materials.new("rece")
mat.use_nodes = True
nt = mat.node_tree
b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
T = {}
for k in ("kolor", "normalna", "orm"):
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(wyj(f"rece_{k}.png"))
    if k != "kolor":
        t.image.colorspace_settings.name = "Non-Color"
    T[k] = t
nt.links.new(T["kolor"].outputs[0], b.inputs["Base Color"])
nm = nt.nodes.new("ShaderNodeNormalMap")
nt.links.new(T["normalna"].outputs[0], nm.inputs["Color"])
nt.links.new(nm.outputs[0], b.inputs["Normal"])
sep = nt.nodes.new("ShaderNodeSeparateColor")
nt.links.new(T["orm"].outputs[0], sep.inputs[0])
nt.links.new(sep.outputs[1], b.inputs["Roughness"])
nt.links.new(sep.outputs[2], b.inputs["Metallic"])

wyn = []
for s, nazwa in (("Right", "reka_prawa"), ("Left", "reka_lewa")):
    bm = bmesh.new()
    bm.from_mesh(me)
    zn = 1 if s == "Left" else -1
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x * zn < 0], context="VERTS")
    bm.transform(RAMKI[s])
    m2 = bpy.data.meshes.new(nazwa)
    bm.to_mesh(m2)
    bm.free()
    m2.materials.clear()
    m2.materials.append(mat)
    for p in m2.polygons:
        p.material_index = 0
        p.use_smooth = True
    o = bpy.data.objects.new(nazwa, m2)
    S.collection.objects.link(o)
    wyn.append(o)
    v = np.empty(len(m2.vertices) * 3, np.float32)
    m2.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    print(nazwa, "trójkątów", tri(o), "zakres (Blender)", v.min(0).round(3), v.max(0).round(3))
bpy.ops.object.select_all(action="DESELECT")
for o in wyn:
    o.select_set(True)
bpy.context.view_layer.objects.active = wyn[0]
bpy.ops.export_scene.fbx(filepath=wyj("rece.fbx"), use_selection=True, object_types={"MESH"}, apply_unit_scale=True,
                         apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", bake_space_transform=True,
                         mesh_smooth_type="OFF", use_tspace=True, bake_anim=False, path_mode="STRIP")
print("FBX rece", os.path.getsize(wyj("rece.fbx")) // 1024, "kB")

if A.get("render"):
    bpy.data.objects.remove(ob)
    scena(tlo=(.05, .055, .065), probki=32)
    S.view_settings.exposure = .6
    swiatlo("SPOT", (.12, .55, .35), (0, 0, 0), 16, (1, .94, .84), stozek=70)
    swiatlo("AREA", (-.8, -.6, .8), (0, 0, 0), 9, (.7, .82, 1), .5)
    tr = []
    for x in (.16, -.16):
        bpy.ops.mesh.primitive_cylinder_add(radius=R, depth=.55, location=(x, 0, .08), vertices=32)
        tr.append(bpy.context.object)
    wyn[0].location.x, wyn[1].location.x = -.16, .16
    W = {"oczy": ((0, .50, .24), (0, -.03, -.01), 32, 900, 650), "przod": ((0, -.85, .12), (0, 0, 0), 55, 900, 650),
         "lewa": ((.62, .10, .12), (.16, .03, 0), 60, 700, 600), "prawa": ((-.62, .10, .12), (-.16, .03, 0), 60, 700, 600),
         "lewa_wew": ((-.30, -.18, .12), (.16, .02, 0), 60, 700, 600), "gora": ((0, .06, .80), (0, .05, 0), 50, 900, 650)}
    for k, (loc, cel, mm, w, h) in W.items():
        for o in wyn + tr:
            o.hide_render = (k.startswith("lewa") and o.location.x < 0) or (k == "prawa" and o.location.x > 0)
        kamera(loc, cel, mm)
        zdjecie(wyj(f"podglad_rece_{k}.png"), w, h)
