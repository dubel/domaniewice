"""Tekstura ściany przy wejściu (orto_wejscie, 800 px/m) z ostrych ujęć filmu 153802 (4–18 s, bez ludzi); ortofoto szczytu jest tam rozmyte, bo kamera patrzyła z ukosa.

Klatki łączone homografiami z cech ściany (otwór drzwi zamaskowany), wymiary z punktów znanych z ortofoto i bryły. Czego klatki nie obejmują
(prawy koniec ściany, góra), to całe bale z lewej ściany z tych samych ujęć: ortofoto ma tam trawę i podjazd."""
import cv2, json, numpy as np, os, subprocess
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); K = ROOT + '/build/wejscie/'; os.makedirs(K, exist_ok=True)
PX, U0, U1, V0, V1 = 800, 2.4, 7.52, -.5, 2.15; W, H = int((U1 - U0) * PX), int((V1 - V0) * PX)
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - .055)
for p, t0, dl in (('a', 3.5, 3), ('b', 14.5, 5)):
    if not os.path.exists(f'{K}{p}001.jpg'): subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t0), '-t', str(dl), '-i', ROOT + '/materialy/20130504153802.m2ts', '-vf', 'yadif', '-q:v', '1', '-y', f'{K}{p}%03d.jpg'], check=True)
F = ['a038', 'b040', 'b056', 'b060', 'b079', 'b083']; im = {n: cv2.imread(f'{K}{n}.jpg') for n in F}; cv2.setRNGSeed(1)
OTW = {'a038': [(1350, 160), (1885, 160), (1885, 1080), (1350, 1080)], 'b056': [(955, 0), (1530, 0), (1585, 1015), (965, 965)], 'b040': [(960, 0), (1500, 0), (1530, 870), (965, 800)], 'b083': [(125, 0), (985, 0), (975, 960), (165, 800)]}
s = cv2.SIFT_create(6000, contrastThreshold=.02); D = {}
for n in F:
    m = np.full((1080, 1920), 255, np.uint8)
    if n in OTW: cv2.fillPoly(m, [np.int32(OTW[n])], 0)
    D[n] = s.detectAndCompute(cv2.createCLAHE(2, (8, 8)).apply(cv2.cvtColor(im[n], cv2.COLOR_BGR2GRAY)), m)


def homografia(a, b):
    m = [x for x, y in cv2.BFMatcher().knnMatch(D[a][1], D[b][1], k=2) if x.distance < .75 * y.distance]
    h, i = cv2.findHomography(np.float32([D[a][0][x.queryIdx].pt for x in m]), np.float32([D[b][0][x.trainIdx].pt for x in m]), cv2.USAC_MAGSAC, 4, maxIters=20000); print(a, '→', b, int(i.sum())); return h


T = {'b056': np.eye(3)}
for a, b in (('b060', 'b056'), ('b040', 'b056'), ('a038', 'b040'), ('b083', 'b056'), ('b079', 'b083')): T[a] = T[b] @ homografia(a, b)
PKT = [('a038', 460, 884, 2.51, .12), ('a038', 1190, 1010, 4.63, .08), ('a038', 940, 690, 3.98, .655), ('a038', 1350, 185, 4.91, 1.52), ('a038', 1885, 165, 5.72, 1.48), ('b056', 956, 965, 4.92, -.205), ('b056', 1581, 1021, 5.73, -.20)]
rz = lambda h, p: (lambda q: q[:2] / q[2])(h @ np.array([*p, 1.])); S_, _ = cv2.findHomography(np.float32([rz(T[n], (x, y)) for n, x, y, *_ in PKT]), np.float32([p[3:] for p in PKT]), 0)
M = np.array([[PX, 0, -U0 * PX], [0, -PX, V1 * PX], [0, 0, 1.]]) @ S_; u = U0 + (np.arange(W) + .5) / PX; v = V1 - (np.arange(H) + .5) / PX; kol = lambda x: int(round((x - U0) * PX)); wier = lambda z: int(round((V1 - z) * PX))

# podkład: dotychczasowe ortofoto (z niego też poziom jasności i barwy)
j = json.load(open(ROOT + '/build/orto/szczyt.json')); o = lin(cv2.imread(ROOT + '/build/tekstury/orto_szczyt_kolor.jpg') / 255.).astype(np.float32); oh, ow = o.shape[:2]
xx, yy = np.meshgrid((u - j['u0']) / (j['u1'] - j['u0']) * ow, (j['v1'] - v) / (j['v1'] - j['v0']) * oh); pod = cv2.remap(o, np.float32(xx), np.float32(yy), cv2.INTER_CUBIC)
num, den = np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32); L0 = None
for n in ('b056', 'b083', 'b079', 'b060', 'b040', 'a038'):   # od najostrzejszych i najbliższych
    c = cv2.warpPerspective(lin(im[n] / 255.).astype(np.float32), M @ T[n], (W, H), flags=cv2.INTER_CUBIC); e = np.zeros((1080, 1920), np.float32); e[8:-8, 8:-8] = 1; e = cv2.warpPerspective(e, M @ T[n], (W, H)); e = np.clip(cv2.distanceTransform((e > .99).astype(np.uint8), cv2.DIST_L2, 5) / 120, 0, 1)
    if n in ('a038', 'b040'): e *= np.clip((u - (2.47 if n == 'a038' else 2.75)) / .05, 0, 1)[None]      # dalej w lewo stoi drabina
    if den.max() > 0:
        q = (e > .5) & (den > .5); c *= np.median(num[q] / den[q][:, None], 0) / np.median(c[q], 0)
    w = e * (1 - np.clip(den, 0, 1)); num += c * w[..., None]; den += w
now = num / np.maximum(den, 1e-6)[..., None]; q = (den > .9) & (u[None] > 3.3) & (u[None] < 4.5) & (v[:, None] < .9) & (v[:, None] > .15); now *= .5 * (np.median(pod[q], 0) / np.median(now[q], 0)).mean() + .5 * np.median(pod[q], 0) / np.median(now[q], 0)

# prawa ściana x > 6: przy futrynie prawdziwe bale z klatek, dalej i wyżej całe bale z lewej ściany (granice jak BALE_P w blender/zewnatrz.py)
X0 = kol(6.0); WP = W - X0; prawa = np.zeros((H, WP, 3), np.float32); g = np.random.default_rng(4); BALE_P = json.load(open(ROOT + '/narzedzia/bale_wejscia.json'))['prawe']
PASY = [((.300, .286), (.112, .092)), ((.396, .386), (.318, .298)), ((.538, .512), (.412, .400)), ((.085, .062), (-.080, -.100))]   # (góra, dół) przy x = 3,0 i 4,5
def pas(k, h, odb, dx):
    (a0, a1), (b0, b1) = PASY[k]; n = lambda x, p, q: p + (q - p) * (x - 3.0) / 1.5; xl = 2.62 + dx; xr = xl + 1.52
    src = np.float32([[(x - U0) * PX, (V1 - z) * PX] for x, z in ((xl, n(xl, a0, a1)), (xr, n(xr, a0, a1)), (xr, n(xr, b0, b1)), (xl, n(xl, b0, b1)))]); dst = np.float32([[0, 0], [WP, 0], [WP, h], [0, h]])
    c = cv2.warpPerspective(now, cv2.getPerspectiveTransform(src, dst), (WP, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT); return c[:, ::-1] if odb else c
wz = now[wier(.68):wier(-.05), kol(6.03):kol(6.4)].reshape(-1, 3).mean(0)
for i, (z0, z1) in enumerate(zip(BALE_P, BALE_P[1:])):
    y1, y0 = wier(z0), max(0, wier(z1))
    if y1 <= 0: break
    c = pas([3, 0, 2, 1, 0, 3, 2, 0, 1, 2, 0, 3, 1, 2][i % 14], y1 - y0, i % 2 == 1, float(g.uniform(0, .30))); c = c * (.55 * wz / c.mean((0, 1)) + .45 * wz.mean() / c.mean()) * g.uniform(.82, 1.08) * (1 - .35 * np.clip((z0 - .7) / .8, 0, 1)); prawa[y0:y1] = c
y = wier(BALE_P[0]); prawa[y:] = now[wier(-.15):wier(-.15) + H - y, kol(2.62):kol(2.62) + WP]      # niżej kamienie cokołu
r = np.clip((6.46 - u[X0:]) / .10, 0, 1)[None] * np.clip((v + .27) / .04, 0, 1)[:, None] * np.clip((.70 - v) / .015, 0, 1)[:, None]; r = (r * np.clip(den[:, X0:] * 1.5, 0, 1))[..., None]
a = np.clip(den * 1.2, 0, 1)[..., None]; out = pod * (1 - a) + now * a; out[:, X0:] = prawa * (1 - r) + now[:, X0:] * r
q = (np.clip((.5 - den) * 3, 0, 1) * (v[:, None] > 1.5))[:, kol(4.7):X0, None]; out[:, kol(4.7):X0] = out[:, kol(4.7):X0] * (1 - q) + prawa[:, ::-1][:, :X0 - kol(4.7)] * q      # nad drzwiami w ortofoto jest niebo
# futryna nad klatkami (z > 1): te same deski przedłużone w górę odbiciem
for a_, b_, z in ((5.74, 6.01, .95),):
    c0, c1 = kol(a_), kol(b_); y = wier(z); h = min(y, H - y); out[y - h:y, c0:c1] = out[y:y + h, c0:c1][::-1]
im8 = np.clip(srgb(out) * 255, 0, 255).astype(np.uint8); b = cv2.GaussianBlur(im8, (0, 0), 1.4); im8 = cv2.addWeighted(im8, 1.35, b, -.35, 0)
cv2.imwrite(ROOT + '/build/tekstury/orto_wejscie_kolor.jpg', im8, [cv2.IMWRITE_JPEG_QUALITY, 91]); json.dump(dict(u0=U0, u1=U0 + W / PX, v0=V1 - H / PX, v1=V1, px=PX), open(ROOT + '/build/orto/wejscie.json', 'w')); print('orto_wejscie', im8.shape)
