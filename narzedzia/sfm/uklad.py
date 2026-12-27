"""Kamery SfM w układzie domu (umowne osie: +X wschód, +Y północ, +Z góra, początek: narożnik płd.-zach. na dole podwaliny).

Model(path)           – rekonstrukcja pycolmap: project / ray / triangulate w układzie SfM
Dom(json)             – to samo w układzie domu [m]; orientacja z krawędzi okien frontu, skala z parametru 'skala' w json
python uklad.py [json] – tabela punktów (układ domu) i błędów reprojekcji
"""
import json, sys, pathlib, zlib, gzip  # noqa
from scipy.optimize import least_squares
import numpy as np
import pycolmap  # po scipy: odwrotna kolejność wywala inflate (konflikt zlib)

ROOT = pathlib.Path(__file__).resolve().parents[2]
JSON = ROOT / 'narzedzia/sfm/punkty.json'
nrm = lambda v: v / np.linalg.norm(v)


class Model:
    def __init__(self, path):
        self.rec = pycolmap.Reconstruction(str(ROOT / path)); self.im = {im.name: im for im in self.rec.images.values() if im.has_pose}
        self.A, self.b, self.s = np.eye(3), np.zeros(3), 1.0   # dom → SfM: X_sfm = A·X_dom/s + b

    def cam(self, name):
        """R, t, params dla współrzędnych BIEŻĄCEGO układu (metry po ustawieniu układu domu)."""
        im = self.im[name]; T = im.cam_from_world(); c = self.rec.cameras[im.camera_id]; R, t = T.rotation.matrix(), np.array(T.translation)
        return R @ self.A, (R @ self.b + t) * self.s, np.array(c.params)

    def project(self, name, X):
        R, t, (f, cx, cy, k) = self.cam(name); P = np.asarray(X, float).reshape(-1, 3) @ R.T + t; z = P[:, 2:]
        x = P[:, :2] / np.where(np.abs(z) < 1e-9, 1e-9, z); return x * (1 + k * (x ** 2).sum(1, keepdims=True)) * f + (cx, cy), P[:, 2]

    def ray(self, name, uv):
        R, t, (f, cx, cy, k) = self.cam(name); y = (np.array(uv, float) - (cx, cy)) / f; x = y.copy()
        for _ in range(15): x = y / (1 + k * (x @ x))
        return -R.T @ t, nrm(R.T @ np.array([*x, 1.0]))

    def plane(self, name, uv, n, d):
        """Przecięcie promienia z płaszczyzną n·X = d."""
        C, r = self.ray(name, uv); return C + r * ((d - np.dot(n, C)) / np.dot(n, r))

    def triangulate(self, obs):
        A = np.zeros((3, 3)); b = np.zeros(3); D = []
        for n, uv in obs.items():
            C, d = self.ray(n, uv); M = np.eye(3) - np.outer(d, d); A += M; b += M @ C; D.append(d)
        f = lambda X: np.concatenate([self.project(n, X)[0][0] - uv for n, uv in obs.items()])
        r = least_squares(f, np.linalg.solve(A, b), loss='soft_l1', f_scale=3.0)
        ang = max(np.degrees(np.arccos(np.clip(a @ c, -1, 1))) for a in D for c in D)
        return r.x, np.abs(f(r.x)).reshape(-1, 2).max(1), ang


class Dom(Model):
    def __init__(self, path=JSON):
        self.j = j = json.load(open(path)); super().__init__(j['model'])
        self.obs = {n: {k: v for k, v in o.items() if k in self.im} for n, o in j['punkty'].items()}; self.obs = {n: o for n, o in self.obs.items() if len(o) >= 2}
        X = {n: self.triangulate(o)[0] for n, o in self.obs.items()}
        W = [w for w in ('W1', 'W2', 'W3') if all(w + c in X for c in ('BL', 'BR', 'TL', 'TR'))]
        up = nrm(sum(nrm(X[w + 'T' + c] - X[w + 'B' + c]) for w in W for c in 'LR'))
        P = np.array([X[w + c] for w in W for c in ('BL', 'BR', 'TL', 'TR')]); c = P.mean(0); n = np.linalg.svd(P - c)[2][2]
        y = nrm(X[W[0] + 'BL'] - X[W[-1] + 'BR']); up = nrm(up - n * (up @ n)); y = nrm(np.cross(up, np.cross(y, up))); y = nrm(y - n * (y @ n))
        z = nrm(up - y * (up @ y)); x = np.cross(y, z); self.A = np.stack([x, y, z], 1)
        o = X['CSW']; o = o - n * ((o - c) @ n); self.b = o; self.s = j['skala']

    def points(self): return {n: self.triangulate(o) for n, o in self.obs.items()}


if __name__ == '__main__':
    d = Dom(sys.argv[1] if len(sys.argv) > 1 else JSON)
    for n, (X, e, a) in d.points().items(): print(f'{n:6s}', np.round(X, 3), 'błąd px', np.round(e, 1), f'kąt {a:.1f}°')
