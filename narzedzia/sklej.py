"""Skleja kadr (z korektą dystorsji k1 z wynik.json), render i nałożenie krawędzi renderu na kadr.

.venv/bin/python narzedzia/sklej.py build/porownania/szary   → <katalog>/<kadr>_para.jpg
"""
import json, os, sys, glob
import cv2, numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
d = sys.argv[1]
cams = json.load(open(os.path.join(ROOT, 'build', 'kamery', 'wynik.json')))['kamery']
W, H = 1920, 1080


def undistort(img, k):
    """Obraz pinhole: dla piksela wyjścia u_p szukamy u_d z u_p = c + d(1 + k|d|²/1e6)."""
    if abs(k) < 1e-6: return img
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    px, py = xx - W / 2, yy - H / 2
    dx, dy = px.copy(), py.copy()
    for _ in range(20):
        s = 1 + k * (dx * dx + dy * dy) / 1e6
        dx, dy = px / s, py / s
    return cv2.remap(img, dx + W / 2, dy + H / 2, cv2.INTER_LINEAR)


for rp in sorted(glob.glob(os.path.join(d, '*_render.png'))):
    name = os.path.basename(rp)[:-11]
    fr = cv2.imread(os.path.join(ROOT, 'build', 'kadry', name + '.jpg'))
    fr = undistort(fr, cams.get(name, {}).get('k1', 0.0))
    rd = cv2.imread(rp)
    edges = cv2.Canny(cv2.cvtColor(rd, cv2.COLOR_BGR2GRAY), 40, 120)
    edges = cv2.dilate(edges, np.ones((2, 2), np.uint8))
    ov = (fr * 0.75).astype(np.uint8)
    ov[edges > 0] = (0, 255, 255)
    top = np.hstack([fr, rd])
    bot = np.hstack([ov, cv2.addWeighted(fr, 0.5, rd, 0.5, 0)])
    out = cv2.resize(np.vstack([top, bot]), (1920, 1080), interpolation=cv2.INTER_AREA)
    cv2.putText(out, f'{name}  kadr | render / krawedzie renderu | 50:50', (12, 30), 0, 0.8, (0, 255, 0), 2)
    cv2.imwrite(os.path.join(d, name + '_para.jpg'), out, [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(name)
