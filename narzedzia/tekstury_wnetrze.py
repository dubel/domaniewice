"""Tekstury wnętrza rysowane wg wzorów odczytanych z klatek (chodnik: build/orto/wn_dywan.png). tekstury_wnetrze.py [nazwy] → build/tekstury"""
import os, sys
ARG = sys.argv[1:]; sys.argv = [sys.argv[0], '_nic']; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tekstury import cv2, fbm, load, normal_from_height, np, s2l, save  # noqa: E402
L = lambda *s: s2l(np.array(s, np.float32) / 255).astype(np.float32)
g = np.random.default_rng(5); mix = lambda a, b, m: a * (1 - m[..., None]) + b * m[..., None]


def chodnik():
    """1,35×2,70 m; raport 0,176×0,252 m: gwiazdy z łukami, owale kreskowane i puste, krzyże z kreskami, rząd choinek przy końcach."""
    W, H, S = 1024, 2048, 2; k = W / 1.35 * S; m = np.zeros((H * S, W * S), np.float32); a, r = .088 * k, .063 * k; P = lambda x, y: (int(round(x)), int(round(y))); lw = lambda mm: max(1, int(round(mm / 1000 * k)))
    x0, x1, y0, y1 = .135 * k, W * S - .135 * k, .20 * k, H * S - .20 * k; nx = int((x1 - x0) / a); xs = x0 + ((x1 - x0) - nx * a) / 2 + np.arange(nx + 1) * a; ny = int((y1 - y0) / r)
    for x in xs: cv2.line(m, P(x, y0), P(x, y0 + ny * r), .8, lw(6))
    for j in range(ny + 1):
        y = y0 + j * r; t = j % 4
        for i, x in enumerate(xs):
            c = x + a / 2; ost = i == nx
            if j in (0, ny): cv2.ellipse(m, P(c, y), P(.036 * k, .021 * k), 0, 0, 360, 1, -1) if not ost else None; continue
            if t == 0:
                cv2.fillPoly(m, [np.array([P(x + s * .017 * k * np.cos(q), y + s * .020 * k * np.sin(q)) for q, s in zip(np.arange(8) * np.pi / 4, (1, .5) * 4)])], 1)
                if not ost:
                    for s in (-1, 1): cv2.ellipse(m, P(c + s * .030 * k, y), P(.022 * k, .024 * k), 0, *((95, 265) if s > 0 else (-85, 85)), 1, lw(6))
            elif t == 2:
                cv2.rectangle(m, P(x - .013 * k, y - .013 * k), P(x + .013 * k, y + .013 * k), 1, -1); cv2.line(m, P(x - .018 * k, y), P(x + .018 * k, y), 1, lw(8))
                if not ost:
                    cv2.line(m, P(x + .02 * k, y), P(x + .068 * k, y), .8, lw(4))
                    for d in np.linspace(.024, .064, 6): cv2.line(m, P(x + d * k, y - .014 * k), P(x + d * k, y + .014 * k), .85, lw(3.6))
            elif not ost:
                if (i + (t == 3)) % 2: cv2.ellipse(m, P(c, y), P(.034 * k, .021 * k), 0, 0, 360, 1, lw(6))
                else:
                    for d in np.linspace(-.030, .030, 9): h = .024 * np.sqrt(1 - (d / .036) ** 2); cv2.line(m, P(c + d * k, y - h * k), P(c + d * k, y + h * k), .8, lw(3.4))
    for yy, s in ((y0, -1), (y0 + ny * r, 1)):       # choinki przy końcach
        for i, x in enumerate(xs[:-1]):
            c = x + a / 2; cv2.line(m, P(c, yy), P(c, yy + s * .085 * k), 1, lw(5)); cv2.circle(m, P(c, yy + s * .092 * k), lw(12), 1, -1)
            for q in range(4): w = (.034 - .006 * q) * k; h = yy + s * (.030 + .015 * q) * k; [cv2.line(m, P(c, h), P(c + z * w, h + s * .008 * k), 1, lw(5)) for z in (-1, 1)]
    q = .075 * k; n = 26; bx = [(q + (W * S - 2 * q) * i / 13, q + (i % 2) * .008 * k) for i in range(14)]; by = [(q + (i % 2) * .008 * k, q + (H * S - 2 * q) * i / n) for i in range(n + 1)]   # zygzak z koralikami
    for pts in (bx, [(x, H * S - y) for x, y in bx], by, [(W * S - x, y) for x, y in by]):
        for p, z in zip(pts, pts[1:]): cv2.line(m, P(*p), P(*z), .7, lw(4))
        for p in pts: cv2.circle(m, P(*p), lw(5), .9, -1)
    m = cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA); f = fbm(H, W, 6, 6, 3); sz = g.normal(0, 1, (H, W)).astype(np.float32); spl = (np.sin(np.arange(H) * np.pi / 1.5)[:, None] * .5 + .5) * .12
    m = np.clip(m * (.62 + .7 * f) + .05 * sz * (m > .05), 0, 1); zie = mix(L(66, 78, 62), L(58, 58, 50), np.clip((f - .4) * 3, 0, 1)); im = mix(zie, L(150, 128, 98), m) * (.82 + .3 * fbm(H, W, 5, 3, 9) + .05 * sz - spl)[..., None]
    save('chodnik', im, normal_from_height(cv2.GaussianBlur(m * .5 + sz * .35, (0, 0), .8), 1.6), np.full((H, W), .95))


def narzuta():
    """1,9×0,95 m: żakard szaro-kremowy, medaliony i postrzępione zygzaki, prążki osnowy."""
    W, H = 2048, 1024; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); u = np.abs(((xx / W * 1.9 + .2375) % .475) - .2375); v = np.abs(((yy / H * .95 + .2375) % .475) - .2375); v2 = np.abs(((yy / H * .95) % .475) - .2375)
    w = .012 * np.sin(u * 160) + .009 * np.sin(v * 240 + 1); r = np.hypot(u / 1.25, v) + w * .7; a = np.arctan2(v, u + 1e-4)
    f = np.where(r < .165, np.sin(r * 118 + 1.3 * np.cos(6 * a)), np.sin((np.abs(u - .2375) * .8 + v2 * 1.25) * 62 + 2.2 * np.sin(u * 70) * np.sin(v * 55))); m = 1 / (1 + np.exp(-f * 7)); pr = np.sin(xx * 2 * np.pi / 6.1 + .6 * np.sin(yy * .02)) * .5 + .5
    m = np.clip(m * .85 + (pr - .5) * .45 * (1 - np.abs(2 * m - 1) * .3), 0, 1); im = mix(L(196, 194, 186), L(74, 72, 74), m) * (.85 + .3 * fbm(H, W, 5, 5, 2))[..., None]; save('narzuta', im, normal_from_height(pr * .6 + g.random((H, W)).astype(np.float32) * .3, 1.0), np.full((H, W), .92))


def pasy_zielone():
    S = 1024; x = np.arange(S) / S; im = np.zeros((S, S, 3), np.float32); kol = [L(150, 150, 92), L(98, 122, 62), L(176, 168, 118), L(120, 132, 72), L(160, 158, 104), L(86, 108, 58)]; e = np.cumsum([0, .10, .035, .05, .02, .09, .04, .12, .03, .06, .05, .11, .025, .07, .04, .16])
    for i, (p, q) in enumerate(zip(e, e[1:])): im[:, (x >= p) & (x < q)] = kol[i * 7 % 6]
    n = g.random((S, S)).astype(np.float32); spl = np.sin(np.arange(S) * np.pi / 2.5)[:, None] * .5 + .5; im = cv2.GaussianBlur(im, (0, 0), 1.2) * (.78 + .16 * n + .12 * spl + .2 * (fbm(S, S, 4, 4, 8) - .5))[..., None]; save('pasy_zielone', im, normal_from_height(cv2.GaussianBlur(n, (0, 0), 1) + spl * .4, 1.2), np.full((S, S), .93))


def mata():
    """Tkanina na ścianie przy łóżku: brąz z ciemnymi przerywanymi pasami, 1,7×0,55 m."""
    W, H = 2048, 1024; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); y = yy / H * 26; p = np.exp(-((y % 1 - .5) / .16) ** 2) * (.55 + .45 * np.sign(np.sin(xx * 2 * np.pi / 42 + np.floor(y) * 1.1))); n = g.random((H, W)).astype(np.float32); os_ = np.sin(xx * 2 * np.pi / 9) * .5 + .5
    im = mix(L(128, 96, 80), L(52, 42, 38), np.clip(p, 0, 1) * .85) * (.72 + .2 * n + .14 * os_ + .35 * (fbm(H, W, 4, 5, 6) - .5))[..., None]; save('mata', im, normal_from_height(p * .8 + os_ * .5 + n * .3, 1.4), np.full((H, W), .95))


def _forn(kol, ct=1.0, H=1024, W=2048):
    """Fornir: długie słoje (szum rozciągnięty wzdłuż u), pory i lekkie falowanie; bez łączeń desek."""
    r = np.random.default_rng(31); w = np.zeros((H, W), np.float32)
    for kw, kh, k in ((3, 14, .5), (5, 60, .35), (10, 240, .3), (40, H, .22)): w += k * cv2.resize(r.random((kh, kw)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); w = cv2.remap(w, xx, np.clip(yy + 26 * (fbm(H, W, 3, 2, 17) - .5) * 2, 0, H - 1), cv2.INTER_LINEAR); w = (w - w.mean()) / w.std()
    pory = (cv2.resize(r.random((H, W // 24)).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR) > .93).astype(np.float32)
    l = np.clip(1 + .17 * ct * w - .16 * ct * pory, .3, 1.8); return (l[..., None] ** np.array([.85, 1.0, 1.12], np.float32) * kol).astype(np.float32)


def orzech():
    a = _forn(L(88, 60, 50), .55); H, W = a.shape[:2]; save('orzech', a, normal_from_height(a.mean(2) * 6, .4), np.full((H, W), .38)); b = _forn(L(146, 96, 68), .45); save('meblowe', b, normal_from_height(b.mean(2) * 6, .3), np.full((H, W), .33))


def jodelka():
    """Fornir szafy: dwa pasy ukośnych listków zbiegające się w dół; pole 0,5×0,5 m, powtarzalne w pionie."""
    S = 1024; a = _forn(L(126, 88, 72), .6); yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); u = np.abs(xx / S - .5); t = yy / S - (.5 - u) * 1.05 * 1.0; b = np.floor(t * 5); fr = t * 5 - b; h = lambda k: np.modf(np.abs(np.sin(k % 5 * 12.9898 + (xx > S / 2) * 4.1)) * 43758.5)[0]
    s = (xx - S / 2) * np.where(xx > S / 2, 1, -1) * .69 + yy * -.72 * -1; p = (xx - S / 2) * np.where(xx > S / 2, -.72, .72) + yy * .69; A = cv2.remap(a, ((s + h(b) * 900) % 2047).astype(np.float32), ((p * .55 + h(b + .3) * 300) % (a.shape[0] - 1)).astype(np.float32), cv2.INTER_LINEAR)
    j = .90 + .20 * h(b + .7); im = A * j[..., None] * (1 - .35 * np.exp(-(np.minimum(fr, 1 - fr) / .012) ** 2) - .3 * np.exp(-(u / .003) ** 2))[..., None]; save('jodelka', im, None, np.full((S, S), .32))


def plamy():
    """Odpryski i przebarwienia tapety na prawo od obrazu: niebieskawe i brązowe plamki, alfa = zasięg."""
    H, W = 1024, 1024; f = fbm(H, W, 6, 9, 41); q = fbm(H, W, 6, 48, 43); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32) / H; pas = np.exp(-((xx - .78 + .62 * yy) / .17) ** 2) * np.exp(-((yy - .42) / .36) ** 4)
    a = np.clip((q + .55 * (f - .5) - .74 + .20 * pas) * 9, 0, 1) * pas ** .5; im = mix(L(98, 116, 112), L(104, 86, 62), np.clip((fbm(H, W, 4, 12, 47) - .5) * 9 + .5, 0, 1)); im = mix(im, L(150, 150, 130), np.clip((q - .66) * 14, 0, 1) * .5)
    c = (np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)[..., ::-1]; cv2.imwrite(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'build', 'tekstury', 'plamy_kolor.png'), np.dstack([c, (np.clip(a, 0, 1) * 190).astype(np.uint8)]))


def pustak():
    """Nieotynkowany mur sąsiada: bloczki 50 × 25 cm, kafel 1 m."""
    S = 512; f = fbm(S, S, 6, 10, 21); q = fbm(S, S, 4, 40, 22); yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S; w = np.floor(yy * 4); u = (xx * 2 + .5 * (w % 2)) % 1; v = (yy * 4) % 1; k = np.floor((xx * 2 + .5 * (w % 2)) % 2) + 2 * w
    im = L(176, 176, 172) * (.80 + .22 * np.modf(np.sin(k * 12.9898) * 43758.5)[0] ** 2 + .35 * (f - .5) + .25 * (q - .5))[..., None]; im = mix(im, L(120, 116, 108), (np.minimum(np.minimum(u, 1 - u) * .5, np.minimum(v, 1 - v) * .25) < .007).astype(np.float32)); save('pustak', im, normal_from_height(f * 2, 1), np.full((S, S), .95))


def cerata():
    S = 1024; f = fbm(S, S, 6, 10, 4); q = fbm(S, S, 5, 24, 8); im = mix(L(206, 204, 192), L(140, 140, 126), np.clip((q - .5) * 3, 0, 1) * .5) * (.8 + .35 * f)[..., None]; save('cerata', im, normal_from_height(f * 3, 1), np.full((S, S), .35))


def kafle():
    S = 512
    for n, k, z, ro in (('kafel_bialy', L(222, 222, 212), .10, .16), ('kafel_braz', L(128, 66, 34), .55, .14)):
        f = fbm(S, S, 5, 4, 7); m = fbm(S, S, 5, 20, 9); im = np.broadcast_to(k, (S, S, 3)) * (1 + z * (f - .5) * 2 + z * .5 * (m - .5))[..., None]; br = np.clip((m - .735) * 12, 0, 1); im = mix(im, L(70, 60, 48), br * .5); save(n, im, normal_from_height(cv2.GaussianBlur(f, (0, 0), 6) * 6, .6), np.clip(ro + br * .4 + .1 * (m - .5), .05, 1))


def szklo_fakt():
    W, H = 512, 1024; n = cv2.GaussianBlur(g.normal(0, 1, (H, W)).astype(np.float32), (0, 0), sigmaX=2.2, sigmaY=14); n = n / n.std(); im = L(62, 62, 56) * (1 + .5 * np.clip(n, -1, 2))[..., None]; save('szklo_fakt', im, normal_from_height(n * .6, 1.2), np.full((H, W), .15))


def panterka():
    S = 1024; p = g.uniform(0, S, (420, 2)); yy, xx = np.mgrid[0:S:2, 0:S:2].astype(np.float32); d = np.full(xx.shape, 1e9, np.float32); e = d.copy()
    for x, y in p:
        q = np.hypot((xx - x + S / 2) % S - S / 2, (yy - y + S / 2) % S - S / 2); e = np.minimum(e, np.maximum(d, q)); d = np.minimum(d, q)
    m = np.clip((e - d) / 9 - .8, 0, 1); m = cv2.resize(m, (S, S)); im = mix(L(172, 162, 140), L(66, 54, 46), m) * (.75 + .3 * g.random((S, S)).astype(np.float32))[..., None]; save('panterka', im, normal_from_height(g.random((S, S)).astype(np.float32), 1), np.full((S, S), .95))


for f in (pustak, chodnik, narzuta, pasy_zielone, mata, orzech, jodelka, plamy, cerata, kafle, szklo_fakt, panterka):
    if not ARG or f.__name__ in ARG: f()
