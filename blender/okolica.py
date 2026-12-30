"""Okolica stacji i domu: drogi, przejazd kolejowy, zabudowa, płoty, słupy, drzewa, kapliczka i wierzba.

Co gdzie stoi, mówi plik układu (zmienna OKOLICA, format w docs/POTOK.md); prawdziwego położenia w repo nie ma, bo z niego dałoby się wyliczyć,
gdzie stał dom. Bez pliku moduł nic nie buduje. Budynki są zmyślone, z mapy mają tylko obrys. Światło: GI na wierzchołkach.
"""
import math

import numpy as np

import bryla as B
import drzewa
from lib import Zbior, nrm, rot, szum2

MATERIALY = {
    'ok_asfalt': ('ok_asfalt', 1, None, .9, 0, ''), 'ok_polna': ('ok_polna', 1, None, .95, 0, ''), 'ok_kora': ('kora', 1.3, None, .95, 0, ''), 'ok_wierzba': ('ok_wierzba', 1, None, .7, 0, 'alfa'), 'ok_okna': ('ok_okna', 1, None, .6, 0, ''),
    'ok_tynk_sz': ('ok_tynk_sz', 3.0, None, .95, 0, ''), 'ok_tynk_zo': ('ok_tynk_zo', 3.0, None, .95, 0, ''), 'ok_tynk_bi': ('ok_tynk_bi', 3.0, None, .95, 0, ''), 'ok_silikat': ('silikat', 1.0, None, .95, 0, ''), 'ok_pustak': ('pustak', 1, None, .95, 0, ''), 'ok_cegla': ('st_cegla', 2.24, None, .85, 0, ''),
    'ok_deski': ('deski_pion', 1.7, None, .92, 0, ''), 'ok_eternit': ('ok_eternit', 2.4, None, .92, 0, ''), 'ok_dachowka': ('ok_dachowka', 2.1, None, .5, 0, ''), 'ok_dachowka_br': ('ok_dachowka_br', 2.1, None, .5, 0, ''), 'ok_papa': ('papa', 2.6, None, .9, 0, ''), 'ok_beton': ('beton', 2.2, None, .9, 0, ''),
    'ok_bialy': (None, 1, (.60, .60, .57), .6, 0, ''), 'ok_czerwony': (None, 1, (.42, .030, .022), .5, 0, ''), 'ok_niebieski': (None, 1, (.050, .130, .330), .5, 0, ''), 'ok_ciemny': (None, 1, (.045, .042, .040), .7, 0, ''), 'ok_metal': (None, 1, (.30, .31, .31), .45, .5, ''), 'ok_zielony': (None, 1, (.040, .085, .052), .6, 0, ''), 'ok_zolty': (None, 1, (.55, .36, .05), .7, 0, ''), 'ok_drut': (None, 1, (.10, .10, .102), .6, 0, ''),
}
OKNA = ('okno_f', 'okno_c', 'okno_3', 'okno_male', 'okno_z', 'okno_st', 'luksfery', 'okno_dl', 'drzwi_br', 'drzwi_bi', 'drzwi_st', 'drzwi_balk', 'garaz', 'wrota_zi', 'wrota_br', 'wrota_st')      # narzedzia/okolica_tekstury.py
GRUNT = ('pole', 'laka', 'grunt', 'st_trawa')
drzewa.GATUNKI.update(
    ok_klon=dict(h=11.0, r=.26, start=.18, lean=.04, wob=.07, poz=[(10, .56, 50, .28, 6, 5), (6, .50, 46, .02, 3, 3)], karta=(1, 1.75, 4)), ok_lipa=dict(h=17.0, r=.36, start=.16, lean=.02, wob=.05, poz=[(14, .44, 54, .22, 6, 5), (7, .46, 46, .0, 3, 3)], karta=(0, 2.0, 4)),
    ok_sliwa=dict(h=3.6, r=.09, start=.26, lean=.10, wob=.12, poz=[(8, .85, 55, .10, 5, 4), (5, .5, 50, .05, 3, 3)], karta=(2, .95, 4)))


class Teren:
    """Wysokość zbudowanego gruntu: promień z góry w te same trójkąty, które widać, więc nic nie wisi i nic nie tonie."""

    def __init__(self, Z):
        from mathutils.bvhtree import BVHTree
        V, F, n = [], [], 0
        for (_, m), b in Z.d.items():
            if m not in GRUNT: continue
            for v, f in zip(b['V'], b['F']): V.append(v)
            F += [f + n for f in b['F']]; n += b['n']
        self.t = BVHTree.FromPolygons(np.concatenate(V).tolist(), [list(dict.fromkeys(f)) for f in np.concatenate(F).tolist()])
    def __call__(self, x, y):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); w = [self.t.ray_cast((a, b, 60.), (0, 0, -1))[0] for a, b in zip(x.ravel(), y.ravel())]; return np.array([-.4 if p is None else p[2] for p in w]).reshape(x.shape)


class Miejsce(Zbior):
    """Zbiór Z widziany z układu budynku: x wzdłuż frontu, −y ku drodze, z od gruntu."""

    def __init__(self, Z, o, kat, ziarno=1): self.Z, self.o, self.R = Z, np.array(o, float), rot((0, 0, 1), kat); self.d, self.kafel, self.starte, self.ruch = Z.d, Z.kafel, Z.starte, Z.ruch; self.g = np.random.default_rng(ziarno); self._ofs = np.zeros(2)
    strefa = property(lambda self: self.Z.strefa, lambda self, v: setattr(self.Z, 'strefa', v))
    def _put(self, mat, V, N, UV, F): super()._put(mat, np.asarray(V, float).reshape(-1, 3) @ self.R.T + self.o, np.asarray(N, float).reshape(-1, 3) @ self.R.T, UV, F)


# ---------- drogi

def lamana(p, krok):
    p = np.asarray(p, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; u = np.linspace(0, d[-1], max(3, int(d[-1] / krok) + 1)); q = np.stack([np.interp(u, d, p[:, i]) for i in (0, 1)], 1)
    m = max(1, int(4 / krok)); w = np.pad(q, ((m, m), (0, 0)), mode='edge'); w[:m] = 2 * q[0] - q[1:m + 1][::-1]; w[-m:] = 2 * q[-1] - q[-m - 1:-1][::-1]; return np.stack([np.convolve(w[:, i], np.ones(2 * m + 1) / (2 * m + 1), 'valid') for i in (0, 1)], 1), u      # zaokrąglone załamania


def drogi(Z, T, U):
    s0 = U['przejazd']['s']
    for nr, d in enumerate(U['drogi']):
        asf = d['rodzaj'] == 'asfalt'; mat = 'ok_asfalt' if asf else 'ok_polna'; W = d['szer'] + (1.0 if asf else 0); p, u = lamana(d['p'], 1.6 if asf else 1.2); k = nrm(np.gradient(p, axis=0)); n = np.stack([-k[:, 1], k[:, 0]], 1); a = np.linspace(-.5, .5, 9 if asf else 5)
        if d['rodzaj'] == 'sciezka': a = np.array([-.5, 0, .5])
        P = p[:, None] + n[:, None] * (a * W)[None, :, None]; z = T(P[..., 0], P[..., 1]); z = z + .022 + .004 * (nr % 7) + (.05 if asf else .012) * (1 - (2 * a) ** 4)[None]
        s, t = B.st_lokalne(P[..., 0], P[..., 1]); poza = np.ones((len(p) - 1, len(a) - 1), bool)
        if nr == U['przejazd']['droga']:      # przejazd: jezdnia dochodzi do poziomu główek szyn, po bokach skarpy, między szynami płyty
            w = (t > -41) & (t < 4) & (np.abs(s - s0) < 30); most = np.interp(t, (-41, -31, -24, -9, -3, 4), (.20, -.22, -.462, -.462, -.30, -.09)) + B.ST_O[2]; z = np.where(w, np.maximum(z, most), z); tk = (t[:-1, :-1] + t[1:, 1:]) / 2; poza = ~(w[:-1, :-1] & (tk > -21.3) & (tk < -18.1))
            for b, zn in ((0, -1), (-1, 1)):
                i = np.flatnonzero(w[:, b]); e = np.concatenate([P[i, b], z[i, b, None]], 1); q = np.concatenate([P[i, b] + n[i] * zn * 1.7, np.full((len(i), 1), -1.6)], 1); r = i[:-1][np.diff(i) == 1]; Z.siatka('st_trawa', np.stack([e, q]), na=(0, 0, 1))
        uv = np.stack([np.repeat((a + .5)[None], len(p), 0), np.repeat((u / (11.2 if asf else 5.2))[:, None], len(a), 1)], -1)
        if d['rodzaj'] == 'sciezka': uv = np.stack([.10 + .27 * uv[..., 0], uv[..., 1]], -1)
        V = np.concatenate([P, z[..., None]], -1); N = nrm(np.cross(np.gradient(V, axis=1), np.gradient(V, axis=0))); zle = N[..., 2].mean() < 0; N = -N if zle else N; i = np.arange(z.size).reshape(z.shape); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1)[poza]
        for c in range(0, len(p), 60):      # kawałki po ok. 100 m: rysuje się tylko to, co widać
            Z.strefa = f'okolica_droga{nr}_{c // 60}'; w = F[(F[:, 0] // len(a) >= c) & (F[:, 0] // len(a) < c + 60)]
            if not len(w): continue
            j, q = np.unique(w, return_inverse=True); q = q.reshape(-1, 4); Z._put(mat, V.reshape(-1, 3)[j], N.reshape(-1, 3)[j], uv.reshape(-1, 2)[j], q[:, ::-1] if zle else q)


def st_miejsce(Z, s, t, z=0., obrot=0.): S, O = B.ST_S, B.ST_O; return Miejsce(Z, (O[0] + s * S[0] - t * S[1], O[1] + s * S[1] + t * S[0], O[2] + z), math.degrees(math.atan2(S[1], S[0])) + obrot, 3)      # x wzdłuż torów, y w głąb


def przejazd(Z, U):
    s = U['przejazd']['s']; Z.strefa = 'okolica_przejazd'; L = st_miejsce(Z, s, 0)
    for a in np.arange(-4.4, 4.4, 1.1):
        for t0, t1 in ((-18.88, -17.95), (-20.36, -19.04), (-21.5, -20.50)): L.box('ok_beton', (a + .01, t0, -.75), (a + 1.09, t1, -.478), faza=.012)
    for t, zn, z0 in ((-27.2, -1, -.55), (-11.4, 1, -.55)):      # krzyż św. Andrzeja, sygnalizator i podniesiony drąg po prawej stronie jezdni
        M = st_miejsce(Z, s + zn * 4.4, t, z0, 90 * zn - 90); M.rurka('ok_metal', [(0, 0, -.6), (0, 0, 3.3)], .045, 8)
        for q in (-1, 1):
            R = rot((0, 1, 0), q * 28); o = (0, 0, 2.95); M.box('ok_bialy', (-.60, .05, 2.88), (.60, .075, 3.02), R=R, o=o); [M.box('ok_czerwony', (x0, .047, 2.88), (x1, .078, 3.02), R=R, o=o) for x0, x1 in ((-.605, -.36), (.36, .605))]
            M.toczony('ok_ciemny', (q * .24, .06, 2.30), [(.0, -.10), (.12, -.10), (.13, .0), (.13, .02), (.0, .02)], 14, R=rot((1, 0, 0), -90)); M.toczony('ok_czerwony', (q * .24, .125, 2.30), [(.085, .0), (.06, .025), (.0, .035)], 14, R=rot((1, 0, 0), -90))
        M.box('ok_ciemny', (-.42, .03, 2.12), (.42, .05, 2.48)); D = st_miejsce(Z, s + zn * 4.6, t - zn * 1.0, z0, 90 * zn - 90); D.box('ok_metal', (-.22, -.22, -.6), (.22, .22, 1.15), faza=.03); R = rot((0, 1, 0), -78 * 1); n = 9
        for k in range(n): D.box('ok_czerwony' if k % 2 else 'ok_bialy', (.1 + k * .72, -.035, .93), (.1 + (k + 1) * .72, .035, 1.05), R=R, o=(0, 0, 1.0))
        D.box('ok_ciemny', (-1.0, -.10, .86), (-.15, .10, 1.12), R=R, o=(0, 0, 1.0))


# ---------- budynki

def otwor(F, n, u, z, w, h, d=.015, parapet=True):
    """Okno albo drzwi z atlasu na licu ściany; z = dół."""
    i = OKNA.index(n); x, y = i % 4 / 4, 1 - i // 4 / 4; e = .003; F.czw('ok_okna', [F.p([u - w / 2, u + w / 2, u + w / 2, u - w / 2], d, [z, z, z + h, z + h])], F.n, [[[x + e, y - .25 + e], [x + .25 - e, y - .25 + e], [x + .25 - e, y - e], [x + e, y - e]]])
    if parapet: F.skrz('ok_metal', u - w / 2 - .08, u + w / 2 + .08, z - .05, z, .0, .13)
    for a, b, c, e in ((u - w / 2 - .05, u - w / 2, z, z + h), (u + w / 2, u + w / 2 + .05, z, z + h), (u - w / 2 - .05, u + w / 2 + .05, z + h, z + h + .05)): F.skrz('ok_bialy', a, b, c, e, 0, .035, bez=F._tyl())      # glif: cień daje oknu głębokość


def sciany(L, l, w):
    from stacja import Fasada
    return [Fasada(L, (-l / 2, -w / 2), (1, 0), (0, -1)), Fasada(L, (l / 2, -w / 2), (0, 1), (1, 0)), Fasada(L, (l / 2, w / 2), (-1, 0), (0, 1)), Fasada(L, (-l / 2, w / 2), (0, -1), (-1, 0))]


def dach(L, l, w, h, hk, mat, okap=.45, szcz=.35, gr=.10):
    """Dwie połacie, kalenica wzdłuż x."""
    from stacja import polac
    n = (hk - h) / (w / 2); y, z = w / 2 + okap, h - okap * n; x = l / 2 + szcz
    for q in (-1, 1): polac(L, (-x, q * y, z), (x, q * y, z), (x, 0, hk), (-x, 0, hk), gr, mat, max(4, int(l / 2)), 5)
    L.rurka('ok_ciemny' if mat != 'ok_eternit' else 'ok_beton', [(-x, 0, hk + .02), (x, 0, hk + .02)], .07, 6)
    for q in (-1, 1): L.rurka('ok_metal', [(-x, q * (y + .05), z - .02), (x, q * (y + .05), z - .06)], .065, 6)
    L.rurka('ok_metal', [(l / 2 - .12, -y, z - .1), (l / 2 - .12, -w / 2 - .06, z - .45), (l / 2 - .12, -w / 2 - .06, .1)], .045, 6)


def komin(L, x, y, z0, z1, mat='ok_cegla'): L.box(mat, (x - .24, y - .30, z0), (x + .24, y + .30, z1), krok=.8); L.box('ok_beton', (x - .30, y - .36, z1), (x + .30, y + .36, z1 + .08)); L.box('ok_ciemny', (x - .12, y - .20, z1 + .08), (x + .12, y + .20, z1 + .085))


def schody(L, x, y, n, sz=1.5):
    for i in range(n): L.box('ok_beton', (x - sz / 2, y - .30 * (n - i) - .5, -.4), (x + sz / 2, y - .30 * (n - i - 1) - (.5 if i < n - 1 else 0), .17 * (i + 1)), krok=1.)


def dom(L, l, w):
    """Dom parterowy z poddaszem; bywa ustawiony szczytem do drogi."""
    g = L.g; mat = str(g.choice(['ok_tynk_zo', 'ok_tynk_bi', 'ok_tynk_sz', 'ok_cegla'], p=[.34, .28, .28, .10])); da = str(g.choice(['ok_eternit', 'ok_dachowka', 'ok_dachowka_br'], p=[.42, .36, .22])); coko = g.uniform(.45, .8)
    if g.random() < .45 or w > l * .95: L.R = L.R @ rot((0, 0, 1), 90); l, w, bok = w, l, 3
    else: bok = 0
    h = coko + g.uniform(2.75, 3.35); hk = h + w / 2 * g.uniform(.62, .86); S = sciany(L, l, w); ok = str(g.choice(['okno_f', 'okno_z', 'okno_3', 'okno_st', 'okno_f']))
    for i, F in enumerate(S):
        d = l if i % 2 == 0 else w; F.sciana('ok_beton', 0, d, -.6, coko, .03, krok=1.3, rzedy=(.04,)); gora = h if i % 2 == 0 else (lambda u, d=d: h + (1 - np.abs(np.asarray(u, float) / d * 2 - 1)) * (hk - h - .10)); F.sciana(mat, 0, d, coko, gora, 0, krok=1.1, lamy=(d / 2,) if i % 2 else ())
        n = max(2, int(d / 3.1)); drzwi = n // 2 if i == bok else -1
        for k in range(n):
            u = d * (k + .5) / n
            if k == drzwi:
                otwor(F, str(g.choice(['drzwi_br', 'drzwi_bi'])), u, coko, 1.0, 2.08, parapet=False); p = F.p(u, 0, 0); K = Miejsce(L.Z, L.o + L.R @ p, math.degrees(math.atan2(L.R[1, 0], L.R[0, 0])) + (0 if i == 0 else -90), 5); schody(K, 0, 0, max(2, int(coko / .17)))
                if g.random() < .7: K.box('ok_dachowka_br', (-1.1, -1.25, coko + 2.35), (1.1, 0, coko + 2.45), R=rot((1, 0, 0), 9), o=(0, 0, coko + 2.4)); [K.rurka('ok_metal', [(x, -1.1, 0), (x, -1.1, coko + 2.2)], .035, 6) for x in (-1, 1)]
            elif g.random() < (.92 if i == bok else .7): otwor(F, ok if g.random() < .85 else 'okno_c', u, coko + .85, g.uniform(1.15, 1.5) if ok != 'okno_3' else 1.8, 1.35)
        if i % 2: otwor(F, 'okno_male' if hk - h < 2.6 else ok, d / 2, h + .35, .9, 1.05)
    dach(L, l, w, h, hk, da); komin(L, g.uniform(-.25, .25) * l, .35, h, hk + .75)
    if g.random() < .5: x = g.uniform(-.3, .3) * l; L.rurka('ok_metal', [(x, .1, hk), (x, .1, hk + 2.1)], .02, 5); [L.rurka('ok_metal', [(x - .45, .1 + d, hk + 1.9), (x + .45, .1 + d, hk + 1.9)], .008, 4) for d in np.linspace(-.6, .6, 7)]; L.rurka('ok_metal', [(x, -.6, hk + 1.9), (x, .8, hk + 1.9)], .010, 4)


def kostka(L, l, w):
    """Dom „kostka" z lat 70.: piwnica z garażem, dwie kondygnacje, płaski dach, balkon nad wejściem."""
    g = L.g; mat = str(g.choice(['ok_tynk_sz', 'ok_tynk_bi', 'ok_tynk_zo'], p=[.55, .22, .23])); c = g.uniform(.9, 1.35); h = c + 5.75; S = sciany(L, l, w); ok = str(g.choice(['okno_f', 'okno_3', 'okno_z', 'okno_f']))
    for i, F in enumerate(S):
        d = l if i % 2 == 0 else w; F.sciana('ok_beton', 0, d, -.6, c, .03, krok=1.2, rzedy=(.04,)); F.sciana(mat, 0, d, c, h, 0, krok=1.15); n = max(2, int(d / 3.2))
        for p in (0, 1):
            for k in range(n):
                u = d * (k + .5) / n; z = c + .1 + p * 2.8
                if i == 0 and k == 0: otwor(F, 'drzwi_balk' if p else str(g.choice(['drzwi_br', 'drzwi_st'])), u, z - .1 if p == 0 else z, 1.0 if p == 0 else 1.5, 2.1, parapet=False)
                elif i == 0 or g.random() < .72: otwor(F, 'luksfery' if i == 1 and k == 0 else ok, u, z + .80, .95 if i == 1 and k == 0 else 1.7, 1.35)
        if i == 0:
            u = d * .5 / n; F.skrz('ok_beton', u - 1.5, u + 1.5, c + 2.72, c + 2.88, 0, 1.25); [F.skrz('ok_ciemny', u - 1.45 + k * .145, u - 1.43 + k * .145, c + 2.88, c + 3.85, 1.18, 1.20) for k in range(21)]; F.skrz('ok_ciemny', u - 1.48, u + 1.48, c + 3.83, c + 3.88, 1.16, 1.22); schody(L, -l / 2 + u, -w / 2, int(c / .17))
            if n > 2 or l > 9: otwor(F, 'garaz', d - 1.75, -.02, 2.4, min(2.0, c + .72), .04, False)
        for k in range(n): otwor(F, 'okno_male', d * (k + .5) / n, c - .52, .7, .36) if i in (1, 3) else None
    L.box('ok_beton', (-l / 2 - .5, -w / 2 - .5, h), (l / 2 + .5, w / 2 + .5, h + .24), krok=1.6); L.box('ok_papa', (-l / 2 - .4, -w / 2 - .4, h + .24), (l / 2 + .4, w / 2 + .4, h + .29), krok=2.5); komin(L, g.uniform(-2, 2), .8, h, h + 1.25)


def gospodarczy(L, l, w):
    g = L.g; mat = str(g.choice(['ok_silikat', 'ok_pustak', 'ok_cegla', 'ok_tynk_sz'], p=[.32, .28, .22, .18])); h = g.uniform(2.6, 3.3); S = sciany(L, l, w); pul = g.random() < .5; h2 = h + (w * g.uniform(.10, .16) if pul else 0); wr = str(g.choice(['wrota_zi', 'wrota_br', 'wrota_st']))
    for i, F in enumerate(S):
        d = l if i % 2 == 0 else w; hk = h + w / 2 * .72
        gora = (h2 if i == 0 else h if i == 2 else (lambda u, d=d, i=i: h2 + (h - h2) * (np.asarray(u, float) / d if i == 1 else 1 - np.asarray(u, float) / d))) if pul else h if i % 2 == 0 else (lambda u, d=d: h + (1 - np.abs(np.asarray(u, float) / d * 2 - 1)) * (hk - h - .10)); F.sciana(mat, 0, d, -.6, gora, 0, krok=1.2, rzedy=(.04,), lamy=(d / 2,) if i % 2 else ())
    n = max(2, int(l / 3.0)); rod = [str(g.choice(['wrota', 'drzwi_st', 'okno_st', 'okno_c'], p=[.34, .26, .2, .2])) for _ in range(n)]; rod[int(g.integers(n))] = 'wrota'
    for k, r in enumerate(rod):
        u = l * (k + .5) / n
        if r == 'wrota': otwor(S[0], wr, u, .02, min(2.5, l / n - .4), 2.25, .03, False)
        elif r == 'drzwi_st': otwor(S[0], r, u, .02, .95, 1.95, .03, False)
        else: otwor(S[0], r, u, 1.25, 1.0, .75)
    if pul:
        from stacja import polac
        x, y = l / 2 + .3, w / 2 + .35; e = (h2 - h) / w * .35; polac(L, (-x, y, h - e), (x, y, h - e), (x, -y, h2 + e), (-x, -y, h2 + e), .10, 'ok_papa', max(4, int(l / 2)), 5)
    else: dach(L, l, w, h, hk, str(g.choice(['ok_eternit', 'ok_eternit', 'ok_dachowka'])))


def stodola(L, l, w):
    g = L.g; mat = str(g.choice(['ok_deski', 'ok_silikat', 'ok_cegla'], p=[.5, .28, .22])); h = min(4.4, 2.6 + w * .16); hk = h + w / 2 * g.uniform(.75, .95)
    for i, F in enumerate(sciany(L, l, w)):
        d = l if i % 2 == 0 else w; F.sciana('ok_beton', 0, d, -.6, .25, .04, krok=1.4, rzedy=(.04,)); F.sciana(mat, 0, d, .25, h if i % 2 == 0 else (lambda u, d=d: h + (1 - np.abs(np.asarray(u, float) / d * 2 - 1)) * (hk - h - .10)), 0, krok=1.3, lamy=(d / 2,) if i % 2 else ())
        if i % 2 == 0: otwor(F, str(g.choice(['wrota_br', 'wrota_zi', 'wrota_st'])), d * g.uniform(.4, .6), .05, min(3.6, d * .4), min(3.3, h - .4), .04, False)
        else: otwor(F, 'okno_male', d / 2, h + .5, .7, .7, parapet=False)
    dach(L, l, w, h, hk, 'ok_eternit', .55, .4)


def hala(L, l, w):
    h = 4.4; hk = h + w / 2 * .32
    for i, F in enumerate(sciany(L, l, w)):
        d = l if i % 2 == 0 else w; F.sciana('ok_silikat', 0, d, -.6, h if i % 2 == 0 else (lambda u, d=d: h + (1 - np.abs(np.asarray(u, float) / d * 2 - 1)) * (hk - h - .10)), 0, krok=1.8, rzedy=(.04,), lamy=(d / 2,) if i % 2 else ()); n = int(d / 4.2)
        for k in range(n):
            if i == 0 and k % 4 == 1 or i % 2 and k == n // 2: otwor(F, 'wrota_st', d * (k + .5) / n, .02, 3.0, 3.2, .04, False)
            else: otwor(F, 'luksfery' if L.g.random() < .5 else 'okno_c', d * (k + .5) / n, 1.9, 2.2, 1.2)
    dach(L, l, w, h, hk, 'ok_eternit', .4, .3)


def szopa(L, l, w):
    from stacja import polac
    h, h2 = 2.0, 2.55
    for i, F in enumerate(sciany(L, l, w)): d = l if i % 2 == 0 else w; F.sciana('ok_deski', 0, d, -.4, h2 if i == 0 else h if i == 2 else (lambda u, d=d, i=i: h2 + (h - h2) * (np.asarray(u, float) / d if i == 1 else 1 - np.asarray(u, float) / d)), 0, krok=1.2, rzedy=(.04,)); i == 0 and otwor(F, 'wrota_br', d * .4, .02, 1.7, 1.9, .03, False)
    x, y = l / 2 + .3, w / 2 + .3; polac(L, (-x, y, h - .02), (x, y, h - .02), (x, -y, h2 + .08), (-x, -y, h2 + .08), .06, 'ok_papa', 5, 4)


def nastawnia(L, l, w):
    """Piętrowa nastawnia: ceglany dół, u góry pas okien i płaski dach z okapem."""
    h = 6.3
    for i, F in enumerate(sciany(L, l, w)):
        d = l if i % 2 == 0 else w; F.sciana('ok_cegla', 0, d, -.8, h, 0, krok=1.0, rzedy=(.04,)); n = max(1, int(d / 2.4)); F.skrz('ok_beton', -.05, d + .05, 3.05, 3.20, 0, .06)
        for k in range(n):
            if i != 2: otwor(F, 'okno_dl', d * (k + .5) / n, 4.0, d / n - .3, 1.55)
            if i % 2: otwor(F, 'okno_male', d * (k + .5) / n, 1.2, .8, .8)
        if i == 0: otwor(F, 'drzwi_st', 1.0, .05, .95, 2.05, .03, False)
    L.box('ok_beton', (-l / 2 - .6, -w / 2 - .6, h), (l / 2 + .6, w / 2 + .6, h + .2), krok=1.5); L.box('ok_papa', (-l / 2 - .55, -w / 2 - .55, h + .2), (l / 2 + .55, w / 2 + .55, h + .24), krok=2.); komin(L, l / 4, w / 4, h, h + 1.1)


RODZAJE = dict(dom=dom, kostka=kostka, gospodarczy=gospodarczy, stodola=stodola, hala=hala, szopa=szopa, nastawnia=nastawnia)


def budynki(Z, T, U):
    for i, b in enumerate(U['budynki']):
        Z.strefa = f'okolica_dom{i}'; a = math.radians(b['kat']); c = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1), (0, 0)]) * (b['l'] / 2, b['w'] / 2) @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]) + (b['x'], b['y']); z = T(c[:, 0], c[:, 1]); L = Miejsce(Z, (b['x'], b['y'], float(np.sort(z)[1])), b['kat'], b['ziarno']); RODZAJE[b['rodzaj']](L, b['l'], b['w'])


# ---------- płoty i słupy

def ploty(Z, T, U):
    for i, p in enumerate(U['ploty']):
        Z.strefa = f'okolica_plot{i // 4}'; a, b = np.array(p['p']); l = float(np.hypot(*(b - a))); n = max(1, round(l / 2.4)); kat = math.degrees(math.atan2(*(b - a)[::-1])); g = np.random.default_rng(p['ziarno']); r = p['rodzaj']; kol = str(g.choice(['ok_zielony', 'ok_ciemny', 'ok_metal']))
        X = a + (b - a) * (np.arange(n + 1) / n)[:, None]; z = T(X[:, 0], X[:, 1])
        for k in range(n + 1): L = Miejsce(Z, (*X[k], z[k]), kat, k); L.box('ok_beton', (-.06, -.06, -.3), (.06, .06, 1.45)) if r in ('siatka', 'prefabrykat', 'sztachety') else L.box(kol, (-.035, -.035, -.3), (.035, .035, 1.4))
        for k in range(n):
            L = Miejsce(Z, (*X[k], (z[k] + z[k + 1]) / 2), kat, k); w = l / n
            if r == 'siatka': L.siatka('siatka', np.array([[(.05, 0, h), (w - .05, 0, h)] for h in (.05, .7, 1.35)]), uvs=np.array([[(k * w / .6, h / .6), ((k + 1) * w / .6, h / .6)] for h in (.05, .7, 1.35)])); L.rurka('ok_drut', [(0, 0, 1.35), (w, 0, 1.35)], .004, 3)
            elif r == 'prefabrykat': [L.box('ok_beton', (.05, -.025, h), (w - .05, .025, h + .43), krok=1.3) for h in (.02, .46, .90)]
            elif r == 'sztachety': [L.box('ok_deski', (0, .0, h), (w, .035, h + .08)) for h in (.35, .95)]; [L.box('ok_deski', (x, -.022, .10), (x + .085, .0, 1.22 + g.normal(0, .018)), uv='drewno') for x in np.arange(.04, w - .06, .135)]
            else: L.box('ok_beton', (0, -.09, -.2), (w, .09, .32)); [L.box(kol, (.03, -.015, h), (w - .03, .015, h + .035), bez=('-x', '+x')) for h in (.42, 1.25)]; [L.box(kol, (x - .008, -.008, .36), (x + .008, .008, 1.36), bez=('-z',)) for x in np.linspace(.15, w - .15, 14)]


def slupy(Z, T, U):
    for nr, l in enumerate(U['slupy']):
        P = np.array(l['p']); z = T(P[:, 0], P[:, 1]); k = nrm(np.gradient(P, axis=0)); n = np.stack([-k[:, 1], k[:, 0]], 1); g = np.random.default_rng(nr)
        for i, (p, h) in enumerate(zip(P, z)):
            Z.strefa = f'okolica_slupy{nr}_{i // 4}'; L = Miejsce(Z, (*p, h), math.degrees(math.atan2(*n[i][::-1])) + g.normal(0, 2), i); R = rot((0, 1, 0), g.normal(0, .8)); L.box('ok_beton', (-.11, -.09, -.5), (.11, .09, 8.4), krok=2.1, R=R, o=(0, 0, 0), warp=lambda q: q * (1 - .035 * q[:, 2:], 1 - .02 * q[:, 2:], np.ones((len(q), 1)))[0] if 0 else q); L.box('ok_metal', (-.75, -.04, 7.75), (.75, .04, 7.85), R=R, o=(0, 0, 0))
            for x in (-.68, -.24, .24, .68): L.toczony('ok_bialy', (x, 0, 7.85), [(.0, .0), (.035, .01), (.03, .08), (.045, .10), (.0, .14)], 6)
            if i % 3 == 1: L.rurka('ok_metal', [(-.1, 0, 7.2), (-1.0, 0, 7.65)], .025, 5); L.box('ok_metal', (-1.65, -.11, 7.60), (-.95, .11, 7.74), faza=.03)      # lampa uliczna
            if i + 1 < len(P) and np.hypot(*(P[i + 1] - p)) < 60:
                for x in (-.68, -.24, .24, .68): a, b = (np.array([*(P[j] + n[j] * x), z[j] + 7.98]) for j in (i, i + 1)); t = np.linspace(0, 1, 9)[:, None]; q = a + (b - a) * t; q[:, 2] -= (.75 + .05 * x) * 4 * (t * (1 - t))[:, 0]; Z.rurka('ok_drut', q, .008, 3)


# ---------- drzewa

def wierzba(seed):
    """Wierzba płacząca: krótki gruby pień, łukowate konary, z nich do samej ziemi zwisające witki na kartach."""
    g = np.random.default_rng(seed); pien, lisc = drzewa.Geo(), drzewa.Geo(); n = 18; an = np.linspace(0, 2 * math.pi, 19); t = np.linspace(0, 1, n); T = np.stack([.35 * t ** 2 + .06 * np.sin(t * 5), .12 * np.sin(t * 4), -.3 + 3.3 * t], 1); r = .56 - .16 * t + .28 * np.exp(-t * 7); b = 1 + .09 * np.sin(an * 5 + 3 * t[:, None]) + .06 * np.sin(an * 3 + 1) + g.normal(0, .015, (n, 19)); b[:, -1] = b[:, 0]; pien.tube(T, r, 18, 1., 0, b); C, W = [], []
    for k in range(11):
        a = k * 2.4 + g.normal(0, .25); d = np.array([math.cos(a), math.sin(a), 0]); L = g.uniform(3.0, 5.4); hg = g.uniform(2.6, 5.4); u = np.linspace(0, 1, 11); s = T[-1 - int(g.integers(4))]; P = s + d * (L * (u ** 1.25))[:, None] + np.array([0, 0, 1.]) * (hg * np.sin(u * 2.15) / math.sin(2.15 if False else 1.5708))[:, None] + np.cross(d, (0, 0, 1)) * (.5 * np.sin(u * 4 + a))[:, None]; pien.tube(P, .20 * (1 - u) ** .8 + .022, 7, 1., g.uniform(0, 3)); drogi_ = [P]
        for _ in range(5):
            i = int(g.integers(3, 10)); e = nrm(d + g.normal(0, .8, 3) * (1, 1, .25)); v = np.linspace(0, 1, 6); l = g.uniform(1.2, 2.6); Q = P[i] + e * (l * v)[:, None] + np.array([0, 0, 1.]) * (.55 * l * (v - 1.35 * v ** 2))[:, None]; pien.tube(Q, .045 * (1 - v) + .010, 4, 1., 0); drogi_.append(Q)
        for D in drogi_:
            for _ in range(20 if D is P else 9): i = g.uniform(.35 if D is P else .1, 1) * (len(D) - 1); j = min(int(i), len(D) - 2); C.append(D[j] + (D[j + 1] - D[j]) * (i - j)); W.append(d)
    for p, d in zip(C, W):
        L = min(p[2] - g.uniform(.25, 1.5), g.uniform(2.2, 4.8))
        if L < .8: continue
        e = nrm(np.array([*g.normal(0, 1, 2), 0])); q = np.linspace(0, 1, 4); o = p + nrm(d + g.normal(0, .5, 3) * (1, 1, 0)) * (.40 * np.sin(q * 1.7))[:, None] - np.array([0, 0, 1.]) * (L * q)[:, None]; sz = .38 * (1 + .15 * q)[:, None]; V = np.stack([o - e * sz, o + e * sz], 1); N = nrm(np.stack([np.stack([*(v[:2] * .6), 1.2]) for v in V.reshape(-1, 3)])); v1 = min(1., L / 3.2)
        lisc.V.append(V.reshape(-1, 3)); lisc.N.append(N); lisc.UV.append(np.stack([np.tile([0., 1.], 4), 1 - np.repeat(q, 2) * v1], 1)); i = np.arange(3)[:, None] * 2 + lisc.n; lisc.F.append(np.concatenate([i, i + 1, i + 3, i + 2], 1)); lisc.n += 8
    return pien, lisc


def rosnij(Z, nr, P, mat, o=(0, 0, 0)):
    Z.strefa = f'okolica_drzewo{nr}'
    for G, m in zip(P, mat):
        if G.n: Z._put(m, np.concatenate(G.V) + o, *(np.concatenate(q) for q in (G.N, G.UV, G.F)))


def zielen(Z, T, U):
    from stacja import swierk
    for i, d in enumerate(U['drzewa']):
        o = (d['x'], d['y'], float(T(d['x'], d['y'])) - .05)
        if d['gatunek'] == 'swierk': rosnij(Z, i, swierk(np.random.default_rng(d['ziarno']), d['skala']), ('ok_kora', 'st_liscie'), o)
        else: rosnij(Z, i, drzewa.drzewo(d['gatunek'], d['ziarno'], o, skala=d['skala'], min_z=1.2), ('ok_kora', 'galezie', 'liscie'))
    x, y = U['wierzba']; rosnij(Z, len(U['drzewa']), wierzba(7), ('ok_kora', 'ok_wierzba'), (x, y, float(T(x, y))))


def pobocza(Z, T, U):
    """Kępy niekoszonej trawy przy drodze lokalnej i drogach polnych; im dalej od jezdni, tym wyższe."""
    g = np.random.default_rng(31); D = [(lamana(d['p'], 1.5)[0], d['szer'] / 2) for d in U['drogi']]
    for nr, d in enumerate(U['drogi']):
        if nr and d['rodzaj'] != 'polna': continue
        p, u = lamana(d['p'], 1.); k = nrm(np.gradient(p, axis=0)); w = d['szer'] / 2
        for c in range(0, len(p), 70):
            m = min(70, len(p) - c); n = int(m * 9); i = c + g.integers(0, m, n); o = w + .25 + 2.9 * g.random(n) ** 1.6; q = p[i] + g.normal(0, .5, (n, 2)) + np.stack([-k[i, 1], k[i, 0]], 1) * (o * g.choice([-1, 1], n))[:, None]
            ok = np.all([np.hypot(*(q[:, None] - r[None]).transpose(2, 0, 1)).min(1) > h + .22 for r, h in D], 0); s, t = B.st_lokalne(*q.T); ok &= ~((t > -41) & (t < 4)); q, o = q[ok], o[ok]
            if not len(q): continue
            h = (.13 + .09 * np.clip(o - w, 0, 3)) * g.uniform(.6, 1.5, len(q))
            Z.strefa = f'okolica_trawa{nr}_{c // 70}'; Z._put('zdzbla', *drzewa.kepy(g, np.concatenate([q, T(*q.T)[:, None] - .012], 1), h))


def las(Z, U):
    """Ściana lasu z kart; na końcach niezamkniętej linii drzewa maleją."""
    for i, l in enumerate(U['las']):
        p = np.array(l['p']); d = np.diff(p, axis=0); c = np.array(U['srodek']) - p[:-1]; p = p[::-1] if (d[:, 0] * c[:, 1] - d[:, 1] * c[:, 0]).sum() > 0 else p; x, y = p.T      # licem do środka
        h, w = l['h'], l['w']; u = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; k = .2 + .8 * B.wyg(np.minimum(u, u[-1] - u), 0, 35); z = np.full(len(x), -.9) + np.clip(y - 14, 0, 200) * .012 * B.wyg(-B.st_lokalne(x, y)[1], 85, 190); m = len(x) // 40 + 1
        for c in range(m): q = slice(c * (len(x) // m), len(x) if c == m - 1 else (c + 1) * (len(x) // m) + 1); Z.strefa = f'okolica_las{i}_{c}'; Z.siatka('las', [np.stack([x[q], y[q], z[q] + d * k[q]], -1) for d in (0, h)], uvs=np.stack([np.stack([.13 * i + u[q] / (h * 8), np.full(len(x[q]), .5 * w + d)], -1) for d in (.005, .495)]))


# ---------- kapliczka

def kapliczka(Z, T, U):
    """Murowana kapliczka przydrożna: cokół, wnęka z figurką Matki Boskiej, daszek z krzyżem, płotek, znicze i sztuczne kwiaty."""
    x, y, kat = U['kapliczka']; Z.strefa = 'okolica_kapliczka'; L = Miejsce(Z, (x, y, float(T(x, y))), kat, 11); g = L.g; bi = 'ok_tynk_bi'
    L.box('ok_beton', (-1.0, -1.05, -.4), (1.0, .85, .12), faza=.02, krok=.5); L.box('ok_beton', (-.66, -.56, .12), (.66, .56, .62), faza=.03, krok=.35); L.box(bi, (-.54, -.44, .62), (.54, .44, 1.12), faza=.015, krok=.3); L.box(bi, (-.62, -.52, 1.12), (.62, .52, 1.20), faza=.02, krok=.4)
    L.box(bi, (-.54, -.10, 1.20), (.54, .44, 2.28), krok=.3); [L.box(bi, (q * .54, -.44, 1.20), (q * .36, -.10, 2.28), krok=.25) for q in (-1, 1)]; an = np.linspace(0, math.pi, 13); c, s = .36 * np.cos(an), .36 * np.sin(an)      # łuk wnęki
    L.siatka(bi, np.stack([np.stack([c, np.full(13, -.44), 1.90 + s], -1), np.stack([c, np.full(13, -.44), np.full(13, 2.28)], -1)]), na=(0, -1, 0)); L.siatka(bi, np.stack([np.stack([c, np.full(13, w), 1.90 + s], -1) for w in (-.44, -.10)]), na=(0, 0, -1)); L.siatka('ok_niebieski', np.stack([np.stack([c * .999, np.full(13, -.104), np.full(13, 1.20)], -1), np.stack([c * .999, np.full(13, -.104), 1.90 + s], -1)]), na=(0, -1, 0))
    for q in (-1, 1): P = np.array([(q * .80, -.68, 2.22), (q * .80, .62, 2.22), (0, .62, 2.86), (0, -.68, 2.86)]); L.siatka('ok_dachowka', np.linspace(np.linspace(P[0], P[1], 5), np.linspace(P[3], P[2], 5), 4), na=(0, 0, 1)); L.siatka('ok_ciemny', np.linspace(np.linspace(P[0], P[1], 3), np.linspace(P[3], P[2], 3), 2) - (0, 0, .05), na=(0, 0, -1))
    for yy, zn in ((-.44, 1), (.44, -1)): L.faces(bi, [np.array([(-.60, yy, 2.28), (.60, yy, 2.28), (0, yy, 2.80)])[::zn]])
    L.box('ok_ciemny', (-.022, -.06, 2.82), (.022, -.02, 3.62)); L.box('ok_ciemny', (-.20, -.06, 3.30), (.20, -.02, 3.345)); [L.toczony('ok_zolty', (a, -.04, b), [(.0, -.03), (.03, .0), (.0, .03)], 8) for a, b in ((0, 3.64), (-.21, 3.32), (.21, 3.32))]
    f = (0, -.26, 1.20); L.toczony('ok_bialy', f, [(.0, .0), (.105, .0), (.10, .04), (.075, .10), (.082, .16), (.066, .30), (.058, .40), (.050, .46), (.0, .47)], 16); L.toczony('ok_niebieski', (0, -.245, 1.20), [(.115, .03), (.100, .14), (.088, .28), (.082, .40), (.052, .50), (.050, .56), (.030, .605), (.0, .615)], 16); L.toczony('ok_tynk_zo', (0, -.285, 1.20), [(.0, .47), (.034, .50), (.038, .54), (.026, .58), (.0, .59)], 12)
    for q in (-1, 1): L.rurka('ok_bialy', [(q * .07, -.29, 1.58), (q * .055, -.35, 1.48), (0, -.36, 1.53)], .018, 6)
    for a, b, m in ((-.62, -.85, 'ok_czerwony'), (-.40, -.92, 'ok_bialy'), (.55, -.88, 'ok_czerwony'), (.34, -.80, 'ok_niebieski')): L.toczony(m, (a, b, .12), [(.0, .0), (.045, .0), (.05, .02), (.05, .13), (.042, .15)], 12); L.toczony('ok_zolty', (a, b, .27), [(.052, .0), (.04, .03), (.02, .05), (.0, .055)], 12)
    for a, b in ((-.78, -.60), (.78, -.62), (-.24, -.36), (.24, -.36)):      # wazony ze sztucznymi kwiatami
        zb = .12 if abs(a) > .5 else 1.20; L.toczony('ok_metal', (a, b, zb), [(.0, .0), (.04, .0), (.05, .10), (.035, .13)], 10); sk = 1 if zb < 1 else .55
        for _ in range(13): v = g.normal(0, 1, 2) * .085 * sk; e = np.array([a + v[0], b + v[1], zb + .13 + sk * g.uniform(.14, .30)]); L.rurka('ok_zielony', [(a, b, zb + .10), e], .003, 3); L.toczony(str(g.choice(['ok_czerwony', 'ok_bialy', 'ok_zolty', 'ok_czerwony', 'ok_niebieski'])), e, [(.0, -.02), (.028 * sk + .006, .0), (.02 * sk, .02), (.0, .022)], 7)
    p = np.array([(-1.5, -1.5), (-1.5, 1.4), (1.5, 1.4), (1.5, -1.5)])      # niski płotek z furtką od drogi
    for a, b in ((p[0], p[1]), (p[1], p[2]), (p[2], p[3]), (np.array([-.45, -1.5]), p[0]), (p[3], np.array([.45, -1.5]))):
        l = np.hypot(*(b - a)); R = Miejsce(Z, L.o + L.R @ (*a, 0), kat + math.degrees(math.atan2(*(b - a)[::-1])), 2); [R.box('ok_bialy', (k - .02, -.012, -.15), (k + .02, .012, .72 + .05 * (i % 2))) for i, k in enumerate(np.linspace(0, l, int(l / .13) + 1))]; [R.box('ok_bialy', (0, .012, h), (l, .032, h + .045)) for h in (.18, .52)]
    for a in (-1.15, 1.15):
        P, Q = swierk_(g, 2.6); Z.strefa = 'okolica_kapliczka'; o = L.o + L.R @ (a, 1.0, 0); [Z._put(m, np.concatenate(G.V) + o, *(np.concatenate(q) for q in (G.N, G.UV, G.F))) for G, m in ((P, 'ok_kora'), (Q, 'st_liscie'))]


def swierk_(g, h): from stacja import swierk; return swierk(g, h)


def buduj(Z):
    U = B.UKLAD
    if not U: return
    T = Teren(Z); drogi(Z, T, U); przejazd(Z, U); budynki(Z, T, U); ploty(Z, T, U); slupy(Z, T, U); zielen(Z, T, U); pobocza(Z, T, U); las(Z, U); kapliczka(Z, T, U)
