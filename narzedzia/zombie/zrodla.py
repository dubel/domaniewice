# Próbkuje klipy Mixamo (tylko odczyt) do build/zombie/klipy/<nazwa>.npz: obroty i położenia kości w świecie, 30 kl./s.
import os
import re
import sys

import bpy
import numpy as np

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from wspolne import args, wyj, DOM  # noqa: E402

Y = DOM + "/Projects/yacht-unity/Import/mixamo/"
M = DOM + "/Projects/mir/Import/mixamo/"
N = DOM + "/Projects/nocne-dryblingi/Assets/Mixamo/"
X = DOM + "/Projects/matrix/assets/mixamo/"
LISTA = [Y + f for f in ("Drunk Walk", "Drunk Idle", "Idle", "Breathing Idle", "Pushing", "Walking", "Standing Yell", "Yelling")] + \
    [M + f for f in ("Injured Walking", "Injured Idle", "Injured Hurting Idle", "Injured Run", "Injured Jog", "Crawling", "Getting Up Stomach",
                     "Getting Up Back", "Goofy Running", "Head Hit", "Hit To Body", "Big Stomach Hit", "Knocked Down", "Knocked Out Back", "Side Hit",
                     "Death From The Front", "Standing React Death Backward", "Writhing In Pain", "Swatting Bugs", "Rifle Shielding Face",
                     "Prone To Crouch", "Rifle Prone Forward", "Rifle Kick Door", "Hiding", "Being Strangled")] + \
    [N + f for f in ("Low Crawl", "Old Man Idle", "Stunned", "Tonic Seizure", "Getting Up")] + \
    [X + f for f in ("anim_reach", "anim_hook", "anim_jab", "anim_hithead", "anim_hitbody", "anim_down", "anim_block", "anim_cross")]


def nazwa(p):
    return re.sub(r"[^A-Za-z0-9]", "", os.path.basename(p))


def probkuj(p):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = 30
    bpy.ops.import_scene.fbx(filepath=p + ".fbx")
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    act = arm.animation_data.action
    f0, f1 = (int(round(x)) for x in act.frame_range)
    kosci = [b.name for b in arm.data.bones]
    krotkie = [k.split(":")[-1] for k in kosci]
    mw = arm.matrix_world.copy()

    def kwat(m):
        return tuple(m.to_3x3().normalized().to_quaternion())
    rq = np.array([kwat(mw @ b.matrix_local) for b in arm.data.bones])
    rp = np.array([tuple(mw @ b.head_local) for b in arm.data.bones])
    Q, P = [], []
    for f in range(f0, f1 + 1):
        s.frame_set(f)
        mw = arm.matrix_world
        Q.append([kwat(mw @ arm.pose.bones[k].matrix) for k in kosci])
        P.append([tuple(mw @ arm.pose.bones[k].head) for k in kosci])
    Q, P = np.array(Q), np.array(P)
    n = nazwa(p)
    np.savez_compressed(wyj("klipy", n + ".npz"), kosci=np.array(krotkie), rq=rq, rp=rp, q=Q, p=P)
    h = krotkie.index("Hips")
    print("KLIP", n, len(Q), "kl", round(len(Q) / 30, 2), "s; biodra spocz.", np.round(rp[h], 2), "start", np.round(P[0, h], 2), "koniec", np.round(P[-1, h], 2))


os.makedirs(wyj("klipy"), exist_ok=True)
A = args()
for p in LISTA:
    if A.get("tylko") and A["tylko"] not in p:
        continue
    try:
        probkuj(p)
    except Exception as e:  # noqa: BLE001
        print("BŁĄD", p, repr(e)[:200])
