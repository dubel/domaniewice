"""Triangulacja ręcznie wskazanych punktów w kamerach SfM i przejście do układu domu.

punkty.json: { model: "build/sfm/front/m/0", punkty: {nazwa: {"z_a2/t0021.52.jpg": [u, v], ...}} }
Bez argumentów wypisuje punkty w układzie SfM; po zdefiniowaniu CSW/CNW (podwalina frontu) i pionu liczy układ domu.
"""
import json, sys, pathlib, zlib, gzip  # noqa
from scipy.optimize import least_squares
import numpy as np
import pycolmap  # po scipy: odwrotna kolejność wywala inflate (konflikt zlib)

ROOT = pathlib.Path(__file__).resolve().parents[2]


class Model:
    def __init__(self, path):
        self.rec = pycolmap.Reconstruction(str(ROOT / path))
        self.im = {im.name: im for im in self.rec.images.values() if im.has_pose}

    def cam(self, name):
        im = self.im[name]; T = im.cam_from_world(); c = self.rec.cameras[im.camera_id]
        return T.rotation.matrix(), np.array(T.translation), np.array(c.params)  # f, cx, cy, k

    def project(self, name, X):
        R, t, (f, cx, cy, k) = self.cam(name)
        P = np.atleast_2d(X) @ R.T + t; x = P[:, :2] / P[:, 2:]
        r = 1 + k * (x ** 2).sum(1, keepdims=True)
        return x * r * f + (cx, cy), P[:, 2]

    def ray(self, name, uv):
        R, t, (f, cx, cy, k) = self.cam(name)
        y = (np.array(uv, float) - (cx, cy)) / f; x = y.copy()
        for _ in range(15): x = y / (1 + k * (x @ x))
        d = R.T @ np.array([*x, 1.0]); return -R.T @ t, d / np.linalg.norm(d)

    def triangulate(self, obs):
        A = np.zeros((3, 3)); b = np.zeros(3); D = []
        for n, uv in obs.items():
            C, d = self.ray(n, uv); M = np.eye(3) - np.outer(d, d); A += M; b += M @ C; D.append(d)
        X = np.linalg.solve(A, b)
        fun = lambda X: np.concatenate([(self.project(n, X)[0][0] - uv) for n, uv in obs.items()])
        r = least_squares(fun, X, loss='soft_l1', f_scale=3.0)
        ang = max(np.degrees(np.arccos(np.clip(a @ b, -1, 1))) for a in D for b in D)
        return r.x, np.abs(fun(r.x)).reshape(-1, 2).max(1), ang


if __name__ == '__main__':
    j = json.load(open(ROOT / (sys.argv[1] if len(sys.argv) > 1 else 'narzedzia/sfm/punkty_front.json')))
    m = Model(j['model'])
    for n, o in j['punkty'].items():
        o = {k: v for k, v in o.items() if k in m.im}
        if len(o) < 2: print(n, 'za mało kamer'); continue
        X, e, a = m.triangulate(o); print(f'{n:6s}', np.round(X, 3), 'błąd', np.round(e, 1), f'kąt {a:.1f}°')
