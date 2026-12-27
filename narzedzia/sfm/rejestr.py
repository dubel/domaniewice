"""Lista zarejestrowanych klatek modelu z ostrością i położeniem kamery. rejestr.py model [filtr]"""
import sys, numpy as np; sys.path.insert(0, 'narzedzia/sfm')
from uklad import Model
import cv2
m = Model(sys.argv[1])
for n in sorted(m.im):
    if len(sys.argv) > 2 and sys.argv[2] not in n: continue
    g = cv2.resize(cv2.imread('build/sfm/obrazy/' + n, 0), (960, 540), interpolation=cv2.INTER_AREA); R, t, p = m.cam(n)
    print(n, int(cv2.Laplacian(g, cv2.CV_64F).var()), (-R.T @ t).round(2), round(p[0]))
