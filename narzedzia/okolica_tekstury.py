"""Tekstury okolicy (blender/okolica.py) w build/tekstury/ok_*: tynki, eternit, blachodachówka, łatany asfalt, atlas okien i drzwi, witki wierzby. Wszystko rysowane.
.venv/bin/python narzedzia/okolica_tekstury.py [nazwa...]"""
import sys

import cv2
import numpy as np
ARG = sys.argv[1:]; sys.argv = [sys.argv[0], '-']      # tekstury.py przy imporcie liczy tylko podane nazwy: tu żadnej
from tekstury import fbm, load, normal_from_height, s2l, save

N = 1024; prog = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1); w = lambda a: a[..., None]
mix = lambda a, b, k: a * (1 - w(k)) + np.asarray(b, np.float32) * w(k)
smugi = lambda s, n=N, f=48: cv2.resize(fbm(24, n, 3, f, s), (n, n), interpolation=cv2.INTER_CUBIC)      # zacieki: wąskie w poziomie, długie w pionie


def tynk():
    """Tynk nakrapiany z zaciekami, kafel 3 m; trzy barwy z tego samego rysunku."""
    for i, (n, kol) in enumerate(dict(ok_tynk_sz=(.235, .222, .198), ok_tynk_zo=(.47, .395, .255), ok_tynk_bi=(.56, .545, .50)).items()):
        a, b, c = fbm(N, N, 5, 6, 11 + i), fbm(N, N, 3, 180, 21 + i), smugi(31 + i); k = np.ones((N, N, 3), np.float32) * kol * w(.72 + .34 * a + .30 * (b - .5)) * w(1 - .30 * prog(c, .52, .85))
        r = prog(fbm(N, N, 5, 5, 41 + i), .68, .73) * (.8 if i == 0 else .45); k = mix(k, (.19, .175, .155), r); rys = np.abs(fbm(N, N, 4, 5, 51 + i) - .5); k *= w(1 - .45 * (1 - prog(rys, 0, .004)) * prog(a, .45, .6))
        save(n, np.clip(k, 0, .8), normal_from_height(.5 * b + .3 * a - .5 * r, 5), .88 + .1 * a)


def eternit():
    """Płyty faliste azbestowe: 1,2 m szerokości, zakłady co 1,1 m, porosty i mech w dolinach. Kafel 2,4 m, fale wzdłuż v."""
    y, x = np.mgrid[0:N, 0:N].astype(np.float32) / N; f = .5 + .5 * np.cos(x * 2 * np.pi * 14); plyta = np.floor(x * 2) + 2 * np.floor(y * 2 + .5 * (np.floor(x * 2) % 2)); los = np.modf(np.sin(plyta * 91.7 + 3) * 4375.5)[0] ** 2
    zak = (y * 2 + .5 * (np.floor(x * 2) % 2)) % 1; szew = 1 - prog(np.minimum(zak, 1 - zak), 0, .012); a, b = fbm(N, N, 5, 6, 61), fbm(N, N, 4, 60, 62); k = np.ones((N, N, 3), np.float32) * (.205, .200, .188) * w((.70 + .45 * a) * (.86 + .22 * los)) * w(.72 + .34 * f)
    k = mix(k, (.33, .335, .27), prog(b * .6 + a * .4, .56, .66) * .65); k = mix(k, (.055, .075, .022), prog(fbm(N, N, 5, 8, 63) + .25 * (1 - f), .68, .92) * .7); k *= w(1 - .65 * szew)
    save('ok_eternit', np.clip(k, 0, .7), normal_from_height(f * 1.6 + .10 * b - .8 * szew, 16), .9 + .08 * a)


def dachowka():
    """Blachodachówka: moduł 0,19 × 0,35 m, kafel 2,1 m."""
    y, x = np.mgrid[0:N, 0:N].astype(np.float32) / N; f = .5 + .5 * np.cos(x * 2 * np.pi * 11); s = (y * 6 + .10 * f) % 1; h = f * .9 + (1 - s) * .8; a, b = fbm(N, N, 5, 5, 71), smugi(72)
    for n, kol in dict(ok_dachowka=(.205, .052, .032), ok_dachowka_br=(.082, .046, .034)).items(): save(n, np.ones((N, N, 3), np.float32) * kol * w(.75 + .4 * a) * w(.80 + .25 * f) * w(1 - .55 * prog(s, .90, 1)) * w(1 - .3 * prog(b, .6, .9)), normal_from_height(h, 14), .42 + .25 * a)


def asfalt():
    """Jezdnia w poprzek u (0–1 = jezdnia z poboczami), wzdłuż v 11,2 m: koleiny, łaty, pęknięcia, wykruszone krawędzie."""
    H, W = 2048, 1024; y, x = np.mgrid[0:H, 0:W].astype(np.float32); u = x / W; d = s2l(load('asphalt_02', 'kolor', N)[..., ::-1].astype(np.float32) / 255) if load('asphalt_02', 'kolor', N) is not None else np.repeat(w(.10 + .10 * fbm(N, N, 4, 128, 80)), 3, 2)
    d = d / d.mean(); d = np.tile(d.mean(-1, keepdims=True), (2, 1, 1)); a, b, c = fbm(H, W, 5, 6, 81), fbm(H, W, 4, 40, 82), fbm(H, W, 3, 200, 83); k = np.ones((H, W, 3), np.float32) * (.098, .096, .092) * d ** .8 * w(.72 + .5 * a)
    kol = np.exp(-((np.abs(u - .5) - .17) / .06) ** 2); k *= w(1 + .20 * kol); h = .4 * c - .12 * kol; g = np.random.default_rng(8)
    for _ in range(7):      # łaty: ciemniejsze, z zalanym smołą brzegiem
        cx, cy, bx, by = g.uniform(.2, .8) * W, g.uniform(0, H), g.uniform(50, 170), g.uniform(60, 300); e = np.maximum(np.abs(x - cx + 24 * (a - .5)) / bx, np.abs((y - cy + H / 2) % H - H / 2 + 30 * (b - .5)) / by); m = 1 - prog(e, .97, 1.0); t = g.uniform(.62, .88); k = k * w(1 - m * (1 - t)); k *= w(1 - .55 * np.exp(-((e - 1) / .03) ** 2)); h += .25 * m
    p = np.minimum(np.abs(fbm(H, W, 5, 7, 84) - .5), np.abs(fbm(H, W, 5, 11, 85) - .5)); pe = (1 - prog(p, .0015, .006)) * prog(a, .40, .52); k *= w(1 - .75 * pe); h -= .6 * pe
    br = prog(np.abs(u - .5) + .10 * (b - .5) + .05 * (c - .5), .395, .425); zw = np.array([.215, .180, .135]) * w(.55 + .8 * c) * w(.7 + .6 * a); tr = prog(np.abs(u - .5) + .16 * (b - .5), .435, .485); zw = mix(zw, (.060, .082, .026), tr * .85) * w(.6 + .8 * c); k = k * w(1 - br) + zw * w(br); h = h - .5 * br + .5 * br * c
    save('ok_asfalt', np.clip(k, 0, .6), normal_from_height(h, 5), .86 + .1 * br - .06 * kol)


def polna():
    """Droga gruntowa: dwie koleiny, trawa pośrodku i po bokach; u w poprzek, v 5,2 m wzdłuż."""
    y, x = np.mgrid[0:N, 0:N].astype(np.float32) / N; a, b, c = fbm(N, N, 5, 6, 91), fbm(N, N, 4, 40, 92), fbm(N, N, 3, 220, 93); z = np.array([.200, .150, .100]) * w(.6 + .55 * a) * w(.72 + .55 * c); ka = prog(c * .5 + b * .5, .63, .70); z = mix(z, (.30, .28, .25), ka * .6)
    t = np.array([.062, .092, .026]) * w(.45 + 1.1 * c) * w(.6 + .8 * b); o = np.abs(np.abs(x - .5) - .27) + .16 * (b - .5) + .06 * (c - .5); m = prog(o, .10, .15); save('ok_polna', np.clip(z * w(1 - m) + t * w(m), 0, .6), normal_from_height(.5 * c + .5 * m + .3 * ka, 6), .95 + 0 * a)


OKNA = ('okno_f', 'okno_c', 'okno_3', 'okno_male', 'okno_z', 'okno_st', 'luksfery', 'okno_dl', 'drzwi_br', 'drzwi_bi', 'drzwi_st', 'drzwi_balk', 'garaz', 'wrota_zi', 'wrota_br', 'wrota_st')


def okna():
    """Atlas 4 × 4: okna z firankami, drzwi, wrota (kolejność w OKNA). Szkło gładkie, reszta matowa."""
    K = 512; g = np.random.default_rng(5); A = np.zeros((4 * K, 4 * K, 3), np.float32); R = np.full((4 * K, 4 * K), .7, np.float32); n0, n1 = fbm(K, K, 5, 6, 95), fbm(K, K, 3, 90, 96); yy, xx = np.mgrid[0:K, 0:K].astype(np.float32) / K
    for i, n in enumerate(OKNA):
        c = np.zeros((K, K, 3), np.float32); r = np.full((K, K), .65, np.float32)
        def pr(x0, y0, x1, y1, kol, sz=None, m=1.): q = np.s_[int(y0 * K):int(round(y1 * K)), int(x0 * K):int(round(x1 * K))]; c[q] = np.asarray(kol, np.float32) * w(.86 + .28 * n0[q]) * m; r[q] = .6 if sz is None else sz
        def szyba(x0, y0, x1, y1, fir=0., zas=None):
            q = np.s_[int(y0 * K):int(round(y1 * K)), int(x0 * K):int(round(x1 * K))]; nieb = 1 - (yy[q] - y0) / (y1 - y0); c[q] = np.array([.030, .034, .038]) + np.array([.035, .042, .050]) * w(nieb * .8); r[q] = .06
            if fir: f = .5 + .5 * np.sin(xx[q] * 150 + 5 * n0[q]); c[q] = c[q] * (1 - .75 * fir) + np.array([.50, .50, .47]) * w(.55 + .35 * f) * fir * .75; r[q] = .12
            if zas is not None: b = np.minimum(xx[q] - x0, x1 - xx[q]) / (x1 - x0) < .2; c[q] = np.where(w(b), np.asarray(zas) * w(.6 + .5 * np.sin(xx[q] * 190) ** 2), c[q])
        BI, BR = (.62, .62, .59), (.13, .062, .034)
        if n in ('okno_f', 'okno_c', 'okno_z', 'okno_st', 'okno_3', 'okno_male', 'okno_dl'):
            ra = BR if n == 'okno_st' else (.40, .41, .40) if n == 'okno_dl' else BI; pr(0, 0, 1, 1, ra); kw = {'okno_3': 3, 'okno_male': 1, 'okno_dl': 5}.get(n, 2)
            for j in range(kw):
                x0, x1 = j / kw + .045, (j + 1) / kw - .045; pr(x0 - .012, .038, x1 + .012, .962, ra, m=.72); pol = [(.05, .95)] if n != 'okno_st' else [(.05, .30), (.36, .95)]
                for a, b in pol: szyba(x0, a, x1, b, dict(okno_f=.9, okno_3=.75, okno_z=.35, okno_male=.5).get(n, .0) if g.random() < .9 else 0, dict(okno_z=(.28, .10, .06), okno_st=(.30, .26, .16)).get(n))
        elif n == 'luksfery':
            pr(0, 0, 1, 1, (.35, .35, .33))
            for a in range(6):
                for b in range(6): q = np.s_[int((a + .06) / 6 * K):int((a + .94) / 6 * K), int((b + .06) / 6 * K):int((b + .94) / 6 * K)]; e = np.hypot(xx[q] * 6 - b - .5, yy[q] * 6 - a - .5); c[q] = np.array([.16, .21, .20]) * w(.7 + .9 * np.exp(-((e - .28) / .09) ** 2)); r[q] = .15
        elif n.startswith('drzwi'):
            kol = dict(drzwi_br=(.115, .052, .028), drzwi_bi=(.55, .55, .52), drzwi_st=(.10, .13, .12), drzwi_balk=BI)[n]; pr(0, 0, 1, 1, kol, m=.6); pr(.05, .025, .95, 1, kol)
            if n == 'drzwi_balk': szyba(.12, .06, .47, .66, .8); szyba(.53, .06, .88, .66, .8); pr(.12, .72, .47, .95, kol, m=.85); pr(.53, .72, .88, .95, kol, m=.85)
            elif n != 'drzwi_st': szyba(.30, .10, .70, .46, .3); pr(.18, .54, .82, .72, kol, m=.75); pr(.18, .77, .82, .94, kol, m=.75); pr(.84, .50, .90, .56, (.45, .43, .38), .3)
            else: pr(.10, .06, .90, .48, kol, m=1.25); pr(.10, .53, .90, .96, kol, m=1.15); pr(.82, .49, .90, .53, (.4, .4, .4), .3)
        else:
            kol = dict(garaz=(.30, .30, .28), wrota_zi=(.055, .095, .060), wrota_br=(.095, .048, .030), wrota_st=(.16, .15, .14))[n]; il = 14 if n != 'garaz' else 9; pr(0, 0, 1, 1, kol)
            for j in range(il): x0 = j / il; q = np.s_[:, int(x0 * K):int((j + 1) / il * K)]; c[q] *= g.uniform(.72, 1.22); c[:, int(x0 * K):int(x0 * K) + 5] *= .30
            for a in (.12, .52, .88) if n != 'garaz' else (): pr(0, a, 1, a + .055, kol, m=.8)
            c[:, K // 2 - 4:K // 2 + 4] *= .15; c *= w(1 - .55 * prog(yy, .86, 1.) * n0); rd = prog(n0, .64, .72) * (.75 if n in ('wrota_st', 'garaz') else .2); c[:] = mix(c, (.115, .050, .024), rd)
        c *= w(.85 + .3 * n1); a, b = i // 4 * K, i % 4 * K; A[a:a + K, b:b + K] = c; R[a:a + K, b:b + K] = np.where(r < .2, r, r + .25 * n0)
    save('ok_okna', np.clip(A, 0, .8), None, R, q=93)


def wierzba():
    """Karta witek: zwisają od górnej krawędzi, wąskie młode listki."""
    W, H = 512, 1024; S = 2; g = np.random.default_rng(12); a = np.zeros((H * S, W * S), np.uint8); c = np.zeros((H * S, W * S, 3), np.float32); c[:] = (.115, .165, .035)
    for i in range(17):
        x0 = (i + .5 + g.uniform(-.4, .4)) / 17 * W * S; L = H * S * g.uniform(.55, .99); t = np.linspace(0, 1, 60); x = x0 + g.normal(0, 26) * t + 14 * np.sin(t * g.uniform(3, 8) + g.uniform(0, 6)); y = t * L; P = np.stack([x, y], 1)
        cv2.polylines(a, [P.astype(np.int32)], False, 255, 4, cv2.LINE_AA); cv2.polylines(c, [P.astype(np.int32)], False, (.16, .125, .035), 5)
        for q in np.arange(20, L, 13.):
            k = np.interp(q, y, x); s = g.choice([-1, 1]); an = np.radians(g.uniform(8, 34)) * s; dl = g.uniform(34, 62) * (1 - .35 * q / L); d = np.array([np.sin(an), np.cos(an)]); n = np.array([d[1], -d[0]]); o = np.array([k, q]); u = np.linspace(0, 1, 7); gr = np.sin(np.pi * u ** .8) * g.uniform(3.2, 5.2)
            pol = np.concatenate([o + d * (u * dl)[:, None] + n * gr[:, None], (o + d * (u * dl)[:, None] - n * gr[:, None])[::-1]]).astype(np.int32); j = g.uniform(.65, 1.45); cv2.fillPoly(a, [pol], 255, cv2.LINE_AA); cv2.fillPoly(c, [pol], tuple(float(v) for v in np.array([.150, .215, .045]) * j * (1, g.uniform(.92, 1.05), g.uniform(.7, 1.3))))
    a = cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; c = cv2.resize(c, (W, H), interpolation=cv2.INTER_AREA); save('ok_wierzba', np.clip(c, 0, .8), None, None, np.clip(a * 1.5, 0, 1))


for n in ARG or ('tynk', 'eternit', 'dachowka', 'asfalt', 'polna', 'okna', 'wierzba'): globals()[n](); print(n)
