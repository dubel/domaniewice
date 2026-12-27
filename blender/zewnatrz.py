"""Zewnętrze domu: ściany z desek wg ortofoto, okna, dach, komin, przybudówka, drabiny, drzwi."""
import json, os

import numpy as np

import bryla as B
from lib import ROOT, fbm1, rot, szum2

L, D, T, XA = B.L, B.D, B.T, B.XA
Fy = lambda c: 7.95 - c / 300          # kolumna ortofoto frontu → y
Fz = lambda r: 2.45 - r / 300          # wiersz → z
Sx = lambda c: -.45 + c / 300          # ortofoto szczytu
Sz = lambda r: 4.25 - r / 300
Ty = lambda c: -.30 + c / 300          # ortofoto tyłu
Tz = lambda r: 1.75 - r / 300

# okna frontu w pikselach ortofoto: opaska(c0,c1,r0,r1), rama, górna szyba, lewa, prawa (kolumny rosną ku płd.)
OKNA = {
    'W1': dict(op=(428, 740, 88, 535), ra=(455, 712, 118, 505), g=(470, 697, 132, 231), l=(480, 566, 270, 492), p=(602, 698, 265, 492)),
    'W2': dict(op=(1062, 1380, 78, 522), ra=(1088, 1353, 106, 492), g=(1105, 1336, 118, 221), l=(1111, 1204, 258, 481), p=(1236, 1338, 254, 481)),
    'W3': dict(op=(1700, 2015, 70, 510), ra=(1722, 2000, 92, 482), g=(1736, 1960, 105, 211), l=(1741, 1838, 246, 464), p=(1869, 1985, 242, 468)),
}
LATKI = [(100, 135), (400, 450), (722, 775), (1050, 1098), (1364, 1420), (1680, 1735), (2012, 2045), (2352, 2384)]
SZWY = {  # szwy desek pod/między oknami z ortofoto; góra uzupełniana co ~0,18 m
    0: [.09, .24, .41, .55, .69, .78, 1.05, 1.19, 1.32, 1.43, 1.53, 1.72, 1.90, 2.08, 2.24], 1: [.02, .15, .31, .46, .67], 2: [.06, .18, .31, .60, .83, .96, 1.08, 1.21, 1.34, 1.47, 1.58, 1.76, 1.93, 2.10, 2.24],
    3: [.07, .20, .32, .42, .55, .64], 4: [.08, .22, .39, .53, .68, .82, 1.0, 1.17, 1.33, 1.5, 1.68, 1.85, 2.02, 2.2], 5: [.09, .17, .30, .37, .54, .65], 6: [.09, .23, .33, .48, .64, .80, .96, 1.14, 1.3, 1.48, 1.66, 1.84, 2.02, 2.2]}


def pr(r): return dict(y0=Fy(r[1]), y1=Fy(r[0]), z0=Fz(r[3]), z1=Fz(r[2]))


def rdzen_z_otworami(Z, mat, x0, x1, y0, y1, z0, z1, otw, wsch=False):
    """Ściana x0..x1 z prostokątnymi otworami (y0,y1,z0,z1), z klocków. Otwór o 12 mm większy, żeby rdzeń nie leżał w jednej płaszczyźnie z ościeżnicą."""
    otw = [(a - .012, b + .012, c - .012, d + .012) for a, b, c, d in otw]
    ys = sorted({y0, y1, *[o[0] for o in otw], *[o[1] for o in otw]})
    for a, b in zip(ys, ys[1:]):
        o = [q for q in otw if q[0] <= a + 1e-6 and q[1] >= b - 1e-6]; z = z0
        for q in sorted(o, key=lambda q: q[2]):
            if q[2] > z: Z.box(mat, (x0, a, z), (x1, b, q[2]))
            z = q[3]
        if z < z1: Z.box(mat, (x0, a, z), (x1, b, z1))


def front(Z):
    g = np.random.default_rng(11); otw = [(*[pr(w['ra'])[k] for k in ('y0', 'y1', 'z0', 'z1')],) for w in OKNA.values()]
    rdzen_z_otworami(Z, 'rdzen', 0, T, 0.0, L, -.02, 2.36, otw)
    for i in range(7):   # panele desek między łątkami; x<0 to na zewnątrz
        y0, y1 = Fy(LATKI[i + 1][0]), Fy(LATKI[i][1]); okno = {1: 'W1', 3: 'W2', 5: 'W3'}.get(i); szwy = [-.03, *SZWY[i], 2.36]
        gora = pr(OKNA[okno]['op'])['z0'] + .02 if okno else 9
        for a, b in zip(szwy, szwy[1:]):
            if a >= gora - .02: break
            b = min(b, gora); w = .026 + g.uniform(-.004, .010); p = g.uniform(-.003, .004, 2); s = g.uniform(.002, .006)
            Z.box('orto_front', (-w, y0 + s, a + .004), (.0, y1 - s, b - .004), uv='orto:front', faza=.006, bez=('+x',), warp=lambda P, p=p, y0=y0, y1=y1: P + np.stack([(P[:, 0] < -.01) * -1.0 * (p[0] + (p[1] - p[0]) * (P[:, 1] - y0) / (y1 - y0)), P[:, 0] * 0, P[:, 0] * 0], 1))
        if okno: Z.box('orto_front', (-.030, y0, pr(OKNA[okno]['op'])['z1'] - .01), (0, y1, 2.38), uv='orto:front', bez=('+x',))
    for k, (c0, c1) in enumerate(LATKI):
        Z.box('orto_front', (-.042 - .006 * (k % 2), Fy(c1), -.03), (0, Fy(c0), 2.38), uv='orto:front', faza=.008, bez=('+x',))
    # końce bali przy narożniku płn. (nierówne)
    for i, z in enumerate(np.arange(0, 2.3, .19)): Z.box('deski', (-.02, L - .02, z + .005), (T + .05, L + .02 + g.uniform(.0, .13), z + .18), uv='drewno', faza=.02)      # bez ortofoto: za narożnikiem ma już trawę i niebo
    # podwalina: dwie zakładkowo łączone belki, lekko opadające ku płn.
    dz = lambda y: np.interp(y, [0, 3.5, 7.6], [.02, 0, -.055])
    for y0, y1, xw in ((-.05, 2.72, .075), (2.70, 5.12, .085), (5.10, L + .06, .07)):
        n = 14; ys = np.linspace(y0, y1, n); prof = [(-xw * .55, -.165), (-xw * .95, -.12), (-xw, -.05), (-xw * .85, .03), (-xw * .4, .06), (0, .062)]
        P = np.array([[(px * (1 + .16 * fbm1(y * 1.7 + 3 * k, 5)), y, pz * (1 + .1 * fbm1(y * 2 + k, 9)) + dz(y)) for y in ys] for k, (px, pz) in enumerate(prof)]); Z.siatka('orto_front', P, uv='orto:front', na=(-1, 0, 0))
        for yk, s in ((y0, 1), (y1, -1)): Z.faces('orto_front', [np.array([(q[0], yk, q[1] + dz(yk)) for q in prof[:4]])[::s]], uv='orto:front')
    # kamienny cokół
    ys = np.linspace(-.08, L + .1, 150); zt = np.linspace(0, 1, 9)
    P = np.array([[(-.02 - .05 * np.sin(np.pi * t) ** .5 * (1 + 1.2 * abs(np.sin(y * 7.3 + np.sin(y * 3)))) + .05 * szum2(y, t, 3, 4), y, (dz(y) - .13) * (1 - t) + (float(B.grunt(0, y)) - .12) * t) for y in ys] for t in zt]); Z.siatka('orto_front', P[::-1], uv='orto:front', na=(-1, 0, 0))


def okno(Z, n):
    w = OKNA[n]; o, r = pr(w['op']), pr(w['ra']); u = 'orto:front'; m = 'orto_front'; f = .007
    gz, gl, gp = pr(w['g']), pr(w['l']), pr(w['p']); par = r['z0'] + .0
    # opaska: nadproże, boki, podokiennik
    Z.box(m, (-.060, o['y0'] - .01, r['z1']), (-.02, o['y1'] + .01, o['z1']), uv=u, faza=f); Z.box(m, (-.075, o['y0'] - .02, o['z1'] - .012), (-.02, o['y1'] + .02, o['z1'] + .018), uv=u, faza=f)
    for a, b in ((o['y0'], r['y0']), (r['y1'], o['y1'])): Z.box(m, (-.055, a, r['z0']), (-.02, b, r['z1']), uv=u, faza=f)
    Z.box(m, (-.095, o['y0'] - .01, o['z0']), (-.0, o['y1'] + .01, r['z0'] + .012), uv=u, faza=.01)
    # ościeżnica: ramka wokół, głębsza niż opaska
    def ram(q0, q1, y0, y1, z0, z1):   # od izby biała farba, bo ortofoto elewacji jest tylko z zewnątrz
        Z.box(m, (q0, y0, z0), (q1 - .012, y1, z1), uv=u, faza=.004, bez=('+x',)); Z.box('drzwi_biale', (q1 - .012, y0, z0), (q1, y1, z1), uv='drewno', faza=.004, bez=('-x',))
    x0, x1 = -.030, .055
    ram(x0, x1, r['y0'], gz['y0'], gz['z0'], r['z1']); ram(x0, x1, gz['y1'], r['y1'], gz['z0'], r['z1']); ram(x0, x1, gz['y0'], gz['y1'], gz['z1'], r['z1'])
    ram(-.048, x1, r['y0'], r['y1'], gl['z1'] + .045, gz['z0'])                                   # ślemię
    ms = (gl['y0'] + gp['y1']) / 2; zt = gl['z1'] + .045
    Z.box('szyba', (-.004, gz['y0'] - .004, gz['z0'] - .004), (-.001, gz['y1'] + .004, gz['z1'] + .004), bez=('+y', '-y', '+z', '-z'))
    for i, (q, a, b, kat) in enumerate(((gl, ms + .004, r['y1'], -100), (gp, r['y0'], ms - .004, 100))):                     # skrzydła, otwierane na zewnątrz
        with Z.ruchome(f'okno_{n}_{"lp"[i]}', (x0 - .004, b if i == 0 else a, r['z0']), kat, typ='okno', srodek=[-.0, (r['z0'] + zt) / 2, -(a + b) / 2], para=f'okno_{n}'):
            ram(x0 - .004, .03, a, q['y0'], r['z0'], zt); ram(x0 - .004, .03, q['y1'], b, r['z0'], zt); ram(x0 - .004, .03, q['y0'], q['y1'], q['z1'], zt); ram(x0 - .004, .03, q['y0'], q['y1'], r['z0'], q['z0'])
            if i == 0: Z.box(m, (-.046, ms - .018, r['z0'] + .01), (-.034, ms + .018, zt), uv=u, faza=.004)            # listwa przymykowa
            Z.box('szyba', (-.004, q['y0'] - .004, q['z0'] - .004), (-.001, q['y1'] + .004, q['z1'] + .004), bez=('+y', '-y', '+z', '-z'))


BALE = json.load(open(os.path.join(ROOT, 'narzedzia', 'bale_wejscia.json')))    # szpary między balami odczytane z klatek


def szczyt(Z):
    g = np.random.default_rng(21); u = 'orto:szczyt'; m = 'orto_szczyt'; dt = lambda x: float(np.interp(x, [B.XK], [0]))
    def spod(x):   # spód dachu nad szczytem
        a = B.dach_front(0.0, np.clip((x + .24) / (B.XK + .24), 0, 1))[2] if x < B.XK else B.dach_tyl(0.0, np.clip((x - B.XK) / (B.okap_tyl_x(0.0) - B.XK), 0, 1))[2]
        return float(a) - .07
    Z.box('rdzen', (0, 0, -.02), (D, T, 2.16)); xs = np.linspace(0, D, 24)
    for a, b in zip(xs, xs[1:]): Z.faces('rdzen', [np.array([(a, T, 2.1), (b, T, 2.1), (b, T, spod(b)), (a, T, spod(a))])[::-1], np.array([(a, .004, 2.1), (b, .004, 2.1), (b, .004, spod(b)), (a, .004, spod(a))])])
    P = [(.16, .72), (.90, 2.44), (2.58, 4.42)]
    for x0, x1 in P[:2]:
        z = -.02
        while z < 2.12:
            h = g.uniform(.14, .21); b = min(z + h, 2.14); w = .026 + g.uniform(-.004, .012); Z.box(m, (x0, -w, z + .004), (x1, 0, b - .004), uv=u, faza=.006, bez=('+y',)); z = b
    uw, mw = 'orto:wejscie', 'orto_wejscie'; x0, x1 = P[2]; xc = (x0 + x1) / 2                       # od słupa x = 2,5 w prawo ostra tekstura z bliska; bale leżą na szparach widocznych na niej
    for (a0, a1), (b0, b1) in zip(BALE['lewe'], BALE['lewe'][1:]):
        z0, z1 = (a0 + a1) / 2, (b0 + b1) / 2; k = ((a1 - a0) + (b1 - b0)) / 3.0; w = .026 + g.uniform(-.004, .012); Z.box(mw, (x0, -w, z0 + .003), (x1, 0, z1 - .003), uv=uw, faza=.006, bez=('+y',), R=rot((0, 1, 0), -np.degrees(np.arctan(k))), o=(xc, 0, (z0 + z1) / 2))
    for a, b, mm, uu in ((-.02, .16, m, u), (2.44, 2.58, mw, uw), (4.42, 4.60, mw, uw)): Z.box(mm, (a, -.045, -.03), (b, 0, 2.14), uv=uu, faza=.008, bez=('+y',))
    Z.box(m, (.72, -.020, -.16), (.90, 0, 2.14), uv=u, bez=('+y',))                                # pas papy w złączu
    Z.box(m, (-.03, -.055, 2.12), (D + .02, .0, 2.19), uv=u, faza=.01)                               # belka oczepowa
    x = .02
    while x < D - .01:                                                                               # pionowe deski szczytu
        b = min(x + g.uniform(.13, .20), D); xm = (x + b) / 2; w = .020 + g.uniform(0, .012)
        q = np.array([(x + .003, 0, 2.18), (b - .003, 0, 2.18), (b - .003, 0, spod(b)), (x + .003, 0, spod(x))]); F = q - (0, w, 0); Z.faces(m, [F], uv=u)
        Z.faces(m, [np.array([F[1], q[1], q[2], F[2]]), np.array([q[0], F[0], F[3], q[3]])], uv=u); x = b
    # drzwiczki na strych
    Z.box(m, (Sx(690), -.05, 2.20), (Sx(880), -.03, Sz(258)), uv=u, faza=.004); Z.box('rdza', (Sx(866), -.058, Sz(328)), (Sx(896), -.05, Sz(312)), faza=.002)
    # podwalina i cokół
    xs = np.linspace(-.06, D + .02, 26); prof = [(-.045, -.175), (-.075, -.13), (-.082, -.06), (-.07, .015), (-.03, .045), (0, .047)]; dz = lambda x: .012 * np.sin(x * 1.9)
    for mm, uu, xp, xk in ((m, u, np.linspace(-.06, 2.5, 15), np.linspace(-.1, 2.5, 38)), (mw, uw, np.linspace(2.5, D + .02, 13), np.linspace(2.5, XA + .05, 73))):
        Z.siatka(mm, np.array([[(x, py * (1 + .2 * fbm1(x * 1.5 + k, 3)), pz + dz(x)) for x in xp] for k, (py, pz) in enumerate(prof)]), uv=uu, na=(0, -1, 0))
        Z.siatka(mm, np.array([[(x, -.02 - .06 * np.sin(np.pi * t) ** .5 * (1 + abs(np.sin(x * 4.1 + np.sin(x * 2)))) + .05 * szum2(x, t, 4, 4), -.14 * (1 - t) + (float(B.grunt(x, 0)) - .15) * t) for x in xk] for t in np.linspace(0, 1, 8)][::-1]), uv=uu, na=(0, -1, 0))
    # ściana płn.: bale na zrąb (prawie niewidoczna)
    Z.box('rdzen', (0, L - T, -.02), (D, L, 2.2)); z = -.02
    for a, b in zip(xs, xs[1:]): Z.faces('deski', [np.array([(a, L - .01, 2.1), (b, L - .01, 2.1), (b, L - .01, spod(b) - .2), (a, L - .01, spod(a) - .2)])[::-1]])
    Z.box('deski', (-.04, L - T, -.20), (D + .02, L + .05, -.008), uv='drewno', faza=.02)                # podwalina i kamienny cokół
    Z.siatka('slup_beton', np.array([[(x, L + .01 + .06 * np.sin(np.pi * t) ** .5 * (1 + abs(np.sin(x * 4.3 + np.sin(x * 2.2)))) + .05 * szum2(x, t, 6, 4), -.17 * (1 - t) + (float(B.grunt(x, L)) - .15) * t) for x in np.linspace(-.1, D + .1, 80)] for t in np.linspace(0, 1, 8)]), uv='swiat', na=(0, 1, 0))
    while z < 2.15: h = g.uniform(.17, .22); Z.box('deski', (0, L, z), (D + g.uniform(0, .1), L + .035 + g.uniform(0, .02), z + h - .008), uv='drewno', faza=.015); z += h


def dach(Z):
    ys = np.linspace(B.YK0, B.YK1, 60); g = np.random.default_rng(5)
    fal = lambda y, t, s: .006 * szum2(y * 3, t * 9, s, 1.0, 4)
    def polac(mat, fn, ys, ts, uvs=None, brzeg=.055, spod='deski', odw=False, kraw=None):
        yy, tt = np.meshgrid(ys, ts); P = fn(yy, tt); P[..., 2] += fal(yy, tt, 7); U = np.stack([(yy - ys[0]) / (ys[-1] - ys[0]), 1 - tt], -1) if uvs == 'orto' else (np.stack([yy, tt * 3.5], -1) / 2.6)
        Z.siatka(mat, P, uvs=U, na=(0, 0, 1)); Q = P - (0, 0, brzeg); Z.siatka(spod, Q, uvs=np.stack([yy, tt * 3], -1) / 1.7, na=(0, 0, -1))
        for a, b, s in ((P[0], Q[0], (P[0] - P[1])[0]), (P[-1], Q[-1], (P[-1] - P[-2])[0]), (P[:, 0], Q[:, 0], (0, -1, 0)), (P[:, -1], Q[:, -1], (0, 1, 0))):   # krawędzie
            e = np.stack([b, a]); Z.siatka('papa', e, uvs=np.stack(np.broadcast_arrays(np.linspace(0, 3, e.shape[1])[None], np.array([[0], [.02]])), -1), na=s)
    polac('papa', B.dach_front, ys, np.linspace(0, 1, 26)); polac('orto_dach_tyl', B.dach_tyl, ys, np.linspace(0, 1, 26), 'orto', odw=True)
    # podwinięcie papy na okapie frontu + deska
    P = B.dach_front(ys, 0.0); e = np.stack([P + (-.0, 0, .002), P + (-.028, 0, -.02), P + (-.022, 0, -.075), P + (.02, 0, -.10)]); e[1:, :, 0] += .01 * fbm1(ys * 3, 4)[None]; Z.siatka('papa', e, uvs=np.stack(np.broadcast_arrays(ys[None] / 2.6, np.linspace(0, .06, 4)[:, None]), -1), na=(-1, 0, 0))
    # zakłady papy (poziome) na froncie
    for t, h in ((.34, .008), (.66, .007)):
        q = np.stack([B.dach_front(ys, t + .004 * np.sin(ys * 2)) + (0, 0, h), B.dach_front(ys, t - .012) + (0, 0, .001)]); Z.siatka('papa', q, uvs=np.stack(np.broadcast_arrays(ys[None] / 2.6, np.array([[.4], [.41]])), -1), na=(-1, 0, .5))
    # gąsior kalenicy
    P = np.array([[(B.XK + dx, y, float(B.kalen(y)) + dzz + .012 * float(fbm1(y * 2, 3))) for y in ys] for dx, dzz in ((-.16, -.085), (-.05, .008), (.05, .008), (.16, -.085))]); Z.siatka('papa', P, uvs=np.stack(np.broadcast_arrays(ys[None] / 2.6, np.linspace(0, .12, 4)[:, None]), -1), na=(0, 0, 1))
    # wiatrownice szczytu płd.
    for fn, m0 in ((B.dach_front, 'deski'), (B.dach_tyl, 'deski')):
        q = fn(-.10, np.linspace(0, 1, 9)); e = np.stack([q - (0, .025, .13), q - (0, .025, .03)]); Z.siatka(m0, e, uvs=np.stack(np.broadcast_arrays(np.linspace(0, 1.8, 9)[None], np.array([[0], [.09]])), -1), na=(0, -1, 0))
    # dach przybudówki: ściółka, mech, gruby okap
    ys2 = np.concatenate([np.linspace(-.16, 3.3, 40), np.linspace(3.38, 4.02, 12)]); ts = np.linspace(0, 1, 34)
    def przyb(y, t):
        P = B.dach_przyb(y, t); P[..., 2] += .03 * szum2(y * 4, P[..., 0] * 4, 12, 1, 4) - .10 * np.clip((y - 3.5) / .5, 0, 1) ** 2 * t; P[..., 0] += .05 * szum2(y * 5, y * 0, 8, 1, 3) * t; return P
    yy, tt = np.meshgrid(ys2, ts); P = przyb(yy, tt); Z.siatka('sciolka', P, uvs=np.stack([yy, P[..., 0]], -1) / 1.8, na=(0, 0, 1)); Q = P - np.array([0, 0, 1])[None, None] * (.06 + .10 * tt[..., None] ** 3); Z.siatka('deski', Q, uvs=np.stack([yy, P[..., 0]], -1) / 1.7, na=(0, 0, -1))
    for a, b, s in ((P[-1], Q[-1], (1, 0, 0)), (P[:, 0], Q[:, 0], (0, -1, 0)), (P[:, -1], Q[:, -1], (0, 1, 0))):
        m_ = (a + b) / 2; m_[..., 0] += .03 * s[0]; Z.siatka('papa_tyl', np.stack([b, m_, a]), uvs=np.stack(np.broadcast_arrays(np.linspace(0, 1.6, len(a))[None], np.linspace(0, .06, 3)[:, None]), -1), na=s)
    # kępy mchu przy okapie
    for _ in range(1500):
        y = g.uniform(-.1, 3.75); t = 1 - abs(g.normal(0, .15)); w = szum2(np.array(y * 1.4), np.array(t * 3), 31, 1, 3)
        if w < -.10 or t < .5: continue
        c = przyb(np.array(y), np.array(t)); r = g.uniform(.03, .11); k = 7; an = np.linspace(0, 2 * np.pi, k + 1); rr = r * (1 + g.uniform(-.25, .25, k + 1)); rr[-1] = rr[0]
        pr_ = [(1.0, -.01), (.92, .35), (.55, .62), (.08, .72)]; V = np.array([[(c[0] + rr[j] * q * np.cos(an[j]), c[1] + rr[j] * q * np.sin(an[j]) * 1.3, c[2] + h * r * .75) for j in range(k + 1)] for q, h in pr_]); Z.siatka('mech', V, na=(0, 0, 1))


def komin(Z):
    g = np.random.default_rng(3); x0, x1, y0, y1 = 2.20, 2.66, 2.50, 2.91; z = 3.72; w = 0
    Z.box('zaprawa', (x0 + .02, y0 + .02, 2.46), (x1 - .02, y1 - .02, 4.48))
    while z < 4.55:
        gr = .035 if z < 4.02 else 0; a0, a1, b0, b1 = x0 - gr, x1 + gr, y0 - gr, y1 + gr; h = .068
        def rzad(p, q, l0, l1, os, gl):
            a = l0 - (.125 if w % 2 else 0)
            while a < l1 - .01:
                s, e = max(a, l0), min(a + .245, l1)
                if e - s > .04 and not (z > 4.44 and g.random() < .35):
                    j = g.uniform(-.006, .006, 2); lo = [0, 0, z + g.uniform(-.002, .002)]; hi = [0, 0, z + h]
                    if os == 0: lo[0], hi[0], lo[1], hi[1] = s + .004, e - .004, p + j[0], q + j[0]
                    else: lo[1], hi[1], lo[0], hi[0] = s + .004, e - .004, p + j[0], q + j[0]
                    Z.box('cegla_komin', lo, hi, uv='drewno', faza=.006, R=rot((0, 0, 1), g.uniform(-1.6, 1.6)))
                a += .25
        rzad(b0, b0 + .12, a0, a1, 0, 0); rzad(b1 - .12, b1, a0, a1, 0, 0); rzad(a0, a0 + .12, b0 + .12, b1 - .12, 1, 0); rzad(a1 - .12, a1, b0 + .12, b1 - .12, 1, 0); z += .078; w += 1
    # fartuch z papy wokół komina
    for s in (-1, 1):
        P = np.array([[(x, (y0 if s < 0 else y1) + s * d, zz) for x in np.linspace(x0 - .14, x1 + .14, 9) for zz in [float((B.dach_front(y0, (x + .24) / (B.XK + .24)) if x < B.XK else B.dach_tyl(y0, (x - B.XK) / 2.97))[2]) + hh]] for d, hh in ((.13, .008), (.04, .05), (.028, .20))]); Z.siatka('papa', P, uvs=np.stack(np.broadcast_arrays(np.linspace(0, .3, 9)[None], np.linspace(0, .1, 3)[:, None]), -1), na=(0, s, .5))
    for xx, s in ((x0, -1), (x1, 1)):
        fn = (lambda d: float(B.dach_front(2.7, (xx + s * d + .24) / (B.XK + .24))[2])) if s < 0 else (lambda d: float(B.dach_tyl(2.7, (xx + s * d - B.XK) / 2.97)[2]))
        P = np.array([[(xx + s * d, y, fn(d) + hh) for y in np.linspace(y0 - .12, y1 + .12, 7)] for d, hh in ((.20, .008), (.05, .05), (.03, .24))]); Z.siatka('papa', P, uvs=np.stack(np.broadcast_arrays(np.linspace(0, .25, 7)[None], np.linspace(0, .1, 3)[:, None]), -1), na=(s, 0, .5))
    # sucha gałąź leżąca na dachu przez kalenicę i antena
    Z.rurka('pnacza', [(1.55, 3.55, 3.72), (1.9, 3.35, 3.98), (2.15, 3.2, 4.12), (2.42, 3.02, 4.12), (2.9, 2.95, 3.86), (3.6, 2.9, 3.40), (4.3, 2.98, 2.92), (4.8, 3.2, 2.62), (5.3, 3.55, 2.25)], np.linspace(.018, .045, 9), 7)
    Z.rurka('pnacza', [(2.05, 3.27, 4.08), (1.8, 3.42, 4.22), (1.62, 3.62, 4.20), (1.5, 3.7, 4.30)], np.linspace(.018, .008, 4), 5); Z.rurka('pnacza', [(1.72, 3.5, 4.2), (1.6, 3.38, 4.3)], [.010, .005], 5)
    Z.rurka('rdza', [(2.87, .2, 3.70), (2.86, .19, 6.1)], .018, 7)


def przybudowka(Z):
    g = np.random.default_rng(31); u, m = 'orto:tyl', 'orto_tyl'; us, ms = 'orto:wejscie', 'orto_wejscie'; gz = lambda y: float(B.grunt(XA, y))
    zs = lambda x: float(np.interp(x, [D, 5.4, 6.0, XA], [2.12, 1.96, 1.90, 1.36]))                  # góra ściany płd.
    # sień: ściana wsch. z bali
    z = -.40; Z.box('rdzen', (XA - .13, .0, -.45), (XA - .03, Ty(925), 1.32))
    while z < 1.30: h = g.uniform(.17, .24); b = min(z + h, 1.34); xb = XA + g.uniform(-.005, .02); Z.box(m, (XA - .04, .03, z + .005), (xb, Ty(905), b - .005), uv=u, faza=.012); Z.box('deski', (XA - .13, -.045 - g.uniform(0, .02), z + .006), (xb + .004, .05, b - .006), uv='drewno', faza=.012); z = b   # ostatki bali na narożniku
    Z.box(m, (XA - .10, Ty(836), gz(2.6) - .1), (XA + .055, Ty(918), Tz(140)), uv=u, faza=.014); Z.box(m, (XA - .02, -.02, -.52), (XA + .05, 2.6, -.40), uv=u, faza=.02)
    # drabina na ścianie
    for r, y1 in ((203, 975), (317, 975)): Z.box(m, (XA + .066, Ty(110), Tz(r + 11)), (XA + .114, Ty(y1), Tz(r - 5)), uv=u, faza=.016)
    for c in (212, 313, 420, 530, 635, 733, 838): Z.box(m, (XA + .075, Ty(c - 12), Tz(330)), (XA + .115, Ty(c + 12), Tz(178)), uv=u, faza=.006)
    # ściana płd. przybudówki z drzwiami
    xd0, xd1, zd0, zd1 = 4.93, 5.72, -.21, 1.52
    for a, b, lo in ((D, xd0, -.45), (xd1, XA, -.45), (xd0, xd1, zd1)):
        xs = np.linspace(a, b, max(2, int((b - a) / .25) + 1))
        for p, q in zip(xs, xs[1:]): Z.faces('rdzen', [np.array([(p, .12, lo), (q, .12, lo), (q, .12, zs(q)), (p, .12, zs(p))])[::-1], np.array([(p, .0, lo), (q, .0, lo), (q, .0, zs(q)), (p, .0, zs(p))])])
    Z.faces('rdzen', [np.array([(xd0, 0, zd0), (xd0, .12, zd0), (xd0, .12, zd1), (xd0, 0, zd1)]), np.array([(xd1, 0, zd0), (xd1, .12, zd0), (xd1, .12, zd1), (xd1, 0, zd1)])[::-1], np.array([(xd0, 0, zd1), (xd0, .12, zd1), (xd1, .12, zd1), (xd1, 0, zd1)])[::1]]); z = -.42
    for z, b in zip(BALE['prawe'], BALE['prawe'][1:]):
        xr = XA - .125 if b < 1.36 else float(np.interp(b, [1.36, 1.90, 2.1], [XA - .1, 6.0, 4.7]))
        if xr > 6.05: Z.box(ms, (6.02, -.03 - g.uniform(0, .012), z + .004), (xr, 0, b - .004), uv=us, faza=.008, bez=('+y',))
        if b > zd1 + .1 and xr > 4.7: Z.box(ms, (4.62, -.028, z + .004), (min(xr, 6.02), 0, b - .004), uv=us, faza=.006, bez=('+y',))
    # futryna turkusowa i drzwi
    for a, b, t1 in ((Sx(1505), xd0, 1.50), (xd1, Sx(1915), 1.62)): Z.box(ms, (a, -.055, zd0 - .05), (b, .0, t1), uv=us, faza=.006)
    Z.box(ms, (Sx(1505), -.05, zd1 - .02), (Sx(1915), 0, zd1 + .09), uv=us, faza=.006); Z.box('beton', (4.85, -.32, zd0 - .16), (5.85, .14, zd0), faza=.02); Z.box('beton', (4.95, -.82, zd0 - .28), (6.05, -.30, zd0 - .14), faza=.02)
    R = rot((0, 0, 1), -112); o = (xd1, -.03, 0); d = np.random.default_rng(8); x = xd0 + .02                      # skrzydło otwarte do środka sieni (jak w kadrze t=18 s)
    with Z.ruchome('drzwi_dwor', o, 112, typ='drzwi', srodek=[o[0] + .4 * np.cos(np.radians(68)), .65, .03 - .4 * np.sin(np.radians(68))]):
        while x < xd1 - .02: b = min(x + d.uniform(.09, .14), xd1 - .01); Z.box('turkus', (x + .002, -.045, zd0 + .02), (b - .002, -.018, zd1 - .03 - d.uniform(0, .015)), uv='drewno', faza=.004, R=R, o=o); x = b
        for zz in (.1, 1.1): Z.box('turkus', (xd0 + .03, -.018, zz), (xd1 - .02, .004, zz + .10), uv='drewno', faza=.004, R=R, o=o)
        Z.box('rdza', (xd0 + .06, -.06, .55), (xd0 + .10, -.045, .72), R=R, o=o, faza=.003)
    # komórka: ciemny otwór, gruz, folia
    Z.box('ciemne', (D, Y1 := B.Y_SIEN, -.5), (XA - .05, Y1 + .06, 1.6)); Z.box('orto_tyl', (D + .02, B.Y_KOM - .02, gz(4)), (XA - .25, B.Y_KOM + .05, 1.35), uv='swiat')
    for y0, y1, z0, z1, x, k in ((2.76, 3.9, -.35, -.12, 7.0, 4), (2.72, 3.98, -.42, -.20, 7.25, -6), (2.95, 3.9, -.1, .06, 6.7, 9), (3.0, 4.0, -.45, -.28, 7.45, 2)): Z.box('deski', (x - .06, y0, z0), (x + .06, y1, z1), uv='drewno', faza=.012, R=rot((1, 0, 0), k))
    for c, r0, r1, dx, an in ((948, 380, 690, .35, 24), (1165, 470, 660, .30, -42)): Z.box('deski', (XA + dx - .035, Ty(c - 26), Tz(r1)), (XA + dx, Ty(c + 26), Tz(r0)), uv='drewno', faza=.008, R=rot((1, 0, 0), -an) @ rot((0, 1, 0), 18))
    n = 40; a, b = np.meshgrid(np.linspace(0, 2 * np.pi, n), np.linspace(0, 1.5, 22)); rr = .30 * (1 + .55 * szum2(np.cos(a) * 2 + 3, np.sin(a) * 2 + b * 2.6, 6, 1.4, 4) * 2 * np.clip(b / .6, 0, 1)); Z.siatka('folia', np.stack([6.95 + rr * np.sin(b) * np.cos(a) * .8, 3.35 + rr * np.sin(b) * np.sin(a) * 1.25, .04 + rr * np.cos(b) * 1.1], -1), na=(0, 0, 1))
    # obora: pobielona ściana w głębi, drzwi z okienkiem, płyty, deski
    xw = 5.12; Z.box(m, (xw - .1, Ty(1290), -.5), (xw, L + .12, 1.50), uv='orto:tyl'); Z.box('ciemne', (D, 4.05, -.5), (xw - .09, L, 1.62)); Z.box('deski', (xw - .06, 4.05, 1.18), (xw + .05, L, 1.62), uv='drewno', faza=.01)
    def plyta(cs, r0, r1, x, tilt, th=.028, dr=0, uvm='orto:tyl'):
        for k, (c0, c1) in enumerate(cs): j = g.uniform(-6, 6); Z.box(m, (x - th, Ty(c0 + 2), Tz(r1 + j)), (x, Ty(c1 - 2), Tz(r0 + j)), uv=uvm, faza=.005, R=rot((0, 1, 0), tilt), o=(x, 0, Tz(r1)))
    x3 = XA - .02; kol = [(1290, 1322), (1322, 1360), (1360, 1402), (1402, 1452), (1452, 1510), (1510, 1540), (1540, 1575), (1575, 1612)]
    plyta(kol[:4], 210, 645, x3, -9); plyta([kol[4]], 210, 290, x3, -9); plyta([kol[4]], 372, 645, x3, -9); plyta(kol[5:], 210, 645, x3, -9)
    for r in (200, 438): Z.box(m, (x3, Ty(1318), Tz(r + 24)), (x3 + .035, Ty(1612), Tz(r)), uv='orto:tyl', faza=.005, R=rot((0, 1, 0), -9), o=(x3, 0, Tz(645)))
    plyta([(1608, 1690), (1700, 1735), (1735, 1782), (1782, 1835), (1840, 1912)], 300, 665, XA + .12, -14)
    R5 = rot((1, 0, 0), -9) @ rot((0, 1, 0), -20); o5 = (XA, Ty(2080), Tz(690)); r = 345
    while r < 670: Z.box(m, (XA - .03, Ty(1935), Tz(r + 58)), (XA, Ty(2235), Tz(r + 3)), uv='orto:tyl', faza=.005, R=rot((0, 1, 0), -20), o=o5); r += 60
    for c0, c1, r0, r1, dx, k in ((2222, 2262, 270, 680, .10, -5), (2285, 2318, 280, 660, .14, -7), (2305, 2335, 330, 670, .20, -9)): Z.box('deski', (XA + dx, Ty(c0), Tz(r1)), (XA + dx + .05, Ty(c1), Tz(r0)), uv='drewno', faza=.006, R=rot((1, 0, 0), k) @ rot((0, 1, 0), -8))
    Z.box('deski', (XA + .05, Ty(1925), Tz(565)), (XA + .08, Ty(2100), Tz(500)), uv='drewno', faza=.006, R=rot((1, 0, 0), 12)); Z.box('deski', (XA - .5, Ty(1880), Tz(320)), (XA - .4, Ty(2030), Tz(200)), uv='drewno', faza=.01, R=rot((1, 0, 0), -34))
    Z.box('deski', (XA - .10, Ty(1905), -.5), (XA - .02, Ty(1945), Tz(200)), uv='drewno', faza=.008)
    z = -.48
    while z < 1.5: h = g.uniform(.16, .21); xe = float(np.interp(z, [-.5, .9, 1.5], [7.25, 7.1, 6.0])) + g.uniform(-.18, .08); Z.box('wapno', (4.6, L - .10, z), (xe, L + .03 + g.uniform(-.01, .015), z + h - .008), uv='drewno', faza=.015); z += h
    for y, zz in ((7.15, 1.34), (6.4, 1.40), (5.6, 1.46)): Z.box('deski', (5.0, y - .05, zz), (7.0 + g.uniform(-.5, .3), y + .05, zz + .11), uv='drewno', faza=.012, R=rot((0, 1, 0), 8))
    # urwany okap nad oborą: strzępy papy
    for _ in range(9): y = g.uniform(4.2, 7.5); w = g.uniform(.15, .5); p = B.dach_tyl(np.array([y, y + w / 2, y + w]), 1.0); h = g.uniform(.06, .22); Z.siatka('zaprawa' if 0 else 'papa_tyl', np.stack([p - (0, 0, h) + (.02, 0, 0), p + (.015, 0, -.02)]), uvs=np.stack(np.broadcast_arrays(np.linspace(0, w / 2.6, 3)[None], np.array([[0], [.08]])), -1), na=(1, 0, 0))


def drabina(Z):
    """Drabina oparta o szczyt; położenie ze szczebli zmierzonych na kadrach szczyt, drzwi i naroznik (zgodność do 17 mm)."""
    A0, A1 = np.array([2.20, -.24, 1.45]), np.array([2.09, -.93, -.30]); B0, B1 = np.array([2.61, -.24, 1.45]), np.array([2.66, -.93, -.30])
    for p, q in ((A0, A1), (B0, B1)):
        n = q - p; n = n / np.linalg.norm(n); s = np.cross(n, (1, 0, 0)); s /= np.linalg.norm(s); w = np.array([1.0, 0, 0]) * .024; d = s * .042
        for a, b in ((-w - d, w - d), (w - d, w + d), (w + d, -w + d), (-w + d, -w - d)): P = np.array([p + a, p + b, q + b, q + a]); Z.faces('drabina_bok', [P], uvs=[np.array([(0, 0), (0, .05), (1.5, .05), (1.5, 0)])])
        Z.faces('drabina_bok', [np.array([p - w - d, p + w - d, p + w + d, p - w + d])[::-1]])
    for t in (.15, .31, .47, .63, .79): a, b = A0 + (A1 - A0) * t, B0 + (B1 - B0) * t; Z.box('drabina', (a[0] - .05, a[1] - .075, a[2] - .03), (b[0] + .05, a[1] - .045, a[2] + .03), uv='drewno', faza=.004)


def firanki(Z):
    """Koronki (W1, W2) i zasłonka (W3) za szybami, w miejscu z ortofoto; dół firanki opada w pokoju poniżej parapetu."""
    for n, c0, c1 in (('W1', 470, 698), ('W2', 1105, 1338)):
        y = np.linspace(Fy(c0), Fy(c1), 90); v = np.linspace(0, 1, 40); z = Fz(100) + (Fz(660) - Fz(100)) * v; yy, zz = np.meshgrid(y, z); s = (yy - y[0]) / (y[-1] - y[0]); po = np.clip((Fz(500) - zz) / .3, 0, 1)
        x = .10 + .012 * np.sin(s * 42 + 2 * np.sin(zz * 2)) * (.6 + v[:, None]) + np.clip((Fz(455) - zz) / .10, 0, 1) * .175 + po * .015; k = int(np.argmax(z < Fz(470))); P = np.stack([x, yy, zz], -1); Z.siatka('firanka_' + n, P[:k + 1], uvs=np.stack([s, np.broadcast_to(1 - v[:, None], s.shape)], -1)[:k + 1]); Z.siatka('firanka', P[k:], uvs=np.stack([yy, zz], -1)[k:] / .6)
    # kuchnia: marszczona zazdrostka na całą szerokość okna z koronkowym brzegiem i wąska zasłona po stronie płd., obie na jednym pręcie (para_front.jpg)
    r = pr(OKNA['W3']['ra']); y0, y1, zg = r['y0'] + .012, r['y1'] - .012, r['z1'] - .035; zd = Fz(272); Z.rurka('plast_krem', [(.095, r['y0'], zg - .008), (.095, r['y1'], zg - .008)], .004, 8)
    def marsz(yy, zz, n, a, s): f = (yy - y0) / (y1 - y0); q = 2 * np.pi * n * (f + .012 * np.sin(f * 23 + s) + .007 * np.sin(f * 51 + 2 * s)); t = np.clip((zg - zz) / .10, 0, 1); return a * (.35 + .65 * t) * (np.sin(q) + .28 * np.sin(2 * q + 1 + s) * t + .18 * np.sin(q * .37 + 5 * (zg - zz) + s))
    yy, zz = np.meshgrid(np.linspace(y0, y1, 260), np.linspace(zg + .012, zd, 16)); Z.siatka('zaslona', np.stack([.088 + marsz(yy, zz, 21, .011, 1), yy, zz], -1))
    yy, zz = np.meshgrid(np.linspace(y0, y1, 260), np.linspace(zd, zd - .075, 5)); Z.siatka('firanka', np.stack([.088 + marsz(yy, zz, 21, .011, 1), yy, zz], -1), uvs=np.stack([yy * 1.3, zz], -1) / .3)
    f, zz = np.meshgrid(np.linspace(0, 1, 90), np.linspace(zg + .014, r['z0'] + .02, 26)); t = (zg - zz) / (zg - r['z0']); sz = .20 - .055 * np.sin(np.pi * np.clip(t, 0, 1)) ** 1.5; yy = y0 + f * sz; q = 2 * np.pi * 5 * (f + .02 * np.sin(f * 9)); Z.siatka('zaslona', np.stack([.128 + (.008 + .010 * np.clip(t * 4, 0, 1)) * np.sin(q) + .004 * np.sin(2 * q + 3 * t), yy, zz], -1))


def buduj(Z):
    front(Z); [okno(Z, n) for n in OKNA]; szczyt(Z); dach(Z); komin(Z); przybudowka(Z); drabina(Z); firanki(Z)
    # ściana tylna części mieszkalnej z otworem drzwi sień → kuchnia
    rdzen_z_otworami(Z, 'rdzen', D - T, D, T, L - T, -.45, 2.2, [(*DRZWI_SK, B.PODLOGA, B.PODLOGA + 1.765)])


DRZWI_SK = (1.16, 2.00)     # drzwi sień → kuchnia: zakres y
