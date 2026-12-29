"""Kuchnia: trzon komina z wyczystką, piec kaflowy z otwieranym paleniskiem, szafka z szufladkami, półka z haczykami, pokrywki, kredens i drobiazgi.

Wymiary pieca i trzonu: SfM kuchni (kadry 58–66 s), kafel 22,5×13,1 cm; meble z kadrów 27–66 s nagrania 153802, ±5 cm.
"""
import numpy as np

import bryla as B
from lib import _Strefa, model, nrm, rot, szum2
from wnetrze import P0, SU, X1, YK0, YK1, komora, kubek, lin, naczynie, plat, poducha, zawin, zwis
from zewnatrz import DRZWI_SK

FAJ, SZCZ = ((3.43, 2.44), (3.05, 2.66)), (.034, .0575, .0905, .1160)      # środki palników i promienie szczelin między kręgami
KT, YT = (2.37, 2.83), 2.62                                      # trzon: zakres x i lico
PX, PY, PZ = (KT[1], 3.69), 2.13, .89                            # piec: zakres x, front, wierzch płyty
FX, FZ, FG = (3.405, 3.555), (.47, .67), .36                     # otwór paleniska i jego głębokość
Rx = lambda a: rot((1, 0, 0), a); Ry = lambda a: rot((0, 1, 0), a); Rz = lambda a: rot((0, 0, 1), a)


def krzywa(P, n=8):
    """Gładka krzywa przez punkty (Catmull-Rom)."""
    P = np.array(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); t = lin(0, 1, n, endpoint=False)[:, None]
    return np.vstack([.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:])] + [P[-1:]])


def graniastoslup(Z, mat, W, os, a, b):
    """Płaski wielokąt wypukły W [(u, z)] wyciągnięty wzdłuż osi os (0: x, u = y; 1: y, u = x) od a do b."""
    W = np.array(W, float); s = W.mean(0); P = lambda q, d: np.array([d, q[0], q[1]] if os == 0 else [q[0], d, q[1]]); m = P(s, (a + b) / 2)
    def dodaj(q): q = np.array(q); n = np.cross(q[1] - q[0], q[2] - q[0]); Z.faces(mat, [q if n @ (q.mean(0) - m) > 0 else q[::-1]])
    for d in (a, b): [dodaj([P(s, d), P(W[i], d), P(W[(i + 1) % len(W)], d)]) for i in range(len(W))]
    for i in range(len(W)): p, q = W[i], W[(i + 1) % len(W)]; dodaj([P(p, a), P(q, a), P(q, b), P(p, b)])


def galka(Z, p, na=(0, 1, 0), mat='krem', r=.012, kat=8):
    """Kwadratowa gałka na trzpieniu, lekko przekręcona jak na kadrach."""
    p, na = np.array(p, float), np.array(na, float); k = int(np.argmax(np.abs(na))); h = np.full(3, .0045); h[k] = .010; Z.box(mat, p + na * .008 - h, p + na * .008 + h); h = np.full(3, r); h[k] = .008; Z.box(mat, p + na * .024 - h, p + na * .024 + h, R=rot(na, kat), faza=.004)


def trzon(Z):
    """Komin wystający ze ściany przy drzwiach do pokoju; tekstura (narzedzia/trzon.py): lico u 0–0,46, bok zach. 0,46–0,76, bok wsch. 0,76–1,06 z 1,06 m."""
    (a, b), r, W = KT, .014, 1.06; h = YK1 - YT + .012; k = lin(0, np.pi / 4, 4)
    luk = lambda sx, od: [((a if sx < 0 else b) - sx * r + sx * r * np.sin(q), YT + r - r * np.cos(q)) for q in od]      # od lica (0) do połowy naroża (45°)
    lico = np.array(luk(-1, k[::-1]) + [(x, YT) for x in lin(a + .04, b - .04, 9)] + luk(1, k)); zach = np.array(luk(-1, np.pi / 2 - k[::-1])[::1] + [(a, y) for y in lin(YT + .05, YK1 + .012, 4)]); wsch = np.array(luk(1, np.pi / 2 - k[::-1]) + [(b, y) for y in lin(YT + .05, YK1 + .012, 4)])
    z = lin(P0, SU + .01, 30)[:, None]
    for L, u, na, zd in ((lico, (lico[:, 0] - a) / W, (0, -1, 0), 0), (zach, (.46 + zach[:, 1] - YT) / W, (-1, 0, 0), 0), (wsch, (W - wsch[:, 1] + YT) / W, (1, 0, 0), 0)):
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]; e = np.clip(np.minimum(s, s[-1] - s) / .10, 0, 1); d = .005 * e * 2 * szum2(s * 2.6 + (.7 if na[0] else 0), z * 2.6, 8, 1.6, 3)
        P = np.stack([L[:, 0] + na[0] * d, L[:, 1] + na[1] * d, np.broadcast_to(z, d.shape)], -1); Z.siatka('trzon', P, uvs=np.stack([np.broadcast_to(u, d.shape), np.broadcast_to((z - P0) / 2.24, d.shape)], -1), na=na)
    Z.box('rdzen', (a + .03, YT + .03, P0), (b - .03, YK1 + .03, SU))
    for p, q in (((a - .018, YT - .018, P0), (b, YT, P0 + .095)), ((a - .018, YT - .018, P0), (a, YK1, P0 + .095))): Z.box('orzech', p, q, uv='drewno', faza=.006)
    # ręcznik, fartuch, gniazdko, rękawice na gwoździu
    zwis(Z, 'recznik', (2.47, YT - .035, 1.98), (2.66, YT - .035, 1.98), .74, 4, .018, .02, (60, 14), (0, -1, 0), .12, 2); [Z.rurka('rdza', [(x, YT, 1.99), (x, YT - .04, 1.975), (x, YT - .05, 1.99)], .003, 5) for x in (2.49, 2.64)]
    zwis(Z, 'zaslona_nieb', (a - .035, YT + .05, 2.10), (a - .035, YK1 - .06, 2.10), 1.45, 3, .016, 0, (70, 16), (-1, 0, 0), .25, 5)
    zwis(Z, 'sukno_ciemne', (2.735, YT - .025, 1.74), (2.765, YT - .025, 1.74), .27, 1, .010, .03, (14, 10), (0, -1, 0), -.6, 3); zwis(Z, 'sukno_ciemne', (2.765, YT - .030, 1.73), (2.79, YT - .030, 1.73), .21, 1, .010, .03, (14, 10), (0, -1, 0), -.6, 7); Z.rurka('rdza', [(2.763, YT, 1.755), (2.763, YT - .04, 1.745)], .003, 5)
    Z.box('plast_krem', (2.755, YT - .022, 1.30), (2.815, YT, 1.36), faza=.006); Z.toczony('plast_czarny', (2.785, YT - .022, 1.33), [(0, .001), (.018, .001), (.019, 0)], 18, Rx(90))


def kafle(Z, g, os, p, s, r, z0, z1, h=.131, l=.225, otw=(), od=0):
    """Rzędy kafli z przesunięciem o pół; os 0: płaszczyzna x = p, 1: y = p; s = zwrot na zewnątrz; otw = [(a, b, z0, z1)] wycięcia."""
    z, k = z0, od
    while z < z1 - .02:
        b = min(z + h, z1); a = r[0] - (l / 2 if k % 2 else 0)
        while a < r[1] - .01:
            czesci = [(max(a, r[0]) + .0022, min(a + l, r[1]) - .0022, z + .0022, b - .0022)]
            for o in otw:
                nowe = []
                for c in czesci:
                    if c[0] >= o[1] or c[1] <= o[0] or c[2] >= o[3] or c[3] <= o[2]: nowe.append(c); continue
                    d0, d1 = max(c[2], o[2]), min(c[3], o[3]); nowe += [(c[0], c[1], c[2], o[2]), (c[0], c[1], o[3], c[3]), (c[0], o[0], d0, d1), (o[1], c[1], d0, d1)]
                czesci = nowe
            q = g.uniform(-.0012, .0018)
            for c in czesci:
                if c[1] - c[0] < .012 or c[3] - c[2] < .008: continue
                lo, hi = [0, 0, c[2]], [0, 0, c[3]]; lo[os], hi[os] = min(p + s * q, p - s * .015), max(p + s * q, p - s * .015); lo[1 - os], hi[1 - os] = c[:2]; Z.box('kafel_bialy', lo, hi, faza=.0035)
            a += l
        z = b; k += 1


def piec(Z):
    g = np.random.default_rng(9); (x0, x1), y0, zt = PX, PY, PZ; zk = zt - .05; (f0, f1), (h0, h1) = FX, FZ; yk = y0 + .012
    # korpus z komorą paleniska; sadza wewnątrz
    for lo, hi in (((x0 + .012, yk, P0), (f0 - .004, YK1, zk)), ((f1 + .004, yk, P0), (x1 - .012, YK1, zk)), ((f0 - .004, yk, P0), (f1 + .004, YK1, h0 - .004)), ((f0 - .004, yk, h1 + .004), (f1 + .004, YK1, zk)), ((f0 - .004, y0 + FG, h0 - .004), (f1 + .004, YK1, h1 + .004))): Z.box('zaprawa', lo, hi)
    s0, Z.strefa = Z.strefa, 'palenisko'
    for lo, hi in (((f0 - .004, yk, h0), (f0, y0 + FG, h1)), ((f1, yk, h0), (f1 + .004, y0 + FG, h1)), ((f0, yk, h0 - .004), (f1, y0 + FG, h0)), ((f0, yk, h1), (f1, y0 + FG, h1 + .004)), ((f0, y0 + FG - .004, h0), (f1, y0 + FG, h1))): Z.box('sadza', lo, hi)
    for i in range(26): r = g.uniform(.010, .022); c = np.array([g.uniform(f0 + .02, f1 - .02), y0 + g.uniform(.07, FG - .03), h0 + r * .7 + .030 * g.random() ** 2]); Z.box('wegiel', c - (r, r * .8, r * .7), c + (r, r * .8, r * .7), R=rot(g.normal(size=3), g.uniform(0, 180)), faza=r * .3)
    Z.strefa = s0
    Z.box('orzech', (x0 - .02, y0 - .045, P0), (x1 + .02, YK1, P0 + .040), uv='drewno', faza=.006)
    ot = [(f0 - .020, f1 + .020, h0 - .020, h1 + .020)]; z0 = P0 + .040
    kafle(Z, g, 0, x0, -1, (y0, YT + .02), z0, zk, od=1); kafle(Z, g, 1, y0, -1, (x0, x1), z0, zk, otw=ot); kafle(Z, g, 0, x1, 1, (y0, YK1), z0, zk, od=1)
    # ścianka nad płytą i cerata z drewienkami
    ys, xs, zs = YK1 - .075, 3.56, zt + 5 * .131; Z.box('zaprawa', (x0, ys + .012, zt), (xs - .012, YK1 + .01, zs - .004)); kafle(Z, g, 1, ys, -1, (x0 + .004, xs), zt, zs, od=1); kafle(Z, g, 0, xs, 1, (ys, YK1), zt, zs)
    zawin(Z, 'cerata_gran', (x0 - .01, xs + .004), (ys - .004, YK1 + .01), zs + .004, .105, zao=.003, fala=.005, seed=4, n=60)
    for x, w, k in ((2.93, .10, 3), (3.06, .07, -4), (3.27, .13, 2), (3.45, .10, 5)): Z.box('drewno_jasne2', (x - w / 2, ys + .016, zs + .006), (x + w / 2, ys + .054, zs + .030), R=Rz(k), uv='drewno', faza=.005)
    # rama i płyta z fajerkami
    for lo, hi in (((x0, y0 - .012, zk), (x1 + .010, y0 + .075, zt)), ((x0 - .012, y0 - .012, zk), (x0 + .045, YT - .004, zt)), ((x0 + .012, YT - .05, zk), (x0 + .045, ys, zt)), ((x1 - .035, y0 + .07, zk), (x1 + .010, YK1, zt))): Z.box('plyta_rama', lo, hi, faza=.005)
    for a, b in ((x0 + .047, 3.235), (3.239, x1 - .037)): Z.box('plyta_kuchni', (a, y0 + .077, zt - .02), (b, ys, zt - .002), faza=.002)
    # fajerki: krążek z rowkiem na pogrzebacz i trzy kręgi różnej szerokości, wszystkie w jednej płaszczyźnie; szczeliny SZCZ prześwitują, gdy się pali (web/ogien.js)
    for c in FAJ:
        Z.toczony('sadza', (*c, zt - .0018), [(SZCZ[-1] + .002, 0), (0, .0002)], 48)
        for a, b in zip((0, *SZCZ), (*SZCZ, SZCZ[-1] + .015)): i, o = a + .0017 * (a > 0), b - .0017 * (b < .12); Z.toczony('fajerka', (*c, zt - .002), [(i, 0), (i + .0012 * (a > 0), .006), (o - .0012 - .004 * (b > .12), .006), (o, 0)] if a else [(o, 0), (o - .0012, .006), (0, .006)][::-1], 48)
        Z.box('sadza', (c[0] - .0035, c[1] - .012, zt + .0035), (c[0] + .0035, c[1] + .012, zt + .0043))
    # piekarnik: rama i emaliowane drzwi z uchwytem
    a, b, c, d = 2.945, 3.325, .29, .705; Z.box('zeliwo', (a - .014, y0 - .010, c - .012), (b + .014, y0 + .01, d + .012), faza=.003); Z.box('zeliwo', (a, y0 - .040, c), (b, y0 - .008, d), faza=.004); Z.box('emalia', (a + .012, y0 - .047, c + .010), (b - .012, y0 - .030, d - .010), faza=.006)
    Z.rurka('plast_czarny', krzywa([(3.075, y0 - .045, .585), (3.075, y0 - .075, .583), (3.09, y0 - .092, .580), (3.135, y0 - .096, .578), (3.18, y0 - .092, .580), (3.195, y0 - .075, .583), (3.195, y0 - .045, .585)], 5), .0105, 10); [Z.rurka('zelazo', [(q, y0 - .030, z - .02), (q, y0 - .030, z + .02)], .008, 8, True) for q in (a - .004,) for z in (.36, .63)]
    # drążek wokół płyty
    zr, w = zt - .075, .055; Z.rurka('zeliwo', krzywa([(x0 + .03, y0 - .02, zr), (x0 + .05, y0 - w, zr), (3.2, y0 - w - .004, zr), (x1 - .02, y0 - w, zr), (x1 + w - .012, y0 - w + .016, zr), (x1 + w, y0 + .05, zr), (x1 + w, y0 + .26, zr), (x1 + .02, y0 + .30, zr)], 7), .0075, 8, True)
    for p, q in (((x0 + .16, y0, zr), (x0 + .16, y0 - w, zr)), ((x1 - .12, y0, zr), (x1 - .12, y0 - w, zr)), ((x1, y0 + .18, zr), (x1 + w, y0 + .18, zr))): Z.rurka('rdza', [p, q], .006, 6)
    Z.box('rdza', (3.20, y0 - w - .014, zr - .012), (3.245, y0 - w + .010, zr + .012), faza=.004)
    # palenisko: rama i drzwiczki na zawiasach
    for lo, hi in (((f0 - .018, y0 - .010, h0 - .018), (f0, y0 + .02, h1 + .018)), ((f1, y0 - .010, h0 - .018), (f1 + .018, y0 + .02, h1 + .018)), ((f0, y0 - .010, h0 - .018), (f1, y0 + .02, h0)), ((f0, y0 - .010, h1), (f1, y0 + .02, h1 + .018))): Z.box('rdza', lo, hi, faza=.003)
    o = (f1 + .010, y0 - .018, .5 * (h0 + h1)); ya, yb = y0 - .026, y0 - .012; sr = .5 * (f0 + f1)
    with Z.ruchome('palenisko', o, 112, typ='piec', srodek=[sr, o[2], -(y0 - .02)], ogien=[f0, h0, -(y0 + FG), f1, h1, -y0], fajerki=[[x, zt + .004, -y, s] for (x, y), s in zip(FAJ, (1, .45))], szczeliny=list(SZCZ)):
        Z.box('drzwiczki', (f0 - .012, ya, h0 - .010), (f1 + .006, yb, h1 + .010), faza=.004); Z.box('drzwiczki', (f0 + .014, ya - .005, h0 + .018), (f1 - .020, ya + .002, h1 - .018), faza=.004); Z.box('sadza', (f0 - .008, yb, h0 - .006), (f1 + .002, yb + .002, h1 + .006))
        Z.toczony('drzwiczki', (sr, ya - .005, o[2]), [(.034, 0), (.030, .004), (.016, .005), (.012, .008), (0, .009)], 20, Rx(90)); Z.rurka('zelazo', [(f0 + .004, ya, o[2]), (f0 + .004, ya - .022, o[2]), (f0 - .002, ya - .030, o[2] - .022), (f0 - .002, ya - .030, o[2] - .042)], .0055, 8, True)
        for z in (h0 + .035, h1 - .035): Z.rurka('zelazo', [(o[0], o[1], z - .014), (o[0], o[1], z + .014)], .007, 8, True); Z.box('zelazo', (f1 - .05, ya - .004, z - .007), (o[0], ya + .002, z + .007), faza=.001)
    # na płycie: kuchenka elektryczna z przewodem, czajnik, garnek, patelnia, deseczka i okruchy
    c = np.array([3.04, 2.40, zt]); Z.toczony('emalia', c, [(0, 0), (.098, 0), (.106, .022), (.132, .032), (.134, .054), (.120, .058), (.10, .044), (0, .044)], 32); [model(Z, 'czajnik', q, m, c + (0, 0, .046), Rz(-115), .245) for q, m in (('korpus', 'czajnik'), ('pokrywka', 'czajnik_pokr'))]
    Z.rurka('plast_czarny', krzywa([(3.02, 2.290, zt + .014), (2.99, 2.24, zt + .008), (2.90, 2.20, zt + .008), (2.825, 2.19, zt - .004), (2.800, 2.24, zt - .10), (2.798, 2.36, zt - .155), (2.800, 2.50, zt - .08), (2.800, 2.592, zt + .10), (2.792, 2.602, 1.20), (2.785, 2.597, 1.33)], 7), .0042, 7); Z.toczony('plast_krem', (3.02, 2.304, zt + .014), [(0, 0), (.012, .002), (.013, .022), (.008, .028)], 12, Rx(90))
    [model(Z, 'garnek', q, 'garnek_pokr' if q == 'pokrywka' else 'garnek', (3.40, 2.70, zt), Rz(20), 1.24) for q in ('korpus', 'ucha', 'pokrywka')]
    Z.box('deski', (2.862, 2.50, zt), (2.955, 2.70, zt + .024), R=Rz(-14), uv='drewno', faza=.004); Z.box('drewno_jasne2', (2.868, 2.52, zt + .024), (2.945, 2.68, zt + .042), R=Rz(-20), uv='drewno', faza=.004)
    for _ in range(70): r = g.uniform(.0015, .006); p = np.array([2.87 + abs(g.normal(0, .07)), 2.36 + g.normal(0, .08), zt + r * .4]); Z.box('platki_wapno', p - (r, r * .8, r * .4), p + (r, r * .8, r * .4), R=Rz(g.uniform(0, 180)))
    # ciemna blacha wokół pieca z odgiętym brzegiem (kadry 59–61 s), wiadro z węglem, taboret
    x_, y_ = np.meshgrid(lin(2.33, 3.74, 56), lin(1.93, YT - .02, 28)); Z.siatka('blacha_ciemna', np.stack([x_ + .010 * szum2(y_ * 5, 0 * y_, 3), y_, P0 + .006 + .006 * szum2(x_ * 4, y_ * 5, 12, 1, 3) + .030 * np.clip((1.99 - y_) / .06, 0, 1) ** 2 * np.clip(szum2(x_ * 3, 0 * x_, 5) * 3 + .3, 0, 1)], -1), na=(0, 0, 1))
    c = np.array([3.62, 1.90, P0 + .012]); model(Z, 'wiadro_rdza', 'korpus', 'wiadro_rdza', c, Rz(40), 1.08); poducha(Z, 'wegiel', c + (0, 0, .165), .195, .195, .06, seed=4, zg=.03, p=.2)
    for _ in range(38): r = g.uniform(.010, .024); q, d = g.uniform(0, 6.28), .078 * g.random() ** .5; p = c + (d * np.cos(q), d * np.sin(q), .204 - d * .20); Z.box('wegiel', p - (r, r * .8, r * .7), p + (r, r * .8, r * .7), R=rot(g.normal(size=3), g.uniform(0, 180)), faza=r * .3)
    taboret(Z, (3.94, 2.13), 4)


def taboret(Z, c, kat, h=.46):
    R = Rz(kat); o = np.array([*c, P0]); bx = lambda m, lo, hi, **k: Z.box(m, o + lo, o + hi, R=R, o=o, uv='drewno', **k)
    for a in (-1, 1):
        for b in (-1, 1): bx('krem', (a * .14 - .018, b * .12 - .018, 0), (a * .14 + .018, b * .12 + .018, h - .025), faza=.004)
        bx('krem', (a * .14 - .010, -.12, h - .085), (a * .14 + .010, .12, h - .025)); bx('krem', (-.14, a * .12 - .010, h - .085), (.14, a * .12 + .010, h - .025)); bx('krem', (a * .14 - .009, -.12, .13), (a * .14 + .009, .12, .16), faza=.003)
    bx('orzech', (-.175, -.155, h - .025), (.175, .155, h), faza=.006)


def szafka_wiszaca(Z):
    """Kremowa szafka przy narożniku nad stolikiem: płyta, dolna półka z czterema szufladkami, górna półeczka z bokami (kadry 49–51 s)."""
    a, b, z0, z1 = 3.70, 4.385, 1.68, 2.15; y = YK1 - .008; Z.box('krem', (a, y - .016, z0), (b, y + .006, z1), faza=.003)
    s0, s1, g = a + .085, b + .012, .135; Z.box('krem', (s0, y - g, z0 + .008), (s1, y - .014, z0 + .118), faza=.004); Z.box('krem', (s0 - .006, y - g - .006, z0 + .112), (s1 + .002, y - .014, z0 + .124), faza=.003); [Z.box('ciemne', (s0 + .012, y - g - .0008, z0 + .016), (s1 - .012, y - g + .002, z0 + .110))]; w = (s1 - s0 - .028) / 4
    for i in range(4): p = s0 + .014 + w * i; Z.box('krem_kr' if i in (0, 3) else 'krem', (p + .003, y - g - .006, z0 + .019), (p + w - .003, y - g + .02, z0 + .107), uv='drewno', faza=.003); galka(Z, (p + w / 2, y - g - .006, z0 + .064), (0, -1, 0), r=.013, kat=(18, -8, 6, 0)[i])
    p0, p1, zp = a + .185, b - .055, z0 + .300; Z.box('krem', (p0, y - .115, zp), (p1, y - .014, zp + .014), faza=.003); luk = [(y - .014, zp + .10), (y - .014, zp)] + [(y - .115, zp), (y - .115, zp + .05)] + [(y - .115 + .05 * (1 - np.cos(q)), zp + .05 + .05 * np.sin(q)) for q in lin(.3, np.pi / 2, 5)]
    for q in (p0, p1 - .013): graniastoslup(Z, 'krem', luk, 0, q, q + .013)
    zd = z0 + .124; yy = y - .085; q = a + .165      # puszka w pasy, pudełko, biały kubek; wyżej dzbanek i szklanki
    for i, (m, h) in enumerate((('plast_zolty', .018), ('emalia', .024), ('plast_czarny', .020), ('plast_zolty', .010), ('plast_czarny', .018), ('emalia', .030), ('plast_zolty', .012))): zz = zd + (0, .018, .042, .062, .072, .090, .120)[i]; Z.toczony(m, (q, yy, zz), [(.034, 0), (.034, h)], 24)
    Z.toczony('plast_zolty', (q, yy, zd + .131), [(.035, 0), (.035, .006), (.030, .008), (0, .008)], 24); Z.box('pudelko_ziel', (q + .085, yy - .025, zd), (q + .140, yy + .025, zd + .075), R=Rz(-6)); Z.box('pudelko_nieb', (q + .085, yy - .025, zd + .075), (q + .140, yy + .025, zd + .135), R=Rz(-6)); kubek(Z, (q + .235, yy, zd), -20)
    c = (p0 + .075, y - .065, zp + .014); Z.toczony('wzor_nieb', c, [(0, .002), (.026, 0), (.030, .008), (.032, .05), (.029, .085), (.033, .108), (.030, .108), (.026, .085), (0, .08)], 26); Z.rurka('emalia', krzywa([(c[0] + .028, c[1], c[2] + .092), (c[0] + .052, c[1], c[2] + .090), (c[0] + .054, c[1], c[2] + .050), (c[0] + .030, c[1], c[2] + .026)], 5), .0042, 7)
    for x in (p1 - .115, p1 - .055): naczynie(Z, 'szyba', (x, y - .06, zp + .014), .022, .027, .085, boki=18)


def polka_z_haczykami(Z):
    """Kremowa półka na ścianie wschodniej na lewo od wejścia: dwie deski, ukośnie ścięte boki, listwa z trzema haczykami i ręcznik w kratę (kadry 38–40 s)."""
    a, b, z0, z1 = .34, .935, 1.655, 2.12; x = X1 - .006; Z.box('krem', (x - .014, a, z0), (x + .006, b, z1), faza=.003)
    for q in (a, b - .014): graniastoslup(Z, 'krem', [(x - .012, z0), (x - .045, z0), (x - .175, z0 + .20), (x - .175, z1), (x - .012, z1)], 1, q, q + .014)
    for z in (z0 + .20, z1 - .10): Z.box('krem', (x - .172, a + .014, z), (x - .012, b - .014, z + .014), faza=.003)
    for y in (a + .13, (a + b) / 2, b - .13): Z.toczony('zelazo', (x - .014, y, z0 + .085), [(.013, 0), (.012, .003), (.005, .004), (.005, .022), (.010, .026), (.011, .032), (0, .036)], 14, Ry(-90)); Z.rurka('zelazo', [(x - .015, y, z0 + .075), (x - .040, y, z0 + .060), (x - .046, y, z0 + .074)], .0035, 6)
    c = np.array([x - .045, (a + b) / 2, z0 + .085]); s, t = np.meshgrid(lin(-1, 1, 30), lin(0, 1, 26)); w = .012 + .10 * t ** .7; fa = np.sin(s * 9 + .8 * t) * .014 * np.minimum(1, 2 * t) + .02 * szum2(s * 2, t * 3, 6, 1, 3) * t
    Z.siatka('kratka', np.stack([np.minimum(c[0] + fa, x - .016), c[1] + w * s + .010 * t, c[2] - .62 * t - .05 * np.abs(s) * t], -1), uvs=np.stack([s * .55, t * 1.5], -1), na=(-1, 0, 0)); kubek(Z, (x - .09, a + .12, z0 + .214), 60); Z.toczony('chrom', (x - .09, b - .15, z0 + .214), [(0, 0), (.036, 0), (.038, .06), (.036, .062), (0, .064)], 20)


def pokrywki(Z):
    """Dwie pokrywki na białym wieszaku z pasków, ściana wschodnia przy narożniku (kadry 49–51 s)."""
    x, y = X1 - .010, 2.60; [Z.box('emalia', (x - .006, y + s * .042 - .010, 1.50), (x, y + s * .042 + .010, 2.20), R=Rx(s * 1.8), faza=.002) for s in (-1, 1)]; Z.box('emalia', (x - .010, y - .10, 1.485), (x, y + .10, 1.515), faza=.002); [Z.rurka('zelazo', [(x - .008, y + q, 1.505), (x - .030, y + q, 1.498), (x - .034, y + q, 1.510)], .0025, 5) for q in (-.06, 0, .06)]
    for z, r, m, d in ((1.925, .098, 'emalia', .012), (1.735, .112, 'aluminium', .018)):
        o = np.array([x - d, y, z]); R = Ry(-90 + 5); P = lambda q: np.array(q) @ R.T + o; Z.toczony(m, o, [(r, -.004), (r + .003, .001), (r - .004, .006), (r * .86, .009), (r * .82, .014), (r * .45, .024), (0, .028)], 34, R); Z.toczony(m, o, [(0, .002), (r, -.004)], 34, R)
        Z.rurka('plast_czarny', krzywa([P((.03, .03, .024)), P((.024, .024, .048)), P((0, 0, .054)), P((-.024, -.024, .048)), P((-.03, -.03, .024))], 4), .006, 8)
        if m == 'emalia': q = lin(0, 2 * np.pi, 41); Z.rurka('plast_czarny', np.array([P(((r + .001) * np.cos(i), (r + .001) * np.sin(i), 0)) for i in q]), .0028, 5)


def kredens(Z):
    """Kredens przy ścianie południowej (kadry 28–35 s): blat pod granatowoturkusowym linoleum podwiniętym w fałdki, boczne szafeczki, górne drzwi z fakturowanym szkłem w falistych ramach, drewniana niecka na wierzchu.
    Osiem drzwiczek otwiera się (nazwy kredens_<dol|bok|gora><nr>); rama frontu i drzwiczki mają światło na wierzchołkach."""
    x0, x1 = 2.62, 3.70; w = (x1 - x0) / 3; ya, yf, zb = YK0 + .015, .600, .835
    Z.box('ciemne', (x0 + .02, ya, P0), (x1 - .02, yf - .05, P0 + .06)); Z.box('krem', (x0, ya, P0 + .055), (x1, yf - .010, zb), faza=.003, bez=('+y',)); Z.box('krem', (x0, yf - .012, .688), (x1, yf + .004, .702), faza=.002)

    def skrzydlo(nazwa, a, b, y, z, lewy):      # zawias przy a (lewy) albo b, oś na licu y
        return Z.ruchome('kredens_' + nazwa, (a if lewy else b, y, 0), 92 if lewy else -92, typ='szafka', srodek=[(a + b) / 2, z, -y])

    def rama(xs, zs, y, gr=.012):      # listwy frontu między drzwiczkami, licem na y
        with _Strefa(Z, 'kredens'):
            for a, b in xs: Z.box('krem_w', (a, y - gr, zs[0][0]), (b, y, zs[-1][1]), krok=.07)
            for c, d in zs: Z.box('krem_w', (x0 + .004, y - gr - .0004, c), (x1 - .004, y - .0004, d), krok=.07)
    for i in range(3):
        a, b = x0 + w * i + (.004 if i == 0 else .016), x0 + w * (i + 1) - (.004 if i == 2 else .016); Z.box('krem', (a, yf - .010, .708), (b, yf + .012, zb - .012), faza=.006); galka(Z, ((a + b) / 2, yf + .012, .765), kat=(12, -10, 5)[i])
        with skrzydlo(f'dol{i}', a, b, yf + .012, .44, i != 2):
            Z.box('krem_w', (a, yf - .009, P0 + .065), (b, yf + .012, .682), faza=.006, krok=.07)
            if i != 1: q = b - .045 if i == 0 else a + .045; Z.toczony('zelazo', (q, yf + .012, .43), [(.010, 0), (.009, .003), (.004, .004), (.004, .016), (0, .017)], 14, Rx(-90)); Z.box('zelazo', (q - .002, yf + .026, .405), (q + .002, yf + .032, .438), R=Ry(20), faza=.001)
    rama([(x0 + .004, x0 + .022), (x0 + w - .012, x0 + w + .012), (x0 + 2 * w - .012, x0 + 2 * w + .012), (x1 - .022, x1 - .004)], [(P0 + .058, P0 + .080), (.670, zb - .002)], yf - .010)
    # blat: płyta, linoleum, zakład z fałdkami; od strony drzwi kawałek płyty goły
    xa, xb, yb = x0 - .018, x1 + .018, yf + .035; Z.box('orzech', (xa, ya, zb), (xb, yb, zb + .020), uv='drewno', faza=.004); zl = zb + .0215; n = 220; X, Y = np.meshgrid(lin(xa - .002, xb, n), lin(ya, yb - .004, 26))
    pom = .0035 * np.clip(szum2(X * 7, Y * 3, 4, 1, 3) - .05, 0, 1) * np.clip((Y - ya) / .1, 0, 1); Z.siatka('linoleum', np.stack([X, Y, zl + pom], -1), na=(0, 0, 1)); xk = xb - .115; Xs = lin(xa - .002, xk, n)
    dl = .030 + .012 * szum2(Xs * 6, 0 * Xs, 9, 1, 3) * 2 + .006 * np.sin(Xs * 190); q = np.array([(0, 0), (.004, .0012), (.0065, .004), (.0075, .009)]); t = lin(0, 1, 7)[1:]; Q = [(yb - .004 + a, np.full(n, zl - b)) for a, b in q] + [(yb + .0035 + (.0045 * np.sin(Xs * 190 + 2 * np.sin(Xs * 23)) + .004) * s, zl - .009 - dl * s) for s in t]
    Z.siatka('linoleum', np.stack([np.stack([Xs, np.broadcast_to(a, (n,)), b], -1) for a, b in Q]), na=(0, 1, 0)); Yb = lin(ya, yb + .003, 60); Z.siatka('linoleum', np.stack([np.stack([np.full(60, xa - .003 - .004 * s), Yb, zl - .001 - .034 * s + .004 * np.sin(Yb * 160) * s], -1) for s in lin(0, 1, 5)]), na=(-1, 0, 0))
    # szafeczki na blacie i plecy
    z0, z1, zn, yd, yg = zl, 1.235, 2.02, .455, .490; Z.box('krem', (x0, ya, z0), (x1, ya + .012, zn))
    for i, (a, b) in enumerate(((x0, x0 + .335), (x1 - .335, x1))):
        s, zd = 1 - 2 * i, z0 + .028; Z.box('krem', (a, ya, z0 + .004), (b, yd - .016, z1), faza=.003, bez=('+y',))
        with _Strefa(Z, 'kredens'): [Z.box('krem_w', p, q, krok=.07) for p, q in (((a + .003, yd - .028, z0 + .007), (a + .018, yd - .0164, z1 - .003)), ((b - .018, yd - .028, z0 + .007), (b - .003, yd - .0164, z1 - .003)), ((a + .003, yd - .028, z0 + .007), (b - .003, yd - .0160, zd + .008)), ((a + .003, yd - .028, z1 - .020), (b - .003, yd - .0160, z1 - .003)))]
        with skrzydlo(f'bok{i}', a + .004, b - .004, yd, 1.05, s > 0): Z.box('krem_w', (a + .004, yd - .0155, zd), (b - .004, yd, z1 - .004), faza=.006, krok=.07); galka(Z, (b - .040 if s > 0 else a + .040, yd, 1.07), kat=-9 * s, mat='krem_w')
    # nadstawka
    Z.box('krem', (x0, ya, z1), (x1, yg - .016, z1 + .018), faza=.003); [Z.box('krem', (a, ya, z1), (a + .018, yg - .016, zn)) for a in (x0, x1 - .018)]; Z.box('krem', (x0 - .010, ya, zn), (x1 + .010, yg + .014, zn + .022), faza=.005)
    rama([(x0 + w - .012, x0 + w + .012), (x0 + 2 * w - .012, x0 + 2 * w + .012)], [(z1 + .0185, z1 + .024), (zn - .014, zn - .0005)], yg - .0185)
    for i in range(3):
        a, b = x0 + w * i + (.003 if i == 0 else .010), x0 + w * (i + 1) - (.003 if i == 2 else .010); p, r = z1 + .006, zn - .004; o0, o1 = p + .078, r - .062; t = np.r_[p, lin(o0, o1, 22), r]; f = np.clip((t - o0) / (o1 - o0), 0, 1); k = .050 + .017 * np.sin(np.pi * f) ** 1.3
        with skrzydlo(f'gora{i}', a, b, yg, 1.62, i == 0):
            for s, e in ((1, a), (-1, b)):
                kr = np.stack([np.full_like(t, e), e + s * k]); [Z.siatka('krem_w', np.stack([np.stack([c, np.full_like(t, y), t], -1) for c in kr]), na=(0, n, 0)) for y, n in ((yg, 1), (yg - .018, -1))]; Z.siatka('krem_w', np.stack([np.stack([kr[1], np.full_like(t, y), t], -1) for y in (yg, yg - .018)]), na=(s, 0, 0)); Z.siatka('krem_w', np.stack([np.stack([np.full_like(t, e), np.full_like(t, y), t], -1) for y in (yg, yg - .018)]), na=(-s, 0, 0))
            [Z.box('krem_w', (a + .050, yg - .018, c), (b - .050, yg, d), krok=.07) for c, d in ((p, o0), (o1, r))]; [plat(Z, 'szklo_fakt_w', (b - .03, yg - y, o0 - .01), (-1, 0, 0), (0, 0, 1), b - a - .06, o1 - o0 + .02, (0, n, 0), n=(5, 9)) for y, n in ((.008, 1), (.012, -1))]; galka(Z, (b - .026 if i == 0 else a + .026, yg, 1.60), kat=(10, -14, 7)[i], mat='krem_w')
    zawartosc_kredensu(Z, x0, w, ya, yf, yd, yg, z0, z1, zn)
    # niecka: wydłużona, z prostymi uchwytami
    for s, k in ((1, 1.), (-1, .90)):
        u, v = np.meshgrid(lin(-1, 1, 30), lin(0, np.pi, 18)); kz = (1 - np.abs(u) ** 5) ** .5; Zz = zn + .145 - .120 * np.sin(v) ** .8 * kz * k; Z.siatka('deski', np.stack([3.14 + .40 * u * k, .31 + .125 * np.cos(v) * (1 - .10 * u * u) * k, Zz], -1), uvs=np.stack([u * .4 / 1.7, v * .1], -1), na=(0, -s, -s * .3) if 0 else None, odwroc=s < 0)
    Z.box('deski', (2.70, .20, zn + .022), (3.58, .42, zn + .030), uv='drewno')
    # na blacie: talerz, słój dnem do góry, patera z papierami, zielona teczka z czerwoną gumką; papier, karafka i szklanka odsunięte sprzed szafeczek, żeby drzwiczki miały miejsce
    with _Strefa(Z, 'kredens'):
        Z.toczony('papier', (x0 + .62, .235, zl + .058), [(.021, 0), (.056, 0), (.056, .10), (.021, .10), (.021, 0)], 26, Rz(35) @ Rx(-90)); Z.toczony('szyba_w', (x0 + .555, .245, zl), [(0, .002), (.026, 0), (.030, .008), (.016, .022), (.040, .052), (.052, .085), (.040, .115), (.015, .135), (.012, .185), (.018, .20)], 28); naczynie(Z, 'szyba_w', (x0 + .568, .602, zl), .022, .027, .085, boki=18)
    Z.toczony('emalia', (x0 + .45, .49, zl), [(0, .003), (.06, .001), (.075, .010), (.118, .022), (.120, .025), (.074, .015), (0, .008)], 36); Z.toczony('szyba', (x0 + .44, .33, zl), [(.040, 0), (.042, .02), (.052, .03), (.052, .125), (.044, .138), (0, .140)], 26)
    c = np.array([x0 + .665, .46, zl]); Z.toczony('szyba', c, [(0, .004), (.045, .001), (.047, .006), (.012, .018), (.012, .075), (.05, .088), (.115, .110), (.118, .114), (.05, .096), (0, .090)], 30); [Z.box('papier', c + (-.10, -.07, .112 + .007 * i), c + (.10, .07, .117 + .007 * i), R=Rz((12, -18, 30)[i]), faza=.002) for i in range(3)]
    Z.box('teczka', (x1 - .37, .34, zl + .002), (x1 - .17, .625, zl + .022), R=Rz(9), faza=.004); u = lin(-1, 1, 17); Z.siatka('plast_czerw', np.stack([np.stack([x1 - .295 + (.050 - e * .9) * u, .638 + .010 * np.cos(u * 3) + 0 * u, zl + .012 - (.078 - e) * (1 - np.abs(u) ** 3)], -1) for e in (0, .026)]), na=(0, 1, 0))


def zawartosc_kredensu(Z, x0, w, ya, yf, yd, yg, z0, z1, zn):
    """Komory za drzwiczkami i zwykłe kuchenne naczynia w środku (na nagraniu szafki są zamknięte, więc układ jest zmyślony)."""
    talerz = lambda m, x, y, z, r=.115, n=1: [Z.toczony(m, (x, y, z + .007 * i), [(0, .003), (r * .55, .001), (r * .66, .008), (r, .020), (r + .002, .023), (r * .64, .013), (0, .007)], 30) for i in range(n)]
    sloj = lambda x, y, z, h=.15, r=.045, zakr='aluminium': (Z.toczony('szyba_w', (x, y, z), [(0, .003), (r - .004, 0), (r, .006), (r, h * .78), (r * .78, h * .88), (r * .78, h)], 24), Z.toczony(zakr, (x, y, z + h - .012), [(r * .82, 0), (r * .84, .014), (r * .80, .017), (0, .017)], 24))
    y0 = ya + .016; g = .010; kom = lambda n, a, b, c, d, y, polki, lico, e: komora(Z, 'kredens_' + n, 'krem_w', (a, y0, c), (b, y, d), '+y', polki, opaska=(lico, e))
    cx = [(x0 + w * i + g, x0 + w * (i + 1) - g) for i in range(3)]; zd, zg = P0 + .070, .676
    with kom('dol0', *cx[0], zd, zg, yf - .022, (.44,), yf - .0097, .010):
        x = sum(cx[0]) / 2; naczynie(Z, 'emalia_nieb', (x - .05, .36, zd), .095, .105, .13); Z.toczony('emalia_nieb', (x - .05, .36, zd + .131), [(.108, 0), (.10, .010), (.03, .022), (.012, .024), (.014, .040), (0, .043)], 28); naczynie(Z, 'emalia_czerw', (x + .09, .47, zd), .050, .056, .085); naczynie(Z, 'aluminium', (x - .06, .34, .44), .085, .090, .10); naczynie(Z, 'aluminium', (x + .09, .42, .44), .055, .060, .075); talerz('emalia', x - .06, .34, .541, .10, 1)
    with kom('dol1', *cx[1], zd, zg, yf - .022, (.44,), yf - .0097, .010):
        x = sum(cx[1]) / 2; [sloj(x - .10 + .10 * i, .44 - .05 * (i % 2), zd, .19 - .02 * i, .046) for i in range(3)]; [sloj(x - .06 + .11 * i, .28, zd, .16, .046) for i in range(2)]; naczynie(Z, 'plast_czerw', (x - .02, .38, .44), .09, .13, .085, boki=32); naczynie(Z, 'wzor_nieb', (x - .02, .38, .455), .06, .10, .085, boki=32)
    with kom('dol2', *cx[2], zd, zg, yf - .022, (.44,), yf - .0097, .010):
        x = sum(cx[2]) / 2; naczynie(Z, 'zeliwo', (x - .01, .38, zd), .10, .125, .075, boki=32); Z.rurka('zeliwo', [(x + .105, .40, zd + .066), (x + .125, .50, zd + .075)], .009, 8, True); poducha(Z, 'recznik', (x - .03, .36, .475), .24, .28, .06, None, 14, .02, 4); poducha(Z, 'sukno_nieb', (x - .02, .37, .535), .22, .26, .05, None, 14, .02, 6)
    for i, (a, b) in enumerate(((x0 + .008, x0 + .327), (x0 + 3 * w - .327, x0 + 3 * w - .008))):
        with kom(f'bok{i}', a, b, z0 + .030, z1 - .012, yd - .028, (1.055,), yd - .0158, .008):
            x = (a + b) / 2; zp = z0 + .030
            if i == 0: [(Z.box(m, (x + d - .032, .27 + e, zp), (x + d + .032, .27 + e + .045, zp + h), R=Rz(r), faza=.002)) for m, d, e, h, r in (('pudelko_ziel', -.09, .07, .13, 6), ('pudelko_nieb', -.01, .09, .11, -4), ('papier', .075, .06, .14, 9))]; sloj(x - .08, .34, 1.055, .11, .034); sloj(x + .0, .32, 1.055, .11, .034, 'plast_czerw'); sloj(x + .08, .35, 1.055, .11, .034)
            else: naczynie(Z, 'aluminium', (x - .06, .32, zp), .052, .052, .12); Z.toczony('aluminium', (x - .06, .32, zp + .12), [(.055, 0), (.054, .012), (.012, .020), (.014, .032), (0, .034)], 24); naczynie(Z, 'emalia', (x + .07, .33, zp), .040, .044, .075); [naczynie(Z, 'szyba_w', (x - .09 + .062 * q, .31 + .04 * (q % 2), 1.055), .020, .026, .09, boki=16) for q in range(4)]
    p1, p2, zq = 1.50, 1.765, z1 + .024; cx[0], cx[2] = (x0 + .022, cx[0][1]), (cx[2][0], x0 + 3 * w - .022)      # skrajne ścianki nadstawki mają 18 mm
    for i in range(3):
        with kom(f'gora{i}', *cx[i], zq, zn - .003, yg - .032, (p1, p2), yg - .0183 - .0004 * i, .020):
            x = sum(cx[i]) / 2
            if i == 0: talerz('emalia', x - .02, .30, zq, .122, 7); talerz('wzor_nieb', x - .01, .30, p1, .098, 5); [naczynie(Z, 'szyba_w', (x - .10 + .068 * q, .28 + .05 * (q % 2), p2), .024, .031, .115, boki=18) for q in range(4)]
            elif i == 1: naczynie(Z, 'emalia', (x - .02, .30, zq), .075, .125, .10, boki=34); [naczynie(Z, 'wzor_nieb', (x - .09 + .09 * q, .33 - .04 * (q % 2), p1), .028, .040, .070, boki=24) for q in range(3)]; [talerz('emalia', x - .09 + .09 * q, .33 - .04 * (q % 2), p1 - .001, .062) for q in range(3)]; Z.toczony('wzor_nieb', (x - .01, .30, p2), [(0, .002), (.050, 0), (.082, .035), (.088, .070), (.066, .110), (.050, .122), (.046, .128), (.014, .140), (.014, .152), (0, .156)], 30)
            else: [Z.toczony('szyba_w', (x - .08 + .08 * q, .30 + .04 * (q % 2), zq), [(.030, .002), (.030, .004), (.004, .008), (.004, .060), (.022, .075), (.028, .11), (.024, .14)], 18) for q in range(3)]; talerz('wzor_nieb', x, .30, p1, .115, 4); naczynie(Z, 'emalia_jasnonieb', (x - .05, .30, p2), .060, .068, .11, boki=28); sloj(x + .08, .32, p2, .15, .042)


def szafka_narozna(Z):
    """Niska szafka między kredensem a wejściem: miska, ciemny kocioł, czerwona miska (kadr 43,6 s)."""
    Z.box('krem', (3.92, YK0 + .02, P0 + .05), (X1 - .01, .74, .76), faza=.004); Z.box('cerata', (3.89, YK0 + .01, .76), (X1 - .005, .77, .785), faza=.004); [Z.box('krem', (3.905, a, P0 + .09), (3.922, b, .73), faza=.005) for a, b in ((.22, .47), (.48, .73))]; [galka(Z, (3.905, y, .50), (-1, 0, 0)) for y in (.44, .51)]
    model(Z, 'misa', 'korpus', 'misa', (4.10, .56, .786), Rz(70), .36); naczynie(Z, 'emalia_czerw', (4.29, .31, .786), .08, .125, .10); Z.toczony('zeliwo', (4.05, .29, .786), [(0, 0), (.07, 0), (.085, .02), (.085, .10), (.075, .115), (.080, .120), (.070, .122), (0, .125)], 24)


def buduj(Z):
    trzon(Z); piec(Z); szafka_wiszaca(Z); polka_z_haczykami(Z); pokrywki(Z); kredens(Z); szafka_narozna(Z)
