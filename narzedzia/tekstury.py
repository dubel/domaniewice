"""Przygotowuje tekstury sceny w build/tekstury/: kolor (sRGB, JPG), normalne (GL), mr (G = szorstkość).

Źródła: build/tekstury_src (Poly Haven, CC0; narzedzia/pobierz_tekstury.py) + wzory proceduralne (tapety, kilim,
firanki, chodnik, narzuta) rysowane tutaj. Kolor średni każdego materiału ustawiany na albedo odczytane z kadrów
(liniowe RGB), z tekstury bierzemy tylko detal (stosunek do średniej), więc balans bieli zdjęć źródłowych nie przecieka.

.venv/bin/python narzedzia/tekstury.py [nazwa ...]
"""
import os, sys
import numpy as np, cv2

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SRC = os.path.join(ROOT, 'build', 'tekstury_src')
OUT = os.path.join(ROOT, 'build', 'tekstury')
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)


def s2l(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def l2s(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def load(tid, nm, size):
    im = cv2.imread(os.path.join(SRC, tid, nm + '.jpg'), cv2.IMREAD_UNCHANGED)
    if im is None: return None
    if size and im.shape[0] != size:
        im = cv2.resize(im, (size, size), interpolation=cv2.INTER_AREA)
    return im


def save(name, kolor_lin=None, normal=None, rough=None, alpha=None, q=90):
    if kolor_lin is not None:
        c = (l2s(kolor_lin) * 255 + 0.5).astype(np.uint8)[..., ::-1]
        if alpha is not None:
            c = np.dstack([c, (np.clip(alpha, 0, 1) * 255).astype(np.uint8)])
            cv2.imwrite(os.path.join(OUT, name + '_kolor.png'), c)
        else:
            cv2.imwrite(os.path.join(OUT, name + '_kolor.jpg'), c, [cv2.IMWRITE_JPEG_QUALITY, q])
    if normal is not None:
        cv2.imwrite(os.path.join(OUT, name + '_normal.jpg'), normal, [cv2.IMWRITE_JPEG_QUALITY, 92])
    if rough is not None:
        r = (np.clip(rough, 0, 1) * 255).astype(np.uint8)
        mr = np.dstack([np.zeros_like(r), r, np.full_like(r, 255)])  # BGR: B=metal 0? -> glTF: R unused, G rough, B metal
        mr[..., 0] = 0  # B (metal) = 0
        mr[..., 2] = 255  # R = occlusion/unused
        cv2.imwrite(os.path.join(OUT, name + '_mr.jpg'), mr, [cv2.IMWRITE_JPEG_QUALITY, 92])


def graded(tid, target, size=2048, desat=0.5, contrast=1.0, rough_mul=1.0, rough_add=0.0, normal=True):
    """Detal z tekstury, średnia = target (liniowe RGB)."""
    c = s2l(load(tid, 'kolor', size)[..., ::-1].astype(np.float32) / 255)
    m = c.reshape(-1, 3).mean(0)
    d = c / m
    lum = (d * (0.2126, 0.7152, 0.0722)).sum(-1, keepdims=True)
    d = d * (1 - desat) + lum * desat
    out = np.asarray(target, np.float32) * np.power(np.maximum(d, 1e-4), contrast)
    r = load(tid, 'szorstkosc', size)
    r = (r.astype(np.float32) / 255 if r is not None else np.full(out.shape[:2], 0.8)) * rough_mul + rough_add
    if r.ndim == 3: r = r[..., 0]
    n = load(tid, 'normal', size) if normal else None
    return out, n, r


def fbm(h, w, oct=5, base=8, seed=0):
    g = np.random.default_rng(seed)
    acc = np.zeros((h, w), np.float32); amp = 1.0; tot = 0
    for o in range(oct):
        s = base * 2 ** o
        n = g.random((s, s)).astype(np.float32)
        x, y = np.meshgrid((np.arange(w, dtype=np.float32) + .5) * s / w - .5, (np.arange(h, dtype=np.float32) + .5) * s / h - .5)
        acc += amp * cv2.remap(np.pad(n, 2, mode='wrap'), x + 2, y + 2, cv2.INTER_CUBIC); tot += amp; amp *= 0.5      # okresowy: bez skoku na krawędzi kafla
    return acc / tot


def normal_from_height(hgt, strength=2.0):
    hgt = np.asarray(hgt, np.float32)
    p = np.pad(hgt, 2, mode='wrap')
    gx = cv2.Sobel(p, cv2.CV_32F, 1, 0, ksize=3)[2:-2, 2:-2] * strength
    gy = cv2.Sobel(p, cv2.CV_32F, 0, 1, ksize=3)[2:-2, 2:-2] * strength
    n = np.dstack([-gx, gy, np.ones_like(hgt)])
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return ((n * 0.5 + 0.5) * 255).astype(np.uint8)[..., ::-1]


# ------------------------------------------------------------------ materiały ze zdjęć

def zdjeciowe():
    L = lambda *s: tuple(float(v) for v in s2l(np.array(s) / 255))
    spec = {
        # nazwa: (źródło, albedo sRGB, desat, kontrast, rough_mul, rough_add, rozmiar)
        'deski': ('weathered_brown_planks', L(84, 77, 73), 0.6, 1.2, 1.0, 0.05, 2048),
        'deski_pion': ('weathered_planks', L(98, 92, 88), 0.5, 1.1, 1.0, 0.05, 2048),
        'podwalina': ('weathered_peeling_timber', L(78, 70, 64), 0.85, 0.9, 1.0, 0.1, 1024),
        'papa': ('bitumen', L(37, 37, 39), 0.9, 1.3, 1.0, 0.0, 1024),
        'przyb': ('moss_wood', L(90, 108, 58), 0.15, 1.0, 1.0, 0.1, 1024),
        'deski_obora': ('weathered_planks', L(150, 146, 136), 0.85, 0.8, 1.0, 0.05, 1024),
        'cegla': ('brick_4', L(112, 52, 42), 0.25, 1.05, 1.0, 0.0, 1024),
        'kamien': ('stone_wall', L(140, 136, 128), 0.6, 1.1, 1.0, 0.0, 1024),
        'trawa': ('sparse_grass', L(70, 125, 40), 0.0, 1.0, 1.0, 0.0, 1024),
        'ziemia': ('forest_ground_06', L(78, 66, 54), 0.4, 1.0, 1.0, 0.0, 1024),
        'beton': ('concrete_floor_worn_001', L(122, 117, 108), 0.85, 1.0, 1.0, 0.0, 1024),
        'podloga_pokoj': ('wood_floor_worn', L(74, 42, 36), 0.55, 0.45, 0.8, 0.05, 1024),
        'podloga': ('raw_wooden_floor_01', L(54, 47, 42), 0.6, 1.0, 1.0, 0.05, 1024),
        'sufit': ('white_plaster_rough_01', L(214, 212, 204), 1.0, 0.5, 1.0, 0.1, 1024),
        'gruz_beton': ('concrete_floor_worn_001', L(104, 94, 82), 0.8, 1.4, 1.0, 0.0, 1024), 'slupek': ('concrete_floor_worn_001', L(76, 72, 64), 0.8, 1.4, 1.0, 0.0, 1024),
        'kora': ('tree_bark_03', L(64, 62, 52), 0.6, 1.2, 1.0, 0.0, 1024),
    }
    for name, (tid, tgt, ds, ct, rm, ra, sz) in spec.items():
        if NAMES and name not in NAMES: continue
        c, n, r = graded(tid, tgt, sz, ds, ct, rm, ra)
        save(name, c, n, r); print(name)


def farba_biala():
    """Łuszcząca się biała farba na szarym drewnie: maska farby z tekstury (turkus → biel)."""
    if NAMES and 'farba_biala' not in NAMES: return
    src = load('wood_peeling_paint_weathered', 'kolor', 1024)[..., ::-1].astype(np.float32) / 255
    hsv = cv2.cvtColor((src * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
    # farba = chłodne, ciemne-niebieskie; drewno = cieplejsze, jaśniejsze
    paint = ((hsv[..., 0] > 70) & (hsv[..., 0] < 130)).astype(np.float32)
    paint = cv2.GaussianBlur(paint, (0, 0), 1.0)
    lum = s2l(src).mean(-1); lum = lum / lum.mean()
    wood = np.array(s2l(np.array([120, 112, 104]) / 255), np.float32) * lum[..., None] ** 1.2
    white = np.array(s2l(np.array([214, 214, 206]) / 255), np.float32) * (0.92 + 0.08 * lum[..., None])
    n = load('wood_peeling_paint_weathered', 'normal', 1024)
    r = load('wood_peeling_paint_weathered', 'szorstkosc', 1024)[..., 0] / 255.0
    m = np.clip(paint, 0, 1)[..., None]; save('farba_biala', white * m + wood * (1 - m), n, r * (1 - 0.4 * m[..., 0]) + 0.1); print('farba_biala')


# ------------------------------------------------------------------ wzory proceduralne

def _wzor_kuchnia(S=4):
    """Kafel 230×384 jedn. (ok. 11,5×19 cm); pozycje kwiatów odczytane z raportu narzedzia/raport_tapety_kuchnia.py."""
    w, h = 230, 384; m = np.zeros((h * S, w * S), np.float32); g = np.random.default_rng(4)

    def each(fn):
        for dx in (-w, 0, w):
            for dy in (-h, 0, h): fn(dx, dy)

    def el(x, y, a, b, rot, v):
        each(lambda dx, dy: cv2.ellipse(m, (int((x + dx) * S), int((y + dy) * S)), (int(a * S), int(b * S)), rot, 0, 360, v, -1, cv2.LINE_AA))

    def flower(x, y, r, rot):
        for k in range(5):
            t = np.radians(rot + 72 * k); el(x + np.cos(t) * r * .62, y + np.sin(t) * r * .62, r * .46, r * .40, rot + 72 * k, .92)
        for k in range(5):
            t = np.radians(rot + 72 * k); each(lambda dx, dy: cv2.line(m, (int((x + dx + np.cos(t) * r * .3) * S), int((y + dy + np.sin(t) * r * .3) * S)), (int((x + dx + np.cos(t) * r * .8) * S), int((y + dy + np.sin(t) * r * .8) * S)), .55, S // 2, cv2.LINE_AA))
        el(x, y, r * .24, r * .24, 0, .12)
        for k in range(6): t = np.radians(60 * k); el(x + np.cos(t) * r * .13, y + np.sin(t) * r * .13, r * .05, r * .05, 0, .8)

    def stem(pts, v=.5, t=1.3):
        q = np.array(pts, float); n = np.linspace(0, 1, 30); a, b, c = q
        cur = ((1 - n) ** 2)[:, None] * a + (2 * n * (1 - n))[:, None] * b + (n ** 2)[:, None] * c
        each(lambda dx, dy: cv2.polylines(m, [((cur + (dx, dy)) * S).astype(np.int32)], False, v, max(1, int(t * S)), cv2.LINE_AA))

    def leaf(x, y, L, rot):
        t = np.radians(rot); el(x + np.cos(t) * L / 2, y + np.sin(t) * L / 2, L / 2, L * .16, rot, .62)
    stem([(80, 290), (118, 312), (140, 352)]); stem([(95, 100), (120, 120), (132, 150)]); stem([(205, 172), (190, 145), (175, 122)]); stem([(60, 270), (70, 300), (20, 316)]); stem([(45, 122), (62, 112), (70, 92)])
    stem([(100, 45), (110, 75), (95, 104)]); stem([(188, 262), (200, 290), (205, 325)]); stem([(140, 352), (165, 366), (190, 350)])
    for x, y, L, r in ((45, 122, 22, 195), (52, 118, 22, -62), (20, 314, 24, 20), (12, 312, 20, -60), (118, 132, 20, 100), (124, 135, 18, 10), (112, 312, 22, 60), (100, 303, 20, -20), (196, 150, 18, -20), (140, 350, 18, 95), (165, 60, 18, 80), (160, 215, 16, -70), (150, 235, 18, 30)): leaf(x, y, L, r)
    for x, y, r, k in ((38, 258, 26, 10), (82, 226, 27, 40), (203, 342, 27, 25), (247, 409, 27, 60)): flower(x, y, r, k)
    for x, y in ((95, 38), (175, 116), (130, 8), (188, 262), (120, 190)): el(x, y, 8, 6.5, 35, .85); el(x - 2, y - 2, 2.2, 1.8, 0, .4)
    return cv2.GaussianBlur(m, (0, 0), S * .35)


def _zuzycie(img, seed, sila=1.0):
    """Zacieki, wyblaknięcia, przebarwienia; img liniowe, tablica HxWx3 (całe pole, nie kafel wzoru)."""
    H, W_ = img.shape[:2]; g = np.random.default_rng(seed)
    big = fbm(H, W_, 4, 3, seed); mid = fbm(H, W_, 5, 12, seed + 1)
    img = img * (1 + sila * ((big - .5) * .5 + (mid - .5) * .22))[..., None]
    yel = np.clip((fbm(H, W_, 4, 4, seed + 2) - .56) * 5, 0, 1) * .35 * sila
    img = img * (1 - yel[..., None] * np.array([.12, .30, .55], np.float32))
    return img


def tapeta_kuchnia():
    """Niebieskoturkusowa tapeta w białe kwiatki; pole 1,38 × 1,52 m (12 × 8 raportów) z jednym zużyciem."""
    if NAMES and 'tapeta_kuchnia' not in NAMES: return
    k = cv2.resize(_wzor_kuchnia(4), (171, 256), interpolation=cv2.INTER_AREA); m = cv2.resize(np.tile(k, (8, 12)), (2048, 2048), interpolation=cv2.INTER_AREA)
    base = np.array(s2l(np.array([92, 109, 117]) / 255), np.float32); white = np.array(s2l(np.array([150, 172, 176]) / 255), np.float32)
    H, W_ = m.shape; fade = .42 + .3 * fbm(H, W_, 4, 6, 3); a = (m * fade)[..., None]
    img = _zuzycie(base * (1 - a) + white * a, 5, .5); paper = fbm(H, W_, 3, 256, 9)
    save('tapeta_kuchnia', img, normal_from_height(cv2.GaussianBlur(paper * .5 + m * .25, (0, 0), .8), 2.0), .72 + .14 * paper); print('tapeta_kuchnia', m.shape)


def tapeta_pokoj():
    """Żółta tapeta z prawdziwym raportem z kadru (narzedzia/raport_tapety.py); pole 2 bryty × 3 powtórzenia = 1,06 × 1,05 m."""
    if NAMES and 'tapeta_pokoj' not in NAMES: return
    k = cv2.imread(os.path.join(ROOT, 'build', 'tapety', 'pokoj_maska.png'), 0).astype(np.float32) / 255
    # wzór ma przesunięcie o pół raportu, więc pas przy krawędzi kafla to ciągły środek przesunięty o pół szerokości i pół wysokości
    kh, kw = k.shape; q = np.roll(k, (kh // 2, kw // 2), (0, 1)); x = np.arange(kw); d = np.minimum(x, kw - x); a = np.clip((d - 40) / 24, 0, 1)[None].astype(np.float32); k = k * a + q * (1 - a)
    k = cv2.resize(k, (1024, 682), interpolation=cv2.INTER_AREA); m = cv2.resize(np.tile(k, (3, 2)), (2048, 2048), interpolation=cv2.INTER_AREA)
    base = np.array(s2l(np.array([196, 184, 142]) / 255), np.float32); white = np.array(s2l(np.array([222, 219, 204]) / 255), np.float32)
    H, W_ = m.shape; fade = .55 + .45 * fbm(H, W_, 4, 5, 3); a = (m * fade)[..., None]
    img = base * (1 - a) + white * a
    img = _zuzycie(img, 21, .45); paper = fbm(H, W_, 3, 256, 13)
    save('tapeta_pokoj', img, normal_from_height(cv2.GaussianBlur(paper * .5 + m * .5, (0, 0), .8), 2.0), .74 - .12 * m + .12 * paper); print('tapeta_pokoj', m.shape)


def firanka():
    """Koronkowa firanka (alfa): siatka + ornament w romby; 1024 px = 0,6 m."""
    if NAMES and 'firanka' not in NAMES: return
    S = 1024
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    mesh = ((np.abs(((xx + yy) % 12) - 6) < 0.9) | (np.abs(((xx - yy) % 12) - 6) < 0.9)).astype(np.float32) * 0.55
    # romby i kwiaty
    cell = 256
    u = (xx % cell) / cell - 0.5; v = (yy % cell) / cell - 0.5
    rhomb = (np.abs(np.abs(u) + np.abs(v) - 0.33) < 0.03).astype(np.float32)
    flower = ((u * u + v * v) < 0.012).astype(np.float32) * 0.9
    petals = (np.abs(np.sqrt(u * u + v * v) - 0.17) < 0.04).astype(np.float32) * (np.cos(np.arctan2(v, u) * 6) > 0.2)
    wzor = np.clip(rhomb + flower + petals * 0.9, 0, 1); dense = cv2.GaussianBlur(np.clip(.34 + mesh + wzor, 0, 1), (0, 0), 0.7)   # prześwity siatki poniżej progu alfa 0,5
    l = lambda *k: np.array(s2l(np.array(k) / 255), np.float32); w = cv2.GaussianBlur(wzor, (0, 0), 1.5)[..., None]; col = l(186, 179, 160) * (1 - w) + l(220, 215, 200) * w
    save('firanka', col, None, None, alpha=dense); print('firanka')


def chodnik():
    """Zielony chodnik z ornamentem (pokój)."""
    if NAMES and 'chodnik' not in NAMES: return
    W_, H_ = 512, 1024
    base = np.array(s2l(np.array([70, 92, 66]) / 255), np.float32)
    img = np.ones((H_, W_, 3), np.float32) * base
    m = np.zeros((H_, W_), np.float32)
    cv2.rectangle(m, (30, 30), (W_ - 30, H_ - 30), 1, 10)
    cv2.rectangle(m, (60, 60), (W_ - 60, H_ - 60), 1, 4)
    for k in range(6):
        cy = 140 + k * 150
        cv2.ellipse(m, (W_ // 2, cy), (120, 55), 0, 0, 360, 1, 6)
        cv2.ellipse(m, (W_ // 2, cy), (50, 22), 0, 0, 360, 1, -1)
    ochre = np.array(s2l(np.array([170, 140, 80]) / 255), np.float32)
    img = img * (1 - 0.8 * m[..., None]) + ochre * 0.8 * m[..., None]
    img *= (0.8 + 0.35 * fbm(H_, W_, 5, 8, 17))[..., None]
    save('chodnik', img, normal_from_height(fbm(H_, W_, 3, 128, 2), 2), np.full((H_, W_), 0.95)); print('chodnik')


def narzuta():
    """Szarobiała narzuta z dużym ornamentem (tapczan)."""
    if NAMES and 'narzuta' not in NAMES: return
    S = 1024
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    u, v = (xx - 0.5) * 2, (yy - 0.5) * 2
    r = np.sqrt((u / 0.8) ** 2 + (v / 0.45) ** 2)
    pat = (np.abs(r - 0.8) < 0.06) | (np.abs(r - 0.55) < 0.03) | ((r < 0.3) & (np.cos(np.arctan2(v, u) * 8) > 0))
    pat = pat.astype(np.float32)
    small = ((np.sin(xx * 2 * np.pi * 24) * np.sin(yy * 2 * np.pi * 24)) > 0.4).astype(np.float32) * (r > 0.95)
    m = np.clip(pat + small * 0.7, 0, 1)
    light = np.array(s2l(np.array([200, 198, 190]) / 255), np.float32)
    dark = np.array(s2l(np.array([96, 92, 90]) / 255), np.float32)
    img = light * (1 - m[..., None]) + dark * m[..., None]
    img *= (0.88 + 0.2 * fbm(S, S, 4, 16, 8))[..., None]
    save('narzuta', img, normal_from_height(fbm(S, S, 3, 256, 1), 1.5), np.full((S, S), 0.95)); print('narzuta')


def pojedyncze():
    """Jednorodne powierzchnie wycięte z pojedynczych desek/cegieł (bez fug), kafelkowane lustrzanie."""
    L = lambda *s: s2l(np.array(s) / 255)
    zad = {  # nazwa: (źródło, wycinek r0,r1,c0,c1 @2048, kolor, desat, kontrast)
        'turkus': ('blue_painted_planks', (250, 560, 0, 2048), L(74, 116, 98), .9, 1.25), 'drabina_bok': ('weathered_brown_planks', (250, 380, 0, 2048), L(66, 58, 53), .85, 1.0), 'drabina': ('weathered_brown_planks', (250, 380, 0, 2048), L(112, 101, 90), .8, .7),
        'wapno': ('weathered_brown_planks', (250, 560, 0, 2048), L(176, 172, 160), .9, .9), 'cegla_pojed': ('brick_4', None, L(96, 60, 50), .45, 1.2), 'cegla_komin': ('brick_4', None, L(64, 48, 45), .55, 1.3), 'pnacza': ('weathered_brown_planks', (720, 850, 0, 2048), L(101, 92, 95), .9, 1.3), 'drewno_jasne': ('weathered_planks', None, L(150, 118, 84), .4, .7)}
    for n, (src, w, kol, ds, ct) in zad.items():
        if NAMES and n not in NAMES: continue
        c = s2l(load(src, 'kolor', 2048)[..., ::-1].astype(np.float32) / 255); r = load(src, 'szorstkosc', 2048).astype(np.float32) / 255; r = r[..., 0] if r.ndim == 3 else r
        if n.startswith('cegla'): c = c[1500:1580, 250:450]; r = r[1500:1580, 250:450]; c = cv2.resize(c, (1024, 512), interpolation=cv2.INTER_CUBIC); r = cv2.resize(r, (1024, 512)); c = c * (.7 + .6 * fbm(512, 1024, 6, 8, 5))[..., None]
        elif n == 'drewno_jasne': c = c[:, 140:320].transpose(1, 0, 2); r = r[:, 140:320].T
        else: c = c[w[0]:w[1], w[2]:w[3]]; r = r[w[0]:w[1], w[2]:w[3]]
        c = np.vstack([c, c[::-1]]); r = np.vstack([r, r[::-1]]); m = c.mean((0, 1)); d = c / m; lum = d.mean(2, keepdims=True); d = d * (1 - ds) + lum * ds; d = np.maximum(d, 1e-3) ** ct; d /= d.mean((0, 1))
        H = max(256, 2 ** int(np.ceil(np.log2(c.shape[0])))); H = min(H, 1024); c = cv2.resize(d * kol.astype(np.float32), (2048 if n != 'cegla_pojed' else 1024, H)); g = cv2.resize(lum[..., 0], (c.shape[1], H))
        if n == 'pnacza': c = c * np.interp(np.arange(H) / H, np.linspace(0, 1, 9), [.35, .8, 1.7, .55, 1.15, .45, 2.0, .7, .35])[:, None, None].astype(np.float32)   # wiersz tekstury = pęd: od prawie czarnych po jasnoszare
        save(n, c, normal_from_height(cv2.GaussianBlur(g, (0, 0), .8), 1.2), cv2.resize(r, (c.shape[1], H)) * .6 + .35); print(n, c.shape)


NAMES = sys.argv[1:]
zdjeciowe(); pojedyncze(); farba_biala(); tapeta_kuchnia(); tapeta_pokoj(); firanka(); chodnik(); narzuta()


def pnacza_karta():
    """Kurtyna zwisających pędów (RGBA), 1024×2048 px = 1 m × 2 m; u powtarzalne, góra gęsta, dół rzadki."""
    if NAMES and 'pnacza_karta' not in NAMES: return
    W_, H_ = 1024, 2048
    S = 2  # nadpróbkowanie
    acc = np.zeros((H_ * S // 2, W_ * S // 2), np.float32)  # rysujemy w połowie rozdzielczości ×2 = pełna
    acc = np.zeros((H_, W_), np.float32)
    shade = np.zeros((H_, W_), np.float32)
    g = np.random.default_rng(23)
    n = 420
    for i in range(n):
        x0 = g.uniform(0, W_)
        length = H_ * g.uniform(0.25, 1.0) ** 0.7
        y0 = g.uniform(-40, 120) if g.random() < 0.85 else g.uniform(0, H_ * 0.5)
        amp = g.uniform(4, 30); fr = g.uniform(1.0, 4.0) / 1000; ph = g.uniform(0, 6.28); drift = g.uniform(-0.12, 0.12)
        th = g.uniform(1.0, 4.0)
        ys = np.arange(y0, min(H_, y0 + length), 6.0)
        xs = x0 + amp * np.sin(ph + ys * fr * 6.28) + drift * (ys - y0) + g.normal(0, 1.2, len(ys)).cumsum() * 0.6
        tone = g.uniform(0.6, 1.25)
        for k in range(len(ys) - 1):
            t = th * (1 - 0.6 * (ys[k] - y0) / max(length, 1))
            for dx in (-W_, 0, W_):  # zawijanie w poziomie
                p1 = (int(xs[k] + dx), int(ys[k])); p2 = (int(xs[k + 1] + dx), int(ys[k + 1]))
                cv2.line(acc, p1, p2, 1.0, max(1, int(round(t))), cv2.LINE_AA)
                cv2.line(shade, p1, p2, tone, max(1, int(round(t))), cv2.LINE_AA)
    alpha = np.clip(acc, 0, 1)
    tone = np.where(acc > 0, shade / np.maximum(acc, 1e-3), 1.0)
    base = np.array(s2l(np.array([128, 112, 104]) / 255), np.float32)
    col = base * np.clip(tone, 0.4, 1.5)[..., None] * (0.85 + 0.3 * fbm(H_, W_, 4, 16, 3))[..., None]
    save('pnacza_karta', col, None, None, alpha=alpha)
    print('pnacza_karta')


pnacza_karta()


def roslinne():
    """lisc, kielek, zdzblo, siatka, las, pole – drobne tekstury z alfą rysowane tutaj."""
    g = np.random.default_rng(3); L = lambda *s: s2l(np.array(s) / 255)
    if not NAMES or 'lisc' in NAMES:
        S = 128; yy, xx = np.mgrid[0:S, 0:S] / S; w = .40 * np.sin(np.pi * np.clip(yy, 0, 1)) ** .7; a = (np.abs(xx - .5) < w * (1 - .1 * np.abs(np.sin(yy * 30)))).astype(np.float32); c = L(140, 172, 74) * (.8 + .35 * (1 - np.abs(xx - .5) * 2))[..., None]; c = np.where((np.abs(xx - .5) < .012)[..., None], c * 1.3, c); save('lisc', c, alpha=a)
    if not NAMES or 'kielek' in NAMES:
        S = 256; m = np.zeros((S, S), np.float32); v = np.ones((S, S), np.float32)
        for x, y, r, an in ((128, 70, 58, 90), (70, 105, 50, 150), (186, 105, 50, 30), (96, 150, 36, 170), (160, 152, 36, 10)):
            dx, dy = np.cos(np.radians(an)), -np.sin(np.radians(an)); t = g.uniform(.75, 1.15); q = np.zeros((S, S), np.float32); cv2.ellipse(q, (x, y), (r, int(r * .48)), -an, 0, 360, 1, -1, cv2.LINE_AA); cv2.line(m, (128, 255), (x - int(dx * r * .8), y - int(dy * r * .8)), 1, 5, cv2.LINE_AA); m = np.maximum(m, q); v = np.where(q > .5, t, v); cv2.line(v, (x - int(dx * r), y - int(dy * r)), (x + int(dx * r), y + int(dy * r)), t * 1.3, 2)
        save('kielek', L(108, 132, 58) * v[..., None], alpha=m)
    if not NAMES or 'zdzblo' in NAMES:
        u = np.linspace(0, 1, 256)[None, :, None]; v = np.linspace(1, 0, 64)[:, None, None]; c = L(58, 112, 36) * (1 - np.clip(u * 2, 0, 1)) + L(104, 142, 58) * np.clip(u * 2, 0, 1); c = np.where(u > .5, c * (1 - (u - .5) * 2) + L(186, 164, 104) * (u - .5) * 2, c); save('zdzblo', c * (.35 + .75 * v))
    if not NAMES or 'siatka' in NAMES:
        S = 512; yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); p = S / 12; d = np.minimum(np.abs(((xx + yy) / p) % 1 - .5), np.abs(((xx - yy) / p) % 1 - .5)) * p; save('siatka', np.ones((S, S, 3), np.float32) * L(96, 88, 80), alpha=np.clip(1.6 - d, 0, 1))
    if not NAMES or 'las' in NAMES:
        H, W_ = 512, 2048; out = []
        for wr in range(2):   # kolejność: góra obrazu = wariant 1 (v 0,5–1)
            col = np.zeros((H, W_, 3), np.float32); al = np.zeros((H, W_), np.float32)
            for d in range(5):
                for _ in range(46):
                    x = g.uniform(0, W_); ob = np.sin(x * 2 * np.pi / W_ * 3 + 1.3 + wr) + .6 * np.sin(x * 2 * np.pi / W_ * 7 + 4 * wr) + .3 * np.sin(x * 2 * np.pi / W_ * 19); h = H * g.uniform(.35, .92) * np.clip(.62 + .55 * ob, .16, 1) * (1 - .10 * d) * (.75 if d > 2 else 1); w = h * g.uniform(.16, .34); igl = g.random() < (.55 if wr else .25); t = g.uniform(.55, 1.15) * (.75 + .1 * d); k = L(74, 92, 60) if igl else [L(122, 142, 84), L(128, 118, 96), L(142, 152, 104)][g.integers(3)]
                    for q in range(90 if igl else 150):
                        f = g.random() ** .8; ww = w * ((1 - f) ** .8 * .9 + .05) if igl else w * np.sin(np.pi * np.clip(f * .85 + .18, 0, 1)) ** .7; cx = x + g.normal(0, .42) * ww; cy = H - 1 - (h * (.12 + .88 * f)); r = max(2, int(w * g.uniform(.05, .16))); c = (k * t * g.uniform(.7, 1.25) * (.75 + .4 * f)).tolist()
                        for dx in (-W_, 0, W_): cv2.circle(col, (int(cx + dx), int(cy)), r, c, -1); cv2.circle(al, (int(cx + dx), int(cy)), r, 1, -1)
            al[-40:] = 1; col[-40:] = np.where(col[-40:].sum(2, keepdims=True) > 0, col[-40:], L(70, 78, 52)); n = fbm(H, W_, 5, 64, 9 + wr); al = np.clip((al * (.55 + n) - .62) * 9 + .5, 0, 1) * (al > 0); al[-60:] = np.maximum(al[-60:], 1); hz = L(196, 204, 208); out.append((np.where(col.sum(2, keepdims=True) > 0, col, L(110, 122, 84)) * .72 + hz * .16, al))
        save('las', np.vstack([out[1][0], out[0][0]]), alpha=np.vstack([out[1][1], out[0][1]]))
    if not NAMES or 'pole' in NAMES:
        S = 1024; n = fbm(S, S, 6, 8, 4); yy = np.mgrid[0:S, 0:S][0]; r = .5 + .5 * np.sin(yy * 2 * np.pi / 32); c = L(62, 100, 46) * (.62 + .55 * n + .18 * r)[..., None]; save('pole', c)


roslinne()


def kuchnia_drobne():
    """Pościel w różowe kwiatki, ręcznik w zielonobiałą kratę i niebieski wzór na dzbanku (kadry 153802: 206 s, 39 s, 50 s)."""
    L = lambda *s: s2l(np.array(s) / 255).astype(np.float32); S = 1024; g = np.random.default_rng(6)
    def kwiaty(n, r0, r1, gal):      # maska kwiatów i gałązek powtarzalna na kaflu
        a = np.zeros((S, S), np.float32)
        def kolo(x, y, r):
            for dx in (-S, 0, S):
                for dy in (-S, 0, S): cv2.circle(a, (int(x + dx), int(y + dy)), max(1, int(r)), 1, -1, cv2.LINE_AA)
        for _ in range(n):
            x, y = g.uniform(0, S, 2); r = g.uniform(r0, r1); f = g.uniform(0, 6.28)
            for k in range(5): kolo(x + r * np.cos(f + k * 1.2566), y + r * np.sin(f + k * 1.2566), r * .62)
            for k in range(gal): u = f + g.uniform(-1, 1); [kolo(x + (2 + q) * r * np.cos(u + q * .12), y + (2 + q) * r * np.sin(u + q * .12), r * .22) for q in np.linspace(0, 3, 12)]
        return a
    if not NAMES or 'posciel_roz' in NAMES:
        m = cv2.GaussianBlur(kwiaty(150, 11, 19, 3), (0, 0), 1.2); t = fbm(S, S, 3, 256, 3); a = (m * (.55 + .35 * fbm(S, S, 4, 8, 2)))[..., None]; save('posciel_roz', L(206, 196, 202) * (1 - a) + L(188, 128, 152) * a, normal_from_height(t, 1.2), .92 + 0 * t)
    if not NAMES or 'kratka' in NAMES:
        x = np.arange(512) / 512; p = lambda x: np.select([x < .30, x < .36, x < .62, x < .68, x < .94], [0, 1, 0, 1, 2], 0); u, v = np.meshgrid(p(x), p(x)); c = np.ones((512, 512, 3), np.float32) * L(196, 206, 196); c *= np.where((u == 2)[..., None], L(112, 168, 128) / L(196, 206, 196), 1); c *= np.where((v == 2)[..., None], L(112, 168, 128) / L(196, 206, 196), 1); c *= np.where(((u == 1) | (v == 1))[..., None], .35, 1); save('kratka', c)
    if not NAMES or 'wzor_nieb' in NAMES:
        m = cv2.GaussianBlur(kwiaty(120, 14, 30, 4), (0, 0), 1.5) * (.5 + .5 * (fbm(S, S, 4, 16, 8) > .47)); a = m[..., None]; save('wzor_nieb', cv2.resize(L(222, 224, 226) * (1 - a) + L(34, 58, 132) * a, (512, 512), interpolation=cv2.INTER_AREA))
    if not NAMES or 'linoleum' in NAMES:      # granatowoturkusowe, marmurkowe, starte do jaśniejszego
        a, b, d = fbm(S, S, 6, 6, 21), fbm(S, S, 6, 20, 22), fbm(S, S, 4, 4, 23); k = np.clip((a - .5) * 4 + .5 + (b - .5) * 1.2, 0, 1)[..., None]; st = np.clip((d - .56) * 6, 0, 1)[..., None] * np.clip(b * 2 - .5, 0, 1)[..., None]; rys = np.zeros((S, S), np.float32)
        for _ in range(170): x, y = g.uniform(0, S, 2); q = g.uniform(0, 3.14); r = g.uniform(10, 90); cv2.line(rys, (int(x), int(y)), (int(x + r * np.cos(q)), int(y + r * np.sin(q))), 1, 1, cv2.LINE_AA)
        c = L(26, 62, 92) * (1 - k) + L(40, 92, 114) * k; c = c * (1 - .30 * st) + L(96, 140, 152) * .30 * st + .03 * rys[..., None]; save('linoleum', c, normal_from_height(cv2.GaussianBlur(a, (0, 0), 3) * .8 - .12 * rys, 1.5), .22 + .30 * st[..., 0] + .25 * rys)
    if not NAMES or 'drzwiczki' in NAMES:      # żeliwo z brązową rdzą i łuszczącą się farbą
        a, b = fbm(S, S, 6, 8, 31), fbm(S, S, 5, 40, 32); k = np.clip((a - .5) * 5 + .5, 0, 1)[..., None]; c = (L(68, 52, 47) * (1 - k) + L(82, 60, 52) * k) * (.85 + .3 * b[..., None]); save('drzwiczki', c, normal_from_height(.5 * a + .5 * b, 1.0), .68 + .2 * k[..., 0])
    if not NAMES or 'blacha_ciemna' in NAMES:
        a, b = fbm(S, S, 6, 5, 41), fbm(S, S, 5, 60, 42); k = np.clip((a - .54) * 5, 0, 1)[..., None]; c = L(70, 59, 55) * (.75 + .5 * b[..., None]) * (1 - k) + L(78, 68, 62) * k; save('blacha_ciemna', c, normal_from_height(a, 1.5), .62 + .3 * k[..., 0])


kuchnia_drobne()
