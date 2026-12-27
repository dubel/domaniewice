"""Ortofoto → tekstury albedo orto_{front,szczyt,tyl}: usunięcie gałązek i drabiny z obrazu, zdjęcie światła, skala jasności do albedo.
Bieli opasek odpowiada ~0,6; ciemne drewno wychodzi ~0,05–0,2 (tak jak na kadrach)."""
import cv2, numpy as np, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); O = ROOT + '/build/orto/'; T = ROOT + '/build/tekstury/'
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - .055)


def zapisz(n, L, szer=4096):
    im = np.clip(srgb(L) * 255, 0, 255).astype(np.uint8); s = szer / im.shape[1]; im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
    b = cv2.GaussianBlur(im, (0, 0), 1.6); im = cv2.addWeighted(im, 1.45, b, -.45, 0); cv2.imwrite(T + n + '_kolor.jpg', im, [cv2.IMWRITE_JPEG_QUALITY, 90]); print(n, im.shape, 'śr. albedo', L.mean((0, 1)).round(3))


def wypelnij(im, m):
    """Zastępuje maskę treścią z tego samego wiersza przesuniętą w poziomie (deski są poziome)."""
    out = im.copy(); left = m.copy()
    for dx in (70, -70, 110, -110, 160, -160, 220, -220, 300, -300, 380, -380):
        s = np.roll(im, dx, 1); ms = np.roll(m, dx, 1); q = left & ~ms; out[q] = s[q]; left &= ~q
    a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 3)[..., None]; a = np.clip(a * 1.6, 0, 1); return (out * a + im * (1 - a)).astype(np.uint8)


def front():
    im = cv2.imread(O + 'front.png')[..., :3]; b, g, r = [im[..., i].astype(int) for i in range(3)]
    m = ((g > r + 7) & (g > b + 7)); m[270:] = False; m[:, 800:] = False; m = cv2.dilate(m.astype(np.uint8), np.ones((9, 9))) > 0
    im = cv2.inpaint(im, m.astype(np.uint8), 7, cv2.INPAINT_TELEA); L = lin(im[..., ::1] / 255.); H = L.shape[0]
    z = 2.45 - np.arange(H) / 300; k = 1 + .9 * np.clip((z - 1.75) / .55, 0, 1); L = L * k[:, None, None]      # cień okapu (wróci z bake'u)
    zapisz('orto_front', L * .80)


def szczyt():
    im = cv2.imread(O + 'szczyt.png')[..., :3]; m = np.zeros(im.shape[:2], np.uint8)
    for a, c, w in (((895, 925), (1078, 1440), 46), ((1030, 945), (1245, 1440), 52), ((880, 928), (1050, 930), 36), ((900, 1023), (1095, 1027), 36), ((942, 1127), (1150, 1132), 40), ((992, 1238), (1200, 1242), 38), ((1050, 1352), (1270, 1356), 42)): cv2.line(m, a, c, 1, w)
    im = wypelnij(im, m > 0); L = lin(im / 255.); H = L.shape[0]; z = 4.25 - np.arange(H) / 300; k = 1 + .5 * np.clip((z - .6) / .8, 0, 1) - .15 * np.clip((z - 2.4) / .6, 0, 1); zapisz('orto_szczyt', L * k[:, None, None] * 1.15 * np.array([.93, .98, 1.03]))


def tyl():
    im = cv2.imread(O + 'tyl.png')[..., :3]; c = int(im.shape[1] * .0535); im[:, :c] = im[:, c:2 * c][:, ::-1]   # za narożnikiem było podwórko sąsiada
    L = lin(im / 255.); zapisz('orto_tyl', L * .80)


def dach():
    im = cv2.imread(O + 'dach_tyl.png')[..., :3]; H, W = im.shape[:2]; m = np.zeros((H, W), bool); m[:52, 980:2000] = True; m[:150, 700:925] = True; m[:60, 1900:] = im[:60, 1900:].mean(2) > 150
    out = im.copy(); s1 = np.roll(im, 330, 1); s2 = np.roll(im, -60, 0); out[:150, 700:925] = s1[:150, 700:925]; q = m.copy(); q[:, 700:925] = False; out[q] = s2[q]
    a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 4)[..., None]; im = (out * np.clip(a * 1.5, 0, 1) + im * (1 - np.clip(a * 1.5, 0, 1))).astype(np.uint8); L = lin(im / 255.); zapisz('orto_dach_tyl', L * .48)
    lustro = lambda c: np.vstack([np.hstack([c, c[:, ::-1]]), np.hstack([c, c[:, ::-1]])[::-1]])
    def kafel(n, c, k, kol=None):
        L = lin(c / 255.); lo = cv2.GaussianBlur(L.astype(np.float32), (0, 0), 60); L = L / lo * lo.mean((0, 1)) * k
        if kol is not None: g = L.mean(2, keepdims=True); L = g / g.mean() * np.array(kol[::-1])
        zapisz(n, lustro(L), 2048)
    kafel('sciolka', im[690:1040, 60:600], .75); kafel('papa', im[330:800, 1790:2310], 1, (.025, .025, .028)); kafel('papa_tyl', im[330:800, 1790:2310], .62)


def firanki():
    """Koronka z ortofoto okien W1, W2 → alfa; poza szybami motyw uzupełniony powtórzeniem."""
    im = lin(cv2.imread(O + 'front.png')[..., :3] / 255.); Y = im[..., 1]
    for n, x0, x1, top, sash in (('W1', 470, 698, (134, 230), ((480, 565), (603, 697), (272, 490))), ('W2', 1105, 1338, (122, 218), ((1112, 1203), (1237, 1336), (260, 480)))):
        H, W = 560, x1 - x0; A = np.full((H, W), np.nan, np.float32); y0 = 100   # wiersze od y0
        def daj(r0, r1, c0, c1):
            p = Y[r0:r1, c0:c1]; b = cv2.GaussianBlur(p.astype(np.float32), (0, 0), 30); d = (p - b * .45) / (b * 1.1 + .02); A[r0 - y0:r1 - y0, c0 - x0:c1 - x0] = np.clip(d * 1.5 - .25, 0, 1)
        daj(*top, x0, x1); daj(*sash[2], *sash[0]); daj(*sash[2], *sash[1])
        r0, r1 = sash[2][0] - y0, sash[2][1] - y0; h = r1 - r0; ok = ~np.isnan(A[r0:r1]).any(0); kol = np.where(ok)[0]
        for c in range(W):   # słupek i brzegi: najbliższa znana kolumna odbita
            if not ok[c]: A[r0:r1, c] = A[r0:r1, kol[np.argmin(np.abs(kol - (2 * kol[np.argmin(np.abs(kol - c))] - c)))]]
        B = np.nan_to_num(A, nan=-1); roz = B[top[0] - y0:top[1] - y0]; kr = B[r0:r1]
        for r in range(H):
            if B[r].min() < 0: B[r] = np.where(B[r] < 0, kr[(r - r1) % h] if r >= r1 else roz[r % len(roz)], B[r])
        S = 4; a = cv2.resize(B, (W * S, H * S), interpolation=cv2.INTER_CUBIC); a = np.clip((a - .32) * 3.2 + .32, 0, 1)
        yy, xx = np.mgrid[0:H * S, 0:W * S]; siat = np.maximum((np.sin(xx * 2 * np.pi / 13) > .72), (np.sin(yy * 2 * np.pi / 13) > .72)).astype(np.float32); al = np.clip(np.maximum(a, siat * .55 + .10), 0, 1)
        c = np.dstack([np.full(al.shape, 206), np.full(al.shape, 214), np.full(al.shape, 216), al * 255]).astype(np.uint8); cv2.imwrite(T + f'firanka_{n}_kolor.png', c); print('firanka', n, c.shape)


for f in (front, szczyt, tyl, dach, firanki):
    if len(__import__('sys').argv) < 2 or f.__name__ in __import__('sys').argv: f()
