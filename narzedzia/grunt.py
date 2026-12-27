"""Tekstura gruntu działki (x −14…28, y −12…10,5 m, 5040×2700 px) wg ortofoto grunt_f/grunt_t: beton podjazdu, trawnik, ziemia ze ściółką, płyty z tyłu, sucha trawa.
Maski: wielokąty + zaszumione brzegi. Kanał maski zapisany do build/grunt_maski.npz (rozsiew roślin w blender/otoczenie.py)."""
import cv2, numpy as np, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, ROOT + '/blender'); S = ROOT + '/build/tekstury_src/'
X0, X1, Y0, Y1 = -14, 28, -12, 10.5; W = 5040; PX = W / (X1 - X0); H = int((Y1 - Y0) * PX); g = np.random.default_rng(2)
lin = lambda c: (c / 255.) ** 2.2
srgb = lambda c: np.clip(c, 0, 1) ** (1 / 2.2) * 255
px = lambda P: np.array([((x - X0) * PX, (Y1 - y) * PX) for x, y in P])


def szum(base, okt=5, seed=0):
    r = np.random.default_rng(seed); s = np.zeros((H, W), np.float32); a = 1; t = 0
    for o in range(okt): n = max(2, int(base * 2 ** o)); s += a * cv2.resize(r.random((int(n * H / W) + 2, n)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC); t += a; a *= .55
    return s / t - .5


N1, N2, N3 = szum(30, 6, 1), szum(86, 5, 2), szum(11, 5, 3)


def maska(polys, roz=.25, szor=.5):
    m = np.zeros((H // 4, W // 4), np.uint8)
    for P in polys: cv2.fillPoly(m, [(px(P) / 4).astype(np.int32)], 255)
    d = cv2.distanceTransform(m, cv2.DIST_L2, 5) - cv2.distanceTransform(255 - m, cv2.DIST_L2, 5); d = cv2.resize(d, (W, H), interpolation=cv2.INTER_LINEAR) * 4 / PX
    return np.clip((d + szor * (N1 * 1.0 + N2 * .5)) / roz + .5, 0, 1)


def kafel(src, met, kol, ds=.4, ct=1.0, rot=0):
    c = lin(cv2.imread(S + src + '/kolor.jpg').astype(np.float32)); k = int(met * PX); c = cv2.resize(c, (k, k), interpolation=cv2.INTER_AREA)
    if rot: c = np.rot90(c).copy()
    r = lambda c: np.tile(c, (H // k + 2, W // k + 2, 1))
    a = r(c)[:H, :W]; b = r(np.rot90(c, 1))[k // 3:H + k // 3, k // 2:W + k // 2]; q = np.clip(N3 * 6 + .5, 0, 1)[..., None]; a = a * q + b * (1 - q); m = a.mean((0, 1)); d = a / m; l = d.mean(2, keepdims=True); d = np.maximum(d * (1 - ds) + l * ds, 1e-3) ** ct
    return d * np.array(kol[::-1], np.float32)


ziemia = kafel('forest_ground_06', 2.2, (.080, .058, .044), .3, 1.1); trawa = kafel('sparse_grass', 1.7, (.084, .122, .054), .35, 1.1); sucha = kafel('sparse_grass', 1.5, (.20, .165, .082), .8, 1.1); beton = kafel('concrete_floor_worn_001', 3.0, (.225, .195, .168), .8, 1.2); zwir = kafel('dirt_floor', 2.0, (.23, .185, .14), .5, 1.1)
trawnik = maska([[(-14, 5.0), (-9.5, 4.6), (-5.2, 4.9), (-4.1, 4.4), (-4.0, 2.6), (-4.6, 1.3), (-4.0, .2), (-3.2, -.7), (-5, -1.6), (-14, -2.5)], [(-3.4, -3.0), (13, -2.9), (13, -5), (4, -5.6), (3.0, -9), (3, -12), (-14, -12), (-14, -4.6), (-5.6, -3.4)]], .35, .8)
podjazd = maska([[(-3.1, -.55), (-1.2, -.80), (3.0, -.72), (6.5, -.62), (8.8, -.4), (9.3, 4.6), (13.5, 3.8), (17, 1), (15.5, -3.0), (13, -2.95), (-3.0, -3.0), (-5.6, -3.3), (-14, -4.4), (-14, -2.7), (-5, -1.5)]], .06, .10)
chwast = maska([[(-4.2, .4), (-.35, .5), (-.35, 6.2), (-2.2, 6.6), (-3.9, 5.4)]], .8, 2.4); suche = maska([[(9.5, 9.2), (9.3, 5.0), (14, 4.2), (17, 1.5), (19.4, .5), (19.8, 9.4), (9.5, 9.6)]], .6, 1.6); bruk = maska([[(4.2, -5.6), (13, -5.0), (13, -10), (3.6, -10)]], .3, .4); pas = maska([[(-14, 8.7), (20, 9.3), (24.5, 9.1), (26.2, 7.6), (26.5, 5), (26.6, -14), (30, -14), (30, 14), (-14, 14)]], .4, .6)
sciezka = maska([[(12.5, -3.2), (16, -3.6), (20, -4.2), (28.5, -4.3), (28.5, -5.5), (20, -5.2), (16, -4.5), (12.5, -3.6)]], .35, .5); tyl_trawa = maska([[(13, -3.6), (16, -4.6), (20, -5.4), (26.6, -5.7), (26.6, -12), (13, -12)], [(15.5, -2.9), (17, -1.2), (19.2, -1.6), (22, -3.4), (18, -3.5)]], .5, 1.2)
piasek = maska([[(18.7, 9.3), (19.0, 5.5), (18.9, 2.6), (19.4, -.6), (21, -2.6), (26.4, -3.2), (26.4, 6.6), (25.8, 8.4), (24, 9.3)]], .7, 1.1)
C = ziemia.copy()
lisc = g.random((H, W)) < .0032; lk = np.zeros((H, W), np.float32); ys, xs = np.nonzero(lisc)
for y, x in zip(ys, xs): cv2.ellipse(lk, (int(x), int(y)), (int(g.integers(1, 5)), int(g.integers(1, 3))), float(g.uniform(0, 180)), 0, 360, float(g.uniform(.3, 1)), -1)
C = C * (1 - .55 * lk[..., None]) + np.array((.055, .10, .16)) * .55 * lk[..., None]
mix = lambda C, T, m: C * (1 - m[..., None]) + T * m[..., None]
C = mix(C, np.array((.03, .115, .075)) * (1 + N2[..., None] * 1.6), chwast * np.clip(N2 * 5 + .25 + N1 * 2, 0, .6)); C = mix(C, sucha, suche * np.clip(N1 * 3.5 + .62, 0, 1)); C = mix(C, trawa * (1 + N1[..., None] * .5), trawnik * np.clip(1.25 + N1 * 1.6, 0, 1)); C = mix(C, trawa * .9, pas * np.clip(1.2 + N1 * 2, 0, 1))
# kostka przy budynkach gospodarczych
kk = np.zeros((H, W), np.float32); s = PX * .2; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); kk = np.maximum(np.abs((yy / s) % 1 - .5), np.abs((xx / s + .5 * np.floor(yy / s)) % 1 - .5)) > .45; C = mix(C, np.where(kk[..., None], ziemia * .9, beton * np.array((.62, .74, .78)) * (1 + N2[..., None])), bruk)
# beton: spękania, płyty, brud, mech w szczelinach
b = beton * .72 * (1 + N3[..., None] * .5 + N1[..., None] * .5); sp = np.zeros((H, W), np.float32)
def pek(p, d, n, gr):
    for _ in range(n): q = p + d * PX * .09; cv2.line(sp, tuple(p.astype(int).tolist()), tuple(q.astype(int).tolist()), 1.0, gr, cv2.LINE_AA); p = q; a = g.normal(0, .5); d = np.array([d[0] * np.cos(a) - d[1] * np.sin(a), d[0] * np.sin(a) + d[1] * np.cos(a)])
for P in ([(-5.5, -2.35), (9, -1.85)], [(-14, -3.6), (-5.5, -2.35)], *[[(x, -3.1), (x + .1, -.5)] for x in (-2.6, .2, 3.1, 5.9)], *[[(x, -.5), (x - .2, 4.6)] for x in (9.4, 10.9, 12.4, 13.8)], *[[(8.6, y), (15.5, y - .5)] for y in (.6, 2.1, 3.5)]): q = px(P); cv2.line(sp, tuple(q[0].astype(int).tolist()), tuple(q[1].astype(int).tolist()), 1.0, 3, cv2.LINE_AA)
for _ in range(120): a = g.uniform(0, 6.28); x = g.choice([g.uniform(-5, 9), g.uniform(8, 16)]); y = g.uniform(-3, -.6) if x < 8.5 else g.uniform(-3, 4.5); pek(px([(x, y)])[0], np.array([np.cos(a), np.sin(a)]), int(g.integers(5, 26)), int(g.choice([1, 1, 2])))
plac = np.clip((xx / PX + X0 - 8.2) / 1.0, 0, 1); szer = cv2.GaussianBlur(sp, (0, 0), 7); zar = np.clip(szer * 5 * (.12 + plac * 1.3) + plac * (N1 * 5 - .55) + N2 * plac * 2, 0, 1)
b = b * (1 - .75 * np.clip(sp + szer * .8, 0, 1))[..., None]; b = mix(b, ziemia * 1.1, np.clip(N1 * 4 - .75 + (1 - np.clip((cv2.GaussianBlur(podjazd, (0, 0), 25) - .75) * 5, 0, 1)) * 1.1, 0, .9)); b = mix(b, np.array((.035, .16, .14)) * (1 + N2[..., None]), zar * .85); C = mix(C, b, podjazd)
C = mix(C, trawa * np.array((.9, 1.02, 1.12)) * (1 + N1[..., None] * .7), tyl_trawa * np.clip(1.1 + N1 * 3 + N2 * 2, 0, 1) * (1 - podjazd))
# klepisko dawnej stodoły: ubity, jasny piasek z wydeptanymi, ciemniejszymi pasami i kępkami trawy przy ścianach
pia = zwir * np.array((.135 / .14, .195 / .185, .265 / .23)) * (1 + N3[..., None] * .6 + N1[..., None] * .5); C = mix(C, pia, piasek * np.clip(1.05 + N1 * 1.2, 0, 1)); C = mix(C, ziemia * 1.25, sciezka * .85)
obrys = maska([[(19.95, -1.55), (25.95, -1.55), (25.95, 7.85), (19.95, 7.85)]], .12, .1); przy = np.clip(cv2.GaussianBlur(obrys, (0, 0), 38) * 2.4, 0, 1)      # okap kapie: ciemny pas i mech wokół stodoły
C = mix(C, ziemia * 1.05, przy * np.clip(.75 + N2 * 3, 0, 1) * .8); C = mix(C, trawa * np.array((1, 1.1, 1.35)), np.clip(przy * 1.5, 0, 1) * np.clip(N1 * 5 + N2 * 4 - .15, 0, 1) * .85)
tyl = np.clip(tyl_trawa * np.clip(1.1 + N1 * 3, 0, 1) + przy * (1 - obrys) * np.clip(N1 * 4 + .55, 0, 1) + pas * (xx / PX + X0 > 20), 0, 1) * (1 - sciezka)
# mokra, ciemniejsza ziemia przy ścianach i ślad gruzu ceglanego
ceg = maska([[(8.8, 4.8), (14.6, 3.6), (15.2, 7), (12, 9.3), (9, 9.4)]], .5, 1.2) * np.clip(N2 * 5 + .1, 0, .7); C = mix(C, np.array((.07, .10, .26)) * (1 + N2[..., None]), ceg)
cv2.imwrite(ROOT + '/build/tekstury/grunt_kolor.jpg', srgb(C).astype(np.uint8), [1, 88]); hg = cv2.GaussianBlur(C.mean(2).astype(np.float32), (0, 0), 1.0); hg = hg / cv2.GaussianBlur(hg, (0, 0), 20); gx, gy = cv2.Sobel(hg, 5, 1, 0) * .7, cv2.Sobel(hg, 5, 0, 1) * .7; n = np.dstack([np.ones_like(gx), gy, -gx]); n /= np.linalg.norm(n, axis=2, keepdims=True); cv2.imwrite(ROOT + '/build/tekstury/grunt_normal.jpg', ((n * .5 + .5) * 255).astype(np.uint8), [1, 88])
q = lambda m: (np.clip(m[::8, ::8], 0, 1) * 255).astype(np.uint8); np.savez_compressed(ROOT + '/build/grunt_maski.npz', trawnik=q(trawnik * (1 - podjazd)), chwast=q(chwast * (1 - podjazd) * np.clip(N1 * 3 + .8, 0, 1)), suche=q(suche * (1 - podjazd)), pas=q(pas), zar=q(zar * podjazd), tyl=q(tyl), zakres=[X0, X1, Y0, Y1])
