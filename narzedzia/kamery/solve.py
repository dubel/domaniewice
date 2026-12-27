"""Wspólne dopasowanie parametrów domu i kamer do ręcznych punktów 2D (punkty2d.json).

Kamera: obrót (Rodrigues), położenie, ogniskowa [px], środek obrazu w środku kadru, bez dystorsji.
Wynik: build/kamery/wynik.json + nałożenia krawędzi modelu na kadry (build/kamery/*.jpg).
Użycie: .venv/bin/python narzedzia/kamery/solve.py [--fix L=8] [--geo]
"""
import json, sys, os
import numpy as np, cv2
from scipy.optimize import least_squares

sys.path.insert(0, os.path.dirname(__file__))
from model import P0, points

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'build', 'kamery')
W, H = 1920, 1080
FMIN = 1350.0   # Sony HDR, najszerszy kąt ~26 mm ekw. (ok. 69°) → f ≥ ~1400 px; z zapasem

obs = json.load(open(os.path.join(os.path.dirname(__file__), 'punkty2d.json')))
obs = {k: v for k, v in obs.items() if not k.startswith('_')}
fixed = {'L': 8.0}
ONLY = None
WARM = '--warm' in sys.argv
for a in sys.argv[1:]:
    if a.startswith('L='): fixed['L'] = float(a[2:])
    if a.startswith('--only='): ONLY = a[7:].split(',')
    if a == '--sym': fixed['SYM'] = 1
if ONLY: obs = {k: v for k, v in obs.items() if k in ONLY}
PREV = None
if WARM and os.path.exists(os.path.join(OUT, 'wynik.json')):
    PREV = json.load(open(os.path.join(OUT, 'wynik.json')))

# parametry, które da się wyznaczyć z obserwowanych punktów
used = set()
for fr in obs.values():
    for n in fr:
        used.update(n[2:].split('-') if n.startswith('L:') else [n])
probe = points(P0)
free = []
for k in P0:
    if k in fixed: continue
    p2 = dict(P0); p2[k] += 0.37
    q2 = points(p2)
    if any(not np.allclose(q2[n], probe[n]) for n in used if n in probe):
        free.append(k)
frames = sorted(obs)
# niepewność priorów [m] (1 sigma kosztuje jak 5 px)
SIG = {'ox': 0.15, 'oy': 0.15, 'Cw': 0.15, 'Cd': 0.15, 'A': 1.5, 'Hb': 0.5, 'Hr': 0.6, 'Ch': 0.6, 'xr': 0.6, 'Ccx': 0.6, 'He': 0.4}


def unpack(x):
    p = dict(P0); p.update(fixed)
    for i, k in enumerate(free): p[k] = x[i]
    cams = {}
    o = len(free)
    for j, fr in enumerate(frames):
        c = x[o + NC * j: o + NC * j + NC]
        cams[fr] = (c[:3], c[3:6], np.exp(c[6]), c[7])
    return p, cams


NC = 8   # obrót 3, położenie 3, log f, k1 (dystorsja radialna, korekta obserwacji)


def undist(u, k):
    d = np.asarray(u, float) - (W / 2, H / 2)
    return (W / 2, H / 2) + d * (1 + k * (d ** 2).sum(-1, keepdims=True) / 1e6)


def project(X, rv, tv, f, k=0.0):
    R, _ = cv2.Rodrigues(np.asarray(rv, float))
    Xc = X @ R.T + tv
    return np.stack([f * Xc[:, 0] / Xc[:, 2] + W / 2, f * Xc[:, 1] / Xc[:, 2] + H / 2], 1), Xc[:, 2]


def frame_res(fr, q, cam):
    r = []
    if True:
        cams = {fr: cam}
        names = [n for n in obs[fr] if n in q]
        X = np.array([q[n] for n in names]); u = undist([obs[fr][n] for n in names], cams[fr][3])
        uv, z = project(X, *cams[fr])
        r.append((uv - u).ravel())
        r.append(np.minimum(z, 0) * 100)   # przed kamerą
        for n, pts in obs[fr].items():      # linie: odległość punktów od rzutu krawędzi modelu
            if not n.startswith('L:'): continue
            a, b = n[2:].split('-')
            ab, _ = project(np.array([q[a], q[b]]), *cams[fr])
            d = ab[1] - ab[0]; nrm = np.array([-d[1], d[0]]) / (np.hypot(*d) + 1e-9)
            r.append((undist(pts, cams[fr][3]) - ab[0]) @ nrm)
        r.append([(np.log(cams[fr][2]) - np.log(1700)) / 0.35 * 5.0])   # słaby prior ogniskowej
        r.append([min(0.0, np.log(cams[fr][2] / FMIN)) * 300])
        r.append([cams[fr][3] / 0.04 * 5.0])        # kamera nie jest szersza niż ok. 69° poziomo
    return r


def residuals(x):
    p, cams = unpack(x)
    q = points(p)
    r = []
    for fr in frames:
        r += frame_res(fr, q, cams[fr])
    # słabe priory geometrii (żeby nieobserwowane kierunki nie uciekały)
    for k in free:
        r.append([(p[k] - P0[k]) / SIG.get(k, 1.5) * 5.0])
    return np.concatenate(r)


def init_cam(fr, p):
    q = points(p)
    names = [n for n in obs[fr] if n in q]
    X = np.array([q[n] for n in names]); u = np.array([obs[fr][n] for n in names], float)
    best = None
    for f in (900, 1200, 1500, 1900, 2500, 3200, 4200):
        K = np.array([[f, 0, W / 2], [0, f, H / 2], [0, 0, 1]])
        ok, rv, tv = cv2.solvePnP(X, u, K, None, flags=cv2.SOLVEPNP_SQPNP)
        if not ok: continue
        uv, z = project(X, rv.ravel(), tv.ravel(), f)
        e = np.sqrt(((uv - u) ** 2).sum(1)).mean() + (1e6 if (z < 0).any() else 0)
        if best is None or e < best[0]: best = (e, rv.ravel(), tv.ravel(), f)
    c0 = np.concatenate([best[1], best[2], [np.log(best[3]), 0.0]])
    fun = lambda c: np.concatenate(frame_res(fr, q, (c[:3], c[3:6], np.exp(c[6]), c[7])))
    c = least_squares(fun, c0, loss='soft_l1', f_scale=8.0).x
    return c[:3], c[3:6], c[6:8]


EDGES = [('CSW', 'CNW'), ('CSW', 'CSWt'), ('CNW', 'CNWt'), ('CSWt', 'CNWt'), ('ESW', 'ENW'), ('ESW', 'RS'),
         ('ENW', 'RN'), ('RS', 'RN'), ('CSW', 'CSE'), ('CSE', 'GSE'), ('RS', 'ESE'),
         ('DTL', 'DTR'), ('DTL', 'DBL'), ('DTR', 'DBR'),
         ('KFL', 'KFR'), ('KFR', 'KBR'), ('KBR', 'KBL'), ('KBL', 'KFL')]
for i in (1, 2, 3):
    EDGES += [(f'W{i}TL', f'W{i}TR'), (f'W{i}TR', f'W{i}BR'), (f'W{i}BR', f'W{i}BL'), (f'W{i}BL', f'W{i}TL')]


def overlay(fr, p, cam, path):
    img = cv2.imread(os.path.join(ROOT, 'build', 'kadry', fr + '.jpg'))
    q = points(p)
    for a, b in EDGES:
        uv, z = project(np.array([q[a], q[b]]), *cam)
        if (z > 0.1).all():
            cv2.line(img, tuple(int(v) for v in uv[0]), tuple(int(v) for v in uv[1]), (0, 255, 255), 2, cv2.LINE_AA)
    errs = []
    for n, pts in obs[fr].items():
        if not n.startswith('L:'): continue
        for u in pts: cv2.drawMarker(img, (int(u[0]), int(u[1])), (255, 128, 0), cv2.MARKER_CROSS, 14, 2)
    for n, u in obs[fr].items():
        if n not in q: continue
        u = undist(u, cam[3])
        uv, _ = project(q[n][None], *cam)
        e = float(np.hypot(*(uv[0] - u))); errs.append(e)
        cv2.circle(img, (int(u[0]), int(u[1])), 7, (0, 0, 255), 2)
        cv2.line(img, (int(u[0]), int(u[1])), (int(uv[0, 0]), int(uv[0, 1])), (255, 0, 255), 2)
        cv2.putText(img, f'{n} {e:.0f}', (int(u[0]) + 8, int(u[1]) - 8), 0, 0.6, (0, 0, 255), 2)
    cv2.putText(img, f'{fr} f={cam[2]:.0f}px  sr.{np.mean(errs):.1f} max {np.max(errs):.1f} px', (20, 50), 0, 1.1, (0, 255, 0), 3)
    cv2.imwrite(path, img, [cv2.IMWRITE_JPEG_QUALITY, 88])
    return errs


def main():
    os.makedirs(OUT, exist_ok=True)
    p = dict(P0); p.update(fixed)
    if PREV: p.update({k: v for k, v in PREV['param'].items() if k not in fixed})
    x0 = [p[k] for k in free]
    for fr in frames:
        if PREV and fr in PREV['kamery']:
            c = PREV['kamery'][fr]; x0 += list(c['rvec']) + list(c['tvec']) + [np.log(c['f']), c.get('k1', 0.0)]
        else:
            x0 += list(np.concatenate(init_cam(fr, p)))
    x0 = np.array(x0, float)
    res = least_squares(residuals, x0, loss='soft_l1', f_scale=8.0, max_nfev=4000)
    # druga runda: ponowne zainicjowanie kamer z dopasowanego modelu
    p, cams = unpack(res.x)
    x1 = [p[k] for k in free]
    for fr in frames:
        x1 += list(np.concatenate([cams[fr][0], cams[fr][1], [np.log(cams[fr][2]), cams[fr][3]]]))
    res = least_squares(residuals, np.array(x1), loss='soft_l1', f_scale=8.0, max_nfev=4000)
    p, cams = unpack(res.x)
    out = {'param': {k: round(float(p[k]), 4) for k in P0}, 'free': free, 'kamery': {}}
    allerr = []
    for fr in frames:
        rv, tv, f, k1 = cams[fr]
        R, _ = cv2.Rodrigues(rv)
        C = -R.T @ tv
        e = overlay(fr, p, cams[fr], os.path.join(OUT, fr + '.jpg'))
        allerr += e
        out['kamery'][fr] = {'rvec': rv.tolist(), 'tvec': tv.tolist(), 'f': float(f), 'k1': float(k1), 'C': C.tolist(),
                             'blad_sr': float(np.mean(e)), 'blad_max': float(np.max(e)), 'n': len(e)}
        print(f'{fr}: f={f:6.0f} k1={k1:+.3f} C=({C[0]:6.2f},{C[1]:6.2f},{C[2]:5.2f})  błąd śr {np.mean(e):5.1f} max {np.max(e):5.1f} px  n={len(e)}')
    print('param:', {k: round(float(p[k]), 3) for k in free})
    print(f'wszystkie: śr {np.mean(allerr):.1f} px, mediana {np.median(allerr):.1f}, max {np.max(allerr):.1f}')
    json.dump(out, open(os.path.join(OUT, 'wynik.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
