"""Eksport wybranych kamer SfM do build/kamery.json (układ domu): poz, oś patrzenia, góra, fov, klatka. Do renderów porównawczych (Blender i three.js)."""
import sys; sys.path.insert(0, 'narzedzia/sfm')
from uklad import *
from orto import dom
LISTA = {
    'front': ('f', 'z_a4/t0176.14'), 'naroznik': ('f', 'z_a2/t0022.22'), 'front_blisko': ('f', 'z_b0/t0002.16'), 'szczyt': ('f', 'z_a1/t0012.10'), 'szczyt_gora': ('f', 'z_a1/t0009.94'),
    'dach_komin': ('f', 'z_a2/t0025.18'), 'podjazd': ('f', 'z_b0/t0007.08'), 'drzewa': ('f', 'z_b0/t0022.96'), 'drzewa2': ('f', 'z_a3/t0078.68'), 'drzwi': ('f', 'z_a0/t0005.50'),
    'tyl': ('t', 't_c2/t0135.28'), 'tyl_daleko': ('t', 't_c2/t0125.28'), 'tyl_ukos': ('t', 't_c1/t0065.52'), 'od_wschodu': ('t', 't_c0/t0019.64'),
}
M = {k: dom(k) for k in 'ft'}
try: W = json.load(open(ROOT / 'narzedzia/sfm/wnetrze.json'))
except FileNotFoundError: W = None
if W:
    m = Model(W['model']); m.A, m.b, m.s = np.array(W['A']), np.array(W['b']), W['s']; M['w'] = m; LISTA.update({k: ('w', v) for k, v in W['kamery'].items()})
out = {}
for n, (k, f) in LISTA.items():
    f += '.jpg'; m = M[k]
    if f not in m.im: print('brak', f); continue
    R, t, (fo, cx, cy, kk) = m.cam(f); C = -R.T @ t
    out[n] = dict(klatka=f.replace('e_d', 'w_d'), poz=C.tolist(), przod=R[2].tolist(), gora=(-R[1]).tolist(), f=float(fo), k=float(kk)); print(f'{n:14s} {f:22s} poz {C.round(2)}')
json.dump(out, open(ROOT / 'build/kamery.json', 'w'), indent=1)
