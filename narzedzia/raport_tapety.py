"""Raport tapety pokoju z kadru 153802 t=148,80 s: kafel jeden bryt × powtórzenie pionowe (ok. 53 × 35 cm).
Wektory siatki z autokorelacji kadru (px pełnej rozdzielczości). Wynik: build/tapety/pokoj_maska.png (0 = tło, 255 = biały wzór)."""
import cv2, numpy as np, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
im = cv2.imread(ROOT + '/build/sfm/obrazy/w_d2/t0148.80.jpg').astype(np.float32); flat = im / cv2.GaussianBlur(im, (0, 0), 90)
# wzór jest niebieskawy na żółtawym tle: niebieski kanał + jasność
s = flat[..., 0] * 1.3 + flat[..., 1] * 0.35 - flat[..., 2] * 0.35
s -= cv2.GaussianBlur(s, (0, 0), 70); s = cv2.bilateralFilter(s.astype(np.float32), 7, 0.08, 3)
W, H = 1088, 720
v, u = np.mgrid[0:H, 0:W].astype(np.float32); u = (u + .5) / W; v = (v + .5) / H
v1, v2, O = np.array([994, 30.]), np.array([88, 652.]), np.array([176, 6.])
num = np.zeros((H, W)); den = np.zeros((H, W))
for j in range(-1, 3):
    p = O + u[..., None] * v1 + (v + j)[..., None] * v2; x, y = p[..., 0].astype(np.float32), p[..., 1].astype(np.float32)
    d = np.minimum(np.minimum(x, 1919 - x), np.minimum(y, 1079 - y)); w = np.clip(d / 60, 0, 1)
    num += cv2.remap(s, x, y, cv2.INTER_CUBIC) * w; den += w
t = num / np.maximum(den, 1e-3)
lo, hi = np.percentile(t, 45), np.percentile(t, 97); m = np.clip((t - lo) / (hi - lo), 0, 1)
m = np.clip(m * 1.25 - 0.12, 0, 1); os.makedirs(ROOT + '/build/tapety', exist_ok=True)
cv2.imwrite(ROOT + '/build/tapety/pokoj_maska.png', (m * 255).astype(np.uint8))
