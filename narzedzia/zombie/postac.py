# Postać bazowa z MPFB 2 (MakeHuman, CC0): mężczyzna ok. 45 lat w kurtce, dżinsach i butach, szkielet „mixamo”.
#   blender.sh postac.py --wariant zombie|zywy   → build/zombie/<wariant>_surowy.blend
import os
import sys

import addon_utils
import bpy

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from wspolne import args, wyj, tri  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("bl_ext.blender_org.mpfb", default_set=True)
from bl_ext.blender_org.mpfb.services.humanservice import HumanService  # noqa: E402
from bl_ext.blender_org.mpfb.services.locationservice import LocationService  # noqa: E402
from bl_ext.blender_org.mpfb.services.targetservice import TargetService  # noqa: E402

A = args()
ZOMBIE = A.get("wariant", "zombie") == "zombie"
UD = LocationService.get_user_data()
CELE = os.path.join(LocationService.get_mpfb_data("targets"))


def dane(*p):
    return os.path.join(UD, *p)


# sylwetka: wzrost 1,74 m dobrany makrem height; wychudzenie dokładają cele szczegółowe
makra = dict(gender=1.0, age=0.68, muscle=0.5 if not ZOMBIE else 0.42, weight=0.42 if not ZOMBIE else 0.25,
             height=float(A.get("wzrost", 0.49)), proportions=0.75, cupsize=0.5, firmness=0.6,
             race=dict(caucasian=1.0, african=0.0, asian=0.0))
cialo = HumanService.create_human(macro_detail_dict=makra)

# rysy fikcyjnej twarzy (wspólne dla obu wariantów)
RYSY = {"nose/nose-hump-incr": .35, "nose/nose-scale-vert-incr": .1, "nose/nose-scale-depth-decr": .35, "nose/nose-point-width-incr": .15,
        "chin/chin-width-decr": .2, "head/head-rectangular": .45, "ears/l-ear-scale-incr": .25,
        "ears/r-ear-scale-incr": .25, "forehead/forehead-scale-vert-incr": .3, "mouth/mouth-scale-horiz-incr": .2,
        "torso/measure-shoulder-dist-incr": .3}
# rozkład: zapadnięte policzki, skronie i oczodoły, uchylone usta
ROZKLAD = {"cheek/l-cheek-volume-decr": 1.0, "cheek/r-cheek-volume-decr": 1.0, "cheek/l-cheek-inner-decr": .8,
           "cheek/r-cheek-inner-decr": .8, "cheek/l-cheek-bones-incr": .7, "cheek/r-cheek-bones-incr": .7,
           "head/head-fat-decr": .9, "head/head-age-incr": .8, "forehead/forehead-temple-decr": .9,
           "eyes/l-eye-push1-in": .55, "eyes/r-eye-push1-in": .55, "eyes/l-eye-push2-in": .55, "eyes/r-eye-push2-in": .55,
           "eyes/l-eye-bag-incr": .8, "eyes/r-eye-bag-incr": .7, "eyes/l-eye-eyefold-concave": 1.0,
           "eyes/r-eye-eyefold-concave": 1.0, "neck/measure-neck-circ-decr": .5,
           "hands/l-hand-fingers-diameter-decr": .6, "hands/r-hand-fingers-diameter-decr": .6,
           "nose/nose-volume-decr": .1,
           "expression/units/caucasian/mouth-open": .32, "expression/units/caucasian/neck-platysma": .6,
           "expression/units/caucasian/mouth-depression": .35, "expression/units/caucasian/mouth-upward-retraction": .2,
           "expression/units/caucasian/eyebrows-left-inner-up": .7, "expression/units/caucasian/eyebrows-right-inner-up": .55,
           "expression/units/caucasian/eye-left-closure": .12, "expression/units/caucasian/eye-right-closure": .22}
for zestaw in (RYSY, ROZKLAD if ZOMBIE else {}):
    for k, v in zestaw.items():
        p = os.path.join(CELE, k + ".target.gz")
        if not os.path.exists(p):
            print("BRAK CELU", k)
            continue
        TargetService.load_target(cialo, p, weight=v, name=os.path.basename(k))

rig = HumanService.add_builtin_rig(cialo, "mixamo")
rig.name = "Szkielet"
HumanService.set_character_skin(dane("skins", "old_caucasian_male", "old_caucasian_male.mhmat"), cialo, skin_type="GAMEENGINE")
for typ, kat, nazwa in (("Eyes", "eyes", "high-poly" if A.get("oczy") else "low-poly"), ("Eyebrows", "eyebrows", "eyebrow002"), ("Eyelashes", "eyelashes", "eyelashes02"),
                        ("Teeth", "teeth", "teeth_base"), ("Tongue", "tongue", "tongue01"), ("Hair", "hair", "short02"),
                        ("Clothes", "clothes", "male_casualsuit05"), ("Clothes", "clothes", "shoes01")):
    o = HumanService.add_mhclo_asset(dane(kat, nazwa, nazwa + ".mhclo"), cialo, asset_type=typ, subdiv_levels=0)
    print("CZĘŚĆ", typ, o and o.name, o and tri(o))

for o in bpy.data.objects:
    print("OB", o.name, o.type, [round(x, 3) for x in o.dimensions], [round(x, 3) for x in o.scale], [m.type for m in o.modifiers],
          o.type == "MESH" and (tri(o), [m.name for m in o.data.materials]))
import numpy as np  # noqa: E402
v = np.empty(len(cialo.data.vertices) * 3, np.float32)
dg = bpy.context.evaluated_depsgraph_get()
me = cialo.evaluated_get(dg).to_mesh()
z = [w.co.z for w in me.vertices]
print("Z", min(z), max(z))
for n in ("Hips", "Spine", "Spine1", "Spine2", "Neck", "Head", "LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand", "LeftUpLeg", "LeftLeg", "LeftFoot", "LeftToeBase"):
    b = rig.data.bones["mixamorig:" + n]
    print("K", n, [round(x, 3) for x in b.head_local], [round(x, 3) for x in (b.tail_local - b.head_local).normalized()])
print(len(rig.data.bones), [b.name for b in rig.data.bones][:80])
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=wyj(("zombie" if ZOMBIE else "zywy") + "_surowy.blend"))
