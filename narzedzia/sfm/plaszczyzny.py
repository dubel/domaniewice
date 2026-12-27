"""RANSAC płaszczyzn w chmurze SfM (model frontu) – kontrola orientacji. Wypisuje normalne i liczności."""
import sys, numpy as np; sys.path.insert(0, 'narzedzia/sfm')
from uklad import Model
m = Model(sys.argv[1]); P = np.array([p.xyz for p in m.rec.points3D.values() if p.track.length() >= 4 and p.error < 1.5]); print(len(P))
C = np.array([m.cam(n)[0].T @ -m.cam(n)[1] for n in m.im]); print('kamery', C.min(0).round(2), C.max(0).round(2))
med = np.median(P, 0); P = P[np.linalg.norm(P - med, axis=1) < 4 * np.median(np.linalg.norm(P - med, axis=1))]
g = np.random.default_rng(0); R = P.copy(); s = np.median(np.linalg.norm(P - np.median(P, 0), axis=1)); thr = s * .012
for k in range(7):
    best = (0,)
    for _ in range(3000):
        a, b, c = R[g.integers(0, len(R), 3)]; n = np.cross(b - a, c - a); l = np.linalg.norm(n)
        if l < 1e-9: continue
        n /= l; q = np.abs((R - a) @ n) < thr; 
        if q.sum() > best[0]: best = (q.sum(), n, a, q)
    q = best[3]; c = R[q].mean(0); n = np.linalg.svd(R[q] - c, full_matrices=False)[2][2]
    print(k, q.sum(), 'n', n.round(3), 'd', round(float(n @ c), 3), 'środek', c.round(2)); R = R[np.abs((R - c) @ n) > thr]
