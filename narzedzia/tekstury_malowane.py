"""Powierzchnie, które wcześniej były gładkim kolorem: malowane drewno, plastik, emalia, płótno, klepisko, radio.

Skala detalu jak w deskach ze zdjęć (ok. 1,5 px/mm), żeby drzwi i szafki nie odstawały ostrością od reszty.
.venv/bin/python narzedzia/tekstury_malowane.py [nazwy] → build/tekstury"""
import os, sys
ARG = sys.argv[1:]; sys.argv = [sys.argv[0], '_nic']; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tekstury import cv2, fbm, graded, load, normal_from_height, np, s2l, save  # noqa: E402
L = lambda *s: s2l(np.array(s, np.float32) / 255).astype(np.float32); mix = lambda a, b, m: a * (1 - m[..., None]) + b * m[..., None]; kl = lambda a: np.clip(a, 0, 1)


def kafluj(a, p=64):
    """Zszywa brzegi płynnym przenikaniem, by powtórzenie nie dawało szwu."""
    for os_ in (0, 1):
        a = np.moveaxis(a, os_, 0); w = np.linspace(.5, 1, p, dtype=np.float32).reshape(-1, *[1] * (a.ndim - 1)); g, d = a[:p].copy(), a[-p:][::-1].copy(); a = a.copy(); a[:p] = g * w + d * (1 - w); a[-p:] = (d * w + g * (1 - w))[::-1]; a = np.moveaxis(a, 0, os_)
    return a


def szum(H, W, kh, kw, r): return cv2.resize(r.random((kh, kw)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)


def rysy(H, W, n, r, dl=(60, 500), gr=(.4, 1.3), kat=.02):
    """Włosowate pęknięcia wzdłuż słojów (u): łamane linie o zmiennej grubości, rysowane w 2×."""
    m = np.zeros((H * 2, W * 2), np.float32)
    for _ in range(n):
        x, y, l = r.uniform(0, W * 2), r.uniform(0, H * 2), r.uniform(*dl) * 2; k = max(3, int(l / 14)); xs = x + np.linspace(0, l, k); ys = y + np.cumsum(r.normal(r.normal(0, kat) * 14, 1.1, k)); v = r.uniform(.35, 1)
        for i in range(k - 1):
            t = max(1, int(round(r.uniform(*gr) * 2 * np.sin(np.pi * (i + .6) / k) ** .5)))
            for dx in (0, -W * 2): cv2.line(m, (int(xs[i] + dx), int(ys[i])), (int(xs[i + 1] + dx), int(ys[i + 1])), v, t, cv2.LINE_AA)
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA)


def farba(nazwa, kol, spod, seed, H=1024, W=2048, prog=.80, pek=70, brud=.5, zolk=.25, ro=.42, sloj=.5, podklad=None, wlos=1.0):
    """Lakier olejny na drewnie: ślady pędzla, prześwitujące słoje, pęknięcia, odpryski z podniesionym brzegiem, zacieki brudu."""
    r = np.random.default_rng(seed)
    pedz = sum(k * szum(H, W, kh, kw, r) for kh, kw, k in ((180, 6, .5), (420, 14, .35), (H, 40, .15))); pedz -= pedz.mean()                            # smugi włosia
    sl = .6 * szum(H, W, 70, 4, r) + .4 * szum(H, W, 260, 9, r); sl -= sl.mean(); por = cv2.GaussianBlur((szum(H, W, H, W // 40, r) > .95).astype(np.float32), (0, 0), .7)
    skor = cv2.GaussianBlur(r.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 2.2); skor /= skor.std()                                                # skórka pomarańczy
    ry = kl(rysy(H, W, pek, r)); du = fbm(H, W, 6, 7, seed); dr = fbm(H, W, 5, 60, seed + 1); sm = szum(H, W, 160, 22, r)
    pedz = pedz * wlos      # gładki lakier: włosie prawie nie zostawia śladów
    pole = .50 * du + .32 * dr + .30 * sm; pole = (pole - pole.mean()) / pole.std(); odp = kl((pole - prog * 3.6) * 5 + .0)                             # rzadkie, wydłużone odpryski
    odp = np.maximum(odp, kl((cv2.GaussianBlur(ry, (0, 0), 1.6) * 3 + .25 * pole - 1.15) * 3)); brz = kl(cv2.GaussianBlur(odp, (0, 0), 2.0) * 2.2 - odp)
    zn = fbm(H, W, 5, 4, seed + 5); kr = (r.random((H, W)) > .99985).astype(np.float32); kr = kl(cv2.GaussianBlur(kr, (0, 0), 1.3) * 7)                 # muszy brud
    im = np.broadcast_to(kol, (H, W, 3)) * (1 + .10 * pedz + .07 * sloj * sl * 2 + .012 * wlos * skor - .10 * sloj * por + .22 * (zn - .5))[..., None]
    im = im * (1 - kl((zn - .48) * 3)[..., None] * zolk * np.array([.10, .22, .50], np.float32)); im = im * (1 - brud * (.30 * kl((du - .5) * 3.2) + .10 * kl(-pedz * 2.4))[..., None] * np.array([.85, 1, 1.15], np.float32))
    dw = np.broadcast_to(spod, (H, W, 3)) * (1 + 1.6 * sl + .5 * pedz)[..., None]
    if podklad is not None: dw = mix(dw, np.broadcast_to(podklad, (H, W, 3)), kl((dr - .5) * 8 + .5))
    im = mix(im, dw, odp); im = mix(im, spod * .25, ry * .85); im = mix(im, L(52, 40, 28), kr * .8); im = im * (1 - .16 * brz)[..., None]
    wys = .55 * pedz * 2 + .5 * sloj * sl + .05 * wlos * skor - 1.1 * odp + .25 * brz - 1.0 * ry - .25 * por * sloj
    save(nazwa, kafluj(np.maximum(im, 0)), normal_from_height(kafluj(wys), 1.15), kafluj(kl(ro + .10 * (du - .5) + .06 * pedz + .42 * odp + .3 * ry + .10 * kl((du - .5) * 3)))); print(nazwa)


BIEL, KREM = L(208, 212, 206), L(208, 190, 148)
def drzwi_biale(): farba('drzwi_biale', BIEL, L(112, 98, 84), 3, prog=.84, pek=34, brud=.55, zolk=.35)
def drzwi_biale_kr(): farba('drzwi_biale_kr', BIEL * .93, L(104, 88, 72), 5, prog=.46, pek=60, brud=.9, zolk=.5, ro=.5)
def krem(): farba('krem', KREM, L(96, 72, 50), 11, prog=.90, pek=22, brud=.45, zolk=.45, ro=.34, sloj=.06, wlos=.18, podklad=L(196, 192, 178))
def krem_kr(): farba('krem_kr', KREM * .92, L(92, 66, 46), 13, prog=.40, pek=40, brud=.9, zolk=.5, ro=.48, sloj=.2, wlos=.3, podklad=L(190, 186, 170))


def plast_krem():
    """Pożółkły plastik/lakier radia i telewizora: drobna faktura, rysy, kurz."""
    S = 1024; r = np.random.default_rng(21); f = fbm(S, S, 6, 5, 21); d = cv2.GaussianBlur(r.normal(0, 1, (S, S)).astype(np.float32), (0, 0), 1.5); d /= d.std(); ry = kl(rysy(S, S, 90, r, (20, 160), (.2, .5), .5)); ku = kl((fbm(S, S, 5, 40, 22) - .55) * 5)
    im = L(204, 194, 168) * (1 + .20 * (f - .5) + .018 * d)[..., None]; im = im * (1 - kl((f - .5) * 3)[..., None] * np.array([.05, .12, .28], np.float32)); im = mix(im, L(120, 104, 82), .30 * ku + .35 * ry); save('plast_krem', kafluj(im), normal_from_height(kafluj(.10 * d - .5 * ry), 1), kafluj(kl(.36 + .25 * ku + .3 * ry)))


def emalia():
    """Emalia naczyń i lodówki: prawie gładka, z kurzem, otarciami i nielicznymi odpryskami do blachy."""
    S = 1024; r = np.random.default_rng(31); f = fbm(S, S, 6, 4, 31); q = fbm(S, S, 6, 26, 32); d = cv2.GaussianBlur(r.normal(0, 1, (S, S)).astype(np.float32), (0, 0), 5); d /= d.std(); ry = kl(rysy(S, S, 60, r, (20, 120), (.2, .5), .6)); o = kl((q + .2 * f - .955) * 22)
    im = np.broadcast_to(np.array([.62, .63, .60], np.float32), (S, S, 3)) * (1 + .12 * (f - .5) * 2)[..., None]; im = im * (1 - .28 * kl((q - .5) * 3)[..., None] * np.array([.6, .85, 1.25], np.float32)); im = mix(im, L(96, 84, 70), .22 * ry); im = mix(im, L(44, 34, 30), o); save('emalia', kafluj(im), normal_from_height(kafluj(.03 * d - o * .8), 1), kafluj(kl(.17 + .3 * kl((q - .5) * 3) + .25 * ry + .5 * o)))


def _splot(nazwa, S, n, kol, war=.18, krata=None, seed=41):
    r = np.random.default_rng(seed); yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) * n / S; a, b = np.floor(xx), np.floor(yy); wierzch = ((a + b) % 2 == 0); u, v = xx % 1 - .5, yy % 1 - .5; h = np.where(wierzch, np.cos(u * np.pi) * (.6 + .4 * np.cos(v * np.pi)), np.cos(v * np.pi) * (.6 + .4 * np.cos(u * np.pi)))
    g1, g2 = r.normal(0, 1, n).astype(np.float32), r.normal(0, 1, n).astype(np.float32); ton = np.where(wierzch, g1[a.astype(int)], g2[b.astype(int)]); im = np.broadcast_to(kol, (S, S, 3)).copy()
    if krata is not None:
        for os_ in (a, b): m = ((os_ / n * 4) % 1); im = mix(im, krata, .45 * ((m > .10) & (m < .30)) + .3 * ((m > .5) & (m < .54)))
    im = im * (.72 + .34 * h + war * .35 * ton + .10 * (r.random((S, S)).astype(np.float32) - .5))[..., None]; save(nazwa, im, normal_from_height(h * .9 + .15 * ton, 1.3), np.full((S, S), .95)); print(nazwa)


def plotno(): _splot('plotno', 1024, 128, L(222, 218, 214))
def koc(): _splot('koc', 1024, 160, L(126, 120, 124), .3, L(66, 58, 68))
def mata_nieb():
    """Wykładzina na schodku: niebieska, zadeptana, posypana odpryskami wapna (kadr t0020.72)."""
    S = 1024; r = np.random.default_rng(51); n = cv2.GaussianBlur(r.normal(0, 1, (S, S)).astype(np.float32), (0, 0), 1.6); n /= n.std(); f = fbm(S, S, 6, 6, 51); q = fbm(S, S, 5, 90, 52); w = kl((q + .55 * f - .97) * 7) * kl(.45 + .5 * n)
    im = mix(L(58, 84, 112), L(48, 52, 56), kl((f - .42) * 3.5) * .8) * (1 + .16 * n)[..., None]; im = mix(im, L(196, 200, 196), w * .85); save('mata_nieb', kafluj(im), normal_from_height(kafluj(n * .35 + w), 1.2), np.full((S, S), .95))


def _okruchy(im, H, W, r, n, skala=1.0):
    """Odpryski wapna i farby, słomki, kamyki – wielokąty o wielkości 1–9 mm."""
    wys = np.zeros((H, W), np.float32); im = np.ascontiguousarray(im.astype(np.float32)); kol = [L(206, 210, 204), L(190, 196, 190), L(120, 158, 146), L(92, 78, 64), L(150, 132, 100), L(60, 52, 46)]; p = [.36, .2, .14, .14, .08, .08]
    for _ in range(n):
        x, y, s = r.uniform(0, W), r.uniform(0, H), min(9, .7 + r.pareto(2.2)) * skala; k = r.integers(4, 7); an = np.sort(r.uniform(0, 6.28, k)); c = r.choice(6, p=p); wyd = 3.2 if c == 4 else r.uniform(1, 1.8); ob = r.uniform(0, 3.14); P = np.stack([np.cos(an) * s * wyd, np.sin(an) * s], 1) * r.uniform(.6, 1, (k, 1)); P = P @ np.array([[np.cos(ob), -np.sin(ob)], [np.sin(ob), np.cos(ob)]]) + (x, y); Q = [np.int32(P * 8)]
        cv2.fillPoly(im, Q, (kol[c] * r.uniform(.55, 1.05)).tolist(), cv2.LINE_AA, 3); cv2.fillPoly(wys, Q, float(r.uniform(.4, 1)), cv2.LINE_AA, 3)
    return im, wys


def klepisko():
    """Ubita, ciemna glina w sieni z rozdeptanymi okruchami wapna (kadry t0020.72, t0041.76, t0043.00)."""
    S = 2048; r = np.random.default_rng(61); c, n, ro = graded('dirt_floor', L(66, 58, 54), S, .75, .8); f = fbm(S, S, 6, 5, 61); q = fbm(S, S, 6, 22, 62); lum = c.mean(2) / c.mean(); c = c * (.72 + .56 * f)[..., None]; c = mix(c, L(112, 106, 98), kl((q - .56) * 4) * .35)
    ry = kl(rysy(S, S, 26, r, (60, 260), (.4, 1.0), .5)); c = c * (1 - .5 * ry)[..., None]; c, w = _okruchy(c, S, S, r, 5200, 1.05); h = cv2.GaussianBlur(lum, (0, 0), 1) * .55 + 1.2 * f + .8 * w - .6 * ry; save('klepisko', kafluj(c), normal_from_height(kafluj(h), 1.3), kafluj(kl(.93 - .12 * kl((f - .5) * 3)))); print('klepisko')


def schodek():
    """Betonowy, wydeptany schodek przed progiem."""
    S = 1024; r = np.random.default_rng(71); c, n, ro = graded('concrete_floor_worn_001', L(100, 92, 86), S, .85, 1.1); f = fbm(S, S, 6, 5, 71); q = fbm(S, S, 5, 70, 72); c = mix(c * (.7 + .6 * f)[..., None], L(176, 178, 170), kl((q + .7 * f - 1.0) * 5) * .7); c, w = _okruchy(c, S, S, r, 1500, .8); save('schodek', kafluj(c), normal_from_height(kafluj(c.mean(2) * 2.4 + w * .6 + f), 1.3), kafluj(np.full((S, S), .9, np.float32)))


MIETA = L(132, 160, 146)


def _lin(tid, n='kolor', S=2048): return s2l(load(tid, n, S)[..., ::-1].astype(np.float32) / 255)


def _platy(S=2048):
    """Maska gołego drewna ze zdjęcia łuszczącej się farby (Poly Haven wood_peeling_paint_weathered) i jasność detalu obu warstw."""
    c = _lin('wood_peeling_paint_weathered', S=S); t = c[..., 0] / (c[..., 2] + 1e-3); return kl((t - 2.0) / 1.6), np.clip(c.mean(2) / cv2.GaussianBlur(c.mean(2), (0, 0), 24), .3, 2.2)


def sien():
    """Ściana sieni (kadry t0018–t0021, t0040–t0043): miętowa farba na starszej błękitnej, zdarta do szarego drewna; kafel 1,15 m."""
    S = 2048; o, det = _platy(); d = _lin('weathered_planks').mean(2).T; d = d / d.mean(); f = fbm(S, S, 6, 4, 207); q = fbm(S, S, 6, 30, 208); pas = szum(S, S, 14, 3, np.random.default_rng(209)); ile = kl(.25 + 2.4 * (.55 * f + .45 * pas - .42)); z = szum(S, S, 170, 11, np.random.default_rng(213)) * .55 + szum(S, S, 420, 38, np.random.default_rng(214)) * .45; o = np.maximum(kl((o - 1.05 + .85 * ile) * 1.9), kl((z + .42 * ile - .86) * 9))
    o2 = np.roll(cv2.GaussianBlur(np.roll(o, (377, 911), (0, 1)), (0, 0), 1.4), 0); o2 = kl((o2 + .5 * q - .72) * 4) * (1 - o)
    fa = np.broadcast_to(MIETA, (S, S, 3)) * (.80 + .20 * det + .34 * (f - .5))[..., None]; fa = mix(fa, L(178, 190, 182), kl((q + .5 * f - .78) * 5) * .6); fa = fa * (1 - .75 * kl((fbm(S, S, 5, 7, 210) - .47) * 3)[..., None] * np.array([.40, .33, .40], np.float32))
    im = mix(fa, L(150, 164, 162) * (.75 + .25 * det)[..., None], o2 * .8); im = mix(im, L(104, 98, 88) * np.clip(.55 * d + .45 * det, .2, 2)[..., None], o); br = kl(cv2.GaussianBlur(o, (0, 0), 3) * 1.6 - o * 1.6); im = im * (1 - .35 * br)[..., None]
    h = .35 * det - 1.0 * o - .35 * o2 + .35 * br + .3 * d * o; save('sien', kafluj(im, 140), normal_from_height(kafluj(h, 140), 1.5), kafluj(kl(.60 + .28 * o + .12 * (q - .5)), 140)); print('sien')


def sien_ciemne():
    """Sufit sieni: ciemniejsza zieleń na deskach, od spodu przydymiona."""
    S = 2048; c = _lin('green_rough_planks'); l = c.mean(2); bi = kl((l / (cv2.GaussianBlur(l, (0, 0), 30) + 1e-3) - 1.9) * 1.4); det = np.clip(l / l.mean(), .1, 1.6); f = fbm(S, S, 6, 4, 217); im = np.broadcast_to(L(88, 114, 105), (S, S, 3)) * (det * (.7 + .6 * f))[..., None]; im = mix(im, L(120, 112, 100), bi * .8); im = im * (1 - .5 * kl((fbm(S, S, 5, 6, 218) - .48) * 3))[..., None]; save('sien_ciemne', im, load('green_rough_planks', 'normal', S), kl(.7 + .2 * bi)); print('sien_ciemne')


def sien_tynk():
    """Zielona farba klejowa na tynku i betonie (dół ściany zachodniej, bok schodka): łuszczy się do szarobrązu, przy ziemi zmyta."""
    S = 1024; f = fbm(S, S, 7, 5, 222); q = fbm(S, S, 6, 40, 223); w = fbm(S, S, 5, 90, 224); m = .55 * f + .28 * q + .17 * w; m = (m - m.mean()) / m.std(); o = kl((m - .1) * 2.6); ost = kl((m - .1) * 9); br = kl(cv2.GaussianBlur(ost, (0, 0), 1.6) * 1.6 - ost * 1.6); c, n, ro = graded('concrete_floor_worn_001', L(124, 114, 100), S, .8, 1.2)
    fa = np.broadcast_to(MIETA * 1.05, (S, S, 3)) * (.72 + .5 * q)[..., None]; fa = mix(fa, L(190, 196, 184), kl((w + .6 * f - .84) * 7) * .7); im = mix(fa, c * (.55 + .8 * q)[..., None], .55 * ost + .45 * o) * (1 - .35 * br)[..., None]; im = im * (1 - .45 * kl((fbm(S, S, 5, 4, 226) - .5) * 3))[..., None]; save('sien_tynk', kafluj(im), normal_from_height(kafluj(1.6 * q + 1.0 * w + 1.2 * f - .7 * ost + .3 * br), 1.6), kafluj(kl(.86 + .1 * ost))); print('sien_tynk')


def plaszcz_ciemny(): _splot('plaszcz_ciemny', 512, 72, L(52, 54, 62), .4, None, 231)
def kurtka_ziel(): _splot('kurtka_ziel', 512, 96, L(58, 122, 108), .22, None, 233)
def plaszcz_braz(): _splot('plaszcz_braz', 512, 64, L(92, 80, 76), .35, None, 235)
def dzins(): _splot('dzins', 512, 110, L(66, 84, 104), .35, None, 237)


def glosnik(): _splot('glosnik', 512, 48, L(168, 158, 132), .25, L(120, 104, 78), 81)


def skala():
    """Skala radia: ciemne szkło, trzy rzędy kresek i cyfr, czerwona wskazówka."""
    W, H = 1024, 768; im = np.full((H, W, 3), (34, 30, 26), np.uint8); zl = (206, 184, 120); f = fbm(H, W, 5, 6, 91)
    for i, (y, a, b, k) in enumerate(((150, 150, 2000, 8), (380, 520, 1600, 8), (610, 16, 50, 7))):
        cv2.line(im, (70, y), (W - 60, y), zl, 3, cv2.LINE_AA)
        for j in range(k * 5 - 4): x = int(70 + (W - 130) * j / (k * 5 - 5)); cv2.line(im, (x, y), (x, y - (34 if j % 5 == 0 else 18)), zl, 3, cv2.LINE_AA)
        for j in range(k): cv2.putText(im, str(int(a * (b / a) ** (j / (k - 1)))), (int(46 + (W - 150) * j / (k - 1)), y + 52), cv2.FONT_HERSHEY_SIMPLEX, .95, zl, 2, cv2.LINE_AA)
    cv2.line(im, (642, 40), (642, H - 40), (190, 40, 24), 7, cv2.LINE_AA); save('skala', s2l(im.astype(np.float32) / 255) * (.8 + .4 * f)[..., None], None, np.full((H, W), .15) + .2 * f)


def telewizor():
    """Lazuryt 102, narysowany od zera według zdjęć egzemplarzy: listwa z logo WZT i napisem, prążkowany plastik, ramka, politura."""
    # Listwa 26,5 × 328 mm przy 6 px/mm (lewy pas atlasu), obok trzy czoła gałek po 160 px. Wymiary napisu w mm od góry listwy
    W, H, mm, S = 512, 2048, 6, 4; ry = np.zeros((H * S, W * S), np.uint8)
    def kreska(P, gr, zamk=False): cv2.polylines(ry, [np.round(np.array(P, float) * mm * S).astype(np.int32)], zamk, 255, max(1, round(gr * mm * S)), cv2.LINE_AA)
    cx = 14.2; wzt = lambda *P: [(cx + (x - 742) * .0645, 21.6 + (y - 228) * .0645) for x, y in P]
    t = np.linspace(0, 2 * np.pi, 160, endpoint=False); c, s = np.cos(t), np.sin(t); kreska(np.stack([cx + 10.2 * np.sign(c) * np.abs(c) ** .30, 21.6 + 6.3 * np.sign(s) * np.abs(s) ** .36], 1), .75, True)
    for P in (((655, 218), (655, 292), (738, 292), (738, 185), (776, 185), (776, 295), (812, 295), (812, 160)), ((695, 215), (695, 292)), ((790, 188), (832, 188)), ((654, 184), (662, 184))): kreska(wzt(*P), .78)
    lit = {'L': [[(0, 0), (0, 1), (1, 1)]], 'A': [[(0, 1), (.5, 0), (1, 1)], [(.17, .67), (.83, .67)]], 'Z': [[(0, 0), (1, 0), (0, 1), (1, 1)]], 'R': [[(0, 1), (0, 0), (.62, 0), (.88, .07), (1, .25), (.88, .43), (.62, .50), (0, .50)], [(.55, .50), (1, 1)]],
           'U': [[(0, 0), (0, .72), (.12, .90), (.34, 1), (.66, 1), (.88, .90), (1, .72), (1, 0)]], 'Y': [[(0, 0), (.5, .50), (1, 0)], [(.5, .50), (.5, 1)]], 'T': [[(0, 0), (1, 0)], [(.5, 0), (.5, 1)]]}
    for i, z in enumerate('LAZURYT'):
        for P in lit[z]: kreska([(cx - 3.1 + 6.2 * x, 42.5 + 14.35 * i - 5.8 + 11.6 * y) for x, y in P], .95)
    ra = cv2.resize(ry, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; ra[:, 160:] = 0; r = np.random.default_rng(61); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); f = fbm(H, W, 6, 9, 61)
    ukos = lambda a: .5 + .5 * np.cos(2 * np.pi * (xx * np.cos(a) + yy * np.sin(a)) / 7.5); fakt = (.65 * ukos(1.05) + .35 * ukos(2.2)); fakt[:, 160:] = .5      # drobna, ukośna faktura czarnego plastiku
    tlo = np.array([.0085, .0085, .0105], np.float32) * (.55 + .9 * fakt + .5 * (f - .5))[..., None]; im = mix(tlo, np.array([.50, .50, .48], np.float32) * (.86 + .28 * f)[..., None], ra); ro = np.where(ra > .3, .32, .36 + .12 * f); wys = .16 * fakt + .55 * cv2.GaussianBlur(ra, (0, 0), 1.0)
    for k in range(3):      # czoła gałek: jasność, kontrast, głośność
        q = np.zeros((160 * S, 160 * S), np.uint8); p = lambda *P: np.round(np.array(P, float) * 160 * S).astype(np.int32); l = lambda P, g=.026, z=False: cv2.polylines(q, [p(*P)], z, 255, int(g * 160 * S), cv2.LINE_AA); ko = lambda R, g: cv2.circle(q, (80 * S, 80 * S), int(R * 160 * S), 255, int(g * 160 * S) if g > 0 else -1, cv2.LINE_AA)
        if k == 0: ko(.10, .026); [l([(.5 + .17 * np.cos(a), .5 + .17 * np.sin(a)), (.5 + .33 * np.cos(a), .5 + .33 * np.sin(a))]) for a in np.arange(8) * np.pi / 4]
        if k == 1: ko(.27, .03); cv2.ellipse(q, (80 * S, 80 * S), (int(.27 * 160 * S),) * 2, 0, -45, 135, 255, -1, cv2.LINE_AA)
        if k == 2: l([(.40, .60), (.40, .74), (.60, .74), (.60, .60)], z=True); l([(.40, .60), (.24, .40), (.76, .40), (.60, .60)], z=True); l([(.32, .27), (.5, .33), (.68, .27)])
        q = cv2.resize(q, (160, 160), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; rr = np.hypot(*(np.mgrid[0:160, 0:160] - 79.5)) / 80; o = slice(k * 176, k * 176 + 160), slice(300, 460)
        g = kl((.93 - rr) * 40); im[o] = mix(np.full((160, 160, 3), .010, np.float32), mix(np.array([.46, .46, .44], np.float32) * (.86 + .28 * f[o])[..., None], np.full((160, 160, 3), .012, np.float32), q), g); ro[o] = .30; wys[o] = -.3 * q * g
    save('tv_listwa', im, normal_from_height(wys, 1.4), ro); print('tv_listwa')
    # Panel: poziome prążki co 1,6 mm z brudem w rowkach; kafel 64 mm
    S = 1024; yy = np.mgrid[0:S, 0:S][0].astype(np.float32) / S; pr = np.abs(np.sin(np.pi * 40 * yy)) ** .7; f = kafluj(fbm(S, S, 5, 4, 62)); d = cv2.GaussianBlur(r.normal(0, 1, (S, S)).astype(np.float32), (0, 0), 1.2); d /= d.std()
    im = np.array([.68, .59, .385], np.float32) * (.80 + .20 * pr + .10 * (f - .5) + .012 * d)[..., None]; save('tv_panel', kafluj(im), normal_from_height(1.5 * pr, 1.6), .42 + .10 * f - .05 * pr); print('tv_panel')
    # Ramka kineskopu: różowawy krem, przybrudzony; kafel .5 m
    f = fbm(S, S, 6, 5, 63); q = fbm(S, S, 5, 30, 64); im = np.array([.68, .535, .43], np.float32) * (1 + .07 * (f - .5) + .012 * d)[..., None]; im = mix(im, L(120, 100, 80), .07 * kl((q - .5) * 2)); save('tv_ramka', kafluj(im), None, kafluj(.33 + .10 * f)); print('tv_ramka')
    # Politura: rysunek orzecha pod czerwonobrązowym lakierem na wysoki połysk
    im = s2l(cv2.imread(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build', 'tekstury', 'orzech_kolor.jpg'))[..., ::-1].astype(np.float32) / 255); H, W = im.shape[:2]; f = fbm(H, W, 6, 5, 65); q = fbm(H, W, 5, 40, 66)
    im = (im * np.array([1.22, .76, .60], np.float32)); im = mix(im, np.full_like(im, .16), .07 * kl((q - .5) * 3)); save('tv_politura', im.astype(np.float32), None, .15 + .14 * f + .10 * kl((q - .5) * 3)); print('tv_politura')


FN = (drzwi_biale, drzwi_biale_kr, krem, krem_kr, plast_krem, emalia, plotno, koc, mata_nieb, klepisko, schodek, sien, sien_ciemne, sien_tynk, plaszcz_ciemny, kurtka_ziel, plaszcz_braz, dzins, glosnik, skala, telewizor)
if __name__ == '__main__':
    for f in FN:
        if not ARG or f.__name__ in ARG: f()
