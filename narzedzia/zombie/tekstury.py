# Tekstury „zombie” i rąk: z map roboczych (zloz.py) i szumów 3D w numpy.
#   tekstury.py zombie|zywy   → build/zombie/{zombie|rece}_{kolor,normalna,orm}.png
import os
import sys
from multiprocessing import get_context

import numpy as np
from PIL import Image
from scipy import ndimage as nd

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
Z = os.path.join(REPO, "build", "zombie")
WAR = sys.argv[1] if len(sys.argv) > 1 else "zombie"
ZOMBIE = WAR == "zombie"
f32 = np.float32


def mapa(n):
    return np.load(os.path.join(Z, "wypal", f"{WAR}_{n}.npy")).astype(f32)


maska = mapa("maska")
N = maska.shape[0]
OK = maska[..., 2] > .5
ID = np.rint(maska[..., 1] * 10).astype(int)[OK]
ALFA = maska[..., 0][OK]
KOL = np.maximum(mapa("kolor")[OK], 0)
UV = mapa("uvz")[OK]
P = mapa("poz")[OK]
NW = mapa("nrmw")[OK]
AO_s = mapa("ao")[..., 0]
# odszumienie AO tylko wewnątrz wysp
w = nd.gaussian_filter(OK.astype(f32), 1.6)
AO = (nd.gaussian_filter(np.where(OK, AO_s, 0), 1.6) / np.maximum(w, 1e-3))[OK]
NRM = mapa("nrm")
print("texeli", len(P), "atlas", N)


# ---- szumy ----
def _szum(p, skala, ziarno):
    g = np.random.default_rng(ziarno)
    perm = g.permutation(4096).astype(np.int32)
    val = g.random(4096).astype(f32)
    q = p / np.asarray(skala, f32) + 100.37
    i = np.floor(q).astype(np.int32)
    f = (q - i).astype(f32)
    f = f * f * (3 - 2 * f)
    out = np.zeros(len(p), f32)
    for a in (0, 1):
        ha = perm[(i[:, 0] + a) & 4095]
        wa = f[:, 0] if a else 1 - f[:, 0]
        for b in (0, 1):
            hb = perm[(ha + i[:, 1] + b) & 4095]
            wb = wa * (f[:, 1] if b else 1 - f[:, 1])
            for c in (0, 1):
                out += wb * (f[:, 2] if c else 1 - f[:, 2]) * val[(hb + i[:, 2] + c) & 4095]
    return out


def _fbm(a):
    p, s, ziarno, okt, zanik = a
    out, amp, suma = np.zeros(len(p), f32), 1., 0.
    for o in range(okt):
        out += amp * _szum(p, s, ziarno + o * 17)
        suma += amp
        amp *= zanik
        s = s / 2.07
    return out / suma


def fbm(p, skala, ziarno, okt=4, zanik=.5):
    """szum wartości 3D (oktawy), 0…1; skala = rozmiar oczka w metrach (liczba albo 3 osie); liczony na procesach,
    tylko dla texeli z bieżącej ZAKRES (reszta zostaje zerem)"""
    q = p if ZAKRES is None else p[ZAKRES]
    s = np.asarray(skala, f32)
    w_ = np.concatenate(PULA.map(_fbm, [(c, s, ziarno, okt, zanik) for c in np.array_split(q, 16)])) if len(q) else np.zeros(0, f32)
    if ZAKRES is None:
        return w_
    out = np.zeros(len(p), f32)
    out[ZAKRES] = w_
    return out


def szum(p, skala, ziarno):
    return fbm(p, skala, ziarno, 1)


ZAKRES = None
PULA = get_context("fork").Pool(8)


def grzbiet(p, skala, ziarno, okt=2):
    """cienkie linie (żyły, pęknięcia): 1 na grzbiecie"""
    return 1 - np.abs(2 * fbm(p, skala, ziarno, okt) - 1)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lin(r, g, b):
    c = np.array([r, g, b], f32) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).astype(f32)


def mix(a, b, w):
    w = w[:, None] if np.ndim(w) == 1 else w
    return a * (1 - w) + b * w


def pelna(x, tlo=0.):
    a = np.full((N, N) + x.shape[1:], tlo, f32)
    a[OK] = x
    return a


def rozmyj(x, s):
    return (nd.gaussian_filter(pelna(x), s) / np.maximum(nd.gaussian_filter(OK.astype(f32), s), 1e-3))[OK]


LUM = KOL @ np.array([.2126, .7152, .0722], f32)
sk, ub, bu, ok_, ze, wl, br, zg = (ID == i for i in range(1, 9))
x, y, z = P.T
# części ubrania po położeniu w teksturze źródłowej (v w górę)
u, v = UV[:, 0], 1 - UV[:, 1]
dzins = ub & (u < .6) & (v > .555)
koszula = ub & (((u > .575) & (u < .70) & (v < .31)) | ((u > .835) & (v > .25) & (v < .56)) | ((u < .165) & (v > .10) & (v < .17)) | ((u < .215) & (v > .17) & (v < .225)) |
                ((u > .605) & (u < .81) & (v > .55) & (v < .64)))
kurtka = ub & ~dzins & ~koszula
print("udziały", {k: round(float(m.mean()), 3) for k, m in dict(skora=sk, kurtka=kurtka, dzins=dzins, koszula=koszula, buty=bu, wlosy=wl).items()})

K = KOL.copy()
R = np.full(len(P), .8, f32)
M = np.zeros(len(P), f32)
H = np.zeros(len(P), f32)  # wysokość [m] do normalnej

ZIEMIA_S, ZIEMIA_M = lin(116, 102, 82), lin(58, 48, 37)
bryla = fbm(P, .16, 11, 5, .55)
drobny = fbm(P, .012, 23, 4, .6)
ziarno = szum(P, .0016 if ZOMBIE else .0009, 31)
osad = fbm(P, .05, 41, 5, .6)

dlon = sk & (np.abs(x) > .3)
glowa = sk & ~dlon

# ================= SKÓRA =================
ZAKRES = sk
if sk.any():
    d_l = LUM - rozmyj(LUM, N / 2048 * 7)
    if not ZOMBIE:
        d_l = np.clip(d_l, -.06, .06) * .6
    H[sk] += (d_l * .0016 / np.maximum(rozmyj(LUM, N / 2048 * 20), .08))[sk]
    H[sk] += ((szum(P, .0011, 51) - .5) * .00006 + (fbm(P, .004, 52, 3) - .5) * (.00016 if ZOMBIE else .00005))[sk]
if ZOMBIE:
    oczy_p = [P[ok_ & (x * s > 0)].mean(0) for s in (1, -1)]
    usta = np.array([0, 0, 0], f32)
    wnetrze = sk & (KOL[:, 0] > 2.15 * KOL[:, 1]) & (AO < .35) & (np.abs(x) < .06)
    print("oczy", oczy_p, "wnętrze ust", wnetrze.sum())
    # bazowa barwa: ziemistoszara, rysunek starej skóry zostaje
    det = LUM / np.maximum(rozmyj(LUM, N / 2048 * 40), .03)
    baza = lin(121, 121, 111) * np.clip(det, .35, 1.5)[:, None] ** 1.25
    cs = mix(baza, KOL * np.array([.50, .49, .46], f32), .22)
    # plamy opadowe: sinofioletowe i zielonkawe
    pl = ss(.50, .68, fbm(P, .055, 61, 5, .6))
    cs = mix(cs, cs * np.array([.66, .50, .55], f32) * 1.05, pl * .75)
    pl2 = ss(.52, .70, fbm(P, .038, 62, 5, .6))
    cs = mix(cs, cs * np.array([.80, .86, .58], f32), pl2 * .7)
    cs = mix(cs, lin(168, 160, 138) * np.clip(det, .5, 1.3)[:, None], ss(.56, .75, fbm(P, .03, 63, 4)) * .35)
    # żyły
    zy = ss(.90, .99, grzbiet(P + .010 * (fbm(P, .02, 65, 2)[:, None] - .5), .060, 64, 1)) * ss(.50, .7, szum(P, .05, 66))
    cs = mix(cs, lin(66, 66, 76), zy * .30)
    H[sk] += (zy * .00018)[sk]
    # popękana, sucha skóra
    pek = ss(.93, .99, grzbiet(P, .013, 67, 3)) * ss(.45, .62, fbm(P, .05, 68, 3))
    cs = mix(cs, lin(58, 42, 34), pek * .32)
    H[sk] -= (pek * .00012)[sk]
    # zapadnięte oczodoły, skronie, policzki
    for i, c in enumerate(oczy_p):
        q = (P - c) / np.array([.030, .040, .024], f32)
        q[:, 2] -= .10
        d = np.sqrt((q ** 2).sum(1)) + (fbm(P, .012, 71 + i, 3) - .5) * .55
        s = 1 - ss(.55, 1.55, d)
        cs = mix(cs, lin(38, 27, 27) * np.clip(det, .5, 1.4)[:, None], s * .90)
        R[sk] = np.where(s > .5, .5, .66)[sk]
        s2 = 1 - ss(.45, .8, d)
        cs = mix(cs, lin(70, 28, 26), s2 * .35)
        pol = (P - (c + np.array([.012 * np.sign(c[0]), .006, -.062], f32))) / np.array([.022, .045, .032], f32)
        cs = mix(cs, cs * np.array([.50, .44, .42], f32), (1 - ss(.2, 1.3, np.sqrt((pol ** 2).sum(1)))) * .75)
    # wargi i okolice ust: ciemne, spękane
    zeby_p = P[ze & (y < np.percentile(y[ze], 25))].mean(0)
    q = (P - zeby_p) / np.array([.030, .045, .019], f32)
    d = np.sqrt((q ** 2).sum(1)) + (fbm(P, .01, 75, 3) - .5) * .5
    s = (1 - ss(.75, 1.35, d)) * glowa
    cs = mix(cs, lin(48, 34, 31), s * .85)
    q = (P - zeby_p - np.array([.0, 0, -.035], f32)) / np.array([.012, .06, .045], f32)
    struga = (1 - ss(.3, 1.1, np.sqrt((q ** 2).sum(1)) + (fbm(P, (.004, .004, .03), 76, 3) - .5) * 1.4)) * glowa
    cs = mix(cs, lin(40, 27, 22), struga * .65)
    # skalp: rzadki zarost przyprószony ziemią
    oz = oczy_p[0][2]
    lw = z - (oz + .070 - .85 * (y + .10)) + (fbm(P, .012, 77, 3) - .5) * .05
    lw = np.where(y < -.02, np.minimum(lw, z - oz - .028), lw)
    uszy = np.abs(x) > .078
    skalp = ss(-.004, .016, lw) * glowa * ~uszy
    cs = mix(cs, lin(56, 48, 40) * np.clip(det, .55, 1.45)[:, None], skalp * .92)
    # stara tekstura ma krótki zarost także poza nową linią włosów: ściągnięty do barwy skóry
    H[sk] *= (1 - .75 * skalp)[sk]
    # dłonie: ciemniejsze palce, ziemia pod paznokciami i w liniach
    if dlon.any():
        for s in (1, -1):
            m = dlon & (x * s > 0)
            if m.any():
                c = P[m]
                czub = np.percentile(z[m], 1)
                g = 1 - ss(.0, .11, z - czub + (fbm(P, .02, 78, 3) - .5) * .05)
                cs = np.where(m[:, None], mix(cs, lin(52, 41, 35) * np.clip(det, .4, 1.4)[:, None], g * .78), cs)
    cs = np.where(wnetrze[:, None], lin(26, 13, 12), cs)
    # ziemia: zagłębienia, płaty zaschnięte
    zaw = np.clip(1 - AO, 0, 1)
    # twarz: lewa strona i czoło leżały w ziemi, reszta czystsza
    smuga = glowa * (.045 + .10 * ss(.35, .65, fbm(P, .07, 79, 3)) * ss(-.02, .06, x) + .07 * ss(oz + .01, oz + .07, z))
    # drobne plamki i starta sadza na wypukłościach
    kr = ss(.60, .72, fbm(P, .0045, 80, 3)) * ss(.40, .62, fbm(P, .035, 82, 3)) * glowa
    cs = mix(cs, lin(45, 34, 28), kr * .55)
    b = ss(.50, .66, osad * .75 + bryla * .25 + zaw * .10 + dlon * .06 + smuga)
    cs = mix(cs, ZIEMIA_S * (.55 + .6 * drobny[:, None]), b * .62 * (1 - .8 * skalp))
    # błoto na skórze: miękki, starty brzeg i ziarno zamiast płaskiej łaty
    ob2 = osad * .62 + drobny * .38 + dlon * .03 + smuga * .55
    b2 = ss(.60, .80, ob2) * (.45 + .55 * ss(.30, .62, fbm(P, .0028, 83, 3)))
    cs = mix(cs, cs * .35 + ZIEMIA_M * (.35 + .9 * drobny[:, None]), b2 * .85)
    H[sk] += (b2 * (.0002 + .0008 * drobny))[sk]
    K[sk] = cs[sk]
    R[sk] = np.clip(R + .12 * b + .2 * b2 + (drobny - .5) * .15, .3, .95)[sk]
    R[wnetrze] = .35
elif sk.any():
    # żywy: zdrowa, lekko ogorzała skóra; drobne linie, trochę brudu od pracy
    cs = mix(KOL, LUM[:, None] * np.ones(3, f32), .16) * np.array([.76, .69, .64], f32)
    lum0 = np.maximum(rozmyj(LUM, 24), .05)
    det = np.clip(LUM / lum0, .5, 1.5)
    cs = cs * det[:, None] ** .8
    cs *= (.90 + .2 * fbm(P, .02, 61, 4))[:, None]
    cs = mix(cs, cs * np.array([1.08, .74, .68], f32), ss(.5, .72, fbm(P, .022, 62, 3)) * .5)
    zy = ss(.95, .995, grzbiet(P, .035, 64, 2)) * ss(.45, .6, szum(P, .05, 66))
    cs = mix(cs, cs * np.array([.80, .88, .96], f32), zy * .35)
    H[sk] += (zy * .00025)[sk]
    brud = ss(.56, .72, osad * .8 + drobny * .2) + ss(.06, .5, 1 - det) * .3
    cs = mix(cs, ZIEMIA_M, np.clip(brud, 0, 1) * .38)
    K[sk] = cs[sk]
    R[sk] = (.50 + .16 * drobny + .15 * np.clip(brud, 0, 1))[sk]


# ================= UBRANIE =================
ZAKRES = ub
def dziura(c, r_, ziarno_, postrz=.55, stretch=(1, 1, 1)):
    """postrzępiona dziura: 1 w środku, pierścień brzegu"""
    q = (P - np.array(c, f32)) / (np.array(r_, f32) if np.ndim(r_) else np.full(3, r_, f32))
    d = np.sqrt((q ** 2).sum(1)) + (fbm(P, np.array([.022, .022, .022], f32) * np.array(stretch, f32), ziarno_, 4, .6) - .5) * 2 * postrz
    return 1 - ss(.92, 1.0, d), ss(.80, .97, d) * (1 - ss(1.02, 1.45, d))


tk = LUM / np.maximum(rozmyj(LUM, N / 2048 * 24), .004)
if ub.any():
    # kurtka: ciemna oliwka, szwy ciemniejsze z tekstury
    ck = lin(84, 82, 55) * np.clip(tk, .35, 1.6)[:, None] ** 1.35
    splot = .5 + .25 * np.sin(UV[:, 0] * 2 * np.pi * 900) + .25 * np.sin(UV[:, 1] * 2 * np.pi * 900)
    ck *= (.86 + .16 * splot + .14 * (ziarno - .5))[:, None]
    # wypłowienie na barkach i załamaniach
    plow = ss(.45, .7, fbm(P, .11, 81, 4)) * .5 + .6 * np.clip(NW[:, 2], 0, 1) * ss(1.2, 1.45, z)
    ck = mix(ck, lin(126, 121, 92) * np.clip(tk, .5, 1.4)[:, None], np.clip(plow, 0, 1) * (.42 if ZOMBIE else .30))
    # dżinsy
    cd = KOL * np.array([.62, .62, .60], f32)
    cd = mix(cd, LUM[:, None] * np.array([.62, .66, .72], f32), .45)
    # koszula
    cs2 = mix(KOL, LUM[:, None] * np.array([1., .95, .85], f32), .45) * .75 + .012
    cu = np.where(dzins[:, None], cd, np.where(koszula[:, None], cs2, ck))
    H[ub] += ((splot - .5) * .00010 + (ziarno - .5) * .00015 + (fbm(P, .035, 83, 3) - .5) * .0022 * (kurtka * 1.))[ub]
    ru = np.where(kurtka, .82, .9).astype(f32)
    if ZOMBIE:
        # wilgoć i brud wsiąknięty
        zac = ss(.45, .66, fbm(P, .13, 84, 5, .6))
        cu = mix(cu, cu * np.array([.42, .38, .34], f32), zac * .8)
        # sadza i osmalenie: bark, plecy, dół kurtki, prawa nogawka
        so = np.zeros(len(P), f32)
        for c, r_ in (((.17, .05, 1.42), .17), ((-.12, .13, 1.20), .20), ((-.16, -.10, .88), .15), ((.42, -.1, 1.18), .12), ((-.17, -.02, .28), .20), ((.12, .1, .62), .14)):
            so = np.maximum(so, 1 - ss(.45, 1.25, np.sqrt((((P - np.array(c, f32)) / r_) ** 2).sum(1)) + (fbm(P, .05, 85, 5, .6) - .5) * 1.5))
        cu = mix(cu, lin(17, 15, 14) * (.6 + .8 * drobny[:, None]), so * .86)
        ru = ru + so * .1
        # ziemia: kolana, łokcie i przedramiona, pierś (wyłaził z dołu), dół nogawek
        reg = (1 - ss(.10, .42, z)) * .16 + np.exp(-((z - .50) / .10) ** 2) * (NW[:, 1] < 0) * .13 + ss(.30, .48, np.abs(x)) * .12 + \
            np.exp(-((z - 1.0) / .22) ** 2) * (NW[:, 1] < -.2) * .06
        b = ss(.47, .64, osad * .55 + bryla * .45 + reg)
        cu = mix(cu, ZIEMIA_S * (.45 + .75 * drobny[:, None]), b * .72)
        b2 = ss(.595, .665, osad * .72 + drobny * .28 + reg * .72)
        cu = mix(cu, mix(np.tile(ZIEMIA_M, (len(P), 1)), np.tile(ZIEMIA_S, (len(P), 1)), ss(.35, .7, drobny)) * (.6 + .6 * drobny[:, None]), b2 * .95)
        H[ub] += (b2 * (.0004 + .0018 * drobny))[ub]
        ru = np.clip(ru + .1 * b2, 0, .97)
        # dziury i rozdarcia
        DZ = [((.152, -.10, .53), (.052, .09, .040), dzins, "skora"), ((-.145, -.07, .72), (.026, .09, .050), dzins, "skora"),
              ((-.17, -.06, .22), (.030, .09, .035), dzins, "skora"), ((-.33, .03, 1.25), (.032, .05, .040), kurtka, "koszula"),
              ((.24, .05, 1.40), (.038, .045, .028), kurtka, "koszula"), ((-.13, -.18, 1.00), (.026, .08, .060), kurtka, "koszula"),
              ((.10, .14, 1.15), (.030, .08, .075), kurtka, "koszula"), ((.09, -.18, .86), (.022, .07, .045), kurtka, "koszula"),
              ((-.44, -.12, 1.15), (.022, .05, .030), kurtka, "koszula"), ((-.07, .15, .92), (.045, .07, .040), kurtka, "koszula")]
        for i, (c, r_, m, pod) in enumerate(DZ):
            w_, brz = dziura(c, r_, 90 + i, .5, (1.6, 1, .8))
            w_, brz = w_ * m, brz * m
            if pod == "skora":
                spod = lin(92, 84, 70) * (.45 + .6 * fbm(P, .02, 120 + i, 4))[:, None]
                nit = ss(.62, .82, .5 + .5 * np.sin((z + .0035 * fbm(P, .03, 130 + i, 2)) * 2 * np.pi / .0032)) * ss(.42, .55, fbm(P, (.05, .05, .004), 140 + i, 3))
                spod = mix(spod, lin(150, 152, 150), nit * .75)
                cu = mix(cu, spod, w_)
                cu = mix(cu, lin(158, 162, 164), brz * ss(.42, .6, drobny) * .6)
                H[ub] += (nit * w_ * .0008)[ub]
            else:
                spod = lin(27, 23, 21) * (.5 + .9 * drobny)[:, None]
                cu = mix(cu, spod, w_)
                cu = mix(cu, lin(104, 99, 74), brz * ss(.45, .62, drobny) * .55)
            H[ub] -= (w_ * .0022)[ub]
            H[ub] += (brz * .0009 * drobny)[ub]
        # wystrzępiony, osmalony dół kurtki i mankiety
        dol = kurtka & (np.abs(x) < .3)
        if dol.any():
            zd = np.percentile(z[dol], .5)
            s = (1 - ss(.0, .05, z - zd + (fbm(P, (.012, .012, .05), 151, 4) - .5) * .07)) * dol
            cu = mix(cu, lin(22, 19, 16), s * .8)
    else:
        b = ss(.55, .75, osad * .7 + bryla * .3)
        cu = mix(cu, ZIEMIA_S * (.5 + .6 * drobny[:, None]), b * .30)
        cu = mix(cu, cu * .55, ss(.5, .72, fbm(P, .06, 84, 4)) * .35)
    K[ub] = cu[ub]
    R[ub] = ru[ub]

# ================= BUTY, ZEGAREK, OCZY, ZĘBY, WŁOSY =================
ZAKRES = ~(sk | ub)
if bu.any():
    skarp = bu & (KOL[:, 2] > KOL[:, 0] * 1.02) & (LUM > .15)
    cb = mix(KOL, LUM[:, None] * np.array([1.05, .95, .8], f32), .5) * .42
    cb = mix(cb, lin(20, 17, 14), ss(.45, .65, fbm(P, .05, 160, 4)) * .6)
    b = ss(.47, .60, osad * .6 + drobny * .25 + bryla * .15 + (1 - ss(.0, .07, z)) * .13)
    cb = mix(cb, ZIEMIA_S * (.35 + .8 * drobny[:, None]), b * .9)
    H[bu] += (b * (.0008 + .002 * drobny))[bu]
    cb[skarp] = lin(44, 40, 36) * (.5 + drobny[skarp, None])
    K[bu] = cb[bu]
    R[bu] = np.clip(.62 + .3 * b, 0, .95)[bu]
if zg.any():
    pasek = zg & (KOL[:, 0] > KOL[:, 2] * 1.5) & (UV[:, 0] < .23)
    tarcza = zg & (UV[:, 0] > .45)
    kop = zg & ~pasek & ~tarcza
    c = KOL.copy()
    if ZOMBIE:
        c = mix(c, c * np.array([.35, .30, .24], f32), np.full(len(P), .55, f32))
        c = mix(c, ZIEMIA_M * (.5 + drobny[:, None]), ss(.48, .62, drobny * .6 + osad * .4) * (.8 - .45 * tarcza))
    c[kop] *= .9 if not ZOMBIE else 1.
    K[zg] = c[zg]
    R[zg] = np.where(pasek, .65, np.where(tarcza, .22, .38))[zg] + (.25 * ss(.45, .6, drobny)[zg] if ZOMBIE else .1 * drobny[zg])
    M[kop] = .9 if not ZOMBIE else .75
if ZOMBIE:
    # mętne oczy: zmatowiałe białko, tęczówka za bielmem
    ce = mix(KOL, LUM[:, None] * np.ones(3, f32), .75)
    ce = mix(ce, np.tile(lin(150, 148, 132), (len(P), 1)), .60)
    ce *= (.62 + .4 * fbm(P, .006, 170, 3))[:, None]
    ce = mix(ce, lin(92, 40, 32), ss(.93, .99, grzbiet(P, .006, 171, 2)) * .45)
    K[ok_] = ce[ok_]
    R[ok_] = .28
    # zęby pożółkłe, z nalotem przy dziąsłach; dziąsła i język ciemne
    rozowe = ze & (KOL[:, 0] > KOL[:, 1] * 1.55)
    ct = LUM[:, None] ** .9 * lin(178, 158, 112) * 1.5
    ct = mix(ct, lin(62, 42, 26), ss(.42, .7, fbm(P, .006, 175, 3)) * .8)
    ct[rozowe] = lin(46, 23, 21)
    K[ze] = ct[ze]
    R[ze] = .42
    # włosy: suche, przyprószone, kępkami
    # poza włosem tekstura kart jest czarna: tło w barwie włosa, żeby mipmapy nie ciemniały
    K[wl] = np.maximum(KOL * .55, lin(60, 51, 42) * (.7 + .5 * szum(P, .004, 190)[:, None]))[wl]
    K[br] = (LUM[:, None] * np.ones(3, f32) * .5 + lin(30, 26, 22))[br]
    R[wl | br] = .85
    AO[wl] = 1
    H[wl | br] = 0
    ALFA[br] = np.clip(ALFA * 1.3, 0, 1)[br]
ALFA[~(wl | br)] = 1

# ================= normalna, ORM, dopełnienie poza wyspy =================
Hp = pelna(H)
Pp = np.zeros((N, N, 3), f32)
Pp[OK] = P


def poch(a, os_):
    d = np.roll(a, -1, os_) - np.roll(a, 1, os_)
    w_ = np.roll(OK, -1, os_) & np.roll(OK, 1, os_) & OK
    return np.where(w_ if a.ndim == 2 else w_[..., None], d, 0) / 2


skok = []
for o in (1, 0):
    s = np.linalg.norm(poch(Pp, o), axis=2)
    m = (s > 1e-7) & (s < .02)
    skok.append(nd.gaussian_filter(np.where(m, s, 0), 8) / np.maximum(nd.gaussian_filter(m.astype(f32), 8), 1e-4))
gx = poch(Hp, 1) / np.maximum(skok[0], 1e-4)
gy = -poch(Hp, 0) / np.maximum(skok[1], 1e-4)  # wiersz rośnie w dół, v w górę
print("mm na texel", {n: round(float(np.median(skok[0][OK][m])) * 1000, 2) for n, m in dict(glowa=glowa, dlon=dlon, kurtka=kurtka, dzins=dzins).items() if m.any()})
n = NRM * 2 - 1
n[~OK] = (0, 0, 1)
sila = np.where(pelna((sk | ze).astype(f32)) > .5, 0, 1.25)
n[..., 0] = n[..., 0] * sila - np.clip(gx, -1.6, 1.6)
n[..., 1] = n[..., 1] * sila - np.clip(gy, -1.6, 1.6)
n[..., 2] = np.maximum(n[..., 2], .25)
n /= np.linalg.norm(n, axis=2, keepdims=True)

aof = np.clip(AO * .85 + .15, 0, 1) ** .8
if ZOMBIE:
    aof[wnetrze if sk.any() else slice(0)] = .25
else:
    aof = np.clip(AO * .5 + .5, 0, 1)
orm = pelna(np.stack([aof, np.clip(R, .05, 1), M], 1))
kol = pelna(np.clip(K, 0, 1))
kol = np.where(kol <= .0031308, kol * 12.92, 1.055 * np.maximum(kol, 1e-9) ** (1 / 2.4) - .055)
idx = nd.distance_transform_edt(~OK, return_distances=False, return_indices=True)
alfa = pelna(ALFA)[idx[0], idx[1]]
nazwa = "zombie" if ZOMBIE else "rece"


def zapisz(a, pl):
    Image.fromarray((np.clip(a[idx[0], idx[1]], 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(Z, pl))


if ZOMBIE:
    a = np.dstack([kol[idx[0], idx[1]], alfa])
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(Z, "zombie_kolor.png"))
else:
    zapisz(kol, "rece_kolor.png")
zapisz(n * .5 + .5, nazwa + "_normalna.png")
zapisz(orm, nazwa + "_orm.png")
print("zapisano", nazwa, N)
