"""Tekstury prostowane z kadrów BEZ ludzi (wnętrze, film 153802): obrazy, kilim, tapeta kuchni. → build/tekstury/*_kolor.jpg
Światło usuwane przez podział przez mocno rozmytą jasność (obrazy: jedna skala na całość)."""
import cv2, numpy as np, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); K = ROOT + '/build/sfm/obrazy/'; OUT = ROOT + '/build/tekstury/'
rd = lambda p: cv2.imread(K + p + '.jpg').astype(np.float32)
lin = lambda c: (np.clip(c, 0, 255) / 255.) ** 2.2
srgb = lambda c: np.clip(c, 0, 1) ** (1 / 2.2) * 255


def quad(im, q, W, H):
    M = cv2.getPerspectiveTransform(np.float32(q), np.float32([[0, 0], [W, 0], [W, H], [0, H]]))
    return cv2.warpPerspective(im, M, (W, H), flags=cv2.INTER_CUBIC)


def save(n, im): cv2.imwrite(OUT + n + '_kolor.jpg', np.clip(im, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92]); print(n, im.shape)


def obraz_lodz():
    a, b = rd('w_d1/t0112.92'), rd('w_d1/t0110.32')
    s = cv2.SIFT_create(4000); g = lambda i: cv2.cvtColor(np.clip(i * 1.6, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
    ka, da = s.detectAndCompute(g(a), None); kb, db = s.detectAndCompute(g(b), None)
    m = [x for x, y in cv2.BFMatcher().knnMatch(db, da, k=2) if x.distance < .75 * y.distance]
    Hm, inl = cv2.findHomography(np.float32([kb[x.queryIdx].pt for x in m]), np.float32([ka[x.trainIdx].pt for x in m]), cv2.RANSAC, 4); print('dopasowań', int(inl.sum()))
    W, H = 2048, 1064
    M = cv2.getPerspectiveTransform(np.float32([[262, -12], [1775, 22], [1708, 778], [232, 790]]), np.float32([[0, 0], [W, 0], [W, H], [0, H]]))
    A = cv2.warpPerspective(a, M, (W, H), flags=cv2.INTER_CUBIC); B = cv2.warpPerspective(b, M @ Hm, (W, H), flags=cv2.INTER_CUBIC)
    w = cv2.warpPerspective(np.ones(b.shape[:2], np.float32), M @ Hm, (W, H)); w = cv2.erode(w, np.ones((9, 9))); w = cv2.GaussianBlur(w, (0, 0), 8)[..., None] * (w > 0)[..., None]
    B *= np.median(A[300:700, 900:1200], (0, 1)) / np.median(B[300:700, 900:1200], (0, 1))
    c = lin(A * (1 - w) + B * w); c *= 0.62 / np.percentile(c.mean(2), 97); c = c * np.array([1.06, 1.0, 0.95]); save('obraz_lodz', srgb(c))


def obraz_mb():
    """Złożenie 39 klatek (dolny kwartyl po rejestracji: odbicie w szybie wędruje za kamerą, obraz nie); zostaje odbicie okna po lewej, zakryte zielenią z prawego dołu obrazu."""
    import glob, subprocess
    K = ROOT + '/build/obraz_mb/'; os.makedirs(K, exist_ok=True)
    if not os.path.exists(K + 'm001.jpg'): subprocess.run(['ffmpeg', '-v', 'error', '-ss', '230', '-t', '10', '-i', ROOT + '/materialy/20130504153802.m2ts', '-vf', 'yadif,fps=12.5', '-q:v', '2', '-y', K + 'm%03d.jpg'], check=True)
    pol = lambda i: cv2.resize(i, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA); sift = cv2.SIFT_create(2500, contrastThreshold=.006); g = lambda i: cv2.createCLAHE(4, (8, 8)).apply(cv2.cvtColor(i, 6)); cv2.setRNGSeed(1)
    kr, dr = sift.detectAndCompute(g(pol(cv2.imread(K + 'm061.jpg'))), None); H0 = np.float32([[1.6, 0, 100], [0, 1.6, 260], [0, 0, 1]]); st = []
    for f in sorted(glob.glob(K + 'm*.jpg'))[38:118:2]:
        i = pol(cv2.imread(f)); k, d = sift.detectAndCompute(g(i), None); m = [a for a, b in cv2.BFMatcher().knnMatch(d, dr, k=2) if a.distance < .78 * b.distance]
        if len(m) < 20: continue
        h, q = cv2.findHomography(np.float32([k[a.queryIdx].pt for a in m]), np.float32([kr[a.trainIdx].pt for a in m]), cv2.USAC_MAGSAC, 2)
        if h is not None and q.sum() >= 20: st.append(cv2.warpPerspective(i, H0 @ h, (1500, 1700), flags=cv2.INTER_CUBIC, borderValue=(0, 0, 0)))
    A = np.stack(st).astype(np.int16); A[A.sum(-1) < 9] = 999; n = (A[..., 0] < 999).sum(0); A.sort(0); a = np.take_along_axis(A, np.clip((n * .25).astype(int), 0, len(st) - 1)[None, ..., None].repeat(3, -1), 0)[0].astype(np.uint8); print('obraz_mb: klatek', len(st))
    c = lin(quad(a, [[318, 178], [1301, 222], [1293, 1521], [270, 1525]], 1024, 1320)); xm = 147
    r = np.clip((xm - np.arange(1024)) / 10, 0, 1)[None, :, None] * np.clip((620 - abs(np.arange(1320) - 660)) / 30, 0, 1)[:, None, None]; c = c * (1 - r) + c[:, ::-1] * r                                       # lewa listwa i passe-partout = odbita prawa
    for a, b in ((330, 364),): t = np.linspace(0, 1, b - a)[None, :, None]; pas = cv2.GaussianBlur(c.astype(np.float32), (0, 0), sigmaX=2, sigmaY=5); h = np.clip((430 - abs(np.arange(1320) - 745)) / 12, 0, 1)[:, None, None]; c[:, a:b] = c[:, a:b] * (1 - h) + (pas[:, a - 5:a - 4] * (1 - t) + pas[:, b + 4:b + 5] * t) * h      # ciemny pas odbicia ramy okna
    # poświata okna: podkład (filtr zachowujący krawędzie) ściągnięty do jasności tła groty, rysunek zostaje
    L = np.log(c.mean(2).astype(np.float32) + 1e-3); p = L.copy()
    for _ in range(3): p = cv2.bilateralFilter(p, 25, .5, 14)
    t = np.log(np.percentile(c[300:1150, 480:590].mean(2), 35) + 1e-3); x = np.arange(1024); w = np.clip((x - xm + 4) / 6, 0, 1) * np.clip((592 - x) / 55, 0, 1); w = w[None] * np.clip((1262 - 78 - np.arange(1320)) / 8, 0, 1)[:, None] * np.clip((np.arange(1320) - 138) / 8, 0, 1)[:, None]
    hot = cv2.GaussianBlur(cv2.dilate((np.exp(L) > .20).astype(np.float32) * (w > .4), np.ones((21, 21))), (0, 0), 11)[..., None]; hot = np.clip(hot * 1.4, 0, 1) * (w[..., None] > 0)
    k = np.exp(-w * np.clip(p - t, 0, None) * .88)[..., None]; g = c * k; sz = g.mean(2, keepdims=True); g = g * (1 - .45 * w[..., None]) + sz * np.array([.86, 1.06, .97]) * .45 * w[..., None]      # chłodny odcień szyby
    z = c[940:1180, 680:866]; z = z / cv2.GaussianBlur(z, (0, 0), 40) ; z = cv2.resize(z.astype(np.float32), (330, 330), interpolation=cv2.INTER_CUBIC); pas = np.zeros((1320, 330, 3), np.float32)
    for i, y in enumerate(range(380, 1320, 235)): q = np.roll(z[:, ::-1] if i % 2 else z, 90 * i, 1); n = min(330, 1320 - y); r = np.clip(np.arange(n) / 95, 0, 1)[:, None, None] if i else 1; pas[y:y + n] = pas[y:y + n] * (1 - r) + q[:n] * r
    f = np.zeros_like(c); f[:, xm - 4:xm + 326] = pas ** .55 * np.exp(t) * np.array([.86, 1.07, .93]) * np.linspace(1.0, .75, 1320)[:, None, None]; c = g * (1 - hot) + f * hot
    c *= 0.30 / np.percentile(c[:, 300:].mean(2), 98); save('obraz_mb', srgb(c))


def kilim():
    a = rd('w_d1/t0116.04'); W = 2048; H = 1024
    x = np.linspace(168, 1430, W); acc = []
    for off in range(-45, 46, 3):
        y = np.interp(x, [165, 1435], [985, 900]) + off
        acc.append(cv2.remap(a, (x + off * .02).astype(np.float32)[None], y.astype(np.float32)[None], cv2.INTER_LINEAR)[0])
    p = lin(np.median(acc, 0)); L = p.mean(1); s = cv2.GaussianBlur(np.pad(L, 600, mode='reflect')[None], (0, 0), 200)[0][600:-600]
    p = p / s[:, None] * 0.085; p = np.clip(p, 0, .6); m = p.mean(1, keepdims=True); p = np.clip(m + (p - m) * 1.25, 0.004, 1)
    im = np.repeat(p[None], H, 0); r = np.random.default_rng(3)
    yy, xx = np.mgrid[0:H, 0:W]
    weft = .82 + .18 * (np.sin((yy + 1.5 * np.sin(xx * .05)) * 2 * np.pi / 7) * .5 + .5) * (.8 + .2 * np.sin(xx * 2 * np.pi / 9 + (yy // 7 % 2) * np.pi))
    n = cv2.GaussianBlur(r.normal(0, 1, (H, W)).astype(np.float32), (0, 0), sigmaX=6, sigmaY=1) * 0.25 + cv2.GaussianBlur(r.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 60) * 3
    sh = (np.cumsum(r.normal(0, .08, H))).round().astype(int)
    im = np.stack([np.roll(im[y], int(np.clip(sh[y], -3, 3)), 0) for y in range(H)]); save('kilim', srgb(im * (weft * (1 + .5 * n))[..., None]))


for f in (obraz_lodz, obraz_mb, kilim):
    if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]: f()
