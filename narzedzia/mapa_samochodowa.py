"""Mapa w stylu polskiego atlasu samochodowego z lat 90. (PPWK) z danych prywatnej okolicy: build/okolica/mapa.json -> build/okolica/mapa.png i ramka w build/okolica/swiat.json.

mapa.json (poza repo, format w docs/POTOK.md): okno [x0, x1, y0, y1] w metrach, drogi [{rodzaj z OSM, nazwa, p}], lasy, woda, tory, budynki [[x, y, kąt, długość, szerokość]], miejsca {nazwa: [x, y]},
napisy [{t, x, y, rodzaj: miejscowosc|kierunek|dlugopis|numer, kat}]. Północ u góry.
.venv/bin/python narzedzia/mapa_samochodowa.py"""
import json, math, os
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); K = os.path.join(R, 'build', 'okolica'); D = json.load(open(os.path.join(K, 'mapa.json')))
x0, x1, y0, y1 = D['okno']; H = 1500; S = H / (y1 - y0); W = int(round((x1 - x0) * S)); Q = 2; s = S * Q; los = np.random.default_rng(1994)
PAPIER, ZABUD, LAS, WODA, CZARNY, CZERWONY, ZOLTY, BIALY = (250, 244, 224), (244, 208, 158), (188, 217, 160), (104, 164, 205), (38, 34, 34), (214, 52, 40), (252, 214, 74), (255, 253, 246)
P = lambda q: [((a - x0) * s, (y1 - b) * s) for a, b in q]
im = Image.new('RGB', (W * Q, H * Q), PAPIER); d = ImageDraw.Draw(im)
czc = lambda nazwa, r: ImageFont.truetype(os.path.join(K, '..', 'fabula', 'font', 'Caveat.ttf') if nazwa == 'pismo' else f'/usr/share/fonts/liberation/LiberationSans-{nazwa}.ttf', int(r * Q))


def linia(p, w, kolor):
    d.line(p, fill=kolor, width=max(1, int(w * Q)), joint='curve'); r = w * Q / 2
    for x, y in (p[0], p[-1]): d.ellipse((x - r, y - r, x + r, y + r), fill=kolor)


def kreskowana(p, w, kolor, kreska, przerwa):
    q = np.array(p); L = np.r_[0, np.hypot(*np.diff(q, axis=0).T).cumsum()]; f = lambda t: (np.interp(t, L, q[:, 0]), np.interp(t, L, q[:, 1])); t = 0
    while t < L[-1]: d.line([f(u) for u in np.linspace(t, min(t + kreska * Q, L[-1]), 4)], fill=kolor, width=int(w * Q)); t += (kreska + przerwa) * Q


def napis(x, y, t, cz, kolor=CZARNY, kat=0, tlo=PAPIER, obwodka=2.2, rozstaw=0):
    """Napis ze środkiem w punkcie, z obwódką w kolorze papieru, jak na mapach z podkładem"""
    if rozstaw: t = (' ' * rozstaw).join(t)
    b = cz.getbbox(t); o = int(obwodka * Q); k = Image.new('RGBA', (b[2] - b[0] + 4 * o + 8, b[3] - b[1] + 4 * o + 8), (*(tlo or kolor), 0)); ImageDraw.Draw(k).text((2 * o + 4 - b[0], 2 * o + 4 - b[1]), t, font=cz, fill=kolor, stroke_width=o if tlo else 0, stroke_fill=tlo)
    k = k.rotate(kat, resample=Image.BICUBIC, expand=True); im.paste(k, (int(x - k.width / 2), int(y - k.height / 2)), k)


# Teren: zabudowa jako zwarta plama wokół domów, lasy, woda
m = np.zeros((H // 4, W // 4), np.uint8)
for x, y, *_ in D['budynki']: cv2.circle(m, (int((x - x0) * S / 4), int((y1 - y) * S / 4)), int(27 * S / 4), 255, -1)
m = cv2.GaussianBlur(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8)), (0, 0), 3); im.paste(ZABUD, mask=Image.fromarray(cv2.resize(m, (W * Q, H * Q), interpolation=cv2.INTER_CUBIC)).point(lambda v: 255 if v > 127 else 0))
for q in D['lasy']: d.polygon(P(q), fill=LAS, outline=(120, 160, 98))
for q in D['woda']: (d.polygon(P(q), fill=(160, 204, 228), outline=WODA) if q[0] == q[-1] and len(q) > 3 else linia(P(q), 2, WODA))
siatka = 200; cz = czc('Bold', 21)      # kratki skorowidza
for i, x in enumerate(np.arange(math.ceil(x0 / siatka) * siatka, x1, siatka)): linia([((x - x0) * s, 0), ((x - x0) * s, H * Q)], .9, (128, 172, 200))
for i, y in enumerate(np.arange(math.ceil(y0 / siatka) * siatka, y1, siatka)): linia([(0, (y1 - y) * s), (W * Q, (y1 - y) * s)], .9, (128, 172, 200))

STYL = dict(primary=(15, CZERWONY), secondary=(13, CZERWONY), tertiary=(10, ZOLTY), unclassified=(8.5, BIALY), residential=(8.5, BIALY), service=(4, BIALY)); kolej = ['service', 'residential', 'unclassified', 'tertiary', 'secondary', 'primary']
for q in D['drogi']:
    if q['rodzaj'] == 'track': kreskowana(P(q['p']), 1.7, (92, 78, 62), 11, 6)
drogi = sorted((q for q in D['drogi'] if q['rodzaj'] in STYL), key=lambda q: kolej.index(q['rodzaj']))
for q in drogi: linia(P(q['p']), STYL[q['rodzaj']][0] + (3 if q['rodzaj'] != 'service' else 1.6), CZARNY)
for q in drogi: linia(P(q['p']), STYL[q['rodzaj']][0], STYL[q['rodzaj']][1])
for x, y, k, l, w in D['budynki']:
    c, z = math.cos(math.radians(k)), math.sin(math.radians(k)); l, w = max(l, 7) / 2, max(w, 6) / 2; d.polygon(P([(x + a * l * c - b * w * z, y + a * l * z + b * w * c) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]), fill=(92, 70, 60))
t = P(D['tory']); linia(t, 7.5, CZARNY); kreskowana(t, 4.2, BIALY, 24, 24)      # kolej: czarno-biała

# Znaki: stacja, kapliczka, pomnik przyrody, przejazd strzeżony
M = {k: P([v])[0] for k, v in D['miejsca'].items()}; u = Q
x, y = M['stacja']; d.rectangle((x - 15 * u, y - 9 * u, x + 15 * u, y + 9 * u), fill=BIALY, outline=CZARNY, width=3 * u); d.rectangle((x - 7 * u, y - 9 * u, x + 7 * u, y + 9 * u), fill=CZARNY)
x, y = M['kapliczka']; d.ellipse((x - 6 * u, y - 3 * u, x + 6 * u, y + 9 * u), fill=CZARNY); d.line((x, y - 20 * u, x, y), fill=CZARNY, width=3 * u); d.line((x - 7 * u, y - 14 * u, x + 7 * u, y - 14 * u), fill=CZARNY, width=3 * u)
x, y = M['wierzba']; d.line((x, y - 2 * u, x, y + 12 * u), fill=(40, 96, 48), width=4 * u); d.ellipse((x - 11 * u, y - 19 * u, x + 11 * u, y + 2 * u), fill=(66, 142, 72), outline=(30, 80, 40), width=2 * u)
x, y = M['przejazd']; [d.line((x - 15 * u, y + e * 11 * u, x + 15 * u, y - e * 11 * u), fill=k, width=w * u) for k, w in ((CZARNY, 7), (BIALY, 4)) for e in (-1, 1)]
nazwane = set()
for q in drogi:      # ulice wzdłuż najdłuższego odcinka
    if not q['nazwa'] or q['nazwa'] in nazwane: continue
    p = np.array(P(q['p'])); w = (p > 0).all(1) & (p[:, 0] < W * Q) & (p[:, 1] < H * Q); i = np.argmax(np.hypot(*np.diff(p, axis=0).T) * (w[1:] & w[:-1])); a, b = p[i], p[i + 1]
    if not (w[i] and w[i + 1]): continue
    k = math.degrees(math.atan2(-(b - a)[1], (b - a)[0])); k = k - 180 if k > 90 else k + 180 if k < -90 else k; n = np.array([math.sin(math.radians(k)), math.cos(math.radians(k))]); nazwane.add(q['nazwa']); napis(*((a + b) / 2 - n * 19 * Q), q['nazwa'], czc('Regular', 20), kat=k)
for n in D.get('napisy', []):
    (x, y), r, k = P([(n['x'], n['y'])])[0], n['rodzaj'], n.get('kat', 0)
    if r == 'miejscowosc': napis(x, y, n['t'], czc('Bold', 46), kat=k, rozstaw=1)
    elif r == 'kierunek': napis(x, y, n['t'], czc('Italic', 23), kat=k)
    elif r == 'numer': b = czc('Bold', 25).getbbox(n['t']); h = 15 * Q; w = (b[2] - b[0]) / 2 + 8 * Q; d.rounded_rectangle((x - w, y - h, x + w, y + h), 4 * Q, fill=CZERWONY, outline=BIALY, width=2 * Q); napis(x, y, n['t'], czc('Bold', 25), BIALY, tlo=None)
    else: napis(x, y, n['t'], czc('pismo', n.get('r', 62)), (24, 44, 142), kat=k, tlo=None)

# Długopis: dom zakreślony dwa razy
x, y = M['dom']; f = np.linspace(-.6, 4.3 * math.pi, 90); r = 58 * Q * (1 + .05 * np.sin(f * 1.3) + .03 * f / 6); d.line([(x + 1.25 * a * math.cos(b), y + a * math.sin(b) * .92) for a, b in zip(r, f)], fill=(24, 44, 142), width=int(3.4 * Q), joint='curve')
im = im.resize((W, H), Image.LANCZOS)

# Ramka z literami i cyframi skorowidza, tytuł, podziałka
B = 46; ark = Image.new('RGB', (W + 2 * B, H + 2 * B + 74), PAPIER); ark.paste(im, (B, B)); d = ImageDraw.Draw(ark); Q = 1; im = ark
d.rectangle((B - 1, B - 1, W + B, H + B), outline=CZARNY, width=2); d.rectangle((9, 9, W + 2 * B - 10, H + 2 * B - 10), outline=CZERWONY, width=4)
pola = lambda a, b: (lambda v: v[np.r_[True, np.diff(v) > 40]])(np.r_[a, np.arange(math.ceil((a + 1) / siatka) * siatka, b, siatka), b]); gx = pola(x0, x1); gy = pola(y0, y1)[::-1]; cz = czc('Bold', 24)
for i, (a, b) in enumerate(zip(gx[:-1], gx[1:])): [napis(B + ((a + b) / 2 - x0) * S, y, 'ABCDEFGHIJ'[i], cz, CZERWONY, tlo=None) for y in (29, H + B + 18)]
for i, (a, b) in enumerate(zip(gy[:-1], gy[1:])): [napis(x, B + (y1 - (a + b) / 2) * S, str(i + 1), cz, CZERWONY, tlo=None) for x in (28, W + B + 18)]
y = H + 2 * B + 20; d.text((22, y), 'POLSKA', font=czc('Bold', 36), fill=CZERWONY); d.text((182, y + 1), 'mapa samochodowa', font=czc('Regular', 34), fill=CZARNY); L = 200 * S; a = W + 2 * B - 40 - L; [d.rectangle((a + i * L / 4, y + 24, a + (i + 1) * L / 4, y + 32), fill=CZARNY if i % 2 == 0 else BIALY, outline=CZARNY) for i in range(4)]; d.text((a - 420, y + 6), 'dane: © autorzy OpenStreetMap', font=czc('Regular', 18), fill=(110, 100, 90)); d.text((a - 8, y - 4), '0', font=czc('Regular', 20), fill=CZARNY); d.text((a + L - 26, y - 4), '200 m', font=czc('Regular', 20), fill=CZARNY); d.text((620, y + 8), 'wydanie VII, 1994', font=czc('Italic', 23), fill=(90, 84, 80))

# Wiek: zgięcia, przetarcia na krzyżach zgięć, kawa, druk lekko rozjechany
a = np.asarray(im, np.float32) / 255; h, w = a.shape[:2]; a[..., 0] = np.roll(a[..., 0], 1, 1); a[..., 2] = np.roll(a[..., 2], 1, 0); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); szum = lambda k, z: cv2.resize(np.random.default_rng(z).normal(size=(h // k + 2, w // k + 2)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
ZX, ZY = [w * .25, w * .5, w * .75], [h * .5]; cien = np.zeros((h, w), np.float32); starte = np.zeros((h, w), np.float32)
for i, (o, c) in enumerate([(xx, v) for v in ZX] + [(yy, v) for v in ZY]):
    e = o - c - szum(180, i) * 1.2; zn = 1 if i % 2 else -1; cien += zn * .055 * np.sign(e) * np.exp(-np.abs(e) / 90) - .10 * np.exp(-(e / 2.2) ** 2); starte += np.exp(-(e / 2.6) ** 2) * np.clip(.35 + .5 * szum(24, 20 + i), 0, 1)
for cx in ZX:
    for cy in ZY: starte += 1.3 * np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / 90) * (1 + .5 * szum(6, 41))
starte = np.clip(starte, 0, 1)[..., None]; a = a * (1 - .75 * starte) + np.array([.95, .92, .85], np.float32) * .75 * starte
r = np.hypot(xx - w * .16, yy - h * .80) + 3 * szum(60, 7); kawa = .20 * np.exp(-((r - 118) / 5.5) ** 2) + .07 * (r < 118) * (.8 + .3 * szum(40, 9)); kawa += .12 * np.exp(-((np.hypot(xx - w * .16 - 26, yy - h * .80 + 14) - 119) / 3) ** 2) * (xx > w * .16)
a = a * (1 - kawa[..., None] * np.array([.55, 1.0, 1.55], np.float32)); a *= 1 + cien[..., None] + .012 * szum(3, 3)[..., None] + .03 * szum(260, 4)[..., None]; brzeg = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)); a *= 1 - .22 * np.exp(-brzeg / 26)[..., None] * np.array([.5, .8, 1.2], np.float32)
Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(os.path.join(K, 'mapa.png')); p = os.path.join(K, 'swiat.json'); j = json.load(open(p)); j['ramka'] = [B / w, B / h, W / w, H / h]; json.dump(j, open(p, 'w')); print('GOTOWE', w, h, B, W, H)      # gdzie na arkuszu leży mapa (Swiat.NaMapie)
