"""Rozjaśnione kopie klatek wnętrza (CLAHE, najostrzejsza w oknie 0,4 s) → build/sfm/obrazy/e_*"""
import cv2, glob, os, shutil
from concurrent.futures import ThreadPoolExecutor
O = 'build/sfm/obrazy/'
def f(a):
    src, dst = a; im = cv2.imread(src); l = cv2.cvtColor(im, cv2.COLOR_BGR2LAB); l[..., 0] = cv2.createCLAHE(6.0, (12, 7)).apply(cv2.fastNlMeansDenoising(l[..., 0], None, 4, 5, 11)); cv2.imwrite(dst, cv2.cvtColor(l, cv2.COLOR_LAB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 92])
J = []
for k in '0123':
    d = O + 'e_d' + k; shutil.rmtree(d, ignore_errors=True); os.makedirs(d); best = {}
    for p in sorted(glob.glob(O + f'w_d{k}/*.jpg')):
        t = float(os.path.basename(p)[1:-4]); g = cv2.resize(cv2.imread(p, 0), (640, 360), interpolation=cv2.INTER_AREA); s = cv2.Laplacian(g, cv2.CV_32F).var() / (g.mean() + 5) ** 1.5; w = int(t / .4)
        if w not in best or s > best[w][0]: best[w] = (s, p)
    J += [(p, d + '/' + os.path.basename(p)) for s, p in best.values()]
with ThreadPoolExecutor(12) as e: list(e.map(f, J))
print(len(J))
