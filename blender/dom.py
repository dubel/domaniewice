"""Buduje całą scenę i eksportuje glTF.

narzedzia/lim.sh blender -b --factory-startup --python blender/dom.py -- build/dom/dom.gltf [--blend build/dom/dom.blend] [--bez wnetrze,otoczenie,stacja,okolica,pnacza]
OKOLICA=uklad.json w środowisku: stacja na prawdziwym miejscu i cała okolica (blender/okolica.py).
Osie: Blender +X wschód, +Y północ, +Z góra (umowne); w three.js +X wschód, +Y góra, −Z północ. Wymiary: bryla.py.
"""
import json
import os
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bryla as B  # noqa: E402
import materialy  # noqa: E402
from lib import Zbior  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:]; OUT = os.path.abspath(argv[0]); BLEND = argv[argv.index('--blend') + 1] if '--blend' in argv else None; BEZ = argv[argv.index('--bez') + 1].split(',') if '--bez' in argv else []
bpy.ops.wm.read_factory_settings(use_empty=True); t0 = time.time()
Z = Zbior(); moduly = []
for n in ('zewnatrz', 'wnetrze', 'otoczenie', 'stacja', 'okolica', 'pnacza'):
    if n in BEZ or not os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), n + '.py')): continue
    m = __import__(n); getattr(m, 'MATERIALY', None) and materialy.zarejestruj(m.MATERIALY); moduly.append((n, m))
Z.kafel = {k: v[1] for k, v in materialy.M.items()}; Z.starte = {k[:-3] for k in materialy.M if k.endswith('_kr')}
for n, m in moduly: Z.strefa = n; m.buduj(Z); print(f'  {n}: {time.time() - t0:.1f} s')
# Rdzenie ścian i końce stropu za ścianą tylną wystawałyby ponad połać: przyciąć do jej spodu.
for (strefa, mt), b in Z.d.items():
    if strefa.startswith(('otoczenie', 'pnacza', 'drzewo', 'stacja', 'okolica')) or not (mt in ('rdzen', 'ciemne', 'sufit') or mt.startswith(('tapeta', 'sien_'))): continue
    for P in b['V']:
        k = P[:, 0] > 3.6
        if k.any(): P[k, 2] = np.minimum(P[k, 2], B.dach_z(P[k, 0], P[k, 1]) - .062)
tri = Z.pliki(materialy.mat)
for ob in bpy.data.objects: print(f'  {ob.name:32s} {len(ob.data.polygons):8d}')
os.makedirs(os.path.dirname(OUT), exist_ok=True)
if BLEND: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(BLEND))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLTF_SEPARATE', export_yup=True, export_keep_originals=True)
json.dump(Z.ruch, open(os.path.join(os.path.dirname(OUT), 'ruch.json'), 'w'), indent=1)
print(f'GOTOWE {OUT}: {tri} trójkątów, {time.time() - t0:.1f} s')
