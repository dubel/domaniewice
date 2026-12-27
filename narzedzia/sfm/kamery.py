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
import kuchnia, pokoj  # noqa: E402  kamery wnętrza: osobne modele SfM wpasowane w układ domu
M.update(d=pokoj.model('d'), p=pokoj.model('p'), k=kuchnia.model())
LISTA.update({'pokoj_drzwi': ('d', 'e_d0/t0054.36'), 'pokoj_obraz': ('p', 'e_d1/t0105.72'), 'pokoj_tv': ('p', 'e_d1/t0103.24'), 'pokoj_szafa': ('p', 'e_d2/t0155.56'), 'pokoj_lozko': ('p', 'e_d2/t0165.96'), 'pokoj_dywan': ('d', 'e_d0/t0068.80'),
              'kuchnia_piec': ('k', 'e_d0/t0064.44'), 'kuchnia_kafle': ('k', 'e_d0/t0059.36'), 'kuchnia_szafka': ('k', 'e_d0/t0043.56'), 'sien': ('k', 'e_d0/t0040.64')})
out = {}
for n, (k, f) in LISTA.items():
    f += '.jpg'; m = M[k]
    if f not in m.im: print('brak', f); continue
    R, t, (fo, cx, cy, kk) = m.cam(f); C = -R.T @ t
    out[n] = dict(klatka=f.replace('e_d', 'w_d'), poz=C.tolist(), przod=R[2].tolist(), gora=(-R[1]).tolist(), f=float(fo), k=float(kk)); print(f'{n:14s} {f:22s} poz {C.round(2)}')
json.dump(out, open(ROOT / 'build/kamery.json', 'w'), indent=1)
