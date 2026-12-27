"""Para kadr | render (i opcjonalnie nałożenie krawędzi). pary.py katalog [k1,k2] [--krawedzie] → katalog/para_<n>.jpg oraz katalog/arkusz.jpg"""
import cv2, json, numpy as np, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); d = sys.argv[1]; K = json.load(open(ROOT + '/build/kamery.json')); only = sys.argv[2].split(',') if len(sys.argv) > 2 and not sys.argv[2].startswith('--') else None; rows = []
for n, c in K.items():
    p = next((f'{d}/{n}{e}' for e in ('.jpg', '.png') if os.path.exists(f'{d}/{n}{e}')), None)
    if not p or only and n not in only: continue
    r = cv2.imread(p); r = cv2.resize(r, (1280, 720), interpolation=cv2.INTER_AREA); a = cv2.resize(cv2.imread(f'{ROOT}/build/sfm/obrazy/' + c['klatka']), (1280, 720), interpolation=cv2.INTER_AREA)
    if '--krawedzie' in sys.argv: e = cv2.Canny(cv2.GaussianBlur(r, (0, 0), 1.2), 40, 110); r = (a * .8).astype(np.uint8); r[e > 0] = (0, 255, 255)
    x = np.hstack([a, r]); cv2.putText(x, n, (10, 28), 0, .8, (0, 255, 255), 2); cv2.imwrite(f'{d}/para_{n}.jpg', x, [1, 88]); rows.append(cv2.resize(x, (1280, 360), interpolation=cv2.INTER_AREA))
if rows: cv2.imwrite(f'{d}/arkusz.jpg', np.vstack(rows), [1, 88])
