"""Tekstury stacji kolejowej w build/tekstury/st_*: cegła rysowana cegła po cegle (kolory z palety elewacji, bez napisów),
tablice, tłuczeń, asfalt peronu i trelinka z Poly Haven (CC0). Tablice krojem Liberation Sans.
.venv/bin/python narzedzia/stacja_tekstury.py"""
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.argv = [sys.argv[0], '-']      # tekstury.py przy imporcie liczy tylko podane nazwy: tu żadnej
from tekstury import fbm, graded, l2s, normal_from_height, s2l, save

S, L, H, FUGA = 2048, 8, 28, 9      # kafel 2,24 m: 8 wozówek × 28 warstw po 8 cm


def cegla(nazwa, paleta, wagi, fuga, seed, odpryski=.05, sadza=.0):
    """Wątek krzyżykowy: warstwa wozówek i warstwa główek na zmianę, wozówki co drugą warstwę przesunięte o pół cegły."""
    g = np.random.default_rng(seed); kol = np.zeros((S, S, 3), np.float32); hgt = np.zeros((S, S), np.float32); rgh = np.full((S, S), .92, np.float32)
    n1, n2, n3 = fbm(S, S, 5, 8, seed), fbm(S, S, 4, 64, seed + 1), fbm(S, S, 3, 256, seed + 2); yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    wx, wy = xx + (fbm(S, S, 3, 32, seed + 3) - .5) * 7, yy + (fbm(S, S, 3, 32, seed + 4) - .5) * 7      # nierówne krawędzie
    kol[:] = np.asarray(fuga) * (.75 + .5 * n2[..., None]); hgt[:] = .10 + .10 * n3
    paleta = np.asarray(paleta, np.float32); rysy = fbm(S, S, 3, 128, seed + 5); smugi = cv2.resize(fbm(256, S, 4, 32, seed + 6), (S, S), interpolation=cv2.INTER_LINEAR)
    for r in range(H):
        y0, y1 = r * S / H, (r + 1) * S / H; w = S / L if r % 2 == 0 else S / L / 2; o = {0: 0, 1: S / L / 4, 2: S / L / 2, 3: S / L / 4}[r % 4]
        for k in range(int(round(S / w))):
            x0 = k * w + o + g.normal(0, 2); x1 = (k + 1) * w + o + g.normal(0, 2); f = FUGA / 2 + g.uniform(-1, 1.5); dy = g.normal(0, 1.2, 2)
            c = paleta[g.choice(len(paleta), p=wagi)] * g.uniform(.82, 1.18) * g.normal(1, .035, 3); jasn = g.uniform(-.12, .12); chip = g.random() < odpryski * 1.6; cx, cy, cr = g.uniform(x0, x1), g.uniform(y0, y1), g.uniform(18, 60)
            for p in ((0, S) if x1 > S - 8 or x0 < 8 else (0,)):
                a, b = int(np.floor(x0 - p - 8)), int(np.ceil(x1 - p + 8)); a, b = max(a, 0), min(b, S); t, d = max(int(y0) - 6, 0), min(int(y1) + 6, S)
                if a >= b: continue
                q = np.s_[t:d, a:b]; X, Y = wx[q] + p, wy[q]; e = np.minimum(np.minimum(X - x0 - f, x1 - f - X), np.minimum(Y - y0 - f + dy[0], y1 - f - Y + dy[1])); m = np.clip(e / 3 + .5, 0, 1)
                lic = c * (.70 + .30 * n1[q][..., None] + .34 * n2[q][..., None] + .22 * (n3[q][..., None] - .5)) * (1 + jasn) * (.90 + .22 * smugi[q][..., None]); h = .72 + .06 * n2[q] + .05 * n3[q] + jasn * .25 - .28 * np.clip(1 - e / 9, 0, 1) ** 2
                rv = .74 + .2 * n2[q]
                if chip:      # odbite lico: jaśniejsza, pomarańczowa, chropowata głębia
                    z = np.clip((cr - np.hypot(X - cx, (Y - cy) * 1.3) + (n3[q] - .5) * 60 + (n2[q] - .5) * 50) / 3, 0, 1); lic = lic * (1 - z[..., None]) + np.array([.34, .150, .080], np.float32) * (.6 + .7 * n3[q][..., None]) * z[..., None]; h = h - .22 * z + .12 * z * n3[q]; rv = rv * (1 - z) + .97 * z
                kol[q] = kol[q] * (1 - m[..., None]) + lic * m[..., None]; hgt[q] = hgt[q] * (1 - m) + h * m; rgh[q] = rgh[q] * (1 - m) + rv * m
    # zaprawa rozmazana po licach, drobne rysy i sadza
    s = np.clip((fbm(S, S, 4, 16, seed + 7) - .60) * 5, 0, 1)[..., None] * .30; kol = kol * (1 - s) + np.asarray(fuga, np.float32) * s; kol *= 1 - .30 * np.clip(rysy - .62, 0, 1)[..., None] * 3
    if sadza: kol *= 1 - sadza * np.clip((fbm(S, S, 3, 6, seed + 8) - .40) * 3, 0, 1)[..., None]
    save(nazwa, np.clip(kol, 0, .8), normal_from_height(hgt, 9.0), rgh, q=91); print(nazwa, kol.reshape(-1, 3).mean(0).round(3))


CIEMNA = [(.150, .088, .066), (.110, .070, .058), (.205, .125, .085), (.250, .165, .100), (.075, .052, .048), (.225, .100, .060), (.290, .205, .120)]
JASNA = [(.335, .250, .180), (.290, .205, .145), (.390, .300, .215), (.300, .180, .125), (.360, .290, .190), (.215, .150, .110)]


def tablice():
    """Atlas 1024×1024: tablica na elewacji, tablica peronowa, żółta ostrzegawcza, skrzynka pocztowa, blat zegara."""
    im = Image.new('RGB', (1024, 1024), (90, 90, 90)); d = ImageDraw.Draw(im); F = lambda r: ImageFont.truetype('/usr/share/fonts/liberation/LiberationSans-Bold.ttf', r)
    def napis(t, box, r, kolor, odstep=0):
        f = F(r); w = sum(d.textlength(c, f) + odstep for c in t) - odstep; x = (box[0] + box[2] - w) / 2; y = (box[1] + box[3]) / 2
        for c in t: d.text((x, y), c, kolor, f, anchor='lm'); x += d.textlength(c, f) + odstep
    d.rectangle((0, 0, 1023, 229), fill=(172, 182, 168)); d.rectangle((14, 14, 1009, 215), outline=(120, 134, 124), width=5); napis('DOMANIEWICE', (0, 0, 1023, 229), 112, (52, 78, 78), 12)
    d.rectangle((0, 240, 1023, 499), fill=(226, 226, 220)); d.rectangle((10, 250, 1013, 489), outline=(28, 28, 28), width=6); napis('DOMANIEWICE', (0, 240, 1023, 499), 122, (22, 22, 22), 6)
    d.rectangle((0, 510, 499, 809), fill=(222, 178, 26)); d.rectangle((9, 519, 490, 800), outline=(24, 22, 18), width=5); [napis(t, (120, y, 490, y + 50), 38, (24, 22, 18)) for t, y in (('SIEĆ TRAKCYJNA', 545), ('POD NAPIĘCIEM', 600), ('NIE DOTYKAĆ', 690))]
    d.polygon([(70, 610), (24, 700), (116, 700)], outline=(24, 22, 18), width=6); d.polygon([(74, 632), (56, 668), (70, 666), (62, 692), (88, 656), (72, 658)], fill=(24, 22, 18))
    d.rectangle((510, 510, 1023, 809), fill=(176, 24, 22)); napis('POCZTA', (510, 510, 1023, 700), 104, (232, 230, 224), 6); d.rectangle((700, 740, 830, 762), fill=(60, 20, 18))
    d.rectangle((0, 820, 203, 1023), fill=(20, 20, 20)); d.ellipse((6, 826, 197, 1017), fill=(230, 228, 218)); [d.line((101 + 84 * np.sin(a), 921 - 84 * np.cos(a), 101 + (62 if i % 3 == 0 else 72) * np.sin(a), 921 - (62 if i % 3 == 0 else 72) * np.cos(a)), fill=(20, 20, 20), width=8 if i % 3 == 0 else 4) for i, a in enumerate(np.arange(12) * np.pi / 6)]; d.line((101, 921, 101 - 40, 921 - 28), fill=(15, 15, 15), width=9); d.line((101, 921, 101 + 34, 921 - 62), fill=(15, 15, 15), width=6)
    c = s2l(np.asarray(im, np.float32) / 255); n = fbm(1024, 1024, 5, 8, 3)[..., None]; r = np.clip((fbm(1024, 1024, 4, 24, 5) - .66) * 9, 0, 1)[..., None]; c = c * (.72 + .5 * n) * (1 - r * .5) + np.array([.10, .05, .03]) * r * .25
    save('st_tablice', np.clip(c, 0, .85), None, .45 + .3 * n[..., 0], q=92)


def galazki():
    """Karty 2×2: kasztan w kwiecie, kasztan, dwie gałęzie świerka. Rysowane w 2×, nasada u góry karty."""
    W = 1024; kol = np.zeros((2 * W, 2 * W, 3), np.float32); a = np.zeros((2 * W, 2 * W), np.uint8); g = np.random.default_rng(4); kol[:] = (.055, .090, .022)
    def lisc(x, y, kat, dl, c):      # palczasty liść kasztana: siedem listków
        for i in range(7):
            f = kat + (i - 3) * .52; l = dl * (1 - .10 * abs(i - 3)); t = np.linspace(0, 1, 14); w = dl * .17 * np.sin(np.pi * t ** 1.7) + .5; d, n = np.array([np.cos(f), np.sin(f)]), np.array([-np.sin(f), np.cos(f)])
            P = np.concatenate([[x, y] + d * (t * l)[:, None] + n * w[:, None], ([x, y] + d * (t * l)[:, None] - n * w[:, None])[::-1]]).astype(np.int32); k = np.asarray(c) * g.uniform(.75, 1.25); cv2.fillPoly(kol, [P], k.tolist()); cv2.fillPoly(a, [P], 255); cv2.line(kol, (int(x), int(y)), tuple((np.array([x, y]) + d * l * .92).astype(int).tolist()), (k * 1.6).tolist(), 2)
    for q in range(2):
        ox = q * W; cv2.line(a, (ox + W // 2, 0), (ox + W // 2, 820), 255, 13); cv2.line(kol, (ox + W // 2, 0), (ox + W // 2, 820), (.06, .045, .03), 13)
        for k in range(15): f = g.uniform(0, 1); s = 1 if k % 2 else -1; x, y = ox + W / 2 + s * g.uniform(90, 330), 110 + k * 50; cv2.line(a, (ox + W // 2, int(y - 50)), (int(x), int(y)), 255, 5); lisc(x, y, np.pi / 2 - s * g.uniform(.2, 1.1), g.uniform(120, 185), (.085, .165, .030) if g.random() < .7 else (.130, .215, .045))
        for k in range(3 if q == 0 else 0):      # świece kwiatów
            x, y = ox + W / 2 + g.uniform(-230, 230), g.uniform(330, 700)
            for _ in range(110): t = g.uniform(0, 1); px, py = int(x + g.normal(0, 26 * (1 - t) + 4)), int(y - 170 * t + 60); cv2.circle(a, (px, py), 7, 255, -1); cv2.circle(kol, (px, py), 7, (np.array([.62, .60, .50]) * g.uniform(.7, 1.1)).tolist(), -1)
    for q in range(2):
        ox, oy = q * W, W; t = np.linspace(0, 1, 60)
        def igly(x0, y0, x1, y1, w):
            n = int(np.hypot(x1 - x0, y1 - y0) / 3.2); d = np.array([x1 - x0, y1 - y0]) / np.hypot(x1 - x0, y1 - y0)
            cv2.line(a, (int(x0), int(y0)), (int(x1), int(y1)), 255, 6); cv2.line(kol, (int(x0), int(y0)), (int(x1), int(y1)), (.055, .038, .024), 6)
            for k in range(n):
                u = k / n; b = np.array([x0 + (x1 - x0) * u, y0 + (y1 - y0) * u])
                for s in (-1, 1): f = np.arctan2(d[1], d[0]) + s * g.uniform(.6, 1.1); e = b + np.array([np.cos(f), np.sin(f)]) * w * g.uniform(.7, 1.1) * (1 - .4 * u); c = np.array([.030, .062, .030]) * g.uniform(.6, 1.5); cv2.line(a, tuple(b.astype(int).tolist()), tuple(e.astype(int).tolist()), 255, 4); cv2.line(kol, tuple(b.astype(int).tolist()), tuple(e.astype(int).tolist()), c.tolist(), 4)
        igly(ox + W / 2, oy, ox + W / 2, oy + 980, 34)
        for k in range(17): y = oy + 60 + k * 52; l = 390 * (1 - k / 19) * g.uniform(.8, 1.05); s = 1 if (k + q) % 2 else -1; igly(ox + W / 2, y, ox + W / 2 + s * l, y + l * .42, 30)
    kol = cv2.resize(kol, (W, W), interpolation=cv2.INTER_AREA); a = cv2.resize(a, (W, W), interpolation=cv2.INTER_AREA) / 255.
    save('st_galazki', kol, None, None, a)


if __name__ == '__main__':
    galazki()
    cegla('st_cegla', CIEMNA, [.26, .17, .20, .13, .08, .09, .07], (.175, .150, .125), 11, .05, .25)
    cegla('st_cegla_j', JASNA, [.28, .22, .18, .12, .12, .08], (.270, .235, .195), 23, .03, .12)
    tablice()
    for n, t, k, kw in (('st_tluczen', 'gravel_stones', (.205, .182, .160), dict(desat=.5, contrast=.9)), ('st_asfalt', 'asphalt_02', (.155, .150, .145), dict(contrast=.8)), ('st_podklad', 'weathered_brown_planks', (.105, .082, .062), dict(desat=.4)), ('st_trelinka', 'hexagonal_concrete_paving', (.230, .215, .190), dict(contrast=1.0))): save(n, *graded(t, k, 1024, **kw))
