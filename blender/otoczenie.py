"""Otoczenie: grunt działki, trawa i chwasty, drzewa przy siatce, płot, słup, gruz z tyłu, uproszczone budynki, pole.

Położenia: SfM (pnie A, B, D, słupki, słup), LiDAR 2013 (siatka, dom murowany, budynki gospodarcze) po obrocie −98,8° do układu domu.
"""
import os

import numpy as np

import bryla as B
import drzewa
from lib import ROOT, model, nrm, rot, szum2

MATERIALY = {
    'grunt': ('grunt', 1, None, .95, 0, ''), 'pole': ('pole', 4.0, None, .95, 0, ''), 'kora': ('kora', 1.3, None, .95, 0, ''), 'galezie': (None, 1, (.050, .043, .037), .9, 0, ''),
    'liscie': ('galazki', 1, None, .7, 0, 'alfa'), 'zboze': ('zboze', 1, None, .75, 0, 'alfa'), 'stodola': ('stodola', 1, None, .92, 0, ''), 'laka': ('trawa', 1.6, None, .95, 0, ''), 'brama': (None, 1, (.105, .026, .017), .55, 0, ''), 'kamien_brama': ('kamien_brama', 1, None, .9, 0, ''), 'silikat': ('silikat', 1.0, None, .95, 0, ''), 'tuja': (None, 1, (.045, .085, .035), .9, 0, ''), 'zdzbla': ('zdzblo', 1, None, .75, 0, 'dwie'), 'kielki': ('kielek', 1, None, .7, 0, 'alfa'), 'siatka': ('siatka', 1, None, .6, 0, 'alfa'), 'slup_beton': ('beton', 1.1, None, .95, 0, ''), 'gruz_beton': ('gruz_beton', .9, None, .95, 0, ''), 'slupek': ('slupek', .9, None, .95, 0, ''),
    'beczka': (None, 1, (.20, .24, .27), .5, 0, ''), 'tynk': (None, 1, (.30, .25, .20), .95, 0, ''), 'tynk_bialy': (None, 1, (.56, .56, .54), .95, 0, ''), 'pustak': ('pustak', 1, None, .95, 0, ''), 'dach_ciemny': (None, 1, (.05, .05, .055), .9, 0, ''),
    'opona': ('opona', 1, None, .85, 0, ''), 'braz': (None, 1, (.050, .030, .028), .7, 0, ''), 'okno_ciemne': (None, 1, (.03, .035, .04), .15, 0, ''), 'blacha': (None, 1, (.42, .43, .43), .5, .6, ''), 'plastik': (None, 1, (.62, .62, .60), .4, 0, ''), 'las': ('las', 1, None, 1, 0, 'alfa'),
}


X0, X1, Y0, Y1 = -14, 28, -12, 10.5   # działka z teksturą 'grunt' (narzedzia/grunt.py); od płn. i wsch. zaczyna się pole


def grunt(Z):
    nx, ny = 127, 69; x, y = np.meshgrid(np.linspace(X0, X1, nx), np.linspace(Y1, Y0, ny)); z = B.grunt(x, y) + .035 * szum2(x * .8, y * .8, 4, 1, 4) * (np.hypot(np.clip(np.abs(x - 3.7) - 3.9, 0, 9), np.clip(np.abs(y - 3.7) - 3.9, 0, 9)) > .3)
    P = np.stack([x, y, z], -1); uv = np.stack([(x - X0) / (X1 - X0), (y - Y0) / (Y1 - Y0)], -1); i = np.arange(nx * ny).reshape(ny, nx); F = np.stack([i[1:, :-1], i[1:, 1:], i[:-1, 1:], i[:-1, :-1]], -1); c = (P[:-1, :-1] + P[1:, 1:]) / 2
    k = ~((c[..., 0] > .6) & (c[..., 0] < np.where(c[..., 1] < 2.6, 6.9, 4.4)) & (c[..., 1] > .6) & (c[..., 1] < 6.9)); N = nrm(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))); N[N[..., 2] < 0] *= -1; Z._put('grunt', P, N, uv, F[k])
    # podkład pod stykiem działki z polem: siatki mają różne podziały i bez niego widać szczelinę
    for x0, x1, y0, y1 in ((X0 - 1, X0 + 1, Y0 - 1, Y1 + 1), (X1 - 1, X1 + 4, Y0 - 1, Y1 + 1), (X0, X1, Y0 - 1, Y0 + 1), (X0, X1, Y1 - 1, Y1 + 1)):
        a, b = np.meshgrid(np.linspace(x0, x1, 40), np.linspace(y0, y1, 40)); Z.siatka('ziemia', np.stack([a, b, B.grunt(np.clip(a, X0, X1), np.clip(b, Y0, Y1)) - .09], -1), na=(0, 0, 1))
    # pole dookoła (łagodnie rosnące ku północy)
    zf = lambda x, y: B.pole(x, y, szum2); g = lambda a, b, n: np.linspace(a, b, n)
    xs = np.r_[g(-430, -230, 11), g(-218, -28, 20), -20, X0, g(X0, X1, 29)[1:-1], X1, 31, 34, 38, 44, 52, 65, 80, 100, 130, 200, 260]; ys = np.r_[-220, -130, g(-90, -30, 7), -22, -16, g(Y0, Y1, 16), 12, 13.5, 15, 17, 20, 24, g(30, 270, 25), g(290, 470, 10)]
    if B.UKLAD:      # pełna okolica: pole sięga lasu, a między domami jest gęste, żeby cień budynku nie rozlewał się na 10 m
        a, b, c, d = (np.concatenate([g(*q) for q in B.UKLAD['siatka_pola'][k]]) for k in ('zachod', 'wschod', 'poludnie', 'polnoc')); xs = np.r_[a, xs[xs >= X0][:-2], b]; ys = np.r_[c, ys[(ys >= -22) & (ys <= 24)], d]
    x, y = np.meshgrid(xs, ys[::-1]); P = np.stack([x, y, zf(x, y)], -1); i = np.arange(x.size).reshape(x.shape); F = np.stack([i[1:, :-1], i[1:, 1:], i[:-1, 1:], i[:-1, :-1]], -1); cx, cy = (x[:-1, :-1] + x[:-1, 1:]) / 2, (y[:-1, :-1] + y[1:, :-1]) / 2
    # pas stacji ma własny grunt (blender/stacja.py): komórki pola pod nim odpadają, brzegowe kończą się dokładnie na jego krawędzi
    s, t = B.st_lokalne(x, y); w = (t > B.ST_PAS[2]) & (s > B.ST_PAS[0]) & (s < B.ST_PAS[1]); d = np.where(w, t - B.ST_PAS[2], 0); x, y = x + d * B.ST_S[1], y - d * B.ST_S[0]; P = np.stack([x, y, zf(x, y)], -1); pas = w[:-1, :-1] & w[1:, :-1] & w[:-1, 1:] & w[1:, 1:]
    N = np.zeros_like(P); N[..., 2] = 1; poza = ~((cx > X0) & (cx < X1) & (cy > Y0) & (cy < Y1)) & ~pas; laka = (cx > X1) & (cx < 100) & (cy < 7.5) & (cy > -22)   # za bramą: łąka i zarośla, dalej pole
    dz = np.zeros_like(laka)
    for b in B.UKLAD['budynki'] if B.UKLAD else (): dz |= (np.maximum(np.abs(cx - b['x']), np.abs(cy - b['y'])) < 24) & poza & ~laka      # koło domów trawa, nie ozimina
    if B.UKLAD: Z._put('st_trawa', P, N, P[..., :2] / 1.6, F[dz])
    Z._put('pole', P, N, P[..., :2] / 4, F[poza & ~laka & ~dz]); Z._put('laka', P, N, P[..., :2] / 1.6, F[poza & laka])
    # ścieżka od bramy w pole: dwie koleiny
    t = np.linspace(0, 1, 40)[None]; sx = X1 + t * 70; sy = -4.9 - 1.6 * np.sin(t * 2.6) + 2.0 * t ** 2
    for d in (-.75, .75): w = np.linspace(-.24, .24, 3)[:, None]; a, b = np.broadcast_arrays(sx, sy + d + w); Z.siatka('ziemia', np.stack([a, b, zf(a, b) + .02], -1), na=(0, 0, 1))


def maski(): m = np.load(ROOT + '/build/grunt_maski.npz'); X0, X1, Y0, Y1 = m['zakres']; return lambda n, x, y: m[n][np.clip(((Y1 - y) / (Y1 - Y0) * m[n].shape[0]).astype(int), 0, m[n].shape[0] - 1), np.clip(((x - X0) / (X1 - X0) * m[n].shape[1]).astype(int), 0, m[n].shape[1] - 1)] / 255.


def rosliny(Z):
    g = np.random.default_rng(9); M = maski()
    def zdz(x, y, h, w, gi, uv0):   # źdźbło: 2 czworokąty zwężane
        n = len(x); a = g.uniform(0, 6.28, n); s = np.stack([np.cos(a), np.sin(a), 0 * a], 1) * w[:, None]; b = a + g.uniform(-1, 1, n) + 1.57; d = np.stack([np.cos(b), np.sin(b), 0 * a], 1) * (gi * h)[:, None]; p = np.stack([x, y, B.grunt(x, y) - .012], 1); H = np.array([0, 0, 1.0]) * h[:, None]
        V = np.stack([p - s, p + s, p + d * .3 + H * .6 - s * .7, p + d * .3 + H * .6 + s * .7, p + d + H - s * .08, p + d + H + s * .08], 1); N = nrm(np.cross(s, d * .3 + H * .6)); N = nrm(N + (0, 0, .9))[:, None].repeat(6, 1); u = np.broadcast_to(uv0[:, None], (n, 6)); v = np.broadcast_to(np.array([0, 0, .6, .6, 1, 1.0]) * .96 + .02, (n, 6))
        i = np.arange(n * 6).reshape(n, 6); Z._put('zdzbla', V, N, np.stack([u, v], -1), np.concatenate([i[:, [0, 1, 3, 2]], i[:, [2, 3, 5, 4]]]))
    # trawa: kępkami, najgęściej przy brzegach trawnika i podjazdu
    for nm, n, hh, box in (('trawnik', 130000, .085, (-9, 9, -6.5, 5.2)), ('pas', 14000, .16, (-13, 27.6, 8.6, 10.4)), ('suche', 17000, .085, (9, 21, -.5, 9.5)), ('tyl', 52000, .10, (13, 27.8, -10, 9.2)), ('zar', 7000, .05, (8, 16, -3, 4.6))):
        cx, cy = g.uniform(box[0], box[1], n // 6), g.uniform(box[2], box[3], n // 6); x, y = np.repeat(cx, 6) + g.normal(0, .035, n // 6 * 6), np.repeat(cy, 6) + g.normal(0, .035, n // 6 * 6); p = M(nm, x, y) * (np.clip(1.5 - .11 * np.hypot(x + 1, y + 1), .18, 1) if nm != 'tyl' else np.clip(1.35 - .10 * np.hypot(x - 19, y + 3), .2, 1)); k = g.random(len(x)) < p; k &= ~((x > -.15) & (x < 7.5) & (y > -.15) & (y < 7.6)); x, y = x[k], y[k]
        zdz(x, y, hh * g.uniform(.4, 1.5, len(x)), g.uniform(.0022, .0052, len(x)), g.uniform(.1, .9, len(x)), np.clip((g.normal(.62, .14, len(x)) if nm == 'suche' else g.normal(.25, .12, len(x))), .02, .98))
    # zboże za siatką: rzędy co 12,5 cm z półmetrowych kart, coraz niższe w głąb pola, aż przejmie je tekstura
    for r in range(48):
        x = np.arange(-14, 27.6, .47) + g.uniform(0, .47); n = len(x); y = 9.84 + r * .125 + g.normal(0, .012, n); h = .22 * (1 - .75 * (r / 48) ** 2) * g.uniform(.82, 1.15, n); a = g.normal(0, .16, n); G = drzewa.Geo(); k = g.uniform(0, 1, n)
        U = np.stack([np.cos(a), np.sin(a), 0 * a], 1) * .25; W = np.stack([g.normal(0, .08, n), g.normal(-.10, .14, n), np.ones(n)], 1) * h[:, None]; G.quads(np.stack([x, y, B.grunt(x, np.clip(y, -8, 14)) + .015], 1), U, W); UV = np.concatenate(G.UV).reshape(n, 4, 2); UV[..., 0] += k[:, None]; Z._put('zboze', np.concatenate(G.V), nrm(np.concatenate(G.N) * .15 + (0, 0, 1)), UV, np.concatenate(G.F))
    # młode chwasty (podagrycznik) przed frontem: karty z listkami
    n = 11000; x, y = g.uniform(-4.4, -.15, n), g.uniform(.2, 6.8, n); k = (M('chwast', x, y) > .35) & (szum2(x * 2.2, y * 2.2, 8, 1, 3) > -.12); x, y = x[k], y[k]; n = len(x); h = g.uniform(.018, .050, n); a = g.uniform(0, 6.28, n)
    for da in (0, 1.9): U = np.stack([np.cos(a + da), np.sin(a + da), 0 * a], 1) * h[:, None] * .75; W = np.stack([g.normal(0, .35, n), g.normal(0, .35, n), np.ones(n)], 1) * h[:, None]; G = drzewa.Geo(); G.quads(np.stack([x, y, B.grunt(x, y) - .006], 1), U, W); Z._put('kielki', np.concatenate(G.V), nrm(np.concatenate(G.N) * .3 + (0, 0, 1)), np.concatenate(G.UV), np.concatenate(G.F))
    # drobny gruz i kamienie przy ścianie
    for _ in range(160): x, y = (g.uniform(-1.6, -.06), g.uniform(-.6, 7.2)) if g.random() < .6 else (g.uniform(.2, 7.0), g.uniform(-.55, -.08)); r = g.gamma(2, .012) + .008; z = float(B.grunt(x, y)); Z.box('slup_beton' if g.random() < .8 else 'cegla', (x - r, y - r * 1.2, z - r * .5), (x + r, y + r * 1.2, z + r * .6), faza=r * .5, R=rot(g.normal(0, 1, 3), g.uniform(0, 90)))


def rosnace(Z):
    nr = iter(range(99))
    def dod(P, kora='kora'):   # każde drzewo w osobnej strefie: poza kadrem nie jest rysowane
        s0, Z.strefa = Z.strefa, f'drzewo{next(nr)}'
        for G, m in zip(P, (kora, 'galezie', 'liscie')):
            if G.n: V, N, UV, F = np.concatenate(G.V), np.concatenate(G.N), np.concatenate(G.UV), np.concatenate(G.F); Z._put(m, V, N, UV, F)
        Z.strefa = s0
    gz = lambda x, y: float(B.grunt(x, y)); D = drzewa.drzewo
    dod(D('lipa', 5, (-2.25, 7.02, gz(-2.25, 7.0)), r=.44, h=19, lean=(.05, .02), blizniak=(-.40, .22, -.05, .03, .84), min_z=2.6, podstawa=1.2))       # A: podwójny
    dod(D('lipa', 8, (-5.20, 6.62, gz(-5.2, 6.6)), r=.36, h=17, lean=(.16, .01), min_z=3.2, podstawa=.75)); dod(D('lipa', 12, (-6.45, 8.85, gz(-6.45, 8.85)), r=.36, h=15, lean=(-.20, .0), min_z=3, gest=.8, podstawa=.6))
    dod(D('lipa', 21, (18.4, 1.58, gz(18.4, 1.58)), r=.52, h=18, lean=(.01, 0), min_z=3.4, gest=.85)); dod(D('klon', 33, (18.8, 9.3, gz(18.8, 9.3)), min_z=2.4, podstawa=.7)); dod(D('jablon', 3, (5.6, -6.4, gz(5.6, -6.4)), skala=1.25, gest=1.2, min_z=1.9)); dod(D('jablon', 9, (12.5, -6.0, gz(12.5, -6))))
    # wiśnie: za stodołą i nad gruzem (z pamięci domownika)
    for n, x, y, k in ((41, 28.6, .4, 1.1), (42, 29.6, 3.6, 1.0), (43, 28.9, 6.6, 1.15), (44, 14.4, 8.2, .85), (45, 10.4, 8.35, .75)): dod(D('sliwa', n, (x, y, gz(x, y)), skala=k, min_z=.9))
    # za bramą po prawej: śliwy w kwiecie, dalej gęste zarośla i wysokie drzewo przy murowanym budynku
    for n, x, y, k in ((51, 37.5, -8.6, 1.25), (52, 40.5, -9.8, 1.15), (53, 46.0, -9.6, 1.2)): dod(D('sliwa', n, (x, y, gz(x, y)), skala=k, min_z=.8))
    dod(D('lipa', 61, (32.2, -10.4, gz(32, -10)), r=.38, h=14, lean=(-.03, .02), min_z=2.2, gest=.8))
    g = np.random.default_rng(4)
    for _ in range(12): x = g.uniform(33, 66); y = g.uniform(-14.5, -10.5); dod(D('krzak', int(g.integers(99)), (x, y, gz(x, y)), skala=g.uniform(1.8, 2.7), gest=.8))


def stodola(Z):
    """Stodoła na końcu działki, na dawnym klepisku: dłuższy bok wzdłuż płotu, wrota ku domowi. Skan bez własnego gruntu (narzedzia/stodola.py)."""
    x, y = 22.95, 3.15; z = float(B.grunt(x, y)); model(Z, 'stodola', 'c', 'stodola', (x, y, z - .15), rot((0, 0, 1), 90), np.array([1.10, .84, 1.0]))
    # podwalina z polnych kamieni i ziemia nawiana na ściany: ukrywa styk z gruntem
    g = np.random.default_rng(23); a, b = 2.93, 4.62; O = []
    for t in np.arange(0, 1, .0125): p = t * 4; k = int(p); f = p - k; O.append([(-a + 2 * a * f, -b), (a, -b + 2 * b * f), (a - 2 * a * f, b), (-a, b - 2 * b * f)][k])
    O = np.array(O); n = len(O); K = np.stack([O * (1 - .10 / np.abs(O).max(1, keepdims=True)), O, O * (1 + .10 / 3.8), O * (1 + .34 / 3.8)], 0); h = np.array([.10, .085, .045, -.03])[:, None] * (1 + .5 * szum2(K[..., 0] * 2, K[..., 1] * 2, 3, 1, 3)); P = np.dstack([K[..., 0] + x, K[..., 1] + y, B.grunt(K[..., 0] + x, K[..., 1] + y) + h]); P = np.concatenate([P, P[:, :1]], 1); Z.siatka('grunt', P[::-1], uvs=np.stack([(P[::-1][..., 0] - X0) / (X1 - X0), (P[::-1][..., 1] - Y0) / (Y1 - Y0)], -1), na=(0, 0, 1))
    for _ in range(70): i = g.integers(n); q = O[i] * (1 + g.uniform(.01, .10)); r = g.gamma(3, .016) + .02; X, Y = q[0] + x, q[1] + y; zz = float(B.grunt(X, Y)); Z.box('slup_beton', (X - r, Y - r, zz - r * .4), (X + r, Y + r * 1.3, zz + r * .8), faza=r * .5, warp=lomek(g, (X, Y, zz), r), R=rot(g.normal(0, 1, 3), g.uniform(0, 60)))


def plot(Z):
    L = np.array([(-16, 9.35), (-13.4, 9.3), (-10.8, 9.22), (-8.2, 9.12), (-5.7, 8.95), (-3.2, 8.75), (-.6, 8.28), (2.0, 8.45), (4.6, 8.7), (7.2, 8.95), (9.8, 9.2), (12.4, 9.4), (15.0, 9.5), (17.6, 9.55), (20.2, 9.6)]); g = np.random.default_rng(6); T = []
    for x, y in L: z = float(B.grunt(x, y)); h = 1.12 + g.uniform(-.05, .06); k = g.normal(0, 2.2, 2); Z.box('slupek', (x - .065, y - .055, z - .2), (x + .065, y + .055, z + h), faza=.014, R=rot((1, 0, 0), k[0]) @ rot((0, 1, 0), k[1]), o=(x, y, z)); Z.rurka('rdza', [(x + .03, y, z + h - .1), (x + .03, y, z + h + .26)], .012, 5); T.append((x, y + .02, z))
    T = np.array(T)
    for a, b in zip(T, T[1:]):
        d = np.linalg.norm(b - a); n = 9; s = np.linspace(0, 1, n); P = a + (b - a) * s[:, None]; sag = -.05 * np.sin(np.pi * s); W = np.stack([P + np.stack([0 * s, 0 * s, h + sag * h], 1) for h in np.linspace(.04, 1.22, 5)]); W[..., 1] += .03 * np.sin(s * 5 + a[0]); Z.siatka('siatka', W, uvs=np.stack(np.broadcast_arrays(s[None] * d / .6, np.linspace(0, 1.2 / .6, 5)[:, None]), -1)); Z.rurka('rdza', W[-1], .0025, 3); Z.rurka('rdza', W[-1] + (0, 0, .10), .0022, 3)
    c = np.array([(x, y, float(B.grunt(x, y)) + .02) for x, y in L]); [Z.box('slupek', (min(p[0], q[0]), (p[1] + q[1]) / 2 - .05, p[2] - .2), (max(p[0], q[0]), (p[1] + q[1]) / 2 + .05, p[2] + .04), faza=.01) for p, q in zip(c, c[1:])]
    # tył działki: siatka na stalowych słupkach z górną rurą, brama między kamiennymi słupkami, dalej ten sam płot
    for T in (np.array([(20.2, 9.62), (22.8, 9.55), (24.9, 9.2), (26.1, 8.2), (26.5, 6.6), (26.5, 4.2), (26.5, 1.8), (26.5, -.6), (26.45, -2.95)]), np.array([(26.45, -6.75), (26.4, -9.2), (26.4, -11.7)])):
        T = np.column_stack([T, B.grunt(T[:, 0], T[:, 1])])
        for p in T: Z.box('braz', p + (-.025, -.025, -.2), p + (.025, .025, 1.27), faza=.004)
        for a, b in zip(T, T[1:]): d = np.linalg.norm(b - a); s = np.linspace(0, 1, 5); P = a + (b - a) * s[:, None]; W = np.stack([P + (0, 0, h) for h in (.05, .65, 1.24)]); Z.siatka('siatka', W, uvs=np.stack(np.broadcast_arrays(s[None] * d / .6, np.array([.05, .65, 1.24])[:, None] / .6), -1)); Z.rurka('braz', [a + (0, 0, 1.25), b + (0, 0, 1.25)], .021, 6); Z.rurka('braz', [a + (0, 0, .05), b + (0, 0, .05)], .008, 4)
    zb = float(B.grunt(26.4, -4.9))
    for y in (-3.17, -6.52): Z.box('kamien_brama', (26.19, y - .2, zb - .2), (26.61, y + .2, zb + 1.30)); Z.box('dach_ciemny', (26.14, y - .25, zb + 1.30), (26.66, y + .25, zb + 1.37), faza=.02)
    Z.box('slup_beton', (26.30, -6.32, zb - .2), (26.50, -3.37, zb + .06), faza=.01); n = 19
    for k in range(n): y = -3.45 - k * 2.79 / (n - 1); e = abs(k / (n - 1) * 2 - 1); Z.box('brama', (26.36, y - .038, zb + .10), (26.385, y + .038, zb + 1.17 + .07 * e), faza=.006)
    for z in (.30, .98): Z.box('brama', (26.325, -6.31, zb + z), (26.36, -3.38, zb + z + .085), faza=.006)
    for m in (-1, 1): Z.box('brama', (26.33, -4.845 - .78, zb + .64), (26.358, -4.845 + .78, zb + .72), faza=.004, R=rot((1, 0, 0), -m * 26), o=(26.34, -4.845, zb + .68)) if 0 else Z.faces('brama', [np.array([(26.327, -4.845 + m * q, zb + h) for q, h in ((1.42, .34), (.05, .92), (.05, 1.02), (1.42, .44))])[::m]])
    # rabata z tujami między stodołą a bramą
    for k in range(3):
        y = -2.55 + k * .55; x = 26.0; z = float(B.grunt(x, y)); Z.toczony('tuja', (x, y, z), [(.0, -.02), (.10, .02), (.125, .14), (.10, .32), (.05, .52), (.0, .64)], 9)
    # słup z gniazdem przy podjeździe
    x, y = -4.46, -2.83; z = float(B.grunt(x, y)); Z.box('drabina' if 0 else 'slup_beton', (x - .10, y - .085, z - .3), (x + .10, y + .085, z + 3.35), faza=.02, R=rot((0, 1, 0), 1.2)); Z.box('plastik', (x - .17, y - .06, 2.55), (x - .09, y + .06, 2.82), faza=.015); Z.rurka('guma', [(x - .12, y, 2.55), (x - .125, y - .01, 1.6), (x - .115, y + .01, .7), (x - .12, y, z)], .011, 6)


def lomek(g, c, r):
    """Losowe skrzywienie prostopadłościanu w nieregularny odłamek: przesunięcia narożników interpolowane trójliniowo."""
    d = g.normal(0, .26 * r, (2, 2, 2, 3)); c = np.array(c)
    def warp(P):
        t = np.clip((P - c) / (2 * r) + .5, 0, 1); a = np.stack([1 - t, t], -1); return P + np.einsum('...i,...j,...k,ijkc->...c', a[..., 0, :], a[..., 1, :], a[..., 2, :], d)
    return warp


def gruz(Z):
    g = np.random.default_rng(14); zf = lambda x, y: float(B.grunt(x, y))
    kop = lambda x, y: .40 * np.exp(-(((x - 11.6) / 1.2) ** 2 + ((y - 4.75) / 1.35) ** 2)) + .14 * np.exp(-(((x - 10.6) / .9) ** 2 + ((y - 7.2) / 1.0) ** 2)); x, y = np.meshgrid(np.linspace(8.9, 14.4, 22), np.linspace(2.4, 8.6, 24)); Z.siatka('zaprawa', np.stack([x, y, B.grunt(x, y) + kop(x, y) * .9 - .06 + .10 * szum2(x * 2, y * 2, 2, 1, 4)], -1), na=(0, 0, 1))
    for _ in range(900):
        x, y = g.normal(11.6, .85), g.normal(4.75, .95); r = min(g.gamma(2.0, .030) + .025, .22); c = g.random(); m = 'cegla' if c < .36 else ('tynk' if c < .55 else 'gruz_beton'); s = np.array([1, g.uniform(.5, .9), g.uniform(.3, .7)]) * r; z = zf(x, y) + kop(x, y) * .92 + r * .1; Z.box(m, (x - s[0], y - s[1], z - s[2]), (x + s[0], y + s[1], z + s[2]), uv='drewno', faza=r * .10, warp=lomek(g, (x, y, z), r), R=rot(g.normal(0, 1, 3), g.uniform(-38, 38)) @ rot((0, 0, 1), g.uniform(0, 180)))
    for x, y, l, w, h, a, t in ((10.0, 4.4, 1.1, .5, .16, 25, 12), (10.4, 6.0, .9, .7, .14, -30, 8), (12.6, 6.3, 1.7, .24, .16, 84, 3), (12.9, 7.2, 1.6, .24, .16, 93, -4)): z = zf(x, y) + kop(x, y) + .1; Z.box('gruz_beton' if l < 1.5 else 'deski', (x - l / 2, y - w / 2, z - h / 2), (x + l / 2, y + w / 2, z + h / 2), faza=.02, R=rot((0, 0, 1), a) @ rot((0, 1, 0), t))
    for i in range(3): z = zf(9.2, 6.8) + .11 + i * .23; Z.box('deski', (9.0 + .06 * i, 5.5, z - .10), (9.28 + .06 * i, 8.0 - .1 * i, z + .10), faza=.018, R=rot((0, 0, 1), 1.5 * i - 2))
    # opony i felgi przy ścianie sieni
    model(Z, 'opona', 'korpus', 'opona', (7.85, .55, zf(7.85, .55) + .083), rot((0, 0, 1), 25) @ rot((1, 0, 0), 90)); x, y = 7.75, 1.25; z = zf(x, y); Z.toczony('rdza', (x, y, z), [(.16, 0), (.195, 0), (.21, .035), (.21, .105), (.195, .14), (.16, .14), (.152, .07), (.16, 0)], 26)
    z = zf(7.85, .55) + .17; Z.toczony('rdza', (7.85, .55, z), [(.19, 0), (.215, .01), (.17, .04), (.17, .11), (.215, .14), (.20, .15), (.15, .12), (.02, .09)], 24)
    x, y = 19.6, 1.0; Z.toczony('blacha', (17.8, 4.4, zf(17.8, 4.4)), [(.02, .01), (.36, .0), (.37, .05), (.42, .33), (.445, .34), (.43, .35), (.40, .33), (.36, .20), (.02, .22)], 28)
    # cegła i deseczka na podjeździe, płyta z kratą
    Z.box('cegla', (3.55, -2.25, zf(3.6, -2.2)), (3.72, -1.98, zf(3.6, -2.2) + .14), uv='drewno', faza=.008)


def budynki(Z):
    zf = lambda x, y: float(B.grunt(np.clip(x, -14, 20), np.clip(y, -12, 14)))
    # budynek gospodarczy (płd.) z brązowymi wrotami i dachem z papy
    Z.box('tynk', (5.2, -12.5, -.7), (14.6, -8.4, 2.15)); Z.box('dach_ciemny', (4.8, -12.9, 2.15), (15.0, -8.0, 2.30), faza=.02); Z.box('braz', (6.0, -8.45, -.6), (6.9, -8.36, 1.5)); Z.box('okno_ciemne', (8.2, -8.45, .55), (9.6, -8.37, 1.35))
    # budynek z wrotami: narożniki z promieni kamery podjazd przeciętych z gruntem
    e, n = np.array([.445, -.896, 0]), np.array([.896, .445, 0]); q = lambda u, d, z: np.array([15.11, -6.29, 0]) + e * u + n * d + (0, 0, z)
    def sc(m, *P): V = np.array([q(*p) for p in P]); Z.faces(m, [V, V[::-1]])
    sc('tynk', (0, 0, -.7), (0, 0, 1.95), (6, 0, 1.95), (6, 0, -.7)); sc('tynk', (0, 4.5, -.7), (0, 4.5, 2.9), (0, 0, 1.95), (0, 0, -.7)); sc('braz', (1.95, -.03, -.5), (1.95, -.03, 1.75), (3.1, -.03, 1.75), (3.1, -.03, -.5))
    for d in (0, -.09): P = [(-1.3, -.45, 1.93 + d), (6.4, -.45, 1.93 + d), (6.4, 4.8, 3.02 + d), (-1.3, 4.8, 3.02 + d)]; sc('dach_ciemny', *P)
    sc('dach_ciemny', (-1.3, -.45, 1.84), (6.4, -.45, 1.84), (6.4, -.45, 1.93), (-1.3, -.45, 1.93)); sc('dach_ciemny', (-1.3, 4.8, 2.93), (-1.3, -.45, 1.84), (-1.3, -.45, 1.93), (-1.3, 4.8, 3.02))
    a, b = np.array([13.63, -4.56]), np.array([14.29, -5.93]); t = (b - a) / np.linalg.norm(b - a); w = np.linalg.norm(b - a); R = rot((0, 0, 1), np.degrees(np.arctan2(t[1], t[0]))); o = np.array([*a, 0])
    for k in range(9): Z.box('braz', o + (k * w / 9 + .004, -.02, -.24), o + ((k + 1) * w / 9 - .004, .02, 1.56), R=R, o=o, faza=.004)
    Z.box('blacha', o + (0, -.028, -.42), o + (w, .024, -.22), R=R, o=o)
    for zz in (.02, 1.15): Z.box('braz', o + (.45 * w, -.045, zz), o + (w, -.02, zz + .09), R=R, o=o)
    Z.toczony('beczka', (11.75, -6.38, zf(11.75, -6.38)), [(.0, .0), (.27, .0), (.30, .12), (.31, .5), (.30, .88), (.32, .90), (.32, .96), (.0, .97)], 24)
    # skrzynia/klatka przed budynkiem
    R = rot((0, 0, 1), -8); Z.box('deski', (6.1, -7.0, -.55), (8.5, -5.45, .36), uv='drewno', faza=.01, R=R); Z.box('dach_ciemny', (5.9, -7.2, .39), (8.7, -5.25, .43), R=R @ rot((1, 0, 0), 7))
    # koryto i studnia
    for a, b in (((-4.0, -4.35), (-2.3, -3.65)),): z = zf(-3, -4); Z.box('slup_beton', (a[0], a[1], z), (b[0], b[1], z + .06)); [Z.box('slup_beton', (x0, y0, z), (x1, y1, z + .42), faza=.012) for x0, y0, x1, y1 in ((a[0], a[1], b[0], a[1] + .08), (a[0], b[1] - .08, b[0], b[1]), (a[0], a[1], a[0] + .08, b[1]), (b[0] - .08, a[1], b[0], b[1]), (-3.2, a[1], -3.12, b[1]))]
    z = zf(-5, -5); Z.toczony('slup_beton', (-5.0, -4.9, z), [(.62, -.1), (.62, .52), (.60, .54), (.0, .54)], 30); Z.toczony('braz', (-5.0, -4.9, z + .54), [(.0, .05), (.66, .05), (.67, .0)][::-1], 30); Z.rurka('blacha', [(-5, -4.9, z + .5), (-5, -4.9, z + .95)], .05, 10, True); Z.rurka('rdza', [(-5.3, -4.6, z), (-5.3, -4.6, z + 1.9)], .03, 6)
    # dom murowany z LiDAR-u: kalenica wzdłuż X, szczyt ku nam, przybudówka z oknami
    c = np.array([(-17.2, -3.4), (-18.9, -14.5), (-33.2, -12.2), (-31.5, -1.2)]); o = c.mean(0); a = np.degrees(np.arctan2(*(c[0] - c[3])[::-1])); R = rot((0, 0, 1), a); l, w = 14.4, 11.2; q = lambda x, y, z: np.array([x, y, z]) @ R.T + (o[0], o[1], -.5)
    def bry(m, lo, hi): Z.box(m, np.array(lo) + (*o, -.5), np.array(hi) + (*o, -.5), R=R, o=(*o, 0))
    bry('pustak', (-l / 2 + .6, -w / 2 + .7, 0), (l / 2 - .6, w / 2 - .7, 6.4)); h0, h1 = 6.1, 10.9
    for s in (-1, 1): X = s * (l / 2 - .6); Z.faces('pustak', [np.array([q(X, -w / 2 + .7, 6.4), q(X, w / 2 - .7, 6.4), q(X, 0, 10.6)])[::s]]); 
    for s in (-1, 1): Z.faces('dach_ciemny', [np.array([q(-l / 2, s * w / 2, h0), q(l / 2, s * w / 2, h0), q(l / 2, 0, h1), q(-l / 2, 0, h1)])[::-s]]); Z.faces('dach_ciemny', [np.array([q(-l / 2, s * w / 2, h0 - .15), q(l / 2, s * w / 2, h0 - .15), q(l / 2, 0, h1 - .15), q(-l / 2, 0, h1 - .15)])[::s]])
    X = l / 2 - .6
    for y0, y1, z0, z1 in ((-2.6, -1.4, 3.6, 5.0), (.3, 2.4, 6.3, 8.0), (1.4, 2.6, 3.6, 5.0)): bry('okno_ciemne', (X - .05, y0, z0), (X + .03, y1, z1)); bry('tynk_bialy', (X - .05, y0 - .08, z0 - .1), (X + .06, y1 + .08, z0))
    for k in range(16): Z.toczony('tynk_bialy', q(X + 1.2, -2.8 + k * .36, 5.55), [(.05, 0), (.09, .2), (.05, .45), (.08, .75)], 8)
    bry('tynk_bialy', (X, -3.0, 6.3 - .85), (X + 1.3, 3.0, 6.3 - .7)); bry('tynk_bialy', (X + 1.1, -3.0, 6.32), (X + 1.3, 3.0, 6.42))
    bry('tynk', (X - .2, -4.9, 0), (X + 4.2, 4.4, 2.5)); Z.faces('dach_ciemny', [np.array([q(X, -5.2, 3.7), q(X + 4.7, -5.2, 2.55), q(X + 4.7, 4.7, 2.55), q(X, 4.7, 3.7)])]); Z.faces('dach_ciemny', [np.array([q(X + 4.7, -5.2, 2.55), q(X + 4.7, -5.2, 2.42), q(X + 4.7, 4.7, 2.42), q(X + 4.7, 4.7, 2.55)])]); Z.faces('tynk', [np.array([q(X, 4.4, 2.4), q(X + 4.2, 4.4, 2.4), q(X, 4.4, 3.55)])[::-1]])
    for y0, y1 in ((-3.4, -1.2), (1.2, 2.4)): bry('okno_ciemne', (X + 4.15, y0, .95), (X + 4.23, y1, 1.95))
    # długi murowany budynek za bramą: część z płaskim dachem i część ze szczytem ku nam
    zg = zf(24, -11); Z.box('silikat', (20.5, -17.5, zg - .3), (28.2, -11.2, zg + 3.3)); Z.box('dach_ciemny', (20.3, -17.7, zg + 3.3), (28.2, -11.0, zg + 3.42)); Z.box('silikat', (28.2, -18, zg - .3), (33.4, -11.0, zg + 3.5))
    Z.faces('silikat', [np.array([(28.2, -11.0, zg + 3.5), (33.4, -11.0, zg + 3.5), (30.8, -11.0, zg + 5.6)])[::-1]])
    for a, b in ((27.9, 30.8), (33.7, 30.8)): P = np.array([(a, -10.8, zg + 3.3), (a, -18.2, zg + 3.3), (b, -18.2, zg + 5.68), (b, -10.8, zg + 5.68)]); Z.faces('dach_ciemny', [P, P[::-1]])
    for x0, x1 in ((22.0, 22.9), (24.6, 25.4), (29.6, 30.3)): Z.box('okno_ciemne', (x0, -11.2 if x0 < 28 else -11.0, zg + 1.7), (x1, -11.16 if x0 < 28 else -10.96, zg + 2.5))
    # stare okna i płyty oparte o mur
    for x0, w, h, a in ((26.2, .9, 1.25, 14), (27.0, .9, 1.2, 17), (24.9, 1.1, .95, 20), (23.4, .7, 1.1, 24)): z = zf(x0, -10.7); o = (x0, -10.75, z); [Z.box('tynk_bialy', (x0 + p, -10.77, z + q), (x0 + r, -10.73, z + t), R=rot((1, 0, 0), a), o=o, faza=.006) for p, q, r, t in ((0, 0, .06, h), (w - .06, 0, w, h), (w / 2 - .03, 0, w / 2 + .03, h), (0, 0, w, .06), (0, h - .06, w, h))]


def horyzont(Z):
    """Ściana lasu dookoła: karty z alfą, tekstura 'las'. Ku stacji pole jest otwarte, więc dalszy pas odsuwa się
    aż za nią, a bliższy się kończy; za torami drzewa stawia blender/stacja.py."""
    a = np.linspace(0, 2 * np.pi, 241); k = np.stack([np.sin(a), np.cos(a)], -1); f = np.degrees(np.arccos(np.clip(k @ B.ST_S, -1, 1))); s_ = B.st_lokalne(*(k * 300).T)[1] < B.ST_DOM      # kąt od osi torów, strona domu
    kon = np.degrees(np.arctan2(B.ST_PAS[2] - B.ST_DOM, B.ST_PAS[1] - B.st_lokalne(0, 0)[0]))      # po stronie torów las sięga do końca pasa stacji, dalej jest otwarte pole
    dal = 210 + 200 * np.where(s_, 1 - B.wyg(f, 8, 75), f < kon + 5); blisko = 150 + (dal - 153) * (1 - B.wyg(f, 58, 92)) * s_      # bliższy pas odchodzi łagodnie w dalszy
    for R, h, w in ((blisko, 9.5, 0), (dal, 13, 1)):
        x, y = (k * R[:, None]).T; s, t = B.st_lokalne(x, y); z = B.pole(x, y, szum2) - .4; u = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]; u *= round(u[-1] / (h * 8)) / u[-1]
        i = np.flatnonzero((t < -30) & (s_ | (f < kon + 5) | (f > 92)) if w else (t < -45) & (f > np.where(s_, 58, 92)))
        for q in np.split(i, np.flatnonzero(np.diff(i) > 1) + 1):
            g = np.r_[0, np.cumsum(np.hypot(np.diff(x[q]), np.diff(y[q])))]; niski = 1 if len(q) == 241 else .25 + .75 * B.wyg(np.minimum(g, g[-1] - g), 0, 30)      # skraj lasu opada, zamiast kończyć się pionowym cięciem
            Z.siatka('las', [np.stack([x[q], y[q], z[q] + d * niski], -1) for d in (0, h)], uvs=np.stack([np.stack([u[q], np.full(len(q), .5 * w + d)], -1) for d in (.005, .495)]), na=None)


def buduj(Z): grunt(Z); rosliny(Z); rosnace(Z); stodola(Z); plot(Z); gruz(Z); budynki(Z); B.UKLAD or horyzont(Z)
