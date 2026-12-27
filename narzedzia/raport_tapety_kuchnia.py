"""Raport niebieskiej tapety kuchennej z kadru 153802 t=36,48 s. Siatka: v1 (poziom), v2 (pion), homografia z dopasowania wzorca.
Wynik: build/tapety/kuchnia_maska.png (0 tło, 255 biały wzór)."""
import cv2, numpy as np, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
im = cv2.imread(ROOT + '/build/sfm/obrazy/w_d0/t0036.48.jpg').astype(np.float32); flat = im / cv2.GaussianBlur(im, (0, 0), 60)
r = flat[..., 2] * .8 + flat[..., 1] * .4 - flat[..., 0] * .1; g = cv2.GaussianBlur(r, (0, 0), 2)
c0 = np.array([1365., 530.]); v1, v2 = np.array([140., -38.]), np.array([-3., 238.]); rr = 62
T = g[int(c0[1] - rr):int(c0[1] + rr), int(c0[0] - rr):int(c0[0] + rr)]
C = cv2.copyMakeBorder(cv2.matchTemplate(g, T, cv2.TM_CCOEFF_NORMED), rr, rr, rr, rr, cv2.BORDER_CONSTANT, value=-1)
M = np.array([[v1[0], v2[0], c0[0]], [v1[1], v2[1], c0[1]], [0, 0, 1.]])
for it in range(5):
    P, Q = [], []
    for i in range(-1 - it, 2 + it):
        for j in range(-2, 4):
            p = M @ (i, j, 1); x, y = p[:2] / p[2]; s = 32 if it < 2 else 20
            if not (900 < x < 1880 and rr < y < 1020): continue
            w = C[int(y - s):int(y + s), int(x - s):int(x + s)]
            if w.size == 0: continue
            _, mx, _, l = cv2.minMaxLoc(w)
            if mx > .42: P.append((i, j)); Q.append((int(x - s) + l[0], int(y - s) + l[1]))
    P, Q = np.float32(P), np.float32(Q)
    if len(P) >= 6: M, inl = cv2.findHomography(P, Q, cv2.RANSAC, 7) if len(P) >= 8 else (np.vstack([cv2.estimateAffine2D(P, Q)[0], [0, 0, 1]]), np.ones(len(P)))
    print(it, len(P), int(np.sum(inl)) if len(P) >= 6 else 0)
W, H = 384, 640
v, u = np.mgrid[0:H, 0:W].astype(np.float32); u = (u + .5) / W; v = (v + .5) / H; cells = []
for i in range(-2, 4):
    for j in range(-2, 3):
        p = np.stack([u + i, v + j, np.ones_like(u)], -1) @ M.T; x, y = (p[..., 0] / p[..., 2]).astype(np.float32), (p[..., 1] / p[..., 2]).astype(np.float32)
        ok = (x > 1230) & (x < 1880) & (y > 250 + (x - 1000) * .22) & ~((y > 625) & (x < 1590))
        if ok.mean() < .5: continue
        c = cv2.remap(r, x, y, cv2.INTER_CUBIC); c[~ok] = np.nan; cells.append(c)
print('komórek', len(cells)); t = np.nanmedian(np.stack(cells), 0); t = np.where(np.isnan(t), np.nanmedian(t), t).astype(np.float32)
t = np.tile(t, (3, 3)); t -= cv2.GaussianBlur(t, (0, 0), 60); t = cv2.bilateralFilter(t, 7, .06, 4)[H:2 * H, W:2 * W]
lo, hi = np.percentile(t, 50), np.percentile(t, 97.5); m = np.clip((t - lo) / (hi - lo), 0, 1); m = np.clip(m * 1.3 - .15, 0, 1)
os.makedirs(ROOT + '/build/tapety', exist_ok=True); cv2.imwrite(ROOT + '/build/tapety/kuchnia_maska.png', (m * 255).astype(np.uint8))
