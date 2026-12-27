"""Piksele → punkty na płaszczyźnie układu domu. na_plaszczyznie.py klatka x=0|y=0|z=0 nazwa:u,v ..."""
import sys; sys.path.insert(0, 'narzedzia/sfm')
from uklad import *
d = Dom(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4].endswith('.json') else Dom(); ax = 'xyz'.index(sys.argv[2][0]); n = np.eye(3)[ax]; v = float(sys.argv[2][2:])
for a in sys.argv[3:]:
    if a.endswith('.json'): continue
    k, p = a.split(':'); print(f'{k:10s}', d.plane(sys.argv[1] + '.jpg', [float(t) for t in p.split(',')], n, v).round(3))
