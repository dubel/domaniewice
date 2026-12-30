# Zrzut szkieletu spoczynkowego i podeszew butów do build/zombie/klipy/_szkielet.npz (wejście dla klipy.py).
import os
import sys

import bpy
import numpy as np

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from wspolne import wyj  # noqa: E402

bpy.ops.wm.open_mainfile(filepath=wyj("zombie_surowy.blend"))
r = bpy.data.objects["Szkielet"]
B = list(r.data.bones)
n = [b.name.split(":")[1] for b in B]
buty = bpy.data.objects["Human.shoes01"]
dg = bpy.context.evaluated_depsgraph_get()
me = buty.evaluated_get(dg).to_mesh()
v = np.array([tuple(buty.matrix_world @ w.co) for w in me.vertices])
v = v[v[:, 2] < 0.12]
podeszwa = v[:, 2].min()
sole = {}
for s, zn in (("Left", 1), ("Right", -1)):
    q = v[v[:, 0] * zn > 0]
    q = q[q[:, 2] < podeszwa + 0.03]
    x = q[:, 0].mean()
    sole[s] = np.array([(x, q[:, 1].max() - .01, podeszwa), (x, q[:, 1].min() + .09, podeszwa), (x, q[:, 1].min() + .01, podeszwa)])
print("podeszwa z", podeszwa, sole)
np.savez(wyj("klipy", "_szkielet.npz"), kosci=np.array(n), rodzic=np.array([n.index(b.parent.name.split(":")[1]) if b.parent else -1 for b in B]),
         p=np.array([tuple(b.head_local) for b in B]), k=np.array([tuple(b.tail_local) for b in B]),
         q=np.array([tuple(b.matrix_local.to_3x3().to_quaternion()) for b in B]), sL=sole["Left"], sR=sole["Right"], podeszwa=podeszwa)
