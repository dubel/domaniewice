# Zombie: materiały na atlasie, klipy z _gotowe.npz jako akcje i ścieżki NLA, eksport FBX, rendery kontrolne.
#   blender.sh eksport.py [--render modele,arkusz] [--klipy idle,wali] [--bez_fbx]
import json
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from wspolne import args, wyj, tri, scena, kamera, swiatlo, zdjecie, PRE  # noqa: E402

A = args()
bpy.ops.wm.open_mainfile(filepath=wyj("zombie_siatka.blend"))
S = bpy.context.scene
S.render.fps = 30
rig, ob = bpy.data.objects["Szkielet"], bpy.data.objects["Zombie"]


# ---- dwa materiały na jednym atlasie ----
def material(nazwa, alfa):
    m = bpy.data.materials.new(nazwa)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

    def tex(pl, dane):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(wyj(pl), check_existing=True)
        if dane:
            t.image.colorspace_settings.name = "Non-Color"
        return t
    k, n, o = tex("zombie_kolor.png", False), tex("zombie_normalna.png", True), tex("zombie_orm.png", True)
    nt.links.new(k.outputs["Color"], b.inputs["Base Color"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.uv_map = "UVMap"
    nt.links.new(n.outputs[0], nm.inputs["Color"])
    nt.links.new(nm.outputs[0], b.inputs["Normal"])
    s = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(o.outputs[0], s.inputs[0])
    nt.links.new(s.outputs[1], b.inputs["Roughness"])
    nt.links.new(s.outputs[2], b.inputs["Metallic"])
    if alfa:
        c = nt.nodes.new("ShaderNodeMath")
        c.operation = "GREATER_THAN"
        c.inputs[1].default_value = .4
        nt.links.new(k.outputs["Alpha"], c.inputs[0])
        nt.links.new(c.outputs[0], b.inputs["Alpha"])
    else:
        m.use_backface_culling = True
    return m


czesc = [m["czesc"] for m in ob.data.materials]
idx = [1 if czesc[p.material_index] in (6, 7) else 0 for p in ob.data.polygons]
ob.data.materials.clear()
ob.data.materials.append(material("zombie_cialo", False))
ob.data.materials.append(material("zombie_wlosy", True))
ob.data.polygons.foreach_set("material_index", idx)
if "zrodlo" in ob.data.uv_layers:
    ob.data.uv_layers.remove(ob.data.uv_layers["zrodlo"])

# ---- klipy ----
D = np.load(wyj("klipy", "_gotowe.npz"))
KOSCI = [b.name for b in rig.data.bones]
baz = rig.data.bones[PRE + "Hips"]
Rh = np.array(baz.matrix_local.to_3x3())
h0 = np.array(baz.head_local)
for pb in rig.pose.bones:
    pb.rotation_mode = "QUATERNION"
rig.animation_data_create()
LEZACE = ("pada", "wstaje", "pelznie", "pada_przod", "wstaje_brzuch", "przez_okno2")


def akcja(n):
    q, h = D[n + "_q"], D[n + "_h"]
    T = len(q)
    a = bpy.data.actions.new(n)
    a.use_fake_user = True
    rig.animation_data.action = a
    t = np.arange(T, dtype=np.float32)

    def krzywa(sciezka, i, w):
        f = a.fcurve_ensure_for_datablock(rig, sciezka, index=i)
        f.keyframe_points.clear()
        f.keyframe_points.add(T)
        f.keyframe_points.foreach_set("co", np.stack([t, w], 1).astype(np.float32).ravel())
        f.keyframe_points.foreach_set("interpolation", np.ones(T, dtype=np.int32))
        f.update()
    for i, k in enumerate(KOSCI):
        for c in range(4):
            krzywa(f'pose.bones["{k}"].rotation_quaternion', c, q[:, i, c])
    l = (h - h0) @ Rh
    for c in range(3):
        krzywa(f'pose.bones["{PRE}Hips"].location', c, l[:, c])
    if n in LEZACE:
        # ciało na ziemi: korekta wysokości bioder z siatki, wygładzona
        dz = np.zeros(T)
        for f in range(T):
            S.frame_set(f)
            dg = bpy.context.evaluated_depsgraph_get()
            me = ob.evaluated_get(dg).to_mesh()
            v = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", v)
            zz = v[2::3]
            dz[f] = -np.sort(zz)[25]
            ob.evaluated_get(dg).to_mesh_clear()
        waga = np.clip((h0[2] * .75 - h[:, 2]) / .25, 0, 1)
        dz = np.where(waga > 0, dz * waga, np.maximum(dz, 0) * 0)
        g = np.exp(-np.arange(-4, 5) ** 2 / 6.)
        dz = np.convolve(np.pad(dz, 4, mode="wrap" if n == "pelznie" else "edge"), g / g.sum(), "valid")
        if n == "pelznie":
            dz[-1] = dz[0]
        print("korekta wysokości", n, np.round(dz[::6], 3))
        l = (h + np.stack([0 * dz, 0 * dz, dz], 1) - h0) @ Rh
        for c in range(3):
            krzywa(f'pose.bones["{PRE}Hips"].location', c, l[:, c])
    rig.animation_data.action = None
    return a, T


nazwy = [str(x) for x in D["nazwy"]]
if A.get("klipy"):
    nazwy = [n for n in nazwy if n in A["klipy"].split(",")]
AK = {n: akcja(n) for n in nazwy}

if not A.get("bez_fbx"):
    for n, (a, T) in AK.items():
        tr = rig.animation_data.nla_tracks.new()
        tr.name = n
        s = tr.strips.new(n, 0, a)
        s.name = n
    for pb in rig.pose.bones:
        pb.matrix_basis.identity()
    S.frame_start, S.frame_end = 0, max(T for _, T in AK.values()) - 1
    S.frame_set(0)
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.fbx(filepath=wyj("zombie.fbx"), use_selection=True, object_types={"ARMATURE", "MESH"}, global_scale=1.0,
                             apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
                             bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type="OFF", use_tspace=True,
                             add_leaf_bones=False, use_armature_deform_only=False, bake_anim=True, bake_anim_use_all_bones=True,
                             bake_anim_use_nla_strips=True, bake_anim_use_all_actions=False, bake_anim_force_startend_keying=True,
                             bake_anim_step=1.0, bake_anim_simplify_factor=0.0, path_mode="STRIP", embed_textures=False)
    print("FBX", os.path.getsize(wyj("zombie.fbx")) // 1024, "kB, trójkątów", tri(ob))
    for tr in rig.animation_data.nla_tracks:
        tr.mute = True


def poza(n, f):
    rig.animation_data.action = AK[n][0]
    S.frame_set(int(f))


R = str(A.get("render", "")).split(",")
G = A.get("gdzie", wyj())
W = int(A.get("w", 700))
if "modele" in R:
    scena(tlo=(.030, .034, .042), probki=int(A.get("probki", 32)))
    S.view_settings.exposure = .8
    ks = swiatlo("SPOT", (.35, -2.6, 1.75), (0, 0, 1.2), 130, (1, .93, .82), stozek=50)
    swiatlo("AREA", (-1.8, 1.6, 2.4), (0, 0, 1.2), 28, (.55, .68, 1), .8)
    swiatlo("AREA", (2.2, -1.2, 2.0), (0, 0, 1.2), 14, (.8, .85, 1), 1.2)
    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, -.002))
    pl = bpy.context.object
    pm = bpy.data.materials.new("podloga")
    pm.use_nodes = True
    next(n for n in pm.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (.05, .045, .04, 1)
    pl.data.materials.append(pm)
    poza(A.get("poza", "idle"), int(A.get("klatka", 0)))
    H = rig.pose.bones[PRE + "Head"].matrix.translation.copy()
    L, Pr = (rig.pose.bones[PRE + s + "Hand"].matrix.translation.copy() for s in ("Left", "Right"))
    t = H + Vector((0, -.05, .07))
    UJ = {"przod": ((.5, -4.6, 1.3), (0, 0, .88), 85, .62, 1.0), "bok": ((4.6, -.9, 1.3), (0, 0, .88), 85, .62, 1.0),
          "tyl": ((-1.4, 4.4, 1.5), (0, 0, .88), 85, .62, 1.0), "twarz": (t + Vector((.10, -.92, .0)), t, 90, 1, 1.1),
          "twarz_bok": (t + Vector((.75, -.55, .05)), t, 90, 1, 1.1), "potylica": (t + Vector((-.5, .8, .2)), t, 80, 1, 1),
          "tors": ((.25, -1.9, 1.45), (0, -.02, 1.15), 65, 1, 1.1), "dlon_l": (L + Vector((.55, -.55, .12)), L + Vector((0, 0, -.07)), 85, 1, 1),
          "dlon_p": (Pr + Vector((-.45, -.6, .12)), Pr + Vector((0, 0, -.07)), 85, 1, 1), "nogi": ((.6, -2.2, .7), (0, 0, .38), 65, .8, 1)}
    for w in (A.get("widok") or "przod,bok,tyl,twarz,twarz_bok,tors,dlon_l,dlon_p").split(","):
        loc, cel, mm, kx, ky = UJ[w]
        kamera(loc, cel, mm)
        if w not in ("przod", "bok", "tyl", "nogi", "potylica"):
            ks.location = Vector(loc) + Vector((.12, 0, .10))
            ks.rotation_euler = (Vector(cel) - ks.location).to_track_quat("-Z", "Y").to_euler()
            ks.data.energy = 26 * (Vector(loc) - Vector(cel)).length ** 2
        zdjecie(os.path.join(G, f"podglad_{w}.png"), int(W * kx), int(W * ky))
if "arkusz" in R:
    # po 8 klatek z każdego klipu; składanie w arkusz robi arkusz.py
    os.makedirs(wyj("klatki"), exist_ok=True)
    info = json.load(open(wyj("animacje.json")))
    s = scena(tlo=(.32, .34, .38), silnik=A.get("silnik", "BLENDER_WORKBENCH"))
    s.display.shading.light = "STUDIO"
    s.display.shading.color_type = "TEXTURE"
    s.display.shading.show_cavity = True
    s.display.shading.show_shadows = True
    s.view_settings.view_transform = "Standard"
    s.view_settings.exposure = 1.1
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=1, y_subdivisions=1, size=3, location=(0, 0, 0))
    pl = bpy.context.object
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    par = bpy.context.object  # mur pod parapetem albo drzwi, jedzie przeciwnie do drogi klipu
    for n in AK:
        T = AK[n][1]
        par.hide_render = n not in ("przez_okno", "wali")
        dr = info[n].get("droga_klucze_t_x_z")
        kat = Vector((3.0, -3.4, 1.0)) if n not in ("wali", "plonie") else Vector((4.3, -1.2, .8))
        niski = n in ("pelznie",)
        for c in range(8):
            f = round(c * (T - 1) / 7)
            poza(n, f)
            pl.hide_render = n == "wylazi"
            if n == "przez_okno":
                zz = np.interp(f / 30, [q[0] for q in dr], [q[2] for q in dr])
                par.dimensions = (1.4, .22, .80)
                par.location = (0, -.55 + zz, .40)
            elif n == "wali":
                par.dimensions = (1., .04, 1.6)
                par.location = (0, -.66, .8)
            srod = Vector((0, 0, .85 if not niski else .35))
            if n in ("pada", "wstaje"):
                srod = Vector((0, .1, .7))
            if n == "wylazi":
                srod = Vector((0, 0, .3))
            kamera(srod + kat, srod, 74 if n != "wylazi" else 50)
            zdjecie(wyj("klatki", f"{n}_{c}.png"), 340, 340)
