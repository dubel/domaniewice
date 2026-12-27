"""Piksel kadru → punkt na płaszczyźnie (x=const, y=const lub z=const) przez odtworzoną kamerę.
.venv/bin/python narzedzia/kamery/piksel.py 154310_0002.0 x=0 u,v u,v ..."""
import json, os, sys
import numpy as np, cv2
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
fr, plane = sys.argv[1], sys.argv[2]
c = json.load(open(os.path.join(ROOT, 'build', 'kamery', 'wynik.json')))['kamery'][fr]
R, _ = cv2.Rodrigues(np.array(c['rvec'])); C = np.array(c['C']); f = c['f']; k = c.get('k1', 0)
ax = 'xyz'.index(plane[0]); val = float(plane[2:])
for a in sys.argv[3:]:
    u, v = (float(t) for t in a.split(','))
    d = np.array([u - 960, v - 540]); d = d * (1 + k * (d @ d) / 1e6)
    ray = R.T @ np.array([d[0] / f, d[1] / f, 1.0])
    t = (val - C[ax]) / ray[ax]
    print(a, '->', np.round(C + t * ray, 3))
