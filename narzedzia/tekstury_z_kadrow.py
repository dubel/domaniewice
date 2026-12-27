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
    a = rd('w_d3/t0238.92'); c = quad(a, [[470, -8], [1200, 0], [1163, 940], [437, 928]], 1024, 1320)
    c = lin(c); L = c.mean(2)
    # odbicie okna w szybie: wypełnij ciemnym otoczeniem
    m = cv2.dilate((L > np.percentile(L, 80)).astype(np.uint8), np.ones((25, 25))); m[:, 420:] = 0; m[:500] = 0
    u = np.clip(srgb(c), 0, 255).astype(np.uint8); u = cv2.inpaint(u, m, 9, cv2.INPAINT_TELEA).astype(np.float32)
    n = cv2.GaussianBlur(np.random.default_rng(1).normal(0, 9, u.shape[:2]).astype(np.float32), (0, 0), 6)[..., None] * 5; u = np.where(m[..., None] > 0, cv2.GaussianBlur(u, (0, 0), 6) * .8 + n, u)
    c = lin(u); c *= 0.30 / np.percentile(c[:, 300:].mean(2), 98); save('obraz_mb', srgb(c))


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
