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
    """Obicie wersalki (kadry t0067.4, t0097): oliwkowa żółć z cienkimi zielonymi prążkami co ok. 2,7 cm, tkany splot; kafel 0,22 m."""
    S = 1024; x = np.arange(S) / S; im = np.broadcast_to(L(152, 149, 102), (S, S, 3)).copy(); linia = np.zeros(S, np.float32)
    for k in range(8): c = (k + .5) / 8; linia = np.maximum(linia, np.clip(1.6 - np.abs(x - c) / (.008 if k % 2 else .012), 0, 1) * (.8 if k % 2 else .5))
    im = mix(im, L(84, 142, 92), np.broadcast_to(linia, (S, S))); im = mix(im, L(178, 170, 118), np.broadcast_to(np.clip(1 - np.abs((x * 8) % 1 - .02) / .06, 0, 1), (S, S)) * .5)
    n = g.random((S, S)).astype(np.float32); zeb = np.sin(np.arange(S) * 2 * np.pi * 64 / S)[None, :] * .5 + .5; spl = np.sin(np.arange(S) * 2 * np.pi * 128 / S)[:, None] * .5 + .5; f = fbm(S, S, 4, 4, 8)
    im = im * (.76 + .12 * n + .10 * spl + .10 * zeb + .16 * (f - .5))[..., None]; save('pasy_zielone', im, normal_from_height(cv2.GaussianBlur(n, (0, 0), 1) * .5 + spl * .4 + zeb * .5, 1.2), np.full((S, S), .93))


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
    b = _forn(L(134, 100, 80), .4); save('boazeria', b, normal_from_height(b.mean(2) * 6, .3), np.full((H, W), .4))


def jodelka():
    """Fornir szafy: dwa pasy ukośnych listków zbiegające się w dół; pole 0,5×0,5 m, powtarzalne w pionie."""
    S = 1024; a = _forn(L(126, 88, 72), .6); yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); u = np.abs(xx / S - .5); t = yy / S - (.5 - u) * 1.05 * 1.0; b = np.floor(t * 5); fr = t * 5 - b; h = lambda k: np.modf(np.abs(np.sin(k % 5 * 12.9898 + (xx > S / 2) * 4.1)) * 43758.5)[0]
    s = (xx - S / 2) * np.where(xx > S / 2, 1, -1) * .69 + yy * -.72 * -1; p = (xx - S / 2) * np.where(xx > S / 2, -.72, .72) + yy * .69; A = cv2.remap(a, ((s + h(b) * 900) % 2047).astype(np.float32), ((p * .55 + h(b + .3) * 300) % (a.shape[0] - 1)).astype(np.float32), cv2.INTER_LINEAR)
    j = .90 + .20 * h(b + .7); im = A * j[..., None] * (1 - .35 * np.exp(-(np.minimum(fr, 1 - fr) / .012) ** 2) - .3 * np.exp(-(u / .003) ** 2))[..., None]; save('jodelka', im, None, np.full((S, S), .32))


def plamy():
    """Odpryski i przebarwienia tapety na prawo od obrazu: niebieskawe i brązowe plamki, alfa = zasięg."""
    H, W = 1024, 1024; f = fbm(H, W, 6, 9, 41); q = fbm(H, W, 6, 48, 43); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32) / H; pas = np.exp(-((xx - .78 + .62 * yy) / .17) ** 2) * np.exp(-((yy - .42) / .36) ** 4)
    a = np.clip((q + .55 * (f - .5) - .74 + .20 * pas) * 9, 0, 1) * pas ** .5; im = mix(L(52, 72, 78), L(66, 52, 38), np.clip((fbm(H, W, 4, 12, 47) - .5) * 9 + .5, 0, 1)); im = mix(im, L(96, 104, 98), np.clip((q - .70) * 14, 0, 1) * .4)
    c = (np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)[..., ::-1]; cv2.imwrite(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'build', 'tekstury', 'plamy_kolor.png'), np.dstack([c, (np.clip(a, 0, 1) * 190).astype(np.uint8)]))


def pustak():
    """Nieotynkowany mur sąsiada: bloczki 50 × 25 cm, kafel 1 m."""
    S = 512; f = fbm(S, S, 6, 10, 21); q = fbm(S, S, 4, 40, 22); yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S; w = np.floor(yy * 4); u = (xx * 2 + .5 * (w % 2)) % 1; v = (yy * 4) % 1; k = np.floor((xx * 2 + .5 * (w % 2)) % 2) + 2 * w
    im = L(176, 176, 172) * (.80 + .22 * np.modf(np.sin(k * 12.9898) * 43758.5)[0] ** 2 + .35 * (f - .5) + .25 * (q - .5))[..., None]; im = mix(im, L(120, 116, 108), (np.minimum(np.minimum(u, 1 - u) * .5, np.minimum(v, 1 - v) * .25) < .007).astype(np.float32)); save('pustak', im, normal_from_height(f * 2, 1), np.full((S, S), .95))


def cerata():
    """Cerata na stole pod oknem (kadry t0072–t0088): kremowoszara, rozgałęzione załamania, kilka przetarć do brązowego podkładu,
    okruchy i brud w zagłębieniach, drobny tłoczony splot. Kafel 1,4 m, żeby na stole nic się nie powtarzało."""
    S = 2048; r = np.random.default_rng(171); yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); f = fbm(S, S, 6, 4, 4); q = fbm(S, S, 6, 26, 8); dr = fbm(S, S, 4, 150, 12)
    def grzbiety(baza, seed, wsp, ostr):      # linie załamań: poziomica zera szumu na zdeformowanych współrzędnych
        wx, wy = (fbm(S, S, 4, 5, seed + 1) - .5) * 420, (fbm(S, S, 4, 5, seed + 2) - .5) * 420; n = fbm(S, S, 3, baza, seed); n = cv2.remap(n, (xx * wsp + wx) % (S - 1), (yy + wy) % (S - 1), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        gy, gx = np.gradient(cv2.GaussianBlur(n, (0, 0), 3)); return np.exp(-np.abs(n - .5) / (np.hypot(gx, gy) * ostr + 1e-5))
    maska = np.clip((fbm(S, S, 3, 4, 31) - .42) * 5, 0, 1); z1 = grzbiety(6, 21, 1.0, 7) * maska; z2 = grzbiety(13, 41, 1.0, 4) * np.clip((fbm(S, S, 3, 6, 33) - .47) * 6, 0, 1); z3 = grzbiety(24, 61, .6, 3) * np.clip((fbm(S, S, 3, 7, 35) - .52) * 6, 0, 1); z = np.clip(z1 + .6 * z2 + .4 * z3, 0, 1.4)
    splot = (np.sin(xx * 2 * np.pi * 512 / S) * np.sin(yy * 2 * np.pi * 512 / S)) * .5 + .5; bok = np.clip(z - cv2.GaussianBlur(z, (0, 0), 9), -1, 1)
    im = np.broadcast_to(L(196, 194, 182), (S, S, 3)) * (.86 + .30 * f + .05 * (dr - .5) + .03 * splot)[..., None]; im = im * (1 - np.clip((q - .5) * 2.4, 0, 1)[..., None] * np.array([.10, .12, .16], np.float32))
    im = im * (1 + .22 * bok)[..., None]; im = mix(im, L(128, 118, 98), np.clip(cv2.GaussianBlur(z, (0, 0), 6) - .7 * z, 0, 1) * .9 * np.clip(q * 1.8, 0, 1))          # brud przy załamaniach
    # sprane plamy po naczyniach
    for _ in range(9):
        cx, cy, ro = r.uniform(.1, .9) * S, r.uniform(.1, .9) * S, r.uniform(45, 95); d = np.hypot(xx - cx, yy - cy) + (q - .5) * 9; im = mix(im, L(150, 138, 110), np.exp(-((d - ro) / 3.2) ** 2) * r.uniform(.12, .4) * np.clip(dr * 1.8 - .4, 0, 1))
    # przetarcia: wydłużone, z podwiniętym brzegiem
    dz = np.zeros((S, S), np.float32); wy = np.zeros_like(dz)
    for _ in range(11):
        cx, cy, a, ob = r.uniform(.08, .92) * S, r.uniform(.08, .92) * S, r.uniform(12, 46), r.uniform(0, np.pi); b = a * r.uniform(.14, .4); u = (xx - cx) * np.cos(ob) + (yy - cy) * np.sin(ob); v = -(xx - cx) * np.sin(ob) + (yy - cy) * np.cos(ob); d = np.hypot(u / a, v / b) + (dr - .5) * .9 + (q - .5) * .7
        dz = np.maximum(dz, np.clip((1 - d) * 5, 0, 1)); wy = np.maximum(wy, np.exp(-((d - 1.12) / .16) ** 2))
    im = mix(im, L(226, 222, 208), wy * .45); im = mix(im, L(98, 66, 44) * (.7 + .6 * dr[..., None]), dz)
    kr = np.zeros((S, S), np.float32)          # okruchy i muszy brud
    for _ in range(900): cv2.circle(kr, (int(r.uniform(0, S)), int(r.uniform(0, S))), int(r.choice((1, 1, 1, 2, 2, 3))), float(r.uniform(.3, 1)), -1, cv2.LINE_AA)
    im = mix(im, L(70, 54, 40), kr * np.clip(f * 2.2 - .6, .1, 1) * .8); ry = np.clip((fbm(S, S, 5, 60, 77) - .60) * 8, 0, 1)
    h = 4.5 * cv2.GaussianBlur(z, (0, 0), 1.8) + 5 * cv2.GaussianBlur(f, (0, 0), 8) + .10 * splot + .9 * wy - 1.6 * dz + .5 * kr; save('cerata', im, normal_from_height(h, 1.15), np.clip(.36 + .22 * np.clip((q - .45) * 3, 0, 1) + .12 * ry + .45 * dz + .4 * kr, 0, 1))


def koszula(nazwa='koszula', tlo=(158, 172, 192), pas=(92, 114, 150), ile=.75):
    """Koszula z wieszaka w sieni (kadr t0040.6): bawełna w cienkie prążki; kafel 0,12 m."""
    S = 768; x = np.arange(S) / S; p = np.clip(1.5 - np.abs((x * 22) % 1 - .5) / .11, 0, 1); im = mix(np.broadcast_to(L(*tlo), (S, S, 3)).copy(), L(*pas), np.broadcast_to(p, (S, S)).astype(np.float32) * ile); n = g.random((S, S)).astype(np.float32); w = np.sin(np.arange(S) * 2 * np.pi * 96 / S)[:, None] * np.sin(np.arange(S) * 2 * np.pi * 96 / S)[None, :]
    save(nazwa, im * (.86 + .1 * n + .08 * w)[..., None], normal_from_height(cv2.GaussianBlur(n, (0, 0), 1.2) + .3 * w, 1), np.full((S, S), .93))


def koszula_jasna(): koszula('koszula_jasna', (184, 190, 200), (140, 152, 176), .6)


def kafle():
    S = 512
    for n, k, z, ro in (('kafel_bialy', L(222, 222, 212), .10, .16), ('kafel_braz', L(128, 66, 34), .55, .14)):
        f = fbm(S, S, 5, 4, 7); m = fbm(S, S, 5, 20, 9); im = np.broadcast_to(k, (S, S, 3)) * (1 + z * (f - .5) * 2 + z * .5 * (m - .5))[..., None]; br = np.clip((m - .735) * 12, 0, 1); im = mix(im, L(70, 60, 48), br * .5); save(n, im, normal_from_height(cv2.GaussianBlur(f, (0, 0), 6) * 6, .6), np.clip(ro + br * .4 + .1 * (m - .5), .05, 1))


def szklo_fakt():
    W, H = 512, 1024; n = cv2.GaussianBlur(np.pad(g.normal(0, 1, (H, W)).astype(np.float32), 64, mode='wrap'), (0, 0), sigmaX=2.2, sigmaY=14)[64:-64, 64:-64]; n = n / n.std(); im = L(104, 107, 102) * (1 + .35 * np.clip(n, -1, 2))[..., None]; save('szklo_fakt', im, normal_from_height(n * .6, .5), np.full((H, W), .30))


def panterka():
    S = 1024; p = g.uniform(0, S, (420, 2)); yy, xx = np.mgrid[0:S:2, 0:S:2].astype(np.float32); d = np.full(xx.shape, 1e9, np.float32); e = d.copy()
    for x, y in p:
        q = np.hypot((xx - x + S / 2) % S - S / 2, (yy - y + S / 2) % S - S / 2); e = np.minimum(e, np.maximum(d, q)); d = np.minimum(d, q)
    m = np.clip((e - d) / 9 - .8, 0, 1); m = cv2.resize(m, (S, S)); im = mix(L(172, 162, 140), L(66, 54, 46), m) * (.75 + .3 * g.random((S, S)).astype(np.float32))[..., None]; save('panterka', im, normal_from_height(g.random((S, S)).astype(np.float32), 1), np.full((S, S), .95))


for f in (pustak, chodnik, narzuta, pasy_zielone, mata, orzech, jodelka, plamy, cerata, koszula, koszula_jasna, kafle, szklo_fakt, panterka):
    if not ARG or f.__name__ in ARG: f()
