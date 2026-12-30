"""Stacja kolejowa Domaniewice: budynek z cegły (stan z 2013: papa na dachu, zasłonięte okna skrzydła), perony, tory, trakcja, otoczenie.

Układ lokalny stacji: s wzdłuż torów (ku północy), t w głąb od lica bryły głównej (tory po stronie ujemnej), z od poziomu peronu
przy ścianie. Wymiary budynku zmierzone ze zdjęć (dopasowanie trzech kamer, błąd ok. 3 px); przebieg torów i peronów z OpenStreetMap.
Światło: GI na wierzchołkach, dlatego duże płaszczyzny są pocięte na ok. pół metra.
"""
import math

import numpy as np

import bryla as B
import drzewa
from lib import Zbior, model, nrm, rot, szum2

CZERN, BORDO = (.020, .021, .023), (.135, .036, .028)
MATERIALY = {
    'st_cegla': ('st_cegla', 2.24, None, .85, 0, ''), 'st_cegla_j': ('st_cegla_j', 2.24, None, .85, 0, ''), 'st_beton': ('beton', 2.2, None, .9, 0, ''), 'st_papa': ('papa', 2.6, None, .9, 0, ''),
    'st_asfalt': ('st_asfalt', 3.0, None, .9, 0, ''), 'st_trelinka': ('st_trelinka', 2.4, None, .9, 0, ''), 'st_tluczen': ('st_tluczen', 1.6, None, .95, 0, ''), 'st_podklad': ('st_podklad', 1.4, None, .92, 0, ''),
    'st_trawa': ('trawa', 1.6, None, .95, 0, ''), 'st_tablice': ('st_tablice', 1, None, .5, 0, ''), 'st_liscie': ('st_galazki', 1, None, .8, 0, 'alfa'), 'st_kepy': ('zboze', 1, None, .8, 0, 'alfa'), 'st_wagon': ('st_wagon', 1, None, .7, 0, ''), 'st_semafor': ('st_semafor', 1, None, .5, 0, ''),
    'st_drewno': (None, 1, (.052, .036, .028), .8, 0, ''), 'st_okno': (None, 1, BORDO, .5, 0, ''), 'st_parapet': (None, 1, (.33, .060, .030), .8, 0, ''), 'st_szklo': (None, 1, (.030, .034, .038), .06, 0, ''),
    'st_zaslona': (None, 1, (.46, .46, .43), .25, 0, ''), 'st_plyta': (None, 1, (.50, .48, .43), .9, 0, ''), 'st_tynk': (None, 1, (.43, .39, .33), .95, 0, ''), 'st_tynk_c': (None, 1, (.16, .145, .125), .95, 0, ''),
    'st_metal': (None, 1, (.33, .34, .34), .45, .5, ''), 'st_czarny': (None, 1, CZERN, .5, 0, ''), 'st_szyna': (None, 1, (.085, .046, .030), .75, .2, ''), 'st_glowka': (None, 1, (.42, .40, .38), .28, .9, ''),
    'st_zolty': (None, 1, (.62, .43, .035), .8, 0, ''), 'st_turkus': (None, 1, (.085, .21, .20), .6, 0, ''), 'st_drut': (None, 1, (.10, .10, .102), .6, 0, ''),
}

S, O = B.ST_S, B.ST_O; R = np.array([[S[0], -S[1], 0], [S[1], S[0], 0], [0, 0, 1]])
swiat = lambda P: np.asarray(P, float) @ R.T + O
lokalne, wyg = B.st_lokalne, B.wyg
SA, SB, TA, TB = B.ST_PAS
tor1 = lambda s: np.full_like(np.asarray(s, float), -19.7)
tor2 = lambda s: -12.4 - 7.3 * wyg(-np.asarray(s, float), 115, 177) - 7.3 * wyg(s, 185, 275)      # tor przy budynku, na obu końcach wpada w główny
bocznica = lambda s: tor2(np.minimum(s, -62)) + np.clip(-62 - np.asarray(s, float), 0, None) ** 2 / (np.clip(-62 - np.asarray(s, float), 0, None) + 30) * .085
Z_SZ, Z_PODK, Z_TL = -.47, -.63, -.66                                       # główka szyny, wierzch podkładu, tłuczeń
KORA = 'ok_kora' if B.UKLAD else 'kora'      # w pełnej okolicy światło kory siedzi na wierzchołkach, bo lightmapa domu jest wspólna
Z_P1, Z_P2 = -.15, -.17                                                     # krawędzie peronów


def teren(s, t):
    """Poziom gruntu względem peronu: rów i skarpa przed torami, płasko za stacją (przekroje z numerycznego modelu terenu)."""
    z = np.interp(t, (-75, -48, -39, -36, -30, -27, -24.5, -22.8, -21, -10, -7, -1, 12, 39, 46, 75), (-.10, .0, .28, .05, -.70, -1.0, -1.0, -.85, -.95, -.95, -.25, -.12, -.09, -.09, .05, .1))
    z = z + .10 * szum2(np.asarray(s) * .12, np.asarray(t) * .12, 5, 1, 3) * np.where((np.asarray(t) > -20) & (np.asarray(t) < 40), .4, 1)
    x, y = (O[i] + np.asarray(s, float) * S[i] + np.asarray(t, float) * (-S[1], S[0])[i] for i in (0, 1)); k = wyg(t, TA, -45); return z * k + (B.pole(x, y, szum2) - O[2]) * (1 - k)      # od strony domu przechodzi w pole


class Lokalny(Zbior):
    """Zbiór Z widziany w układzie stacji: te same metody, wierzchołki i normalne trafiają obrócone na miejsce."""

    def __init__(self, Z): self.Z = Z; self.d, self.kafel, self.starte, self.ruch = Z.d, Z.kafel, Z.starte, Z.ruch; self.g = np.random.default_rng(77); self._ofs = np.zeros(2)
    strefa = property(lambda self: self.Z.strefa, lambda self, v: setattr(self.Z, 'strefa', v))
    def _put(self, mat, V, N, UV, F): super()._put(mat, swiat(np.asarray(V, float).reshape(-1, 3)), np.asarray(N, float).reshape(-1, 3) @ R.T, UV, F)


class Fasada:
    """Ściana: u wzdłuż lica, w na zewnątrz, z w górę. o, e: początek i kierunek (s, t); normalna na zewnątrz n."""

    def __init__(self, L, o, e, n): self.L, self.o, self.e, self.n = L, np.array([*o, 0.]), np.array([*e, 0.]), np.array([*n, 0.])
    def p(self, u, w, z): u, w, z = np.broadcast_arrays(*(np.asarray(q, float) for q in (u, w, z))); return self.o + u[..., None] * self.e + w[..., None] * self.n + z[..., None] * np.array([0, 0, 1.])

    def czw(self, mat, Q, n, uvs=None):
        """Czworokąty Q (k,4,3) o wspólnej normalnej n; kolejność wierzchołków poprawiana do normalnej."""
        Q = np.asarray(Q, float).reshape(-1, 4, 3)
        if not len(Q): return
        n = nrm(np.asarray(n, float)); c = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]) + np.cross(Q[:, 2] - Q[:, 0], Q[:, 3] - Q[:, 0]); zle = (c * n).sum(-1) < 0; Q[zle] = Q[zle][:, ::-1]
        if uvs is not None: uvs = np.array(uvs, float).reshape(-1, 4, 2); uvs[zle] = uvs[zle][:, ::-1]
        else: ax = int(np.argmax(np.abs(n))); uvs = Q[..., [(1, 2), (0, 2), (0, 1)][ax]] / self.L.kafel.get(mat, 1)
        self.L._put(mat, Q, np.repeat(n[None], len(Q) * 4, 0), uvs, np.arange(len(Q) * 4).reshape(-1, 4))

    def sciana(self, mat, u0, u1, z0, gora, w=0., otwory=(), lamy=(), krok=.55, rzedy=()):
        """Lico z otworami (ul, up, zd, zg, strzałka łuku), górą jako funkcją u. rzedy: dodatkowe poziomy wierzchołków (tuż nad gruntem, bo te pod nim są czarne)."""
        gf = gora if callable(gora) else (lambda u: np.full_like(np.asarray(u, float), gora)); us, zs = {u0, u1, *lamy}, {z0, *rzedy}
        for ul, up, zd, zg, _ in otwory: us |= {ul, up}; zs |= {zd, zg}
        zm = float(np.max(gf(np.linspace(u0, u1, 60)))); zs.add(zm); tnij = lambda q: np.unique(np.concatenate([np.linspace(a, b, max(2, int(np.ceil((b - a) / krok)) + 1)) for a, b in zip(sorted(q)[:-1], sorted(q)[1:])]).round(5))
        us, zs = tnij([u for u in us if u0 <= u <= u1]), tnij([z for z in zs if z <= zm + 1e-6]); Q = []
        for a, b in zip(us[:-1], us[1:]):
            ga, gb = float(gf(a)), float(gf(b))
            for c, d in zip(zs[:-1], zs[1:]):
                m, k = (a + b) / 2, (c + d) / 2
                if any(ul < m < up and zd < k < zg for ul, up, zd, zg, _ in otwory): continue
                z = np.array([min(c, ga), min(c, gb), min(d, gb), min(d, ga)])
                if z[3] - z[0] > 1e-4 or z[2] - z[1] > 1e-4: Q.append(self.p([a, b, b, a], w, z))
        for ul, up, zd, zg, r in otwory:
            if r > 0: x = np.linspace(0, 1, 11); zl = zg - r * (2 * x - 1) ** 2; u = ul + (up - ul) * x; Q += [self.p([u[i], u[i + 1], u[i + 1], u[i]], w, [zl[i], zl[i + 1], zg, zg]) for i in range(10)]
        self.czw(mat, Q, self.n)

    def plyta(self, mat, u0, u1, z0, z1, w0, w1, krok=.55, spod=True, gora=None):
        """Wystająca płyta (lizena, cokół): lico pocięte jak ściana, boki i czoła."""
        self.sciana(mat, u0, u1, z0, gora or z1, w1, krok=krok, rzedy=(.04,) if z0 < 0 else ()); gf = gora or (lambda u: z1)
        for u, s in ((u0, -1), (u1, 1)): z = np.r_[z0, np.linspace(max(z0, .04 if z0 < 0 else z0), float(gf(u)), max(2, int((z1 - z0) / krok) + 2))]; self.czw(mat, [self.p(u, [w0, w1, w1, w0], [a, a, b, b]) for a, b in zip(z[:-1], z[1:])], self.e * s)
        x = np.linspace(u0, u1, max(2, int((u1 - u0) / krok) + 2))
        if gora is None: self.czw(mat, [self.p([a, b, b, a], [w0, w0, w1, w1], z1) for a, b in zip(x[:-1], x[1:])], (0, 0, 1))
        if spod: self.czw(mat, [self.p([a, b, b, a], [w0, w0, w1, w1], z0) for a, b in zip(x[:-1], x[1:])], (0, 0, -1))

    def skrz(self, mat, u0, u1, z0, z1, w0, w1, faza=0., bez=()): a, b = self.p(u0, w0, z0), self.p(u1, w1, z1); self.L.box(mat, a, b, faza=faza, bez=bez)

    def luk(self, u0, u1, zg, r, w, h=.34, mat='st_cegla'):
        """Wysunięty łuk odcinkowy nad otworem: rolka z główek na sztorc i cienki gzymsik."""
        a, b = u0 - .13, u1 + .13; x = np.linspace(-1, 1, 13); u = (a + b) / 2 + (b - a) / 2 * x; zl = zg - r * np.minimum((x * (b - a) / (u1 - u0)) ** 2, 1.5); T = self.L.kafel.get(mat, 1); d = np.cumsum(np.r_[0, np.hypot(np.diff(u), np.diff(zl))])
        for z0, z1, w1 in ((0, h, w + .06), (h, h + .065, w + .11)):
            q = lambda i, zz: [[zz / T, d[i] / T]]
            self.czw(mat, [self.p([u[i], u[i + 1], u[i + 1], u[i]], w1, [zl[i] + z0, zl[i + 1] + z0, zl[i + 1] + z1, zl[i] + z1]) for i in range(12)], self.n, [[*q(i, z0), *q(i + 1, z0), *q(i + 1, z1), *q(i, z1)] for i in range(12)])
            for zz, s in ((z1, 1), (z0, -1)): self.czw(mat, [self.p([u[i], u[i + 1], u[i + 1], u[i]], [w, w, w1, w1], [zl[i] + zz, zl[i + 1] + zz, zl[i + 1] + zz, zl[i] + zz]) for i in range(12)], (0, 0, s))
            for i, s in ((0, -1), (12, 1)): self.czw(mat, [self.p(u[i], [w, w1, w1, w], [zl[i] + z0, zl[i] + z0, zl[i] + z1, zl[i] + z1])], self.e * s)

    def oscieze(self, mat, o, w, gl):
        ul, up, zd, zg, r = o; x = np.linspace(0, 1, 11); u = ul + (up - ul) * x; z = zg - r * (2 * x - 1) ** 2; zb = np.linspace(zd, zg - r, 4)
        for q, s in ((ul, 1), (up, -1)): self.czw(mat, [self.p(q, [w - gl, w, w, w - gl], [a, a, b, b]) for a, b in zip(zb[:-1], zb[1:])], self.e * s)
        self.czw(mat, [self.p([u[i], u[i + 1], u[i + 1], u[i]], [w, w, w - gl, w - gl], [z[i], z[i + 1], z[i + 1], z[i]]) for i in range(10)], (0, 0, -1)); self.czw(mat, [self.p([ul, up, up, ul], [w, w, w - gl, w - gl], zd)], (0, 0, 1))

    def tafla(self, mat, o, w, m=0.):
        """Wypełnienie otworu aż po łuk."""
        ul, up, zd, zg, r = o; x = np.linspace(0, 1, 7); u = ul + m + (up - ul - 2 * m) * x; z = zg - m - r * (2 * x - 1) ** 2; self.czw(mat, [self.p([u[i], u[i + 1], u[i + 1], u[i]], w, [zd + m, zd + m, z[i + 1], z[i]]) for i in range(6)], self.n)

    def okno(self, o, w, cegla, rodzaj, g, sz=2):
        """Otwór z łukiem i wypełnieniem: 'okno' (nadświetle i dwa skrzydła), 'plyta', 'slepe', 'drzwi'."""
        ul, up, zd, zg, r = o; gl = .15; self.oscieze(cegla, o, w, gl); W = up - ul; m = (ul + up) / 2
        if rodzaj == 'plyta': self.tafla('st_plyta', o, w - .07); return
        if rodzaj == 'slepe': self.tafla(cegla, o, w - .12); return
        a = w - gl; self.tafla('st_okno', o, a); zt = zd + .70 * (zg - zd); f = .075
        szkla = [(ul + f, up - f, zt + .05, zg - r - .055)]
        if rodzaj == 'okno': szkla += [(ul + f, m - .045, zd + f, zt - .05), (m + .045, up - f, zd + f, zt - .05)]
        for i, (x0, x1, z0, z1) in enumerate(szkla):
            jasna = g.random() < (.55 if i else .35); self.czw('st_zaslona' if jasna else 'st_szklo', [self.p([x0, x1, x1, x0], a + .012, [z0, z0, z1, z1])], self.n)
            if i and not jasna: self.czw('st_zaslona', [self.p([x0, x1, x1, x0], a + .016, [z1 - .5 * g.uniform(.4, 1.6), z1 - .5, z1, z1])], self.n)
        for x0, x1, z0, z1, d in ((ul, ul + f, zd, zg - r, .05), (up - f, up, zd, zg - r, .05), (ul + f, up - f, zd, zd + f, .05), (ul + f, up - f, zt - .05, zt + .05, .065), (ul + f, up - f, zg - r - .055, zg - r + .01, .045), (m - .045, m + .045, zd + f, zt - .05, .055)): self.skrz('st_okno', x0, x1, z0, z1, a + .001, a + d, .008)
        if rodzaj == 'drzwi':
            for x0, x1 in ((ul + f, m - .045), (m + .045, up - f)):
                for z0, z1 in ((zd + .1, zd + .72), (zd + .82, zt - .12)): self.skrz('st_okno', x0 + .06, x1 - .06, z0, z1, a, a + .03, .015)

    def zabki(self, mat, u0, u1, z0, z1, w0, w1, krok=.27, szer=.135):
        n = int((u1 - u0) / krok); o = u0 + (u1 - u0 - (n * krok - (krok - szer))) / 2
        for i in range(n): self.skrz(mat, o + i * krok, o + i * krok + szer, z0, z1, w0, w1, bez=self._tyl())

    def _tyl(self): ax = int(np.argmax(np.abs(self.n))); return (('-' if self.n[ax] > 0 else '+') + 'xyz'[ax],)


def szczyt(F, mat, mat_l, szer, gora, os_, g, lewe, parter, pietro, skrzynki, tablica):
    """Elewacja szczytowa bryły głównej: cztery lizeny, trzy cofnięte pola okienne, gzyms między piętrami, schodki pod okapem, okno okrągłe."""
    P = -.10; lz = ((0, .70), (3.33, 4.13), (6.71, 7.44), (10.12, szer)); pola = ((.70, 3.33), (4.13, 6.71), (7.44, 10.12)); srod = (2.0, 5.38, 8.78)
    if lewe: lz = [(szer - b, szer - a) for a, b in lz][::-1]; pola = [(szer - b, szer - a) for a, b in pola][::-1]; srod = [szer - x for x in srod][::-1]
    LO = [(m - .66, m + .66, *(parter[i][:2]), .11) for i, m in enumerate(srod)]; UO = [(m - .64, m + .64, 5.55, 7.67, .11) for m in srod]; PI = [(m - .52, m + .52, .47, .80, .05) for m in srod]
    schod = lambda u: gora(u) - .58
    for i, (a, b) in enumerate(pola):
        ot = [LO[i], UO[i]] + ([PI[i]] if parter[i][2] != 'drzwi' else []); F.sciana(mat, a, b, .46 if parter[i][2] != 'drzwi' else 0, lambda u: schod(u) + .05, P, ot, lamy=(os_,) if a < os_ < b else ())
        n = int(round((b - a) / .27)); x = np.linspace(a, b, n + 1)
        for k in range(n):      # schodkowany gzyms pod okapem: płaszczyzna wraca do lica lizen, pod każdym stopniem ząbek
            c, d = x[k], x[k + 1]; zz = float(schod((c + d) / 2)); zz = round(zz / .08) * .08; srodek = i == 1 and abs((c + d) / 2 - os_) < .92
            if srodek: zz = max(zz, 10.32)
            F.sciana(mat, c, d, zz, gora, 0, krok=.8); F.czw(mat, [F.p([c, d, d, c], [P, P, 0, 0], zz)], (0, 0, -1)); F.czw(mat, [F.p(c, [P, 0, 0, P], [zz, zz, zz + .16, zz + .16]), ], -F.e); F.czw(mat, [F.p(d, [P, 0, 0, P], [zz, zz, zz + .16, zz + .16])], F.e); F.skrz(mat, c + .06, c + .20, zz - .16, zz, P, -.02, bez=F._tyl())
        F.plyta(mat, a, b, 5.10, 5.18, P, .02); F.zabki(mat_l, a, b, 4.90, 5.10, P, -.02, .20, .125); F.plyta(mat, a, b, 4.80, 4.90, P, -.03)
        if not (tablica and i == 1): F.zabki(mat, a, b, 4.56, 4.78, P, -.02); F.zabki(mat, a + .135, b, 4.42, 4.56, P, -.055)
        F.okno(LO[i], P, mat, parter[i][2], g); F.okno(UO[i], P, mat, pietro, g); F.luk(LO[i][0], LO[i][1], LO[i][3], .11, P, mat=mat); F.luk(UO[i][0], UO[i][1], UO[i][3], .11, P, mat=mat)
        n = 15; w = 1.5 / n
        for k in range(n): F.skrz('st_parapet', srod[i] - .75 + k * w + .004, srod[i] - .75 + (k + 1) * w - .004, 5.43, 5.55, P - .05, P + .09, .012, bez=F._tyl())
        if parter[i][2] != 'drzwi':
            F.skrz('st_okno', srod[i] - .78, srod[i] + .78, LO[i][2] - .13, LO[i][2], P - .05, P + .08, .015); F.oscieze(mat, PI[i], P, .16); F.tafla('st_szklo', PI[i], P - .15); F.skrz('st_okno', srod[i] - .02, srod[i] + .02, .47, .78, P - .15, P - .12); F.luk(PI[i][0], PI[i][1], .80, .05, P - .035, .13, mat)
        if skrzynki:
            F.skrz('st_czarny', srod[i] - .86, srod[i] + .86, .90, 1.07, P + .04, P + .30, .01); [F.L.rurka('st_czarny', F.p(srod[i] + q, [P, P + .24, P + .02], [.86, .88, .62]), .012, 5) for q in (-.6, .6)]
    for a, b in lz:
        F.sciana(mat_l, a, b, .40, gora, 0, lamy=(os_,) if a < os_ < b else ())
        for u, s in ((a, -1), (b, 1)): z = np.linspace(.40, float(schod(u)), 16); F.czw(mat_l, [F.p(u, [P, 0, 0, P], [q, q, r, r]) for q, r in zip(z[:-1], z[1:])], F.e * s)
    # cokół betonowy z przerwą na drzwi
    kr = [(0, szer)] if all(p[2] != 'drzwi' for p in parter) else [q for i, p in enumerate(parter) if p[2] == 'drzwi' for q in ((0, srod[i] - .75), (srod[i] + .75, szer))]
    for a, b in kr: F.plyta('st_beton', a - (.05 if a == 0 else 0), b + (.05 if b == szer else 0), -.5, .46, P - .1, .05, spod=False)
    # okno okrągłe z wieńcem i półkolistym gzymsem
    zo = 9.36; an = np.linspace(0, 2 * np.pi, 25); c, si = np.cos(an), np.sin(an); w = P + .03; T = 2.24
    def pier(r0, r1, w0, w1, a0=0, a1=24):
        F.czw(mat_l, [F.p(os_ + np.array([r0 * c[k], r1 * c[k], r1 * c[k + 1], r0 * c[k + 1]]), w1, zo + np.array([r0 * si[k], r1 * si[k], r1 * si[k + 1], r0 * si[k + 1]])) for k in range(a0, a1)], F.n, [[[q / T, k * r1 * .2618 / T] for q, k in ((r0, k), (r1, k), (r1, k + 1), (r0, k + 1))] for k in range(a0, a1)])
        for k in range(a0, a1):
            for r_, s in ((r0, -1), (r1, 1)): F.czw(mat_l, [F.p(os_ + r_ * c[[k, k + 1, k + 1, k]], [w0, w0, w1, w1], zo + r_ * si[[k, k + 1, k + 1, k]])], s * (F.e * (c[k] + c[k + 1]) + np.array([0, 0, 1.]) * (si[k] + si[k + 1])))
    pier(.47, .74, P - .02, w); pier(.74, .84, P - .02, w + .05, 0, 12); F.czw('st_szklo', [F.p(os_ + .48 * np.array([0, c[k], c[k + 1], 0]), P + .004, zo + .48 * np.array([0, si[k], si[k + 1], 0])) for k in range(24)], F.n)
    F.skrz('st_okno', os_ - .025, os_ + .025, zo - .47, zo + .47, P, P + .015); F.skrz('st_okno', os_ - .47, os_ + .47, zo - .02, zo + .03, P, P + .015)
    if tablica:
        F.skrz('st_turkus', os_ - 1.13, os_ + 1.13, 4.42, 4.98, P, .16, .01); F.skrz('st_turkus', os_ - 1.22, os_ + 1.22, 4.98, 5.03, P, .30, .01); napis(F, (0, 0, 1023, 229), os_ - 1.10, os_ + 1.10, 4.45, 4.94, .165)


def napis(F, wyc, u0, u1, z0, z1, w):
    x0, y0, x1, y1 = (q / 1024 for q in wyc); F.czw('st_tablice', [F.p([u0, u1, u1, u0], w, [z0, z0, z1, z1])], F.n, [[[x0, 1 - y1], [x1, 1 - y1], [x1, 1 - y0], [x0, 1 - y0]]])


def polac(L, A, B, C, D, gr=.13, mat='st_papa', nx=16, ny=14):
    """Połać: A–B okap, D–C kalenica; wierzch z papy, spód z desek, deska czołowa po obwodzie."""
    A, B, C, D = (np.array(q, float) for q in (A, B, C, D)); u, v = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, ny)); u, v = u[..., None], v[..., None]; P = (A * (1 - u) + B * u) * (1 - v) + (D * (1 - u) + C * u) * v
    lu, lv = np.linalg.norm(B - A), np.linalg.norm(D - A); uv = np.concatenate([u * lu, v * lv], -1) / L.kafel.get(mat, 1); q = np.array([0, 0, -gr]); n = np.cross(B - A, D - A); n = n * np.sign(n[2])
    L.siatka(mat, P, uvs=uv, na=n); L.siatka('st_drewno', P + q, na=-n)
    for a, b in ((A, B), (B, C), (D, A)):      # czoła
        t = np.linspace(0, 1, 9)[None, :, None]; E = a * (1 - t) + b * t; E = np.concatenate([E + (0, 0, .015), E + q - (0, 0, .05)]); m = np.cross(b - a, (0, 0, 1)); m = m * np.sign(m @ (a - (A + C) / 2)); L.siatka('st_drewno', E, na=m)


def komin(L, s0, s1, t0, t1, z0, z1):
    L.box('st_tynk', (s0, t0, z0), (s1, t1, z1 - .34), faza=.02); L.box('st_tynk_c', (s0 - .04, t0 - .04, z1 - .34), (s1 + .04, t1 + .04, z1 - .24), faza=.02); L.box('st_tynk', (s0, t0, z1 - .24), (s1, t1, z1), faza=.02)
    n = max(1, int((t1 - t0) / .45))
    for k in range(n): t = t0 + (k + .5) * (t1 - t0) / n; L.box('st_czarny', (s0 - .004, t - .07, z1 - .2), (s1 + .004, t + .07, z1 - .06))


def budynek(L):
    g = np.random.default_rng(12); M0, M1, D = 11.5, 22.4, 15.1; os_ = (M0 + M1) / 2; nach = .443; gm = lambda s: 9.04 + (np.minimum(s - M0, M1 - s)) * nach
    ok, dz = ('okno', 'drzwi')
    F = Fasada(L, (M0, 0), (1, 0), (0, -1)); szczyt(F, 'st_cegla', 'st_cegla', M1 - M0, lambda u: gm(np.asarray(u) + M0), os_ - M0, g, False, [(1.36, 3.80, ok)] * 3, ok, True, True)
    T = Fasada(L, (M1, D), (-1, 0), (0, 1)); szczyt(T, 'st_cegla_j', 'st_cegla_j', M1 - M0, lambda u: gm(M1 - np.asarray(u)), M1 - os_, g, True, [(1.30, 3.75, ok), (1.30, 3.75, ok), (.05, 3.75, dz)], ok, False, False)
    # ściany boczne bryły głównej
    B = Fasada(L, (M1, 0), (0, 1), (1, 0)); ot = [(6.10, 6.92, 1.30, 3.60, .08), (6.12, 6.66, 5.10, 7.10, .08), (6.98, 7.52, 5.10, 7.10, .08)]
    B.sciana('st_cegla_j', 0, D, .4, 9.04, 0, ot); [B.okno(o, 0, 'st_cegla_j', 'slepe' if i else 'plyta', g) or B.luk(o[0], o[1], o[3], .08, 0, .22, 'st_cegla_j') for i, o in enumerate(ot)]; B.plyta('st_beton', 0, D, -.5, .46, -.1, .05, spod=False); B.plyta('st_cegla', 0, D, 1.12, 1.20, 0, .035)
    B.plyta('st_cegla_j', .5, D - .5, 4.86, 4.96, 0, .07); B.zabki('st_cegla_j', .5, D - .5, 4.60, 4.86, 0, .06); B.zabki('st_cegla_j', .5, D - .5, 8.10, 8.36, 0, .06); B.plyta('st_cegla_j', .5, D - .5, 8.36, 8.44, 0, .07)
    A = Fasada(L, (M0, D), (0, -1), (-1, 0)); A.sciana('st_cegla_j', 0, D, .4, 9.04, 0); A.zabki('st_cegla_j', .5, D - .5, 8.10, 8.36, 0, .06); A.plyta('st_cegla_j', .5, D - .5, 8.36, 8.44, 0, .07)
    for d, m in ((0, 'st_cegla'), (D - .55, 'st_cegla')): B.plyta(m, d, d + .55, .4, 9.04, 0, .05, spod=False); A.plyta(m, D - d - .55, D - d, .4, 9.04, 0, .05, spod=False)
    # dach główny
    e0, e1, y0, y1, zo, zk = M0 - 1.1, M1 + 1.1, -.87, D + .87, 8.75, 11.66
    polac(L, (e0, y0, zo), (e0, y1, zo), (os_, y1, zk), (os_, y0, zk)); polac(L, (e1, y0, zo), (e1, y1, zo), (os_, y1, zk), (os_, y0, zk)); L.rurka('st_metal', [(os_, y0, zk + .01), (os_, y1, zk + .01)], .05, 6)
    kat = math.degrees(math.atan(nach))
    for t in np.arange(-.6, D + .7, .92):
        for s, q in ((M0, 1), (M1, -1)): L.box('st_drewno', (s - q * 1.05, t - .05, 9.04 - .30), (s + q * .1, t + .05, 9.04 - .16), R=rot((0, 1, 0), -q * kat), o=(s, t, 9.04 - .14), faza=.008)
    for y, q in ((0, -1), (D, 1)):      # płatwie z zastrzałami, wieszak z jętką i iglica
        for s in (M0 + .35, M0 + 3.6, M1 - 3.6, M1 - .35):
            zp = float(gm(s)) - .10; L.box('st_drewno', (s - .08, min(y, y + q * .8), zp - .16), (s + .08, max(y, y + q * .8), zp), faza=.012); L.rurka('st_drewno', [(s, y + q * .02, zp - 1.05), (s, y + q * .70, zp - .12)], .075, 4, True)
        yy = y + q * .80; L.box('st_drewno', (os_ - .08, yy - .08, 10.45), (os_ + .08, yy + .08, 11.95), faza=.02); L.toczony('st_drewno', (os_, yy, 10.45), [(.0, -.20), (.07, -.10), (.10, .0)], 8)
        L.toczony('st_drewno', (os_, yy, 11.95), [(.09, 0), (.10, .10), (.055, .22), (.075, .34), (.07, .75), (.095, .85), (.0, 1.42)], 8); L.box('st_drewno', (os_ - 2.05, yy - .06, 10.62), (os_ + 2.05, yy + .06, 10.76), faza=.012)
        for k in (-1, 1): L.rurka('st_drewno', [(os_ + k * 1.95, yy, 10.70), (os_ + k * .08, yy, 11.25)], .045, 4)
    komin(L, 11.65, 12.30, 2.95, 5.25, 9.0, 11.05); komin(L, 11.65, 12.25, 7.70, 9.25, 9.0, 10.95)
    # rynny i rury spustowe
    for s in (e0 - .05, e1 + .05): L.rurka('st_metal', [(s, y0, zo - .06), (s, y1, zo - .10)], .075, 7, True)
    for P in ([(e1 + .02, .5, 8.65), (M1 + .75, .45, 8.40), (M1 + .10, .38, 8.0), (M1 + .10, .38, .35), (M1 + .22, .38, .22)], [(e0, .5, 8.65), (M0 - .7, .45, 8.35), (M0 - .10, .30, 7.95), (M0 - .10, .30, 5.55)], [(e1 + .02, D - .5, 8.65), (M1 + .10, D - .4, 8.0), (M1 + .10, D - .4, .3)]): L.rurka('st_metal', P, .055, 8, True)

    # skrzydło parterowe
    V0, V1 = .94, 12.48; zk, zo = 8.30, 5.25; tk = (V0 + V1) / 2; nw = (zk - zo) / (tk + .07); gw = lambda t: 5.44 + np.minimum(t - V0, V1 - t) * nw
    F = Fasada(L, (0, V0), (1, 0), (0, -1)); ok4 = [(1.50, 2.85, 1.32, 3.84, .10), (4.05, 5.35, 1.32, 3.84, .10), (6.57, 8.05, .32, 3.84, .10), (9.09, 10.49, 1.32, 3.84, .10)]; pw = [(1.55, 2.45, .50, .82, .05), (4.20, 5.15, .50, .82, .05), (9.27, 10.24, .46, .78, .05)]
    F.sciana('st_cegla', .75, 10.95, .30, 4.30, -.08, ok4 + pw); F.sciana('st_cegla_j', .75, 10.95, 4.30, 5.44, -.08); F.sciana('st_cegla', 0, .75, .3, 5.44, 0); F.sciana('st_cegla', 10.95, 11.5, .3, 5.44, 0); [F.czw('st_cegla', [F.p(u, [-.08, 0, 0, -.08], [a, a, a + .5, a + .5]) for a in np.arange(.4, 5, .5)], F.e * s) for u, s in ((.75, 1), (10.95, -1))]
    F.plyta('st_cegla_j', .75, 10.95, 4.86, 5.44, -.08, 0); F.zabki('st_cegla_j', .75, 10.95, 4.66, 4.86, -.08, -.01); F.zabki('st_cegla_j', .885, 10.95, 4.52, 4.66, -.08, -.045)
    for i, o in enumerate(ok4):
        F.okno(o, -.08, 'st_cegla', 'plyta', g); F.luk(o[0], o[1], o[3], .10, -.08)
        if i != 2: F.skrz('st_okno', o[0] - .13, o[1] + .13, 1.19, 1.32, -.12, .02, .015)
    for o in pw: F.oscieze('st_cegla', o, -.08, .15); F.tafla('st_szklo', o, -.22); F.luk(o[0], o[1], o[3], .05, -.115, .13)
    F.plyta('st_beton', -.05, 6.4, -.5, .46, -.2, .05, spod=False); F.plyta('st_beton', 8.2, 11.5, -.5, .46, -.2, .05, spod=False); L.box('st_beton', (6.2, .02, -.3), (8.4, .92, .15), faza=.02); L.box('st_beton', (6.4, .42, .15), (8.2, .92, .31), faza=.02)
    G = Fasada(L, (0, V1), (0, -1), (-1, 0)); W = V1 - V0; gg = lambda u: gw(V1 - np.asarray(u)); ot = [(V1 - 7.26, V1 - 6.04, 1.31, 3.84, .10)]
    G.sciana('st_cegla_j', .6, W - .6, .3, lambda u: gg(u) - .52, -.08, ot, lamy=(W / 2,)); G.okno(ot[0], -.08, 'st_cegla_j', 'plyta', g); G.luk(ot[0][0], ot[0][1], 3.84, .10, -.08); G.skrz('st_okno', ot[0][0] - .13, ot[0][1] + .13, 1.19, 1.32, -.12, .02, .015); G.plyta('st_cegla', .6, W - .6, 1.10, 1.19, -.08, -.02); G.plyta('st_beton', -.05, W + .05, -.5, .46, -.2, .05, spod=False)
    x = np.linspace(.6, W - .6, 39)
    for c, d in zip(x[:-1], x[1:]): z = round(float(gg((c + d) / 2) - .60) / .08) * .08; G.sciana('st_cegla_j', c, d, z, gg, 0, krok=.8, lamy=(W / 2,) if c < W / 2 < d else ()); G.czw('st_cegla_j', [G.p([c, d, d, c], [-.08, -.08, 0, 0], z)], (0, 0, -1)); [G.czw('st_cegla_j', [G.p(u, [-.08, 0, 0, -.08], [z, z, z + .2, z + .2])], G.e * s) for u, s in ((c, -1), (d, 1))]; G.skrz('st_cegla_j', c + .07, c + .21, z - .16, z, -.08, -.01, bez=G._tyl())
    for a, b in ((0, .6), (W - .6, W)): G.sciana('st_cegla', a, b, .3, gg, 0); [G.czw('st_cegla', [G.p(u, [-.08, 0, 0, -.08], [q, q, q + .5, q + .5]) for q in np.arange(.4, 4.9, .5)], G.e * s) for u, s in ((a, -1), (b, 1))]
    zo_ = 5.86; uo = V1 - 6.6; an = np.linspace(0, 2 * np.pi, 21); c, s_ = np.cos(an), np.sin(an)
    for r0, r1, w1, a1 in ((.42, .66, -.04, 20), (.66, .75, 0, 10)):
        G.czw('st_cegla_j', [G.p(uo + np.array([r0 * c[k], r1 * c[k], r1 * c[k + 1], r0 * c[k + 1]]), w1, zo_ + np.array([r0 * s_[k], r1 * s_[k], r1 * s_[k + 1], r0 * s_[k + 1]])) for k in range(a1)], G.n)
        for k in range(a1): G.czw('st_cegla_j', [G.p(uo + r1 * c[[k, k + 1, k + 1, k]], [-.08, -.08, w1, w1], zo_ + r1 * s_[[k, k + 1, k + 1, k]])], G.e * (c[k] + c[k + 1]) + np.array([0, 0, 1.]) * (s_[k] + s_[k + 1]))
    G.czw('st_szklo', [G.p(uo + .43 * np.array([0, c[k], c[k + 1], 0]), -.074, zo_ + .43 * np.array([0, s_[k], s_[k + 1], 0])) for k in range(20)], G.n); G.skrz('st_plyta', uo - .025, uo + .025, zo_ - .42, zo_ + .42, -.08, -.06); G.skrz('st_plyta', uo - .42, uo + .42, zo_ - .02, zo_ + .03, -.08, -.06)
    K = Fasada(L, (11.5, V1), (-1, 0), (0, 1)); ot = [(1.2, 2.55, 1.32, 3.84, .10), (4.2, 5.9, .32, 3.84, .10), (8.3, 9.65, 1.32, 3.84, .10)]; K.sciana('st_cegla_j', 0, 11.5, .3, 5.44, 0, ot); K.plyta('st_beton', 0, 11.55, -.5, .46, -.2, .05, spod=False); K.zabki('st_cegla_j', .4, 11.1, 4.6, 4.86, 0, .06); K.plyta('st_cegla_j', .4, 11.1, 4.86, 4.94, 0, .07)
    for i, o in enumerate(ot): K.okno(o, 0, 'st_cegla_j', 'drzwi' if i == 1 else 'plyta', g); K.luk(o[0], o[1], o[3], .10, 0, mat='st_cegla_j')
    polac(L, (-.87, -.07, zo), (11.5, -.07, zo), (11.5, tk, zk), (-.87, tk, zk)); polac(L, (-.87, V1 + 1.0, zo), (11.5, V1 + 1.0, zo), (11.5, tk, zk), (-.87, tk, zk)); L.rurka('st_metal', [(-.87, tk, zk + .01), (11.5, tk, zk + .01)], .045, 6); kat = math.degrees(math.atan(nw))
    for s in np.arange(-.6, 11.4, .92):
        for t, q in ((V0, 1), (V1, -1)): L.box('st_drewno', (s - .045, t - q * .95, 5.44 - .30), (s + .045, t + q * .1, 5.44 - .17), R=rot((1, 0, 0), q * kat), o=(s, t, 5.44 - .14), faza=.008)
    for t in (V0 + .3, tk, V1 - .3): zp = float(gw(t)) - .12; L.box('st_drewno', (-.80, t - .08, zp - .16), (.02, t + .08, zp), faza=.012)
    komin(L, 6.9, 7.7, 6.3, 7.1, 8.0, 9.2); L.rurka('st_metal', [(-.85, V1 + 1.05, 5.17), (11.5, V1 + 1.05, 5.13)], .07, 7, True); L.rurka('st_metal', [(11.2, V1 + 1.0, 5.1), (11.2, V1 + .15, 4.7), (11.2, V1 + .12, .3)], .05, 8, True)
    # skrzynka pocztowa na narożniku i lampa z kutym wspornikiem od strony placu
    L.box('st_okno', (10.35, V1 + .02, 1.05), (10.80, V1 + .26, 1.45), faza=.02); napis(K, (510, 510, 1023, 809), .71, 1.14, 1.07, 1.43, .265)
    P = np.array([(M0 + .35, D + .02, 7.0), (M0 + .35, D + .10, 7.6), (M0 + .35, D + .35, 8.0), (M0 + .35, D + .75, 8.05), (M0 + .35, D + .95, 7.8)]); L.rurka('st_czarny', P, .016, 6); L.rurka('st_czarny', [(M0 + .35, D + .02, 5.9), (M0 + .35, D + .06, 7.1)], .014, 6); L.rurka('st_czarny', [(M0 + .35, D + .02, 7.0), (M0 + .35, D + .3, 7.4), (M0 + .35, D + .16, 7.62), (M0 + .35, D + .08, 7.45)], .010, 5)
    L.rurka('st_metal', [(M0 + .2, D, 4.7), (M0 - .1, D + .7, 5.2)], .035, 7); L.toczony('st_metal', (M0 - .16, D + .84, 5.12), [(.0, .16), (.12, .14), (.17, .0), (.12, -.10), (.0, -.14)], 12)


def perony(L):
    kr = lambda s: np.interp(s, (-66, -14, -9, 0, 23, 31, 42, 160), (-7.2, -6.2, -4.2, .98, .98, -2.0, -5.2, -6.4))      # wewnętrzna krawędź peronu 1
    P = lambda s, k: np.stack([s, kr(s) + (-10.45 - kr(s)) * k, .004 + (Z_P1 - .004) * k ** 1.2 + .018 * szum2(s * .5, k * 4, 3, 1, 3)], -1)
    for a, b in ((-64, -8), (-8, 32), (32, 96), (96, 159)):
        L.strefa = f'stacja_peron{a}'; s, k = np.meshgrid(np.linspace(a, b, int((b - a) / 1.3) + 1), np.linspace(0, 1, 9)); L.siatka('st_asfalt', P(s, k), na=(0, 0, 1)); s = np.linspace(a, b, int((b - a) / 2) + 1)
        L.siatka('st_zolty', np.stack([np.stack([s, np.full_like(s, t), np.full_like(s, z)], -1) for t, z in ((-9.72, Z_P1 + .020), (-9.84, Z_P1 + .018))]), na=(0, 0, 1))
        krawedz(L, a, b, -10.45, 1, Z_P1)
        if a < 95:
            c = min(b, 95); s, k = np.meshgrid(np.linspace(a, c, int((c - a) / 1.6) + 1), np.linspace(-17.72, -14.38, 5)); L.siatka('st_asfalt', np.stack([s, k, Z_P2 + .012 * szum2(s * .4, k, 6, 1, 3)], -1), na=(0, 0, 1)); s = np.linspace(a, c, int((c - a) / 2) + 1)
            for t in (-15.05, -17.05): L.siatka('st_zolty', np.stack([np.stack([s, np.full_like(s, t + d), np.full_like(s, Z_P2 + .020)], -1) for d in (.06, -.06)]), na=(0, 0, 1))
            krawedz(L, a, c, -14.38, -1, Z_P2); krawedz(L, a, c, -17.72, 1, Z_P2)
    L.strefa = 'stacja_peron_pd'; s, k = np.meshgrid(np.linspace(-98, -64, 18), np.linspace(-17.72, -14.38, 5)); L.siatka('st_asfalt', np.stack([s, k, np.full_like(s, Z_P2)], -1), na=(0, 0, 1)); krawedz(L, -98, -64, -14.38, -1, Z_P2); krawedz(L, -98, -64, -17.72, 1, Z_P2)
    L.strefa = 'stacja'
    # plac i dojście za budynkiem, schodki przy prawym narożniku
    s, t = np.meshgrid(np.linspace(-8, 38, 30), np.linspace(12.6, 38, 18)); L.siatka('st_trelinka', np.stack([s, t, .01 + .04 * szum2(s * .2, t * .2, 8, 1, 3)], -1), na=(0, 0, 1)); s, t = np.meshgrid(np.linspace(-3.2, -.02, 4), np.linspace(-1.5, 12.7, 12)); L.siatka('st_trelinka', np.stack([s, t, np.full_like(s, -.005)], -1), na=(0, 0, 1))
    s, t = np.meshgrid(np.linspace(22.4, 25.0, 4), np.linspace(-.5, 12.7, 12)); L.siatka('st_trelinka', np.stack([s, t, np.full_like(s, .0)], -1), na=(0, 0, 1))
    # przejście przez tory: płyty między szynami i przy krawędziach
    for t0, t1 in ((-11.60, -10.62), (-13.05, -11.75), (-14.20, -13.20), (-18.88, -17.90), (-20.38, -19.02), (-21.6, -20.48)): L.box('st_beton', (7.6, t0, -.75), (10.2, t1, Z_SZ - .01), faza=.015)
    for t0, t1 in ((-14.9, -10.0), (-21.6, -17.2)): L.box('st_beton', (7.62, t0, -.75), (10.18, t1, Z_SZ - .06))      # dno rowków przy szynach
    for t0, t1 in ((-11.15, -10.0), (-14.9, -13.70), (-18.42, -17.2)): L.box('st_beton', (7.6, t0, -.75), (10.2, t1, -.31), faza=.01)


def krawedz(L, a, b, t, str_, z):
    """Ścianka peronowa z betonowych płyt; str_ = 1: tor po stronie mniejszego t."""
    F = Fasada(L, (a, t), (1, 0), (0, -str_)); F.sciana('st_beton', 0, b - a, -1.0, z - .10, .0, krok=1.2, rzedy=(-.62, -.40)); n = int((b - a) / 1.0)
    for i in range(n): d = L.g.normal(0, .006); F.skrz('st_beton', i * (b - a) / n + .008, (i + 1) * (b - a) / n - .008, z - .12, z + .022 + d, -.42, .06 + d, .012)


def tory(L):
    prof = np.array([(-.0625, 0), (.0625, 0), (.0625, .012), (.012, .032), (.010, .105), (.034, .118), (.035, .149), (-.035, .149), (-.034, .118), (-.010, .105), (-.012, .032), (-.0625, .012)])      # szyna S49
    for nr, (tf, s0, s1, mat) in enumerate(((tor1, SA, SB, 'st_beton'), (tor2, -176, 272, 'st_podklad'), (bocznica, SA, -75, 'st_podklad'))):
        for a in np.arange(s0, s1, 80.):
            b = min(a + 80, s1); L.strefa = f'stacja_tor{nr}_{int(a - SA) // 80}'; s = np.linspace(a, b, int((b - a) / 4) + 1); t = tf(s); kier = nrm(np.stack([np.ones_like(s), np.gradient(t, s)], -1)); bok = np.stack([-kier[:, 1], kier[:, 0]], -1)
            for x in (-.7525, .7525):
                for k in range(12):
                    p, q = prof[k], prof[(k + 1) % 12]
                    if k == 0 or (abs(a) > 100 and k in (1, 5, 11, 9)): continue
                    E = np.stack([np.stack([s + bok[:, 0] * (x + v[0]), t + bok[:, 1] * (x + v[0]), np.full_like(s, Z_SZ - .149 + v[1])], -1) for v in (p, q)]); c, d = (p + q) / 2; n = np.array([0, q[1] - p[1], -(q[0] - p[0])]); L.siatka('st_glowka' if k == 6 else 'st_szyna', E, na=n)
            for c in np.arange(a + .3, b, .6):
                tt = float(tf(c)); f = math.degrees(math.atan(float(tf(c + .5) - tf(c - .5)))); d = L.g.normal(0, .02, 2); blisko = -8 < c < 36
                if nr == 1 and 7.4 < c < 10.4 or nr == 0 and 7.4 < c < 10.4: continue
                L.box(mat, (c - .125, tt - 1.3 + d[0], Z_PODK - .16), (c + .125, tt + 1.3 + d[0], Z_PODK + d[1] * .3), uv='drewno' if mat == 'st_podklad' else 'swiat', R=rot((0, 0, 1), f + d[1] * 20), o=(c, tt, 0), faza=.012 if blisko else 0, bez=('-z',))
                if blisko:
                    for x in (-.7525, .7525): L.box('st_szyna', (c - .08, tt + x - .17, Z_PODK), (c + .08, tt + x + .17, Z_PODK + .022), bez=('-z',)); [L.box('st_szyna', (c - .03, tt + x + q - .03, Z_PODK + .02), (c + .03, tt + x + q + .03, Z_PODK + .062), bez=('-z',)) for q in (-.095, .095)]
    # tłuczeń: wspólne torowisko obu torów i bocznicy
    for a in np.arange(SA, SB, 58.):
        b = min(a + 58, SB); L.strefa = f'stacja_tluczen{int(a - SA) // 58}'; s, k = np.meshgrid(np.linspace(a, b, int((b - a) / .8) + 1), np.arange(14)); tx = np.array([-23.4, -21.7, -20.9, -20.4, -19.0, -18.4, -17.5, -16, -14.6, -13.7, -13.1, -11.7, -11.1, -10.2])[k]; pole = np.array([-.42, -.05, .0, -.02, -.02, .0, -.04, -.12, -.04, .0, -.02, -.02, .0, -.05])[k]
        z = Z_TL + pole + .045 * szum2(s * 1.6, tx * 1.6, 4, 1, 3) - .02; L.siatka('st_tluczen', np.stack([s, tx + .12 * szum2(s, tx, 9, 1, 2), z], -1), na=(0, 0, 1))
        if a < -70: x = np.linspace(a, min(b, -70), 30); L.siatka('st_tluczen', np.stack([np.stack([x, bocznica(x) + d, np.full_like(x, Z_TL + e) + .02 * szum2(x, x * 0 + d, 3, 1, 2)], -1) for d, e in ((-1.9, -.10), (-1.4, 0), (-.7, -.02), (.7, -.02), (1.4, 0), (2.4, -.45))]), na=(0, 0, 1))
    # kilka tysięcy kamieni wystających ponad płaszczyznę przy przejściu i peronie
    L.strefa = 'stacja'; g = L.g; n = 5200; s = g.uniform(-22, 52, n); t = g.choice([-12.4, -19.7], n) + g.uniform(-1.9, 1.9, n); ok = ~((s > 7.3) & (s < 10.5)) & (t < -10.7) & ~((t < -14.2) & (t > -17.9)); s, t = s[ok], t[ok]; r = g.uniform(.016, .034, len(s))
    V0 = nrm(np.array([(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1.)])); F0 = np.array([(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]); a = g.uniform(0, 6.28, len(s)); V = V0[None] * (r[:, None, None] * g.uniform(.6, 1.5, (len(s), 5, 3))); c, si = np.cos(a)[:, None], np.sin(a)[:, None]
    V = np.stack([V[..., 0] * c - V[..., 1] * si, V[..., 0] * si + V[..., 1] * c, V[..., 2]], -1) + np.stack([s, t, np.full_like(s, Z_TL - .008) + g.uniform(-.01, .02, len(s))], -1)[:, None]; T = V[:, F0].reshape(-1, 3, 3); N = nrm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])); uv = np.repeat(g.uniform(0, 1, (len(T), 1, 2)), 3, 1) + T[..., :2] - T[:, :1, :2]; i = np.arange(len(T) * 3).reshape(-1, 3)
    L._put('st_tluczen', T, np.repeat(N, 3, 0), uv, np.concatenate([i, i[:, 2:]], 1))


def trakcja(L):
    zs = Z_SZ; zp, zl = zs + 5.45, zs + 7.0
    slupy = list(range(-384, SB, 62))
    def slup(s, t, kier, tt):
        """Słup kratowy z dwóch ceowników, wysięgnik rurowy i odciąg; kier: strona toru."""
        z0 = Z_P2 if -98 < s < 95 and t > -18 else -1.0; H = zs + 8.4; L.box('st_beton', (s - .45, t - .35, z0 - .1), (s + .45, t + .35, z0 + .22), faza=.03); b = lambda z: .24 - .10 * (z - z0) / (H - z0)
        for q in (-1, 1): L.rurka('st_drut', [(s + q * b(z0), t, z0 + .1), (s + q * b(H), t, H)], .055, 4, True)
        z = np.arange(z0 + .3, H, .52); L.rurka('st_drut', np.stack([s + b(z) * np.where(np.arange(len(z)) % 2, 1, -1), np.full_like(z, t), z], -1), .018, 3)
        y = t + kier * .1; k = tt - kier * .15; L.rurka('st_metal', [(s, y, zp + .15), (s, k + kier * .1, zl - .15)], .032, 6); L.rurka('st_drut', [(s, y, zl + .25), (s, k, zl - .05)], .012, 4); L.rurka('st_metal', [(s, y + kier * 1.0, zp + .55), (s, tt + kier * .35, zp + .12)], .020, 5)
        for w in (zp + .15, zl + .25): L.toczony('st_szyna', (s, y + kier * .18, w), [(.0, -.08), (.05, -.06), (.03, -.02), (.055, .0), (.03, .04), (.05, .07), (.0, .09)], 7)
    for nr, (tm, kier, tf) in enumerate(((-16.05, 1, tor2), (-23.6, 1, tor1))):
        for i, s in enumerate(slupy):
            L.strefa = f'stacja_siec{i // 3}'
            if nr == 0 and not -115 < s < 190: continue
            slup(s, tm, kier, float(tf(s)))
        for i, (a, b) in enumerate(zip(slupy[:-1], slupy[1:])):      # lina nośna zwisa, przewód jezdny równy, wieszaki co kilka metrów
            if nr == 0 and (a < -115 or b > 190): continue
            L.strefa = f'stacja_siec{i // 3}'; x = np.linspace(0, 1, 13); s = a + (b - a) * x; z = zl - 1.05 * 4 * x * (1 - x); t = tf(s); L.rurka('st_drut', np.stack([s, t, z], -1), .010, 3); L.rurka('st_drut', np.stack([s[[0, 6, 12]], t[[0, 6, 12]], np.full(3, zp)], -1), .010, 3)
            for k in (1, 3, 5, 7, 9, 11): L.rurka('st_drut', [(s[k], t[k], zp), (s[k], t[k], z[k])], .006, 3)
    L.strefa = 'stacja'


def lawka(L, s, t):
    for x in (-.7, .7): L.box('st_beton', (s + x - .05, t - .2, -.2), (s + x + .05, t + .2, .40), faza=.01)
    for k in range(4): L.box('st_drewno', (s - .95, t - .21 + k * .11, .40), (s + .95, t - .12 + k * .11, .44), faza=.006)


def osprzet(Z, L):
    for i, s in enumerate((-57, -22, 13.2, 48, 83, 118, 153)):      # lampy peronowe: słup betonowy z wysięgnikiem
        L.strefa = f'stacja_peron{(-64, -8, 32, 96)[int(np.searchsorted((-8, 32, 96), s))]}'; t = -4.6 if s < 40 else -6.0; L.toczony('st_beton', (s, t, -.3), [(.17, 0), (.17, 1.5), (.115, 1.62), (.075, 8.2), (.0, 8.22)], 10); x = np.linspace(0, np.pi / 2, 6); L.rurka('st_metal', np.concatenate([[(s, t, 7.8)], np.stack([np.full(6, s), t - .7 + .7 * np.cos(x), 8.1 + .75 * np.sin(x)], -1), [(s, t - 1.5, 8.95)]]), .028, 6); L.box('st_metal', (s - .13, t - 2.05, 8.90), (s + .13, t - 1.4, 9.02), faza=.04)
    L.strefa = 'stacja'
    for s, t in ((-17, -7.6), (44, -7.6)):      # białe tablice peronowe z 2013
        for x in (-1.32, 1.32): L.box('st_plyta', (s + x - .035, t - .035, -.2), (s + x + .035, t + .035, 2.75), faza=.006)
        L.box('st_plyta', (s - 1.30, t - .02, 2.02), (s + 1.30, t + .02, 2.70)); napis(Fasada(L, (s, t), (1, 0), (0, -1)), (0, 240, 1023, 499), -1.26, 1.26, 2.03, 2.69, .024); napis(Fasada(L, (s, t), (-1, 0), (0, 1)), (0, 240, 1023, 499), -1.26, 1.26, 2.03, 2.69, .024)
    for s, t in ((-27, -7.4),): L.rurka('st_metal', [(s, t, -.3), (s, t, 2.3)], .03, 7); napis(Fasada(L, (s, t), (1, 0), (0, -1)), (0, 510, 499, 809), -.45, .45, 1.75, 2.29, .035); L.box('st_metal', (s - .45, t - .03, 1.75), (s + .45, t - .005, 2.29))
    lawka(L, 3.4, .35); lawka(L, 24.8, -3.6); lawka(L, 30, -16.05); lawka(L, -20, -16.05)
    # zegar dworcowy na wysięgniku przy lizenie
    L.rurka('st_czarny', [(15.2, -.02, 4.05), (15.2, -.95, 4.05)], .022, 6); L.box('st_czarny', (15.10, -1.36, 3.72), (15.30, -.92, 4.36 - .2), faza=.02)
    for x, e, n in ((15.31, 1, 1), (15.09, -1, -1)): napis(Fasada(L, (x, -1.14), (0, e), (n, 0)), (4, 824, 199, 1019), -.20, .20, 3.74, 4.14, .0)
    c = np.array([-56.5, -8.6, Z_P1]); model(Z, 'st_semafor', 'korpus', 'st_semafor', swiat(c), R @ rot((0, 0, 1), -90)); model(Z, 'st_semafor', 'korpus', 'st_semafor', swiat((96, -23.6 + 7.3, Z_P2)), R @ rot((0, 0, 1), 90))
    L.strefa = Z.strefa = 'stacja_wagon'
    for s in (-141.0, -152.2): f = math.degrees(math.atan(float(bocznica(s + 2) - bocznica(s - 2)) / 4)); model(Z, 'st_wagon', 'korpus', 'st_wagon', swiat((s, float(bocznica(s)), Z_SZ - .02)), R @ rot((0, 0, 1), f))
    L.strefa = 'stacja_magazyn'      # niski magazynek z płaskim dachem na lewo od stacji, bez napisów
    F = Fasada(L, (-56, -.8), (1, 0), (0, -1)); ot = [(x, x + .75, 1.75, 2.35, 0) for x in (1.2, 3.6, 5.9, 8.2, 10.6, 13.2)]; F.sciana('st_tynk', 0, 15.6, -.4, 3.1, 0, ot)
    for o in ot: F.oscieze('st_tynk', o, 0, .14); F.tafla('st_szklo', o, -.13)
    G = Fasada(L, (-40.4, -.8), (0, 1), (1, 0)); G.sciana('st_tynk', 0, 6.4, -.4, 3.1, 0, [(1.8, 4.2, -.1, 2.5, 0)]); G.czw('st_okno', [G.p([1.8, 4.2, 4.2, 1.8], -.08, [-.1, -.1, 2.5, 2.5])], G.n); Fasada(L, (-56, 5.6), (0, -1), (-1, 0)).sciana('st_tynk', 0, 6.4, -.4, 3.1); Fasada(L, (-40.4, 5.6), (-1, 0), (0, 1)).sciana('st_tynk', 0, 15.6, -.4, 3.1); L.box('st_papa', (-56.4, -1.2, 3.1), (-40.0, 6.0, 3.28), faza=.02); L.box('st_tynk_c', (-46, 1.5, 3.2), (-45.4, 2.1, 4.0), faza=.02)


def kasztan(s, wys): return dict(h=wys, r=.42, start=.16, lean=.03, wob=.08, poz=[(12, .56, 58, .22, 9, 6), (9, .50, 48, .05, 5, 3), (5, .50, 45, -.15, 2, 3)], karta=(s % 2, 1.45, 10))


def swierk(g, H):
    """Świerk: okółki opadających gałęzi z kart, coraz krótszych ku górze."""
    pien, lisc = drzewa.Geo(), drzewa.Geo(); pien.tube(np.array([(0, 0, -.2), (0, 0, H * .5), (0, 0, H)]), np.array([H * .018, H * .011, .012]), 7, 1.0, 0.); C, U, W, i = [], [], [], [[], []]
    for z in np.arange(H * .05, H * .985, .26):
        l = (H - z) * .30 + .25; n = max(4, int(5 + l * 1.7)); a0 = g.uniform(0, 6.28)
        for k in range(n):
            a = a0 + k * 6.283 / n + g.normal(0, .15); d = np.array([math.cos(a), math.sin(a), g.uniform(-.42, -.12)]); d = nrm(d); u = nrm(np.cross(d, (0, 0, 1)) + (0, 0, g.normal(0, .22))); w = l * g.uniform(.85, 1.15); C.append((0, 0, z)); U.append(u * w * .36); W.append(d * w)
    C.append((0, 0, H * .93)); U.append(np.array([.16, 0, 0])); W.append(np.array([0, 0, H * .10])); C, U, W = (np.array(q, float) for q in (C, U, W)); lisc.quads(C, U, W, uv=((0, .5), (.5, .5), (.5, 0), (0, 0))); V = lisc.V[-1]; lisc.N[-1] = nrm(np.stack([V[:, 0], V[:, 1], np.full(len(V), .35 * H * .12)], 1)); return pien, lisc


def zielen(Z, L):
    nr = iter(range(99)); g = np.random.default_rng(31); gz = lambda s, t: float(teren(s, t)); [drzewa.GATUNKI.update({'st_' + n: dict(drzewa.GATUNKI[n], poz=[(*q[:4], max(2, q[4] // 2), 3 if i else 5) for i, q in enumerate(drzewa.GATUNKI[n]['poz'])])}) for n in ('klon', 'lipa', 'sliwa', 'krzak')]; drzewa.GATUNKI['kasztan0'], drzewa.GATUNKI['kasztan1'] = kasztan(0, 14.), kasztan(1, 14.)
    def dod(P, lisc='liscie'):
        Z.strefa = f'stacja_drzewo{next(nr)}'
        for G, m in zip(P, (KORA, 'galezie', lisc)):
            if G.n: Z._put(m, *(np.concatenate(q) for q in (G.V, G.N, G.UV, G.F)))
    D = lambda n, seed, s, t, **k: drzewa.drzewo(n, seed, tuple(swiat((s, t, gz(s, t)))), **k)
    for s, t, h, q in ((3.5, 24, 1.0, 0), (-9, 27, 1.05, 1), (15, 31, 1.1, 0), (-22, 19, .85, 1), (33, 27, .95, 0)): dod(D(f'kasztan{q}', int(s * 7) % 97, s, t, skala=h, gest=.75, min_z=2.4), 'st_liscie')
    for s, t, k in ((42, 8, 1.15), (62, 6, 1.0)): dod(D('st_klon', int(s), s, t, skala=k, gest=.7, min_z=2.0))
    dod(D('st_lipa', 71, -11.5, -2.6, h=9.5, r=.16, gest=.7, min_z=1.6)); dod(D('st_sliwa', 72, -29, 1.5, skala=2.1, min_z=1.0, gest=1.2)); dod(D('st_klon', 73, -34, 10, skala=.9, gest=.7, min_z=2)); dod(D('st_klon', 74, -70, 14, skala=1.0, gest=.7, min_z=2))
    for s, t, h in ((29, 4.5, 9.5), (32.5, 1.5, 7.5), (-6.5, 1.5, 6.2), (-18, 8, 8.5)):
        P, Q = swierk(g, h); Z.strefa = f'stacja_drzewo{next(nr)}'; o = swiat((s, t, gz(s, t)))
        for G, m in ((P, KORA), (Q, 'st_liscie')): Z._put(m, np.concatenate(G.V) + o, *(np.concatenate(q) for q in (G.N, G.UV, G.F)))
    for i, (a, b, t0, t1, n) in enumerate(((-38, -9, -3.2, 1, 7), (26, 60, -3.6, 1.5, 7), (-100, -60, -2, 4, 6), (64, 120, -3.5, 2, 8))):
        for _ in range(n): s, t = g.uniform(a, b), g.uniform(t0, t1); dod(D('st_krzak', int(g.integers(99)), s, t, skala=g.uniform(1.4, 2.3), gest=.7))
    # zielona ściana drzew: karty lasu za stacją i na końcach linii (pierwsza wychodzi poza pas, bo z peronu widać za nią koniec lasu z otoczenie.py)
    Z.strefa = 'stacja_las'      # w pełnej okolicy stoją tam domy, a las rysuje okolica.py
    for t, h, w, u0 in () if B.UKLAD else ((52, 9.5, 0, .1), (76, 13.5, 1, .4)): s = np.linspace(SA, SB, 100); L.siatka('las', np.stack([np.stack([s, t + 5 * szum2(s * .02, s * 0, int(t), 1, 2), np.full_like(s, -.2 + q)], -1) for q in (0, h)]), uvs=np.stack([np.stack([u0 + s / (h * 8), np.full_like(s, .5 * w + q)], -1) for q in (.005, .495)]))
    for s, h, t0 in () if B.UKLAD else ((SB - 2, 13, TA - 140), (SA + 2, 12, TA)): t = np.linspace(t0, TB, 22); L.siatka('las', np.stack([np.stack([np.full_like(t, s), t, np.full_like(t, -.9 + q)], -1) for q in (0, h)]), uvs=np.stack([np.stack([t / (h * 8), np.full_like(t, .5 + q)], -1) for q in (.005, .495)]), na=(-1 if s > 0 else 1, 0, 0))
    # trawa: pas gruntu pod całą stacją
    for a in np.arange(SA, SB, 60.):
        b = min(a + 60, SB); Z.strefa = f'stacja_grunt{int(a - SA) // 60}'; tx = np.array([-75, -70, -65, -57, -48, -43.5, -39, -37.5, -36, -33, -30, -27, -24.5, -23, -21, -10.0, -8.5, -7, -4, -1, 3, 8, 14, 22, 30, 40, 52, 64, 78, *np.arange(82, TB + 1, 4.)]); s, k = np.meshgrid(np.linspace(a, b, 24), np.arange(len(tx))); t = tx[k]; z = teren(s, t); P = np.stack([s, t, z], -1)
        L.siatka('pole', P[:5], uvs=swiat(P[:5])[..., :2] / 4, na=(0, 0, 1)); L.siatka('st_trawa', P[4:], na=(0, 0, 1))      # do miedzy pod ogrodzeniem oziminy jak na polu
        s, t = np.meshgrid(np.linspace(a, b, 24), (-76.5, -73.5)); L.siatka('pole', np.stack([s, t, teren(s, t) - .10], -1), na=(0, 0, 1))      # podkład pod stykiem z polem
    trawa(L, g)
    if not B.UKLAD: ogrodzenie(L)      # stoi tam, gdzie naprawdę biegnie droga


def trawa(L, g):
    """Kępy trawy przy peronie i na skarpie, karty z tekstury zboża."""
    L.strefa = 'stacja_trawa'; n = 5200; s = g.uniform(-45, 62, n); t = np.concatenate([g.uniform(-38, -22.6, n // 2), g.uniform(-8.5, 1.5, n - n // 2)]); ok = (t < -20) | ((s < -10) | (s > 32)) & (t > np.where(s < 0, -5.8, -4.8)); s, t = s[ok], t[ok]; a = g.uniform(0, 3.14, len(s)); h = g.uniform(.10, .26, len(s))
    if B.UKLAD: L._put('zdzbla', *drzewa.kepy(g, np.stack([s, t, teren(s, t) - .012], 1), h * 1.2)); return      # z bliska karty widać jako prostokąty
    U = np.stack([np.cos(a), np.sin(a), 0 * a], 1) * .15; W = np.stack([g.normal(0, .12, len(s)), g.normal(0, .12, len(s)), np.ones(len(s))], 1) * h[:, None]; G = drzewa.Geo(); G.quads(np.stack([s, t, teren(s, t) - .02], 1), U, W); L._put('st_kepy', np.concatenate(G.V), nrm(np.concatenate(G.N) * .3 + (0, 0, 1)), np.concatenate(G.UV), np.concatenate(G.F))


def ogrodzenie(L):
    """Czarne ogrodzenie na jasnej podmurówce na polu za torami."""
    L.strefa = 'stacja_plot'; P = np.array([(-81.7, -37.1), (-104.1, -47.7), (-83.0, -92.5), (-60.6, -81.9)]); g = L.g
    for a, b in zip(P[:-1], P[1:]):
        l = np.hypot(*(b - a)); n = int(round(l / 2.6)); f = math.degrees(math.atan2(*(b - a)[::-1])); Q = rot((0, 0, 1), f)
        for i in range(n):
            o = np.array([*(a + (b - a) * i / n), float(teren(*(a + (b - a) * i / n)))]); w = l / n; B = lambda m, lo, hi, **k: L.box(m, o + lo, o + hi, R=Q, o=o, **k)
            B('st_plyta', (0, -.10, -.3), (w, .10, .38)); B('st_tynk', (0, -.13, .38), (w, .13, .43)); B('st_czarny', (-.035, -.035, .4), (.035, .035, 1.75)); [B('st_czarny', (.03, -.015, z), (w - .03, .015, z + .035), bez=('-x', '+x')) for z in (.58, 1.48)]
            for k in range(1, 19): B('st_czarny', (k * w / 19 - .010, -.010, .50), (k * w / 19 + .010, .010, 1.66), bez=('-z', '+z'))


def buduj(Z):
    L = Lokalny(Z); Z.strefa = 'stacja'; budynek(L); perony(L); tory(L); trakcja(L); osprzet(Z, L); zielen(Z, L)
