"""Percentyle jasności i nasycenie: kadr | render dla kamer z build/kamery.json. tony.py [katalog]"""
import cv2, json, numpy as np, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); d = sys.argv[1] if len(sys.argv) > 1 else ROOT + '/build/porownania/web'; sumy = {0: [], 1: []}
for n, c in json.load(open(ROOT + '/build/kamery.json')).items():
    if not os.path.exists(f'{d}/{n}.jpg'): continue
    w = []
    for p in (f'{ROOT}/build/sfm/obrazy/' + c['klatka'], f'{d}/{n}.jpg'): a = cv2.resize(cv2.imread(p), (480, 270), interpolation=cv2.INTER_AREA).astype(float); y = a.mean(2); w.append(np.r_[np.percentile(y, [5, 25, 50, 75, 95]), (a.max(2) - a.min(2)).mean()].round().astype(int))
    g = 0 if n[:3] in ('pok', 'kuc', 'sie') else 1; sumy[g].append(w); print(f'{n:16s}', *w)
for g, t in ((1, 'zewnątrz'), (0, 'wnętrze')): print(t, *np.mean(sumy[g], 0).round().astype(int))
