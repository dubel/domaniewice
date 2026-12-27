"""Tekstury dworu: stodoła (balans barw po przepieczeniu ze skanu), kora, atlas majowych gałązek, pole ozime, kępka zboża,
las na horyzont, kamień słupków bramy. tekstury_dwor.py [nazwy] → build/tekstury

Gałązki: naga gałązka i pojedyncze liście z atlasu lipy (Sketchfab, CC BY), złożone od nowa w stanie z 4 maja:
drobne, świeże liście, pęczki kwiatów klonu, białe kwiaty śliwy."""
import glob, os, sys
ARG = sys.argv[1:]; sys.argv = [sys.argv[0], '_nic']; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb import Glb  # noqa: E402
from tekstury import OUT, ROOT, cv2, fbm, graded, normal_from_height, np, s2l, save  # noqa: E402
L = lambda *s: s2l(np.array(s, np.float32) / 255).astype(np.float32)
g = np.random.default_rng(11); SRC = ROOT + '/build/modele/'
lin = lambda im: s2l(im[..., 2::-1].astype(np.float32) / 255).astype(np.float32)     # BGR(A) 8 bit → liniowe RGB


def barwa(c, cel, ds=.0, ct=1.0):
    """Średnia = cel, detal = stosunek do średniej; ds odbarwia, ct kontrast."""
    d = c / c.reshape(-1, 3).mean(0); l = d.mean(2, keepdims=True); return cel * np.maximum(d * (1 - ds) + l * ds, 1e-3) ** ct


def stodola():
    im = cv2.imread(SRC + 'stodola_kolor.png'); c = lin(im); k = c.sum(2) > .004; m = c[k].mean(0); c = c * (np.array([1.0, .955, .90], np.float32) * m.mean() / m) * (.105 / m.mean()); save('stodola', c, q=86)
    cv2.imwrite(OUT + '/stodola_normal.jpg', cv2.imread(SRC + 'stodola_normal.png'), [1, 90])


def kora():
    w = Glb('high_detail_elm_tree_collection.glb'); c = lin(w.obraz(0)); save('kora', barwa(c, L(66, 62, 55), .35, 1.15), w.obraz(2)[..., :3])
    im = cv2.imread(OUT + '/kora_normal.jpg'); cv2.imwrite(OUT + '/kora_normal.jpg', cv2.resize(im, (1024, 1024), interpolation=cv2.INTER_AREA), [1, 90])


def galazki():
    """2×2 kwadraty po 1024 px (ok. 1 m): lipa, klon | śliwa w kwiecie, krzew; ogonek gałązki na środku górnej krawędzi."""
    Q = 1024; im = Glb('linden_tree.glb').obraz(2); K, A = lin(im), im[..., 3].astype(np.float32) / 255; ziel = (K[..., 1] > K[..., 2] * 1.6) & (A > .5)
    # pojedyncze liście: spójne zielone plamy o rozsądnym polu
    n, et, st, _ = cv2.connectedComponentsWithStats(ziel.astype(np.uint8), connectivity=4); liscie = []
    for i in range(1, n):
        x, y, w, h, p = st[i]
        if 900 < p < 3600 and .55 < p / (w * h) and .6 < w / h < 1.7: liscie.append((K[y:y + h, x:x + w] * (et[y:y + h, x:x + w] == i)[..., None], (et[y:y + h, x:x + w] == i).astype(np.float32)))
    print('liści', len(liscie))
    def naga(lustro):
        a = A[:Q, Q:].copy(); s = int(a[:60].sum(0).argmax()); a = np.roll(a, Q // 2 - s, 1); a = cv2.GaussianBlur(cv2.dilate(a, np.ones((2, 2))), (0, 0), .7); return np.ascontiguousarray(np.clip(a * 1.5, 0, 1)[:, ::-1 if lustro else 1])
    wy = np.zeros((2 * Q, 2 * Q, 3), np.float32); wa = np.zeros((2 * Q, 2 * Q), np.float32)
    def wklej(C, W, spr, sa, x, y, kat, sk, bar):
        h, w = sa.shape; M = cv2.getRotationMatrix2D((w / 2, 2), kat, sk); r = int(max(h, w) * sk * 1.5) + 2; M[:, 2] += (r - w / 2, r - 2); s2 = cv2.warpAffine(sa, M, (2 * r, 2 * r), flags=cv2.INTER_AREA if sk < 1 else cv2.INTER_LINEAR); c2 = cv2.warpAffine(spr, M, (2 * r, 2 * r))
        x0, y0 = int(x) - r, int(y) - r; X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(Q, x0 + 2 * r), min(Q, y0 + 2 * r)
        if X1 <= X0 or Y1 <= Y0: return
        s2, c2 = s2[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0], c2[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; m = np.clip(s2 * 1.6 - .3, 0, 1)[..., None]; c2 = c2 / np.maximum(s2, .05)[..., None]; C[Y0:Y1, X0:X1] = C[Y0:Y1, X0:X1] * (1 - m) + c2 * bar * m; W[Y0:Y1, X0:X1] = np.maximum(W[Y0:Y1, X0:X1], m[..., 0])
    jl = np.mean([c.sum((0, 1)) / a.sum() for c, a in liscie], 0)
    def kwiat(r, wn):   # pięć płatków
        s = 2 * r + 3; c = np.zeros((s, s, 3), np.float32); a = np.zeros((s, s), np.float32); f = g.uniform(0, 1.2)
        for q in range(5): u = f + q * 1.2566; cv2.circle(a, (int(r + 1 + np.cos(u) * r * .52), int(r + 1 + np.sin(u) * r * .52)), max(1, int(r * .46)), 1, -1, cv2.LINE_AA)
        c[:] = L(236, 234, 226); cv2.circle(c, (r + 1, r + 1), max(1, r // 3), tuple(float(v) for v in L(*wn)), -1); return c * a[..., None], a
    for i, rodz in enumerate(('lipa', 'klon', 'sliwa', 'krzew')):
        W = naga(i % 2); C = np.broadcast_to(L(74, 62, 54), (Q, Q, 3)).copy() * (.8 + .5 * fbm(Q, Q, 3, 32, i))[..., None]
        py, px = np.nonzero(W > .6); gr = cv2.boxFilter((W > .5).astype(np.float32), -1, (41, 41)); wp = np.clip(1.25 - gr[py, px] / np.percentile(gr[py, px], 60), .02, 1) ** 2 * (py > 90); wp /= wp.sum()     # końce gałązek: mało sąsiadów
        ile = {'lipa': 46, 'klon': 14, 'sliwa': 18, 'krzew': 70}[rodz]
        for j in g.choice(len(py), ile, replace=False, p=wp):
            x, y = px[j], py[j]; c, a = liscie[g.integers(len(liscie))]; v = g.uniform(.75, 1.3); sk = {'lipa': g.uniform(.30, .72), 'klon': g.uniform(.5, .95), 'sliwa': g.uniform(.25, .45), 'krzew': g.uniform(.25, .55)}[rodz]
            bar = {'lipa': L(150, 172, 74), 'klon': L(142, 158, 66), 'sliwa': L(130, 152, 78), 'krzew': L(134, 150, 74)}[rodz] / jl * v; wklej(C, W, c, a, x, y, g.uniform(-75, 75), sk, bar)
        if rodz == 'klon':      # baldachogrona: żółtozielone pęczki na końcach
            for j in g.choice(len(py), 24, replace=False, p=wp):
                for _ in range(int(g.integers(14, 26))):
                    u, r = g.uniform(0, 6.28), g.uniform(6, 34); q = (int(px[j] + np.cos(u) * r), int(py[j] + np.sin(u) * r * .8 + 8)); b = tuple(float(v) for v in L(196, 204, 84) * g.uniform(.7, 1.15)); cv2.line(C, (int(px[j]), int(py[j])), q, tuple(float(v) for v in L(150, 160, 70)), 1); cv2.line(W, (int(px[j]), int(py[j])), q, .7, 1); cv2.circle(C, q, 5, b, -1); cv2.circle(W, q, 5, 1, -1, cv2.LINE_AA)
        if rodz in ('sliwa', 'krzew'):
            wk = np.where(py > 60, 1., 0) / (py > 60).sum()
            for j in g.choice(len(py), 250 if rodz == 'sliwa' else 10, replace=False, p=wk): c, a = kwiat(int(g.integers(9, 15)), (176, 186, 110)); wklej(C, W, c, a, px[j] + g.normal(0, 13), py[j] + g.normal(0, 13), g.uniform(0, 360), 1.0, np.float32(g.uniform(.6, 1.0)))
        W[:2] = W[-2:] = 0; W[:, :2] = W[:, -2:] = 0
        # barwa pod przezroczystością: rozlana z brzegów, żeby mipmapy nie dawały ciemnych obwódek
        bl, w0 = C * W[..., None], W.copy(); wyn, ma = C.copy(), W > .5
        for s in (3, 9, 27, 81): bw = cv2.GaussianBlur(w0, (0, 0), s); bc = cv2.GaussianBlur(bl, (0, 0), s) / np.maximum(bw, 1e-4)[..., None]; q = ~ma & (bw > .02); wyn[q] = bc[q]; ma |= q
        y0, x0 = (i // 2) * Q, (i % 2) * Q; wy[y0:y0 + Q, x0:x0 + Q] = wyn; wa[y0:y0 + Q, x0:x0 + Q] = W
    save('galazki', wy, alpha=wa)


def pole():
    """Ozimina z góry, 1 kafel = 4 m: 32 rzędy co 12,5 cm wzdłuż osi x (źdźbła, ziemia między rzędami). Zmienność w dużej skali i koleiny daje shader (web/materialy.js)."""
    S = 2048; y, x = np.mgrid[0:S, 0:S].astype(np.float32); p = S / 32; n = fbm(S, S, 5, 16, 4); fal = (fbm(S, S, 3, 6, 5) - .5) * p * .5
    d = np.abs(((y + fal) / p) % 1 - .5) * 2; gest = np.clip(1.25 - d * 1.1 + (n - .5) * 1.8, 0, 1); C = np.broadcast_to(L(92, 78, 62), (S, S, 3)).copy() * (.6 + .8 * fbm(S, S, 5, 40, 6))[..., None]; H = np.zeros((S, S), np.float32)
    N = 60000; py = g.integers(0, 32, N) * p + p / 2 + g.normal(0, p * .13, N); px = g.uniform(0, S, N); an = g.uniform(0, 6.28, N); dl = g.uniform(14, 44, N); t = g.uniform(.55, 1.25, N)
    for i in range(N):
        a = (px[i], py[i]); b = (px[i] + np.cos(an[i]) * dl[i], py[i] + np.sin(an[i]) * dl[i] * .8); k = tuple(float(v) for v in L(88, 128, 58) * t[i] * (.6 + .4 * i / N))
        for ox in (-S, 0, S):
            for oy in (-S, 0, S):
                if -60 < a[0] + ox < S + 60 and -60 < a[1] + oy < S + 60: q = (int(a[0] + ox), int(a[1] + oy)), (int(b[0] + ox), int(b[1] + oy)); cv2.line(C, *q, k, 2, cv2.LINE_AA); cv2.line(H, *q, float(.4 + .6 * i / N), 2)
    save('pole', C, normal_from_height(cv2.GaussianBlur(H, (0, 0), 1.2), 1.2))


def zboze():
    """Odcinek rzędu oziminy, powtarzalny w poziomie: 1024×512 px = 0,5 × 0,25 m."""
    W, S = 1024, 512; C = np.broadcast_to(L(112, 142, 80), (S, W, 3)).copy(); A = np.zeros((S, W), np.float32)
    for i in range(120):
        x = g.uniform(0, W); w0 = g.uniform(4.5, 8); H = g.uniform(.45, .96) * S; z = g.normal(0, .20) * S; t = np.linspace(0, 1, 26); X = x + z * t ** 2.2; Y = S - H * (t - .22 * abs(z) / S * t ** 3); k = L(112, 146, 78) * g.uniform(.72, 1.25) if g.random() < .95 else L(160, 156, 98)
        for a in range(25):
            w = max(1, int(w0 * (1 - t[a]) ** .55 * 2)); c = tuple(float(v) for v in k * (.35 + .75 * t[a]))
            for ox in (-W, 0, W): p, q = (int(X[a] + ox), int(Y[a])), (int(X[a + 1] + ox), int(Y[a + 1])); cv2.line(C, p, q, c, w, cv2.LINE_AA); cv2.line(A, p, q, 1, w, cv2.LINE_AA)
    A[:3] = 0; save('zboze', C, alpha=A)


def las():
    """Dwa pasy drzew na horyzont (góra obrazu = dalszy, v 0,5–1), złożone z sylwetek modeli (narzedzia/las_sylwetki.py)."""
    sy = {}
    for p in sorted(glob.glob(ROOT + '/build/las/*.png')):
        im = cv2.imread(p, -1); a = im[..., 3].astype(np.float32) / 255; c = lin(im)
        if a.sum() > 2000: ys, xs = np.nonzero(a > .1); sy.setdefault(os.path.basename(p).split('_')[0], []).append((c[ys.min():ys.max() + 1, xs.min():xs.max() + 1], a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]))
    H, W = 512, 4096; pasy = []; cel = {'brzoza': L(126, 146, 82), 'klon': L(116, 128, 78), 'wiaz': L(112, 110, 84), 'sosna': L(46, 58, 44)}
    for wr in range(2):
        C = np.zeros((H, W, 3), np.float32); A = np.zeros((H, W), np.float32); mgla = L(188, 198, 204)
        for war in range(5):    # od najdalszych
            for _ in range((60, 60, 54, 46, 150)[war]):
                x = g.uniform(0, W); f = np.sin(x * 2 * np.pi / W * 2 + 1.7 * wr + 1) + .7 * np.sin(x * 2 * np.pi / W * 5 + 3 * wr) + .4 * np.sin(x * 2 * np.pi / W * 13)      # kępy: sosnowe i liściaste na przemian
                niski = war == 4; rodz = 'sosna' if f > .55 and not niski and g.random() < .85 else g.choice(['brzoza', 'brzoza', 'klon', 'wiaz'] if not niski else ['klon', 'wiaz']); c, a = sy[rodz][g.integers(len(sy[rodz]))]
                h = H * (g.uniform(.13, .30) if niski else g.uniform(.34, .82) * (.74 + .24 * np.cos(x * 2 * np.pi / W * 3 + wr)) * (1.12 if rodz == 'brzoza' else .88)); w = max(4, int(h * a.shape[1] / a.shape[0] * g.uniform(.85, 1.2) * (1.9 if niski else 1))); h = int(h)
                a2 = np.clip(cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA) * 1.5, 0, 1); c2 = cv2.resize(c * a[..., None], (w, h), interpolation=cv2.INTER_AREA) / np.maximum(cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA), .02)[..., None]
                if g.random() < .5: a2, c2 = a2[:, ::-1], c2[:, ::-1]
                m = (c2 * a2[..., None]).sum((0, 1)) / a2.sum(); lum = c2.mean(2, keepdims=True); zi = np.clip((c2[..., 1:2] / np.maximum(c2[..., 0:1], 1e-4) - 1.02) * 5, 0, 1); d = np.clip(lum / m.mean(), .35, 2.0); c2 = cel[rodz] * g.uniform(.8, 1.2) * d * zi + L(120, 116, 106) * np.clip(lum / m.mean() * .5, .25, 1.5) * (1 - zi); c2 = c2 * (1 - (.42 - .07 * war)) + mgla * (.42 - .07 * war) * .75
                xs = (np.arange(w) + int(x) - w // 2) % W; ys = slice(H - 6 - h, H - 6); C[ys, xs] = C[ys, xs] * (1 - a2[..., None]) + c2 * a2[..., None]; A[ys, xs] = np.maximum(A[ys, xs], a2)
        pod = np.clip((np.arange(H) - (H - 46)) / 26, 0, 1)[:, None] * np.clip(fbm(H, W, 4, 48, 3 + wr) * 1.6, 0, 1); C = C * (A[..., None] > .02) + (A[..., None] <= .02) * (L(112, 122, 88) * .7 + mgla * .25); A = np.maximum(A, np.clip(pod * 2, 0, 1)); A[-8:] = 1
        bw = cv2.GaussianBlur(A, (0, 0), 12); bc = cv2.GaussianBlur(C * A[..., None], (0, 0), 12) / np.maximum(bw, 1e-3)[..., None]; C = np.where(A[..., None] > .3, C, bc); pasy.append((C, A))
    save('las', np.vstack([pasy[1][0], pasy[0][0]]), alpha=np.vstack([pasy[1][1], pasy[0][1]]))


def kamien_brama():
    """Słupki bramy: płytki z łupanego piaskowca (0,4 × 1,25 m, dwie szerokości), żółtawe, ciemne fugi."""
    W, H = 512, 1600; C = np.broadcast_to(L(70, 62, 52), (H, W, 3)).copy(); Z = np.zeros((H, W), np.float32); n = fbm(H, W, 6, 8, 3); y = 0; r = 0
    while y < H:
        h = (150, 96, 96, 150)[r % 4]; x0 = (0, -70, 0, -180)[r % 4]; sz = (256, 330, 256, 300)[r % 4]; x = x0
        while x < W:
            a, b = max(0, x + 5), min(W, x + sz - 5); q = slice(y + 5, min(H, y + h - 5))
            if b > a: pl = L(196, 172, 112) * g.uniform(.82, 1.12) * np.array([1, g.uniform(.95, 1.03), g.uniform(.85, 1.1)]); nn = fbm(H, W, 5, 14, 20 + r)[q, a:b]; C[q, a:b] = pl * (.62 + .75 * nn)[..., None]; Z[q, a:b] = .6 + nn * .9
            x += sz
        y += h; r += 1
    save('kamien_brama', C * (.8 + .4 * n)[..., None], normal_from_height(cv2.GaussianBlur(Z, (0, 0), 1.5) * 3, 1.0))


def silikat(): c, n, r = graded('brick_4', L(158, 151, 138), 1024, .9, .8); save('silikat', c, n, r)


def ubytki():
    """Kuchnia nad kredensem: odparzona i podarta tapeta, pod nią glina i wapno, pęknięcia. 2048×768 px = 1,6 × 0,6 m, góra obrazu przy suficie."""
    H, W = 768, 2048; y, x = np.mgrid[0:H, 0:W].astype(np.float32); f = fbm(H, W, 6, 5, 11); d = fbm(H, W, 5, 24, 12); w = np.zeros((H, W), np.float32)
    for cx, cy, sx, sy, s in ((930, 210, 130, 80, 1.), (1110, 250, 100, 60, .95), (1330, 140, 46, 150, 1.), (700, 120, 130, 60, .7), (1660, 600, 22, 34, .9), (1500, 40, 170, 34, .6), (1250, 330, 60, 40, .7)): w = np.maximum(w, s * np.exp(-((x - cx) / sx) ** 2 - ((y - cy) / sy) ** 2))
    k = w * 1.1 + (f - .5) * 1.5 + (d - .5) * .7; dz = np.clip((k - .78) * 14, 0, 1); br = np.clip((k - .70) * 14, 0, 1) - dz      # dziura i odstający, jasny brzeg papieru
    rys = np.zeros((H, W), np.float32)
    for x0, y0, n, a in ((1110, 260, 26, 1.3), (1190, 230, 30, .5), (1335, 180, 34, 1.55), (900, 200, 24, 2.6), (1400, 20, 26, .4), (1330, 40, 30, .9)):
        p = np.array([x0, y0], float)
        for _ in range(n): q = p + 14 * np.array([np.cos(a), np.sin(a)]) + g.normal(0, 3, 2); cv2.line(rys, tuple(int(v) for v in p), tuple(int(v) for v in q), 1., int(g.integers(2, 5)), cv2.LINE_AA); p = q; a += g.normal(0, .35)
    glina = L(122, 98, 76) * (.55 + .9 * d[..., None]); C = np.where(br[..., None] > dz[..., None], L(168, 176, 170) * (.8 + .3 * f[..., None]), glina); C = np.where((rys > .4)[..., None] & (dz < .5)[..., None], L(58, 52, 46), C).astype(np.float32)
    h = -dz * .8 + br * .5 + d * .25 * dz; save('ubytki', C, normal_from_height(cv2.GaussianBlur(h.astype(np.float32), (0, 0), 1.5), 3), alpha=np.maximum(np.maximum(dz, br), rys))


def pajeczyny():
    """Zakurzone pajęczyny pod sufitem: wiszące nitki i filcowe kłaczki, powtarzalne w poziomie. 2048×512 px = 2 × 0,5 m, góra przy suficie."""
    H, W = 512, 2048; A = np.zeros((H, W), np.float32)
    def nit(p, q, zw, w):
        t = np.linspace(0, 1, 24); X = p[0] + (q[0] - p[0]) * t; Y = p[1] + (q[1] - p[1]) * t + zw * np.sin(np.pi * t)
        for a in range(23):
            for o in (-W, 0, W): cv2.line(A, (int(X[a] + o), int(Y[a])), (int(X[a + 1] + o), int(Y[a + 1])), 1., w, cv2.LINE_AA)
    for _ in range(12):
        x0 = g.uniform(0, W); k = g.uniform(.3, 1)
        for _ in range(int(9 * k)): a = x0 + g.normal(0, 40 * k); nit((a, g.uniform(0, 40)), (a + g.normal(0, 90 * k), g.uniform(10, 170 * k)), g.uniform(5, 50), int(g.choice([1, 1, 1, 2])))
        for _ in range(int(5 * k)): c = (int(x0 + g.normal(0, 40)) % W, int(abs(g.normal(0, 60 * k)))); cv2.ellipse(A, c, (int(g.uniform(4, 16)), int(g.uniform(3, 9))), g.uniform(0, 180), 0, 360, 1., -1, cv2.LINE_AA)
    for _ in range(16): a = g.uniform(0, W); nit((a, g.uniform(0, 20)), (a + g.uniform(-260, 260), g.uniform(0, 30)), g.uniform(20, 120), 1)
    A = A * np.clip(fbm(H, W, 5, 60, 5) * 2.2 - .1, 0, 1); save('pajeczyny', L(128, 120, 108) * (.6 + .8 * fbm(H, W, 4, 30, 6)[..., None]), alpha=np.clip(A * 1.3, 0, 1))


for n in ARG or ('ubytki', 'pajeczyny', 'silikat', 'stodola', 'kora', 'galazki', 'pole', 'zboze', 'las', 'kamien_brama'): globals()[n](); print(n)
