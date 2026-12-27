"""Ortofoto płaszczyzn domu z klatek SfM (bez ludzi) → build/orto/<nazwa>.png + .json (zakres w m).
Płaszczyzna: punkt O, osie U (w prawo), V (w górę), zakres [m]. Klatki ważone kątem, rozdzielczością i ostrością; ekspozycje wyrównane."""
import sys; sys.path.insert(0, 'narzedzia/sfm')
from uklad import *
import cv2, os
PX = 300
sys.path.insert(0, str(ROOT / 'blender')); import bryla as B  # noqa
X, Y, Z = np.eye(3)
PL = {  # nazwa: (model, O, U, V, u0,u1, v0,v1, filtry klatek (prefiks, od, do))
    'front': ('f', (-.03, 0, 0), -Y, Z, -7.95, .35, -.45, 2.45, (('z_a2', 18, 24), ('z_a3', 74.5, 88), ('z_a4', 0, 999), ('z_b0', 0, 3.2))),
    'szczyt': ('f', (0, -.03, 0), X, Z, -.45, 7.7, -.55, 4.25, (('z_a1', 0, 99), ('z_a0', 4.9, 9), ('z_b0', 4, 5.5), ('z_a2', 21, 25))),
    'dach_przod': ('f', (0, 0, 0), -Y, None, -7.95, .35, 0, 3.15, (('z_a2', 18, 27.1), ('z_b0', 0, 2.5), ('z_a3', 83, 88))),
    'tyl': ('t', (7.4, 0, 0), Y, Z, -.3, 8.0, -.6, 1.75, (('t_c1', 64, 69), ('t_c2', 119, 156))),
}
# powierzchnie zakrzywione: nazwa: (model, funkcja(y, t), y0, y1, długość połaci [m], filtry); obraz: kolumny = y, wiersze = t (góra = t0)
POW = {
    'dach_tyl': ('t', B.dach_tyl, B.YK0, B.YK1, 3.52, (('t_c1', 64, 69), ('t_c2', 119, 156))),
    'dach_przyb': ('t', B.dach_przyb, -.16, 4.05, 2.85, (('t_c1', 64, 69), ('t_c2', 119, 156), ('t_c0', 17, 22))),
    'grunt_f': ('f', lambda x, t: np.stack([x, 11 - 22 * t, B.grunt(x, 11 - 22 * t)], -1), -14, 16, 22, (('z_a2', 16, 28), ('z_a3', 68, 91), ('z_a4', 0, 999), ('z_b0', 0, 9), ('z_b0', 22, 24), ('z_a0', 1, 8), ('z_a1', 7, 13), ('z_b1', 203, 211))),
    'grunt_t': ('t', lambda x, t: np.stack([x, 14 - 26 * t, B.grunt(x, 14 - 26 * t)], -1), -2, 26, 26, (('t_c0', 0, 22), ('t_c1', 64, 69), ('t_c2', 119, 156))),
}
SL = {'dach_przod': ((-.22, 2.40), (2.40, 4.03))}   # (x, z) okap → kalenica


def dom(k):
    if k == 'f': return Dom()
    j = json.load(open(ROOT / 'narzedzia/sfm/punkty_tyl.json')); m = Model(j['model']); m.A, m.b, m.s = np.array(j['A']), np.array(j['b']), j['s']; return m


def orto(name):
    global PX; PX = 60 if name.startswith('grunt') else 300
    if name in POW:
        k, fn, u0, u1, dl, fl = POW[name]; m = dom(k); v0, v1 = 0, dl; W, H = int((u1 - u0) * PX), int(dl * PX)
        yy, tt = np.meshgrid(u0 + (np.arange(W) + .5) / PX, (np.arange(H) + .5) / H); P = fn(yy, tt); N = np.cross(np.gradient(P, axis=1), -np.gradient(P, axis=0)); N /= np.linalg.norm(N, axis=2, keepdims=True); F = P.reshape(-1, 3)
    else:
        k, O, U, V, u0, u1, v0, v1, fl = PL[name]; m = dom(k); O = np.array(O, float)
    if name not in POW and V is None:
        a, b = SL[name]; O = np.array([a[0], 0, a[1]]); d = np.array([b[0] - a[0], 0, b[1] - a[1]]); V = d / np.linalg.norm(d); v1 = np.linalg.norm(d)
    if name not in POW:
        N = np.cross(U, V); W, H = int((u1 - u0) * PX), int((v1 - v0) * PX)
        uu, vv = np.meshgrid(u0 + (np.arange(W) + .5) / PX, v1 - (np.arange(H) + .5) / PX); P = O + uu[..., None] * U + vv[..., None] * V; F = P.reshape(-1, 3)
    num = np.zeros((H, W, 3), np.float32); den = np.zeros((H, W, 1), np.float32); ref = None; used = 0; layers = []
    for n in sorted(m.im):
        s, t = n.split('/t'); t = float(t[:-4])
        if not any(s == p and a <= t <= b for p, a, b in fl): continue
        uv, z = m.project(n, F); uv = uv.reshape(H, W, 2).astype(np.float32); z = z.reshape(H, W); C = -m.cam(n)[0].T @ m.cam(n)[1]
        D = C - P; dist = np.linalg.norm(D, axis=2); cos = np.clip((D * N).sum(2) / dist, 0, 1); f = m.cam(n)[2][0]
        im = cv2.imread(str(ROOT / 'build/sfm/obrazy' / n)); g = cv2.resize(im, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA); sh = cv2.Laplacian(g, cv2.CV_32F).var()
        e = np.minimum(np.minimum(uv[..., 0], 1919 - uv[..., 0]), np.minimum(uv[..., 1], 1079 - uv[..., 1])) / 80
        w = np.clip(e, 0, 1) * (z > .2) * (cos ** 1.5 if PX > 100 else np.minimum(cos * 3, 1)) * np.minimum(f * cos ** .5 / dist / PX, 1.3) * min(sh / 500, 1.6) ** .5
        if (w > .05).mean() < (.02 if PX > 100 else .002): continue
        c = cv2.remap(im, uv[..., 0], uv[..., 1], cv2.INTER_AREA if 0 else cv2.INTER_CUBIC).astype(np.float32); layers.append((float(w.mean()), n, w.astype(np.float32), c))
    layers.sort(key=lambda a: -a[0]); layers = layers[:22 if PX > 100 else 70]
    for _, n, w, c in layers:
        if used:
            o = (w > .08) & (den[..., 0] > 0)
            if o.sum() > 2000: c = c * np.clip(np.median((num / np.maximum(den, 1e-6))[o], 0) / np.maximum(np.median(c[o], 0), 1), .4, 2.5)
        q = (w ** 7)[..., None] * 1e4; num += c * q; den += q; used += 1
    out = num / np.maximum(den, 1e-9); a = (den[..., 0] > 1e-9); os.makedirs(ROOT / 'build/orto', exist_ok=True)
    cv2.imwrite(str(ROOT / f'build/orto/{name}.png'), np.dstack([np.clip(out, 0, 255), a * 255]).astype(np.uint8)); json.dump(dict(u0=u0, u1=u1, v0=v0, v1=v1, px=PX, klatki=[l[1] for l in layers]), open(ROOT / f'build/orto/{name}.json', 'w'))
    print(name, W, H, 'klatek', used, 'pokrycie', a.mean().round(2))


if __name__ == '__main__':
    for n in sys.argv[1:] or [*PL, *POW]: orto(n)
