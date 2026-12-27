"""Wnętrze: pokój, kuchnia, sień. Położenia mebli z kamer SfM (narzedzia/sfm/pokoj.py, kuchnia.py), ±10–20 cm; to, czego nie widać, opisane w docs/ZALOZENIA.md."""
import numpy as np

import bryla as B
from lib import fbm1, nrm, rot, szum2
from zewnatrz import DRZWI_SK, OKNA, pr

W = B.WN; P0, PS, SU = B.PODLOGA, B.PODLOGA_SIEN, B.SUFIT; X0, X1, YK0, YK1, YP0, YP1 = (W[k] for k in ('x0', 'x1', 'yk0', 'yk1', 'yp0', 'yp1')); DP = (1.66, 2.50); HD = P0 + 1.84   # drzwi kuchnia → pokój
XS1, YS0, YS1 = B.XA - .13, .12, B.Y_SIEN - .06          # sień w świetle
MATERIALY = {
    'tap_kuchnia': ('tapeta_kuchnia', 1.38, None, .85, 0, ''), 'tap_pokoj': ('tapeta_pokoj', 1.06, None, .85, 0, ''), 'podl_kuchnia': ('podloga', 1.8, None, .8, 0, ''), 'podl_pokoj': ('podloga_pokoj', 1.7, None, .55, 0, ''),
    'sufit': ('sufit', 1.6, None, .92, 0, ''), 'sien_ciemne': ('sien_ciemne', 1.15, None, .8, 0, ''), 'sien_deski': ('sien', 1.15, None, .75, 0, ''), 'drzwi_biale': ('drzwi_biale', 1.4, None, .5, 0, ''), 'chodnik': ('chodnik', 1, None, .95, 0, ''), 'narzuta': ('narzuta', 1, None, .92, 0, ''),
    'pasy_zielone': ('pasy_zielone', .22, None, .93, 0, ''), 'mata': ('mata', 1, None, .95, 0, ''), 'orzech': ('orzech', 1.6, None, .38, 0, ''), 'meblowe': ('meblowe', 1.6, None, .33, 0, ''), 'jodelka': ('jodelka', .5, None, .32, 0, ''),
    'cerata': ('cerata', .8, None, .35, 0, ''), 'kafel_bialy': ('kafel_bialy', .6, None, .16, 0, ''), 'kafel_braz': ('kafel_braz', .7, None, .14, 0, ''), 'szklo_fakt': ('szklo_fakt', .4, None, .15, 0, ''), 'panterka': ('panterka', .55, None, .95, 0, ''),
    'plamy': ('plamy', 1, None, .9, 0, 'dwie alfa'), 'kilim': ('kilim', 1, None, .95, 0, ''), 'obraz_lodz': ('obraz_lodz', 1, None, .35, 0, ''), 'obraz_mb': ('obraz_mb', 1, None, .3, 0, ''),
    'krem': ('krem', 1.2, None, .4, 0, ''), 'krem_kr': ('krem_kr', .5, None, .5, 0, ''), 'drzwi_biale_kr': ('drzwi_biale_kr', .5, None, .5, 0, ''), 'plast_krem': ('plast_krem', .5, None, .4, 0, ''), 'plast_zolty': (None, 1, (.55, .42, .08), .4, 0, ''),
    'klepisko': ('klepisko', 1.6, None, .95, 0, ''), 'schodek': ('schodek', 1.1, None, .9, 0, ''), 'glosnik': ('glosnik', .12, None, .95, 0, ''), 'skala': ('skala', 1, None, .15, 0, ''), 'zarowka_kuchnia': (None, 1, (.55, .55, .52), .1, 0, ''), 'zarowka_pokoj': (None, 1, (.55, .55, .52), .1, 0, ''),
    'emalia': ('emalia', .9, None, .2, 0, ''), 'emalia_nieb': (None, 1, (.035, .06, .17), .22, 0, ''), 'emalia_czerw': (None, 1, (.30, .012, .020), .16, 0, ''), 'emalia_jasnonieb': (None, 1, (.16, .34, .46), .25, 0, ''),
    'zeliwo': (None, 1, (.028, .025, .023), .55, .4, ''), 'chrom': (None, 1, (.48, .48, .47), .25, .25, ''), 'plast_czarny': (None, 1, (.014, .014, .015), .4, 0, ''), 'kineskop': (None, 1, (.12, .20, .165), .10, 0, ''), 'lustro': (None, 1, (.30, .28, .19), .12, 0, ''),
    'posciel': ('plotno', .25, None, .95, 0, 'dwie'), 'posciel_szara': ('koc', .4, None, .95, 0, 'dwie'), 'sukno_ciemne': (None, 1, (.022, .025, .035), .95, 0, 'dwie'), 'sukno_nieb': (None, 1, (.40, .50, .60), .95, 0, 'dwie'), 'sukno_turk': (None, 1, (.10, .42, .42), .95, 0, 'dwie'),
    'sukno_roz': (None, 1, (.52, .27, .26), .95, 0, 'dwie'), 'zaslona_nieb': (None, 1, (.030, .055, .15), .92, 0, 'dwie'), 'recznik': (None, 1, (.58, .42, .36), .95, 0, 'dwie'), 'mata_nieb': ('mata_nieb', .5, None, .95, 0, ''),
    'kwiat_bialy': (None, 1, (.68, .60, .60), .8, 0, 'dwie'), 'kwiat_czerw': (None, 1, (.35, .02, .03), .8, 0, 'dwie'), 'lisc_szt': (None, 1, (.03, .09, .035), .7, 0, 'dwie'), 'szklo_waz': (None, 1, (.62, .66, .62), .08, 0, ''), 'papier': (None, 1, (.66, .62, .52), .9, 0, 'dwie'), 'skaj': (None, 1, (.20, .23, .15), .5, 0, ''),
}
rng = np.random.default_rng(77); lin = np.linspace


def plat(Z, mat, o, u, v, w, h, na, n=(2, 2), wyb=None, uvs=None, kr=1.0, uvo=(0, 0)):
    """Prostokątny płat o rogu o, osiach u,v; wyb(a,b)->przesunięcie wzdłuż na; uvs 'pelne' = 0..1, inaczej metry/kafel."""
    a, b = np.meshgrid(lin(0, w, n[0]), lin(0, h, n[1])); na = np.array(na, float); P = np.array(o, float) + a[..., None] * np.array(u, float) + b[..., None] * np.array(v, float)
    if wyb is not None: P = P + wyb(a, b)[..., None] * na
    t = Z.kafel.get(mat, 1.0); U = np.stack([a / w, b / h], -1) if uvs == 'pelne' else np.stack([a / t + uvo[0], b / t + uvo[1]], -1); Z.siatka(mat, P, uvs=U, na=na)


def sciana(Z, mat, os, poz, r, z, otw, na, fala=.007, krok=.12):
    """Ściana pod tapetą (nierówna): os 0 = płaszczyzna x, 1 = płaszczyzna y; r zakres poziomy; otw [(r0,r1,z0,z1)]."""
    R = sorted({*r, *[q for o in otw for q in o[:2]]}); H = sorted({*z, *[q for o in otw for q in o[2:]]}); t = Z.kafel[mat]
    for a, b in zip(R, R[1:]):
        for c, d in zip(H, H[1:]):
            if a < r[0] - 1e-6 or b > r[1] + 1e-6 or c < z[0] - 1e-6 or d > z[1] + 1e-6 or any(o[0] <= a + 1e-6 and o[1] >= b - 1e-6 and o[2] <= c + 1e-6 and o[3] >= d - 1e-6 for o in otw): continue
            s, h = np.meshgrid(lin(a, b, max(2, int((b - a) / krok) + 1)), lin(c, d, max(2, int((d - c) / krok) + 1))); k = poz + (na[os]) * fala * (szum2(s * 1.3, h * 2.6, 3 + os, 1.6, 3) * 2 + .25 * np.sin(h * 2 * np.pi / .19))
            Pp = np.stack([k, s, h] if os == 0 else [s, k, h], -1); sg = -na[1] if os == 1 else na[0]; Z.siatka(mat, Pp, uvs=np.stack([s * sg / t, h / t], -1), na=na)


def poducha(Z, mat, c, w, l, h, R=None, n=22, zg=.02, seed=1, p=.42):
    """Poduszka/materac: superelipsoida z zagnieceniami."""
    a, b = np.meshgrid(lin(-1, 1, n), lin(-1, 1, n)); e = np.clip((1 - a ** 4) * (1 - b ** 4), 0, 1) ** p
    for s in (1, -1):
        z = s * h / 2 * e + (zg * szum2(a * 2, b * 2, seed, 1.5, 3) * e if s > 0 else 0); P = np.stack([a * w / 2 * (1 - .06 * b * b), b * l / 2 * (1 - .06 * a * a), z], -1); P = P if R is None else P @ np.asarray(R).T; na = np.array([0, 0, s]) if R is None else np.asarray(R) @ np.array([0, 0, s])
        Z.siatka(mat, P + np.array(c), uvs=np.stack([a, b], -1) * .5 / Z.kafel.get(mat, 1) * w, na=na)


def zwis(Z, mat, A, B_, h, fald=9, amp=.02, dol=0.0, n=(60, 10), norm=None, zw=0.0, seed=0):
    """Tkanina wisząca z odcinka A–B: fałdy narastają ku dołowi."""
    A, B_ = np.array(A, float), np.array(B_, float); s, t = np.meshgrid(lin(0, 1, n[0]), lin(0, 1, n[1])); d = B_ - A; nn = nrm(np.cross(d, (0, 0, 1))) if norm is None else np.array(norm, float); ss = .5 + (s - .5) * (1 - zw * np.sin(np.pi * np.clip(t * 1.1, 0, 1)))
    f = np.sin(s * fald * 2 * np.pi + 1.5 * np.sin(s * 7 + seed) + .6 * t) * amp * (.35 + .65 * t) + amp * .8 * szum2(s * 5, t * 3, seed, 1, 3); P = A + ss[..., None] * d + f[..., None] * nn; P[..., 2] -= t * (h + dol * np.sin(s * np.pi)); Z.siatka(mat, P, uvs=np.stack([s * np.linalg.norm(d), t * h], -1), na=nn)


def zawin(Z, mat, x, y, z, h, wyst=.0, zao=.012, uvs=None, n=40, fala=.008, seed=0, dl=True):
    """Tkanina na blacie z opadającymi bokami: siatka jak obrus. x,y zakresy blatu."""
    k = 6; a = np.concatenate([-lin(h, .001, k), lin(0, x[1] - x[0], n), x[1] - x[0] + lin(.001, h, k)]); b = np.concatenate([-lin(h, .001, k), lin(0, y[1] - y[0], n), y[1] - y[0] + lin(.001, h, k)]); A, C = np.meshgrid(a, b); X = np.clip(A, 0, x[1] - x[0]); Y = np.clip(C, 0, y[1] - y[0]); dx, dy = A - X, C - Y; o = np.maximum(np.abs(dx), np.abs(dy))
    f = fala * np.sin((X + Y) * 34 + seed) * np.clip(o / h, 0, 1); PX = x[0] + X + np.sign(dx) * (zao + f + .1 * wyst * o); PY = y[0] + Y + np.sign(dy) * (zao + f); PZ = z + .5 * fala * szum2(X * 6, Y * 6, seed, 1, 3) * (o < 1e-3) - np.where((np.abs(dx) > 1e-4) & (np.abs(dy) > 1e-4), np.maximum(np.abs(dx), np.abs(dy)), o)
    U = np.stack([(A + h) / (x[1] - x[0] + 2 * h), (C + h) / (y[1] - y[0] + 2 * h)], -1) if uvs == 'pelne' else np.stack([A, C], -1) / Z.kafel.get(mat, 1); Z.siatka(mat, np.stack([PX, PY, PZ], -1), uvs=U, na=(0, 0, 1))


def deski(Z, mat, r, q, z, wzdl, szer=.15, gr=.02, odw=False):
    """Deski podłogi/sufitu: r zakres w poprzek, q wzdłuż (wzdl = 0: X, 1: Y); z = lico."""
    a = r[0]
    while a < r[1] - .01:
        b = min(a + szer * rng.uniform(.88, 1.15), r[1]); d = rng.uniform(-.0025, .0025); lo, hi = [0, 0, 0], [0, 0, 0]; i = 1 - wzdl; lo[i], hi[i] = a + .0015, b - .0015; lo[wzdl], hi[wzdl] = q
        lo[2], hi[2] = (z + d, z + gr) if odw else (z - gr, z + d); Z.box(mat, lo, hi, uv='drewno', faza=.003, bez=('+z',) if odw else ('-z',)); a = b


def drzwi(Z, o, kat, sz, h, gr=.036, mat='drzwi_biale', klamka=1, lustro=1):
    """Skrzydło płycinowe: zawias w o, kierunek skrzydła = kat [°] w planie."""
    R = rot((0, 0, 1), kat); o = np.array(o, float); bx = lambda m, lo, hi, **k: Z.box(m, np.array(lo) + o, np.array(hi) + o, R=R, o=o, uv='drewno', **k); r = .115; zs = [0, .20, .78, .92, 1.36, 1.48, h - .11, h]
    for a in (0, sz - r): bx(mat, (a, -gr / 2, 0), (a + r, gr / 2, h), faza=.003)
    for a, b in ((zs[0], zs[1]), (zs[2], zs[3]), (zs[4], zs[5]), (zs[6], zs[7])): bx(mat, (r, -gr / 2, a), (sz - r, gr / 2, b), faza=.003)
    bx(mat, (sz / 2 - .05, -gr / 2, zs[1]), (sz / 2 + .05, gr / 2, zs[2]), faza=.003)
    for x0, x1, z0, z1 in ((r, sz / 2 - .05, zs[1], zs[2]), (sz / 2 + .05, sz - r, zs[1], zs[2]), (r, sz - r, zs[3], zs[4]), (r, sz - r, zs[5], zs[6])):
        bx(mat, (x0, -.007, z0), (x1, .007, z1)); bx(mat, (x0 + .03, -.012, z0 + .03), (x1 - .03, .012, z1 - .03), faza=.006)
    if klamka:
        for s in (-1, 1):
            bx('rdza', (sz - .075, min(s * gr / 2, s * (gr / 2 + .004)), .82), (sz - .035, max(s * gr / 2, s * (gr / 2 + .004)), 1.02), faza=.002); p = [(sz - .055, s * gr / 2, .97), (sz - .055, s * (gr / 2 + .045), .97), (sz - .085, s * (gr / 2 + .055), .972), (sz - .165, s * (gr / 2 + .05), .965)]; Z.rurka('rdza', np.array(p) @ R.T + o, .0085, 8, True)


def oscieza(Z, os, poz, gr, r, z1, sz=.085, mat='drzwi_biale', prog=True, z0=P0):
    """Ościeżnica i opaski po obu stronach ściany grubości gr w otworze r."""
    def bx(a, b, c, d, e, f): Z.box(mat, (a, c, e) if os == 0 else (c, a, e), (b, d, f) if os == 0 else (d, b, f), uv='drewno', faza=.004)
    a, b = poz - gr / 2, poz + gr / 2
    bx(a, b, r[0] - .025, r[0], z0, z1); bx(a, b, r[1], r[1] + .025, z0, z1); bx(a, b, r[0] - .025, r[1] + .025, z1, z1 + .025)
    for p, q in ((a - .018, a), (b, b + .018)): bx(p, q, r[0] - sz, r[0], z0, z1); bx(p, q, r[1], r[1] + sz, z0, z1); bx(p, q, r[0] - sz, r[1] + sz, z1, z1 + sz)
    if prog: bx(a - .015, b + .015, r[0], r[1], z0 - .015, z0 + .028)


def naczynie(Z, mat, c, r0, r1, h, pal=None, gr=.004, ucho=None, boki=26):
    pr_ = [(0.0, .004), (r0 * .94, .0), (r0, .008), (r1, h), (r1 + .006, h + .003), (r1 - gr, h), (r0 - gr, .012), (0.0, .01)]; Z.toczony(mat, c, pr_, boki)
    if ucho: an = lin(0, np.pi, 14); Z.rurka('chrom', np.stack([c[0] + r1 * np.cos(an), c[1] + r1 * .35 * np.sin(an) * ucho, c[2] + h + r1 * .1 + r1 * .9 * np.sin(an) * (1 - .6 * abs(ucho))], -1), .0028, 6)


def okna_od_srodka(Z, mat):
    """Szpalety, opaski i parapety okien od strony izb."""
    for n, w in OKNA.items():
        r = pr(w['ra']); x = .055
        for a, b, c, d in ((r['y0'] - .02, r['y0'], r['z0'], r['z1']), (r['y1'], r['y1'] + .02, r['z0'], r['z1']), (r['y0'] - .02, r['y1'] + .02, r['z1'], r['z1'] + .02)): Z.box(mat, (x, a, c), (X0 + .006, b, d), uv='drewno')
        for a, b, c, d in ((r['y0'] - .09, r['y0'], r['z0'] - .02, r['z1'] + .09), (r['y1'], r['y1'] + .09, r['z0'] - .02, r['z1'] + .09), (r['y0'], r['y1'], r['z1'], r['z1'] + .09)): Z.box(mat, (X0 - .004, a, c), (X0 + .020, b, d), uv='drewno', faza=.005)
        Z.box(mat, (x, r['y0'] - .11, r['z0'] - .028), (X0 + .075, r['y1'] + .11, r['z0'] + .002), uv='drewno', faza=.008)


def powloka(Z):
    otK = [(pr(OKNA['W3']['ra'])[a], pr(OKNA['W3']['ra'])[b], pr(OKNA['W3']['ra'])[c], pr(OKNA['W3']['ra'])[d]) for a, b, c, d in [('y0', 'y1', 'z0', 'z1')]]; otP = [tuple(pr(OKNA[n]['ra'])[k] for k in ('y0', 'y1', 'z0', 'z1')) for n in ('W1', 'W2')]; dp = [(DP[0] - .025, DP[1] + .025, P0, HD + .025)]; ds = [(DRZWI_SK[0], DRZWI_SK[1], P0, P0 + 1.80)]; k, p = 'tap_kuchnia', 'tap_pokoj'
    z = (P0, SU)
    sciana(Z, k, 0, X0, (YK0, YK1), z, otK, (1, 0, 0)); sciana(Z, k, 1, YK0, (X0, X1), z, [], (0, 1, 0)); sciana(Z, k, 0, X1, (YK0, YK1), z, ds, (-1, 0, 0)); sciana(Z, k, 1, YK1, (X0, X1), z, dp, (0, -1, 0))
    sciana(Z, p, 0, X0, (YP0, YP1), z, otP, (1, 0, 0)); sciana(Z, p, 1, YP1, (X0, X1), z, [], (0, -1, 0)); sciana(Z, p, 0, X1, (YP0, YP1), z, [], (-1, 0, 0)); sciana(Z, p, 1, YP0, (X0, X1), z, dp, (0, 1, 0))
    Z.box('rdzen', (X0, YK1 + .03, P0), (DP[0] - .025, YP0 - .03, SU)); Z.box('rdzen', (DP[1] + .025, YK1 + .03, P0), (X1, YP0 - .03, SU)); Z.box('rdzen', (DP[0] - .03, YK1 + .03, HD + .025), (DP[1] + .03, YP0 - .03, SU))
    oscieza(Z, 1, B.Y_DZ, B.T_DZ + .012, DP, HD); oscieza(Z, 0, B.D - B.T / 2, B.T + .05, DRZWI_SK, P0 + 1.80); okna_od_srodka(Z, 'drzwi_biale')
    deski(Z, 'podl_kuchnia', (YK0 - .02, YK1 + .06), (X0 - .02, X1 + .1), P0, 0, .19); deski(Z, 'podl_pokoj', (YP0 - .06, YP1 + .02), (X0 - .02, X1 + .02), P0, 0, .16); Z.box('ciemne', (X0 - .02, YK0 - .02, P0 - .1), (X1 + .1, YP1 + .02, P0 - .012))
    # sufity: deski wzdłuż Y na belkach; belki bielone, przy ścianie płn. widać tylko dół
    xs = [X0 - .1, *np.linspace(3.5, X1 + .1, 12)]      # krótkie odcinki: spód dachu od tyłu ścina je w dom.py
    for y0, y1 in ((YK0 - .02, YK1 + .02), (YP0 - .02, YP1 + .02)): deski(Z, 'sufit', (X0 - .02, X1 + .02), (y0, y1), SU + .02, 1, .17, .025, True); [Z.box('ciemne', (a, y0, SU + .035), (b, y1, SU + .06)) for a, b in zip(xs[:-1], xs[1:])]
    for y in (1.45, 4.35, 5.75, YP1 - .07): [Z.box('sufit', (a, y - .075, SU - .105), (b, y + .075, SU + .02), uv='drewno', faza=.012) for a, b in ((X0 - .01, 3.9), (3.9, X1 + .01))]
    # pokój: bielony pas nad tapetą do dołu belek i czarny przewód pod nim, dookoła (kadry t0245.84, t0231.80)
    for a, b in (((X0, YP0, 0), (X1, YP0 + .005, 0)), ((X0, YP1 - .005, 0), (X1, YP1, 0)), ((X0, YP0, 0), (X0 + .005, YP1, 0)), ((X1 - .005, YP0, 0), (X1, YP1, 0))):
        Z.box('sufit', (*a[:2], SU - .106), (*b[:2], SU + .02), uv='drewno'); Z.box('plast_czarny', (*a[:2], SU - .112), (*b[:2], SU - .106))
    # listwy przypodłogowe
    for a, b in (((X0, YP1 - .018, P0), (X1, YP1, P0 + .07)), ((X0, YP0, P0), (X0 + .018, YP1, P0 + .07)), ((X1 - .018, YP0, P0), (X1, YP1, P0 + .07)), ((X0, YK0, P0), (X1, YK0 + .018, P0 + .06)), ((X1 - .018, YK0, P0), (X1, DRZWI_SK[0] - .09, P0 + .06))): Z.box('orzech', a, b, uv='drewno', faza=.004)


def pokoj(Z):
    y = YP1 - .012
    # kilim na listwie, obraz, ryngraf
    x0, x1, zt, zb = .97, 3.08, 1.21, .50; plat(Z, 'kilim', (x0, y, zb), (1, 0, 0), (0, 0, 1), x1 - x0, zt - zb, (0, -1, 0), (70, 16), lambda a, b: .004 * np.sin(a * 23) * (1 - b / .7) + .006 * szum2(a * 3, b * 3, 4, 1, 3) + .006, 'pelne'); Z.box('orzech', (x0 - .03, YP1 - .032, zt - .012), (x1 + .03, YP1 - .006, zt + .012), uv='drewno', faza=.004)
    R = rot((1, 0, 0), 5); o = np.array([2.105, YP1 - .02, 1.80]); w, h = .455, .474
    plat(Z, 'obraz_lodz', o + R @ (-w, -.028, 0), (1, 0, 0), R @ (0, 0, 1), 2 * w, h, R @ (0, -1, 0), uvs='pelne'); Z.box('orzech', o + (-w, -.026, 0), o + (w, -.004, h), R=R, o=o, faza=.003)
    for a, b in (((-w - .004, -.040, -.004), (w + .004, -.022, .030)), ((-w - .004, -.040, h - .030), (w + .004, -.022, h + .004)), ((-w - .004, -.040, .03), (-w + .030, -.022, h - .03)), ((w - .030, -.040, .03), (w + .004, -.022, h - .03))): pass   # rama jest w teksturze; relief z normalnych
    Z.toczony('orzech', (2.08, YP1 - .016, 1.60), [(0, 0), (.026, .0), (.034, .006), (.030, .012), (0, .014)], 14, rot((1, 0, 0), 90) @ np.diag([1, 1.35, 1])); Z.rurka('chrom', [(2.08, YP1 - .012, 1.645), (2.07, YP1 - .01, 1.668), (2.08, YP1 - .01, 1.685), (2.09, YP1 - .01, 1.668), (2.08, YP1 - .012, 1.645)], .0015, 5)
    plat(Z, 'plamy', (2.36, YP1 - .016, 1.24), (1, 0, 0), (0, 0, 1), 1.0, 1.0, (0, -1, 0), uvs='pelne')
    # tapczan pod kilimem z narzutą i wałkiem
    Z.box('orzech', (1.10, 6.42, P0 + .10), (3.06, 7.18, P0 + .20), uv='drewno', faza=.006); [Z.box('orzech', (a, b, P0), (a + .05, b + .05, P0 + .11)) for a in (1.14, 2.98) for b in (6.46, 7.10)]
    zawin(Z, 'narzuta', (1.13, 3.05), (6.42, 7.19), P0 + .43, .24, uvs='pelne', fala=.010, seed=2); an = lin(0, np.pi * .5, 5); Z.box('orzech', (1.05, 6.40, P0 + .12), (1.09, 7.20, P0 + .50), R=rot((0, 1, 0), -9), faza=.006, uv='drewno')
    Rw = rot((1, 0, 0), 90); Z.toczony('skaj', (1.19, 7.19, P0 + .52), [(0, 0), (.055, .003), (.092, .03), (.10, .08), (.10, .70), (.092, .75), (.055, .777), (0, .78)], 26, Rw); Z.toczony('skaj', (1.19, 6.405, P0 + .52), [(0, .0), (.012, .004), (.014, .012), (0, .016)], 12, Rw)
    for k in range(10): q = k * np.pi / 5; Z.rurka('skaj', [(1.19 + .012 * np.cos(q), 6.408, P0 + .52 + .012 * np.sin(q)), (1.19 + .05 * np.cos(q), 6.402, P0 + .52 + .05 * np.sin(q)), (1.19 + .088 * np.cos(q), 6.425, P0 + .52 + .088 * np.sin(q))], .003, 5)
    # telewizor na stoliku
    tv = np.array([.60, 6.93, P0 + .90]); Rt = rot((0, 0, 1), 10); bx = lambda m, lo, hi, **k: Z.box(m, tv + lo, tv + hi, R=Rt, o=tv, **k); tr = lambda p: np.array(p, float) @ Rt.T + tv
    bx('meblowe', (-.42, -.18, -.026), (.42, .20, 0), uv='drewno', faza=.005); bx('meblowe', (-.31, -.13, -.44), (.31, .15, -.42), uv='drewno', faza=.004)
    for s in (-1, 1):
        for q in (-1, 1): Z.rurka('chrom', tr([(s * .36, q * .12, -.026), (s * .33, q * .13, -.42), (s * .37, q * .16, -.90)]), .011, 9, True)
        Z.rurka('chrom', tr([(s * .345, -.12, -.40), (s * .355, -.14, -.445), (s * .355, 0, -.455), (s * .355, .13, -.445), (s * .345, .12, -.40)]), .009, 8)
    bx('orzech', (-.335, -.155, .015), (.335, .19, .44), uv='drewno', faza=.012); bx('plast_krem', (-.325, -.172, .022), (.325, -.150, .432), faza=.006); bx('plast_czarny', (-.300, -.176, .050), (.150, -.168, .405), faza=.004); bx('plast_czarny', (.170, -.176, .035), (.196, -.168, .420), faza=.002); bx('plast_krem', (.205, -.180, .16), (.312, -.170, .420), faza=.004); bx('plast_czarny', (.212, -.178, .05), (.306, -.170, .075))
    a, b = np.meshgrid(lin(-1, 1, 26), lin(-1, 1, 20)); e = (np.abs(a) ** 6 + np.abs(b) ** 6) ** (1 / 6); m = np.maximum(np.abs(a), np.abs(b)); f = np.where(e > 1e-6, m / np.maximum(e, 1e-6), 1); P = np.stack([-.075 + a * f * .205, -.180 - .030 * (1 - (a * a + b * b) / 2), .2275 + b * f * .160], -1); Z.siatka('kineskop', tr(P.reshape(-1, 3)).reshape(P.shape), na=Rt @ (0, -1, 0))
    for zz in (.30, .37): Z.toczony('plast_czarny', tr((.258, -.18, zz)), [(0, .022), (.018, .02), (.022, 0)], 16, Rt @ rot((1, 0, 0), 90))
    Z.toczony('emalia', tr((.01, .02, .44)), [(0, 0), (.022, 0), (.024, .006), (.012, .02), (.016, .05), (.011, .085), (.013, .10), (.006, .118), (0, .12)], 14)
    Z.rurka('plast_czarny', tr([(-.33, .1, .2), (-.42, .1, .05), (-.44, .06, -.3), (-.40, .1, -.86)]), .004, 5)
    # komoda między oknami, wazon, lustro
    for x1, y0, y1, zz in ((.62, 4.58, 5.02, .68), (.58, 5.02, 5.44, .60)):
        Z.box('meblowe', (X0 + .01, y0, P0 + .06), (x1, y1, zz), uv='drewno', faza=.004); Z.box('meblowe', (X0 + .005, y0 - .02, zz), (x1 + .035, y1 + .02, zz + .02), uv='drewno', faza=.005); [Z.box('orzech', (x1 - .001, y0 + .03, c), (x1 + .012, y1 - .03, d), uv='drewno', faza=.004) for c, d in ((P0 + .10, P0 + .30), (P0 + .32, zz - .04))]; [Z.toczony('chrom', (x1 + .012, (y0 + y1) / 2, c), [(0, .02), (.010, .018), (.006, 0)], 10, rot((0, 1, 0), 90)) for c in (P0 + .2, P0 + .43)]
    Z.box('orzech', (X0 + .015, 4.86, .72), (X0 + .055, 5.36, 2.02), R=rot((0, 1, 0), 3), uv='drewno', faza=.006); Rl = rot((0, 1, 0), 3); c = np.array([X0 + .035, 5.11, 1.37]); plat(Z, 'lustro', c + Rl @ (.0215, -.225, -.62), (0, 1, 0), Rl @ (0, 0, 1), .45, 1.24, Rl @ (1, 0, 0))
    v = np.array([.44, 4.76, .70]); Z.toczony('szklo_waz', v, [(0, 0), (.055, 0), (.050, .015), (.022, .05), (.020, .10), (.026, .22), (.040, .31), (.036, .30), (.020, .2), (0, .12)], 20)
    g = np.random.default_rng(5)
    for i in range(23):
        q, r = g.uniform(0, 6.28), g.uniform(.03, .19); t = v + (r * np.cos(q), r * np.sin(q), .42 + g.uniform(-.06, .24) - r * .4); Z.rurka('lisc_szt', [v + (0, 0, .15), v + ((t - v)[0] * .3, (t - v)[1] * .3, .36), t], .0022, 5); d = nrm(np.array([np.cos(q), np.sin(q), .9]) + g.normal(0, .3, 3)); u = nrm(np.cross(d, (.3, .2, 1))); w_ = np.cross(d, u); mm = ('kwiat_bialy', 'kwiat_bialy', 'kwiat_czerw', 'lisc_szt', 'lisc_szt')[i % 5]; n = 6 if 'kwiat' in mm else 5; L_ = .052 if 'kwiat' in mm else .075
        for k in range(n):
            al = k * 2 * np.pi / n; e = np.cos(al) * u + np.sin(al) * w_; f = np.cross(d, e); s = lin(0, 1, 5); P = np.array([[t + e * L_ * s_ + d * (.022 * np.sin(s_ * 2.4) - .012 * s_) + f * z_ * .017 * np.sin(np.pi * min(1, s_ * .9 + .08)) for z_ in (-1, 0, 1)] for s_ in s]); Z.siatka(mm, P, na=d)
    # zielony tapczanik pod oknem W2
    Z.box('orzech', (X0 + .10, 3.18, P0), (1.16, 4.32, P0 + .12), uv='drewno'); zawin(Z, 'pasy_zielone', (X0 + .08, 1.18), (3.15, 4.35), P0 + .40, .27, zao=.018, fala=.003)
    for a, r, k in (((.62, 3.9), 20, .008), ((.70, 3.86), 40, .012), ((.66, 3.95), -15, .02)): Z.box('papier', (a[0] - .07, a[1] - .05, P0 + .41), (a[0] + .07, a[1] + .05, P0 + .41 + k), R=rot((0, 0, 1), r))
    # chodnik
    R = rot((0, 0, 1), 8.5); a, b = np.meshgrid(lin(0, 1.35, 30), lin(0, 2.7, 60)); P = np.stack([a, -b, P0 + .009 + .004 * szum2(a * 2.5, b * 2.5, 8, 1, 3) + .006 * np.exp(-((b - .9 - .2 * a) / .03) ** 2)], -1); Q = P @ R.T; Z.siatka('chodnik', Q + (.80, 6.36, 0) - (0, 0, 0), uvs=np.stack([a / 1.35, 1 - b / 2.7], -1), na=(0, 0, 1))
    # krzesła (pościel, torba i folia z nagrań pominięte: leżały tam tylko do wyprowadzki)
    def krzeslo(c, kat, zz=P0):
        R = rot((0, 0, 1), kat); c = np.array([*c, zz]); f = lambda p: np.array(p, float) @ R.T + c; bb = lambda lo, hi, **k: Z.box('meblowe', c + lo, c + hi, R=R, o=c, uv='drewno', **k)
        for s in (-1, 1): Z.rurka('meblowe', f([(s * .19, -.19, 0), (s * .175, -.18, .44)]), [.014, .02], 9, True); Z.rurka('meblowe', f([(s * .20, .23, 0), (s * .175, .18, .44), (s * .17, .22, .82)]), [.014, .02, .015], 9, True)
        bb((-.205, -.21, .42), (.205, .20, .455), faza=.01); bb((-.17, .195, .70), (.17, .215, .82), R_=None) if 0 else bb((-.17, .195, .70), (.17, .22, .82), faza=.006); bb((-.18, -.19, .37), (.18, -.17, .42)); bb((-.18, .165, .37), (.18, .185, .42)); return f, R, c
    krzeslo((2.02, 5.38), 104)
    krzeslo((2.72, 4.86), 100)
    wlacznik(Z, (1.46, YP0, P0 + 1.42), (0, 1, 0), 2); wlacznik(Z, (X1, 2.17, P0 + 1.42), (-1, 0, 0))
    # szafa (trzydrzwiowa, środek otwarty) ustawiona skośnie do narożnika
    A, C = np.array([3.05, 6.86]), np.array([3.82, 5.30]); d = nrm(C - A); w = np.linalg.norm(C - A); kat = np.degrees(np.arctan2(d[1], d[0])); o = np.array([*A, P0]); Rs = rot((0, 0, 1), kat); bx = lambda m, lo, hi, **k: Z.box(m, o + lo, o + hi, R=Rs, o=o, uv=k.pop('uv', 'drewno'), **k); G, H = .46, 1.84; f = lambda p: np.array(p, float) @ Rs.T + o
    bx('orzech', (0, .02, 0), (.03, G, H)); bx('orzech', (w - .03, .02, 0), (w, G, H)); bx('orzech', (-.02, -.015, H), (w + .02, G + .02, H + .035), faza=.008); bx('orzech', (0, .0, 0), (w, G, .10), faza=.004); bx('orzech', (0, G - .012, .1), (w, G, H)); d1, d2 = (.30, .30 + .50), (w - .10 - .50, w - .10)
    for a, b in ((0, d1[0]), (d2[1], w)): bx('orzech', (a, -.004, .10), (b, .025, H), faza=.004)
    for a, b in ((d1[1] - .01, d1[1] + .012), (d2[0] - .012, d2[0] + .01)): bx('orzech', (a, .025, .1), (b, G - .012, H))
    for a, b in (d1, d2):
        bx('orzech', (a, -.004, .11), (b, .017, H - .008), faza=.004); q = [f((a + .012, -.0055, .12)), f((b - .012, -.0055, .12)), f((b - .012, -.0055, H - .018)), f((a + .012, -.0055, H - .018))]; Z.faces('jodelka', [np.array(q)], uvs=[np.array([(0, 0), (1, 0), (1, (H - .14) / (b - a)), (0, (H - .14) / (b - a))])]); Z.box('chrom', f((b - .035 if a < w / 2 else a + .03, -.018, .95)) - .004, f((b - .035 if a < w / 2 else a + .03, -.006, 1.0)) + .004)
    bx('orzech', (d1[1], .03, 1.52), (d2[0], G - .02, 1.54)); Z.rurka('chrom', f([(d1[1], .22, 1.47), (d2[0], .22, 1.47)]), .010, 8); m = (d1[1], d2[0]); L_ = m[1] - m[0]
    for i, (mm, h) in enumerate((('sukno_turk', .62), ('posciel_szara', 1.0), ('sukno_roz', .30), ('sukno_nieb', .55), ('sukno_ciemne', .95), ('posciel_szara', .9), ('sukno_ciemne', .8))): q = m[0] + L_ * (i + .7) / 7.6; zwis(Z, mm, f((q - .012, .06, 1.42)), f((q + .014, .38, 1.42)), h, 2, .016, .05, (24, 12), seed=i, norm=Rs @ (-1, 0, 0) if i < 3 else Rs @ (-1, 0, 0))
    poducha(Z, 'posciel_szara', f((m[0] + L_ * .4, .2, 1.60)), .30, .28, .13, Rs, 14, .06); poducha(Z, 'sukno_ciemne', f((m[0] + L_ * .7, .2, 1.61)), .24, .28, .14, Rs, 14, .06, 5); poducha(Z, 'sukno_roz', f((m[0] + L_ * .5, .22, .18)), .34, .3, .16, Rs, 14, .06, 7)
    # pufa i obręcz koła
    n = 36; q, zz = np.meshgrid(lin(0, 2 * np.pi, n + 1), lin(0, 1, 14)); rr = .235 * (1 - .10 * zz) * np.where(zz > .86, np.sqrt(np.clip(1 - ((np.maximum(zz, .86) - .86) / .14) ** 2, 0, 1)) * .25 + .75 * (zz < .995), 1) * (1 + .02 * np.sin(q * 7)); Z.siatka('panterka', np.stack([4.15 + rr * np.cos(q), 5.13 + rr * np.sin(q), P0 + .80 * zz], -1), uvs=np.stack([q * .235 / .55, zz * .8 / .55], -1)); Z.toczony('panterka', (4.15, 5.13, P0 + .795), [(.18, 0), (.12, .015), (0, .02)], 24)
    q = lin(0, 2 * np.pi, 49); Rk = rot((0, 0, 1), 62) @ rot((1, 0, 0), 14); P = np.stack([.27 * np.cos(q), 0 * q, .27 * np.sin(q)], -1) @ Rk.T + (3.98, 4.93, P0 + .72); Z.rurka('emalia', P, .012, 8)
    # łóżko przy ścianie wsch., mata, obraz
    Z.box('orzech', (3.52, 3.12, P0 + .14), (4.40, 4.86, P0 + .32), uv='drewno', faza=.006); [Z.box('orzech', (3.50, a, P0), (4.41, a + .035, P0 + h), uv='drewno', faza=.008) for a, h in ((3.09, .82), (4.86, .62))]; poducha(Z, 'sukno_ciemne', (3.96, 3.98, P0 + .40), .88, 1.74, .22, zg=.02, p=.18)
    poducha(Z, 'posciel', (3.95, 4.58, P0 + .58), .58, .46, .17, rot((1, 0, 0), -18), seed=11, zg=.05); a, b = np.meshgrid(lin(0, 1, 60), lin(0, 1, 60)); hh = .09 + .16 * np.clip(szum2(a * 3.2, b * 3.6, 21, 1, 4) + .35, 0, 1) * np.maximum(np.sin(np.pi * np.clip(a, 0, 1)), 0) ** .4 * np.maximum(np.sin(np.pi * b), 0) ** .4; X = 3.46 + .9 * a; Zz = P0 + .46 + hh - np.clip((.12 - a) / .12, 0, 1) ** 1.2 * .42; Z.siatka('posciel_szara', np.stack([X, 3.2 + 1.08 * b, Zz], -1), na=(0, 0, 1))
    plat(Z, 'mata', (X1 - .012, 4.90, .92), (0, -1, 0), (0, 0, 1), 1.72, .52, (-1, 0, 0), (40, 10), lambda a, b: .008 * szum2(a * 3, b * 4, 2, 1, 3) + .006, 'pelne'); Z.box('orzech', (X1 - .03, 3.16, 1.43), (X1 - .006, 4.92, 1.452), uv='drewno', faza=.004)
    R = rot((0, 1, 0), 4); o = np.array([X1 - .016, 4.02, 1.68]); w, h = .20, .515; plat(Z, 'obraz_mb', o + R @ (-.022, w, 0), (0, -1, 0), R @ (0, 0, 1), 2 * w, h, R @ (-1, 0, 0), uvs='pelne'); Z.box('orzech', o + (-.021, -w, 0), o + (-.002, w, h), R=R, o=o)
    # piec kaflowy
    x0, x1, y0, y1 = 2.64, 3.32, YP0 + .01, YP0 + .55; zz = P0 + .02; Z.box('zaprawa', (x0 + .015, y0, P0), (x1 - .015, y1 - .015, 1.92)); r = 0
    while zz < 1.85:
        h = .205 if r not in (0, 8) else .10; e = .018 if r in (0, 8) else 0
        for k in range(3): a, b = x0 - e + (x1 - x0 + 2 * e) * k / 3, x0 - e + (x1 - x0 + 2 * e) * (k + 1) / 3; Z.box('kafel_braz', (a + .002, y1 - .02, zz + .002), (b - .002, y1 + e, zz + h - .002), faza=.007)
        for xx, s in ((x0, -1), (x1, 1)):
            for k in range(2): a, b = y0 + (y1 - .02 - y0) * k / 2, y0 + (y1 - .02 - y0) * (k + 1) / 2; Z.box('kafel_braz', (min(xx + s * e, xx - s * .02), a + .002, zz + .002), (max(xx + s * e, xx - s * .02), b - .002, zz + h - .002), faza=.007)
        zz += h; r += 1
    Z.box('kafel_braz', (x0 - .03, y0, zz), (x1 + .03, y1 + .03, zz + .05), faza=.014); Z.box('zeliwo', (x0 + .24, y1 - .005, P0 + .32), (x0 + .46, y1 + .012, P0 + .56), faza=.006); Z.box('zeliwo', (x0 + .24, y1 - .005, P0 + .15), (x0 + .46, y1 + .012, P0 + .27), faza=.006)
    k_ = np.radians(98); o = (DP[1] - .01, YP0 + .02, P0 + .012)
    with Z.ruchome('drzwi_pokoj', o, 82, typ='drzwi', srodek=[o[0] + .42 * np.cos(k_), 1.05, -(o[1] + .42 * np.sin(k_))]): drzwi(Z, o, 98, DP[1] - DP[0] - .01, 1.82)
    Z.rurka('plast_czarny', [(2.75, 3.95, SU), (2.75, 3.95, SU - .32)], .003, 5); Z.toczony('plast_czarny', (2.75, 3.95, SU - .40), [(0, .09), (.012, .085), (.018, .05), (.018, 0)], 12); Z.toczony('zarowka_pokoj', (2.75, 3.95, SU - .50), [(0, 0), (.022, .012), (.031, .04), (.024, .072), (.014, .10)], 14)


def kuchnia(Z):
    g = np.random.default_rng(9)
    # kuchnia kaflowa przy ścianie płn.: kafle białe (22×11), płyta żeliwna, ścianka
    x0, x1, y0, y1, zt = 2.60, 3.66, 2.34, YK1, .80; Z.box('zaprawa', (x0 + .012, y0 + .012, P0), (x1 - .012, y1, zt - .03)); Z.box('orzech', (x0 - .03, y0 - .05, P0), (x1 + .02, y1, P0 + .045), uv='drewno', faza=.006)
    def rzedy(os, p, s, r, z0, z1, h=.11, l=.22):
        z, k = z0, 0
        while z < z1 - .02:
            b = min(z + h, z1); a = r[0] - (l / 2 if k % 2 else 0)
            while a < r[1] - .01:
                c, d = max(a, r[0]), min(a + l, r[1])
                if d - c > .02: q = g.uniform(-.0012, .0018); lo, hi = [0, 0, z + .0022], [0, 0, b - .0022]; lo[os], hi[os] = min(p + s * (.0 + q), p - s * .015), max(p + s * q, p - s * .015); lo[1 - os], hi[1 - os] = c + .0022, d - .0022; Z.box('kafel_bialy', lo, hi, faza=.0035)
                a += l
            z = b; k += 1
    rzedy(0, x0, -1, (y0, y1), P0 + .045, zt - .045); rzedy(1, y0, -1, (x0, x1), P0 + .045, zt - .045); rzedy(0, x1, 1, (y0, y1), P0 + .045, zt - .045); rzedy(1, YK1 - .035, -1, (2.74, 3.38), zt, 1.50); Z.box('zaprawa', (2.75, YK1 - .034, zt), (3.37, YK1 + .01, 1.49)); rzedy(0, 3.38, 1, (YK1 - .035, YK1), zt, 1.50)
    for a, b in (((x0 - .008, y0 - .008, zt - .045), (x1 + .008, y0 + .03, zt)), ((x0 - .008, y0, zt - .045), (x0 + .03, y1, zt)), ((x1 - .03, y0, zt - .045), (x1 + .008, y1, zt))): Z.box('rdza', a, b, faza=.004)
    Z.box('zeliwo', (x0 + .02, y0 + .02, zt - .02), (x1 - .02, y1, zt - .002), faza=.002)
    for c in ((3.44, 2.57), (3.02, 2.57), (3.44, 2.80)): [Z.toczony('zeliwo', (*c, zt - .002), [(r - .024, 0), (r - .022, .004), (r - .002, .004), (r, 0)], 28) for r in (.03, .06, .09, .115)]
    Z.box('zeliwo', (3.0, y0 - .014, .34), (3.26, y0 + .0, .56), faza=.006); Z.box('zeliwo', (3.0, y0 - .014, .20), (3.26, y0, .30), faza=.005); Z.box('zeliwo', (3.38, y0 - .014, .30), (3.60, y0, .56), faza=.006)
    Z.rurka('chrom', [(x0 + .05, y0 - .055, .70), (x1 + .02, y0 - .055, .70)], .010, 8, True); [Z.rurka('chrom', [(a, y0, .70), (a, y0 - .055, .70)], .007, 6) for a in (x0 + .1, x1 - .05)]
    for i, (a, l, k) in enumerate(((3.42, .9, 9), (3.50, .78, 13), (3.57, .7, 6))): Z.box('deski', (a - .03, y0 - .09 - .022 * i, P0), (a + .03, y0 - .072 - .022 * i, P0 + l * .72), uv='drewno', faza=.003, R=rot((0, 1, 0), k - 8) @ rot((1, 0, 0), -7))
    # czajnik, garnek, talerz, drewienko, pogrzebacz
    c = np.array([2.86, 2.63, zt]); Z.toczony('emalia', c, [(0, 0), (.10, 0), (.125, .012), (.13, .03), (.118, .03), (.10, .012), (0, .01)], 30); c = c + (0, 0, .02); Z.toczony('emalia_czerw', c, [(0, 0), (.088, 0), (.098, .02), (.097, .07), (.083, .125), (.060, .148), (.058, .156), (.03, .168), (0, .172)], 30); Z.toczony('plast_czarny', c + (0, 0, .172), [(.006, 0), (.012, .010), (.010, .02), (0, .024)], 12)
    Z.rurka('emalia_czerw', c + np.array([(-.07, -.05, .05), (-.115, -.075, .085), (-.128, -.085, .135)]), [.022, .015, .011], 10); u = lin(0, np.pi, 14); Z.rurka('emalia_czerw', c + np.stack([.08 * np.cos(u), .06 * np.cos(u), .14 + .085 * np.sin(u)], -1), .006, 7)
    naczynie(Z, 'emalia_nieb', (3.24, 2.71, zt), .115, .118, .17); Z.toczony('rdza', (3.24, 2.71, zt + .165), [(.124, 0), (.12, .012), (.06, .024), (0, .028)], 30); Z.toczony('plast_czarny', (3.24, 2.71, zt + .19), [(.008, 0), (.016, .012), (.012, .024), (0, .026)], 12)
    Z.box('drewno_jasne2', (2.66, 2.80, zt), (2.84, 2.85, zt + .04), R=rot((0, 0, 1), 25), uv='drewno', faza=.004); u = lin(0, np.pi, 18); Z.rurka('rdza', np.stack([np.full(18, x0 - .03) - .02 * np.sin(u), 2.60 + .13 * np.cos(u), zt + .02 - .20 * np.sin(u) ** .8], -1), .004, 6)
    # wałek ceraty na ściance, półka z szufladkami, pokrywki
    Z.toczony('plast_czarny', (2.72, YK1 - .055, 1.545), [(0, 0), (.036, 0), (.042, .01), (.042, .64), (.036, .65), (0, .65)], 18, rot((0, 1, 0), 90)); poducha(Z, 'pasy_zielone', (3.05, YK1 - .06, 1.60), .30, .07, .05, None, 12, .02)
    Z.box('meblowe', (3.36, YK1 - .13, 1.66), (3.92, YK1, 1.675), uv='drewno', faza=.003); Z.box('meblowe', (3.36, YK1 - .125, 1.775), (3.92, YK1, 1.79), uv='drewno', faza=.003); [Z.box('meblowe', (a, YK1 - .125, 1.66), (a + .012, YK1, 1.79), uv='drewno') for a in (3.36, 3.908)]
    for i in range(5): a = 3.374 + .107 * i; Z.box('krem', (a + .002, YK1 - .132, 1.68), (a + .104, YK1 - .02, 1.77), faza=.004); Z.toczony('orzech', (a + .053, YK1 - .132, 1.725), [(0, .014), (.008, .012), (.005, 0)], 10, rot((1, 0, 0), 90))
    for i, c in enumerate(((3.45, .045), (3.62, .04), (3.78, .045))): Z.toczony('emalia', (c[0], YK1 - .07, 1.79), [(0, 0), (c[1], 0), (c[1] * 1.05, .06), (c[1] * .8, .085), (0, .09)], 18)
    for z, r in ((1.62, .085), (1.80, .075)): Z.toczony('emalia', (4.12, YK1 - .010, z), [(r, 0), (r * .96, .010), (r * .5, .022), (0, .026)], 26, rot((1, 0, 0), 90)); Z.toczony('plast_czarny', (4.12, YK1 - .034, z), [(.007, 0), (.013, .012), (0, .02)], 10, rot((1, 0, 0), 90))
    # stolik z ceratą i termosem
    x0, x1, y0, y1, zt = 3.76, 4.38, 2.44, 2.89, .84; [Z.box('meblowe', (a, b, P0), (a + .045, b + .045, zt), uv='drewno', faza=.004) for a in (x0 + .02, x1 - .065) for b in (y0 + .02, y1 - .065)]; Z.box('meblowe', (x0 + .02, y0 + .02, zt - .1), (x1 - .02, y1 - .02, zt), uv='drewno'); zawin(Z, 'cerata', (x0, x1), (y0, y1), zt + .006, .15, zao=.004, fala=.007, seed=3)
    c = (4.02, 2.74, zt + .007); Z.toczony('rdza', c, [(0, 0), (.040, 0), (.042, .008), (.042, .19), (.036, .205)], 22); Z.toczony('chrom', c, [(.043, .0), (.0435, .02)], 22); Z.toczony('emalia', (c[0], c[1], c[2] + .205), [(.034, 0), (.036, .004), (.040, .072), (.038, .075), (0, .075)], 22); Z.box('papier', (4.18, 2.60, zt + .01), (4.32, 2.66, zt + .035), R=rot((0, 0, 1), 24), faza=.003)
    # ręcznik i zasłona przy drzwiach do pokoju
    zwis(Z, 'recznik', (2.62, YK1 - .06, 1.98), (2.72, YK1 - .06, 1.98), .62, 3, .02, .02, (50, 12), (0, -1, 0), .15, 2); Z.rurka('rdza', [(2.62, YK1, 2.0), (2.62, YK1 - .04, 1.985), (2.62, YK1 - .05, 2.0)], .004, 6); zwis(Z, 'zaslona_nieb', (2.53, YK1 - .05, 2.12), (2.64, YK1 - .045, 2.12), 1.72, 4, .018, 0, (90, 16), (0, -1, 0), .25, 5); Z.rurka('chrom', [(1.55, YK1 - .05, 2.13), (2.68, YK1 - .05, 2.13)], .008, 8, True)
    # szafka narożna z naczyniami, ręcznik w kratę
    Z.box('krem', (3.92, YK0 + .02, P0 + .05), (X1 - .01, .74, .76), faza=.004); Z.box('cerata', (3.89, YK0 + .01, .76), (X1 - .005, .77, .785), faza=.004); [Z.box('krem', (3.905, a, P0 + .09), (3.922, b, .73), faza=.005) for a, b in ((.22, .47), (.48, .73))]
    naczynie(Z, 'emalia', (4.14, .56, .786), .10, .165, .085); naczynie(Z, 'emalia', (4.14, .56, .845), .08, .13, .05); naczynie(Z, 'emalia_czerw', (4.28, .29, .786), .08, .12, .10); Z.toczony('chrom', (4.02, .36, .786), [(0, 0), (.06, 0), (.065, .03), (.05, .09), (.02, .11), (0, .115)], 20)
    Z.box('meblowe', (X1 - .022, .32, 1.52), (X1, 1.0, 1.60), uv='drewno', faza=.004); [Z.rurka('rdza', [(X1 - .02, a, 1.56), (X1 - .06, a, 1.55), (X1 - .062, a, 1.58)], .0035, 6) for a in (.42, .60, .78, .94)]; zwis(Z, 'posciel', (X1 - .05, .52, 1.55), (X1 - .05, .70, 1.55), .42, 2, .016, .02, (30, 10), (-1, 0, 0), .2, 9); zwis(Z, 'sukno_turk', (X1 - .055, .74, 1.55), (X1 - .055, .84, 1.55), .36, 1, .014, .02, (20, 10), (-1, 0, 0), .2, 3)
    # kredens przy ścianie płd.
    x0, x1, y1 = 2.62, 3.70, .62; Z.box('krem', (x0, YK0 + .015, P0 + .05), (x1, y1, .84), faza=.004); Z.box('krem', (x0 - .015, YK0 + .015, .84), (x1 + .015, y1 + .02, .865), faza=.005); Z.box('emalia_jasnonieb', (x0 + .01, YK0 + .02, .865), (x1 - .01, y1 + .005, .868))
    for i in range(3): a = x0 + (x1 - x0) * i / 3; Z.box('krem', (a + .012, y1, P0 + .10), (a + (x1 - x0) / 3 - .012, y1 + .016, .64), faza=.006); Z.box('krem', (a + .012, y1, .66), (a + (x1 - x0) / 3 - .012, y1 + .016, .82), faza=.006); Z.toczony('chrom', (a + (x1 - x0) / 6, y1 + .016, .74), [(0, .02), (.011, .016), (.006, 0)], 12, rot((1, 0, 0), -90))
    zg0, zg1, yg = 1.26, 2.06, .48; Z.box('krem', (x0, YK0 + .015, zg0), (x0 + .02, yg, zg1)); Z.box('krem', (x1 - .02, YK0 + .015, zg0), (x1, yg, zg1)); Z.box('krem', (x0 - .01, YK0 + .015, zg1), (x1 + .01, yg + .015, zg1 + .025), faza=.005); Z.box('krem', (x0, YK0 + .015, zg0), (x1, yg, zg0 + .02), faza=.003); Z.box('ciemne', (x0 + .02, YK0 + .016, zg0 + .02), (x1 - .02, yg - .03, zg1 - .002)); [Z.box('krem', (a, YK0 + .015, .868), (a + .02, YK0 + .24, zg0), faza=.003) for a in (x0, x1 - .02)]
    for i in range(3):
        a, b = x0 + (x1 - x0) * i / 3 + .004, x0 + (x1 - x0) * (i + 1) / 3 - .004
        for p, q in (((a, zg0 + .022), (a + .055, zg1 - .004)), ((b - .055, zg0 + .022), (b, zg1 - .004)), ((a + .055, zg0 + .022), (b - .055, zg0 + .085)), ((a + .055, zg1 - .065), (b - .055, zg1 - .004))): Z.box('krem', (p[0], yg - .018, p[1]), (q[0], yg + .004, q[1]), faza=.004)
        plat(Z, 'szklo_fakt', (b - .055, yg - .012, zg0 + .085), (-1, 0, 0), (0, 0, 1), b - a - .11, zg1 - zg0 - .15, (0, 1, 0)); Z.box('krem', (a + .015 if i else b - .04, yg + .004, 1.55), (a + .03 if i else b - .025, yg + .022, 1.60), faza=.004)
    Z.toczony('szklo_waz', (2.92, .40, .868), [(0, 0), (.055, 0), (.075, .05), (.06, .11), (.026, .15), (.022, .20), (.030, .215)], 24); naczynie(Z, 'emalia', (3.18, .42, .868), .055, .11, .022); Z.toczony('papier', (3.42, .36, .868), [(.022, 0), (.056, 0), (.056, .11), (.022, .11)], 24); naczynie(Z, 'emalia', (3.56, .44, .868), .034, .042, .085); Z.toczony('kafel_braz', (2.74, .36, .868), [(0, 0), (.04, 0), (.055, .04), (.05, .10), (.035, .12), (0, .125)], 20)
    # boazeria i leżanka w rogu płd.-zach.
    for a, b, os in ((X0, 2.58, 0), (YK0, 1.02, 1)):
        n = int((b - a) / .105)
        for i in range(n): p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n; Z.box('orzech', (p + .001, YK0, P0), (q - .001, YK0 + .013, 1.13), uv='drewno', faza=.004) if os == 0 else Z.box('orzech', (X0, p + .001, P0), (X0 + .013, q - .001, 1.13), uv='drewno', faza=.004)
    Z.box('plast_czarny', (X0, YK0, 1.13), (2.58, YK0 + .020, 1.142)); Z.box('plast_czarny', (X0, YK0, 1.13), (X0 + .020, 1.02, 1.142)); Z.box('orzech', (.55, YK0 + .02, P0 + .22), (2.45, .88, P0 + .36), uv='drewno', faza=.008); [Z.box('orzech', (a, b, P0), (a + .06, b + .06, P0 + .22)) for a in (.58, 2.36) for b in (.24, .80)]; poducha(Z, 'posciel_szara', (1.50, .54, P0 + .43), 1.88, .68, .17, zg=.02, p=.2)
    poducha(Z, 'mata_nieb', (2.0, .55, P0 + .56), .5, .42, .11, seed=4, zg=.05)
    # stół pod oknem, krzesło, lodówka z radiem
    x0, x1, y0, y1, zt = X0 + .07, .86, 1.16, 2.18, .88; [Z.box('meblowe', (a, b, P0), (a + .05, b + .05, zt - .02), uv='drewno', faza=.004) for a in (x0 + .03, x1 - .08) for b in (y0 + .03, y1 - .08)]; Z.box('meblowe', (x0 + .03, y0 + .03, zt - .12), (x1 - .03, y1 - .03, zt - .003), uv='drewno'); zawin(Z, 'cerata', (x0, x1), (y0, y1), zt, .20, zao=.004, fala=.010, seed=7); naczynie(Z, 'emalia', (.62, 1.36, zt + .004), .032, .042, .085); naczynie(Z, 'szklo_waz', (.48, 1.75, zt + .004), .03, .036, .10); naczynie(Z, 'emalia', (.60, 1.88, zt + .004), .06, .115, .02)
    x0, x1, y0, y1, h = X0 + .06, .80, 2.30, 2.88, P0 + 1.24; Z.box('emalia', (x0, y0, P0 + .06), (x1, y1, h), faza=.03); Z.box('emalia', (x1 + .004, y0 + .008, P0 + .10), (x1 + .045, y1 - .008, h - .01), faza=.018); Z.box('chrom', (x1 + .045, y0 + .04, .96), (x1 + .072, y0 + .062, 1.20), faza=.006); Z.box('plast_czarny', (x0 + .03, y0 + .03, P0), (x1 - .03, y1 - .03, P0 + .07))
    c = np.array([.44, 2.60, h]); b_, l_ = np.meshgrid(lin(0, 1, 41), [-.215, -.209, .209, .215]); an = 2 * np.pi * b_ + np.pi / 4; e = (np.abs(np.cos(an)) ** 7 + np.abs(np.sin(an)) ** 7) ** (-1 / 7); s_ = np.where(np.abs(l_) > .21, .965, 1)
    P = np.stack([c[0] + .092 * np.cos(an) * e * s_, c[1] + l_, c[2] + .122 + .110 * np.sin(an) * e * s_], -1); t_ = Z.kafel['plast_krem']; Z.siatka('plast_krem', P, uvs=np.stack([l_ / t_, b_ * .8 / t_], -1), odwroc=True)
    for q, sg in ((0, 1), (-1, -1)): R_ = P[q, :-1]; m = R_.mean(0); Z.faces('plast_krem', [np.array([m, R_[k], R_[(k + 1) % 40]][::sg]) for k in range(40)])
    f = c[0] + .092; Z.box('orzech', (f - .010, c[1] - .195, h + .030), (f + .003, c[1] + .195, h + .214), uv='drewno', faza=.003); plat(Z, 'glosnik', (f + .0045, c[1] - .185, h + .040), (0, 1, 0), (0, 0, 1), .235, .164, (1, 0, 0)); plat(Z, 'skala', (f + .0045, c[1] + .062, h + .110), (0, 1, 0), (0, 0, 1), .120, .094, (1, 0, 0), uvs='pelne')
    Z.box('chrom', (f + .003, c[1] + .054, h + .038), (f + .007, c[1] + .058, h + .206), faza=.001); [Z.toczony('plast_krem', (f + .002, c[1] + a, h + .072), [(0, .024), (.012, .023), (.019, .021), (.021, .016), (.022, 0)], 28, rot((0, 1, 0), 90)) for a in (.090, .153)]
    for a in (-.17, .17): Z.box('plast_czarny', (c[0] - .07, c[1] + a - .015, h - .001), (c[0] + .07, c[1] + a + .015, h + .014))
    # krzesło przy stole
    c = np.array([1.16, 1.62, P0]); R = rot((0, 0, 1), -86); f = lambda p: np.array(p, float) @ R.T + c
    for s in (-1, 1): Z.rurka('orzech', f([(s * .19, .19, 0), (s * .175, .18, .44)]), [.014, .02], 9, True); Z.rurka('orzech', f([(s * .20, -.23, 0), (s * .175, -.18, .44), (s * .17, -.22, .86)]), [.014, .02, .015], 9, True)
    for lo, hi in (((-.205, -.20, .42), (.205, .21, .455)), ((-.17, -.225, .74), (.17, -.20, .86)), ((-.17, -.215, .58), (.17, -.195, .63))): Z.box('orzech', c + lo, c + hi, R=R, o=c, uv='drewno', faza=.008)
    Z.rurka('plast_czarny', [(2.3, 1.45, SU - .1), (2.3, 1.45, SU - .30)], .003, 5); Z.toczony('plast_czarny', (2.3, 1.45, SU - .38), [(0, .09), (.012, .085), (.018, .05), (.018, 0)], 12); Z.toczony('zarowka_kuchnia', (2.3, 1.45, SU - .48), [(0, 0), (.022, .012), (.031, .04), (.024, .072), (.014, .10)], 14)


def wlacznik(Z, o, na, klawisze=1):
    """Natynkowy włącznik z rurką przewodu do sufitu (kadr t0220.68); o = środek na ścianie, na = normalna ściany (oś x albo y)."""
    o, na = np.array(o, float), np.array(na, float); t = np.array([-na[1], na[0], 0.]); b = lambda c, w, h, g0, g1: np.sort([o + t * (c - w) + na * g0 - (0, 0, h), o + t * (c + w) + na * g1 + (0, 0, h)], 0)
    Z.box('plast_krem', *b(0, .041, .046, 0, .020), faza=.007); Z.box('plast_czarny', *b(0, .021, .029, .019, .0205))
    for k in range(klawisze): c = (k + .5) * .038 / klawisze - .019; Z.box('plast_krem', *b(c, .0185 / klawisze, .027, .018, .026), R=rot(t, 4 if k else -4), o=o + na * .02, faza=.002)
    Z.rurka('plast_krem', [o + na * .008 + (0, 0, .045), o + na * .008 + (0, 0, SU - .10 - o[2])], .008, 8)


def dach_sieni(x, y):
    """Spód deskowania nad sienią: jeden spadek ku wschodowi, pod dachem przybudówki."""
    return np.interp(np.asarray(x, float), [B.D, XS1], [1.99, 1.40]) + 0 * np.asarray(y, float)


def sien(Z):
    xw = B.D + .012; m = 'sien_deski'; T_ = Z.kafel[m]; g = np.random.default_rng(14)
    x_, y_ = np.meshgrid(lin(B.D - .02, XS1 + .02, 60), lin(YS0 - .03, YS1 + .03, 56)); Z.siatka('klepisko', np.stack([x_, y_, PS + .018 * szum2(x_ * 1.5, y_ * 1.5, 31, 1, 3) + .004 * szum2(x_ * 9, y_ * 9, 8, 1, 2) - .012 * np.exp(-((x_ - 5.35) / .35) ** 2 - ((y_ - .5) / .7) ** 2)], -1), na=(0, 0, 1)); Z.box('ciemne', (B.D, YS0 - .1, PS - .1), (XS1, YS1, PS - .012)); Z.box('beton', (4.95, .0, PS - .02), (5.70, YS0 + .02, PS + .012), uv='drewno', faza=.006)
    def pas(os, p, r, z0, zf, na, otw=()):     # poziome deski na ścianie
        z = z0
        while z < 2.4:
            h = g.uniform(.15, .19); R = sorted({r[0], r[1], *[q for o in otw if o[2] < z + h / 2 < o[3] for q in o[:2]]})
            for a, b in zip(R, R[1:]):
                if any(o[0] <= a + 1e-6 and o[1] >= b - 1e-6 and o[2] < z + h / 2 < o[3] for o in otw): continue
                n = max(2, int((b - a) / .12)); s = lin(a, b, n); t = np.minimum(z + h - .005, zf(s)); d = p + na[os] * (.012 + g.uniform(-.004, .006)); lo = np.minimum(z, t)
                if (t - lo).max() < .01: continue
                P = np.array([[[d - na[os] * e, s_, q] if os == 0 else [s_, d - na[os] * e, q] for s_, q in zip(s, qq)] for e, qq in ((.012, lo - .002), (.0, lo + .003), (0, t - .003), (.012, t + .002))]); off = np.floor(g.uniform(0, 6)) / 6; hh = np.stack([lo - lo, lo - lo + .003, t - lo - .003, t - lo]); U = np.stack([np.broadcast_to(s, hh.shape) / T_ + g.uniform(0, 3), hh / T_ + off + .006], -1); Z.siatka(m, P, uvs=U, na=na)
            z += h
    pas(0, xw, (YS0, YS1), PS, lambda s: dach_sieni(np.full_like(s, xw), s), (1, 0, 0), [(DRZWI_SK[0] - .085, DRZWI_SK[1] + .085, P0 - .05, P0 + 1.885)]); pas(0, XS1, (YS0, YS1), PS, lambda s: dach_sieni(np.full_like(s, XS1), s), (-1, 0, 0)); pas(1, YS1, (B.D, XS1), PS, lambda s: dach_sieni(s, np.full_like(s, YS1)), (0, -1, 0)); pas(1, YS0, (B.D, XS1), PS, lambda s: dach_sieni(s, np.full_like(s, YS0)), (0, 1, 0), [(4.93, 5.72, PS - 1, 1.50)]); Z.box('rdzen', (B.D, YS1 + .001, -.45), (XS1, YS1 + .05, 2.2))
    a = YS0
    while a < YS1 - .01:   # deski sufitu w spadku dachu
        b = min(a + g.uniform(.15, .21), YS1); xs = lin(B.D, XS1, 26); P = np.array([[(x, y, float(dach_sieni(x, .5 * (a + b))) + g_) for x in xs] for y, g_ in ((a + .001, .01), (a + .004, 0), (b - .004, 0), (b - .001, .01))]); Z.siatka('sien_ciemne', P, uvs=np.stack(np.broadcast_arrays(xs[None] / T_ + g.uniform(0, 3), np.array([[0], [.004], [b - a - .004], [b - a]]) / T_ + np.floor(g.uniform(0, 6)) / 6 + .006), -1), na=(0, 0, -1)); a = b
    for y in (.95, 2.0): xs = np.array([B.D, 5.2, XS1]); z = dach_sieni(xs, y); Z.siatka('sien_ciemne', np.array([[(x, y + d, zz + e) for x, zz in zip(xs, z)] for d, e in ((-.04, .02), (-.04, -.07), (.04, -.07), (.04, .02))]), uvs=np.stack(np.broadcast_arrays(xs[None] / T_, np.array([[.01], [.05], [.10], [.13]])), -1), na=None)
    # schodki z matą, próg
    Z.box('schodek', (B.D, DRZWI_SK[0] - .10, PS - .03), (4.98, DRZWI_SK[1] + .12, PS + .18), faza=.022); Z.box('drzwi_biale', (B.D - .01, DRZWI_SK[0] - .02, P0 - .06), (B.D + .05, DRZWI_SK[1] + .02, P0 + .012), uv='drewno', faza=.008); poducha(Z, 'mata_nieb', (4.80, 1.56, PS + .19), .32, .66, .03, zg=.02, seed=3, p=.2); poducha(Z, 'mata_nieb', (5.22, 1.5, PS + .012), .40, .70, .025, zg=.015, seed=6, p=.2)
    k_ = np.radians(14); o = (B.D + .035, DRZWI_SK[1] - .01, P0 + .012)
    with Z.ruchome('drzwi_kuchnia', o, -104, typ='drzwi', srodek=[o[0] + .42 * np.cos(k_), 1.05, -(o[1] + .42 * np.sin(k_))]): drzwi(Z, o, 14, DRZWI_SK[1] - DRZWI_SK[0] - .01, 1.77)
    # wiadra
    naczynie(Z, 'emalia', (6.35, 1.88, PS + .004), .10, .135, .27, ucho=.5); naczynie(Z, 'emalia_jasnonieb', (6.30, 1.42, PS + .004), .15, .19, .20); poducha(Z, 'papier', (6.30, 1.42, PS + .20), .30, .28, .12, seed=9, zg=.10, n=18); naczynie(Z, 'emalia', (5.98, 1.02, PS + .004), .11, .15, .28, ucho=-.6); q = lin(0, 2 * np.pi, 33); Z.rurka('plast_zolty', np.stack([5.98 + .153 * np.cos(q), 1.02 + .153 * np.sin(q), np.full(33, PS + .288)], -1), .006, 6); naczynie(Z, 'emalia_czerw', (6.72, 1.02, PS + .004), .10, .14, .22); naczynie(Z, 'zeliwo', (6.85, 2.2, PS + .004), .15, .16, .22)
    # wieszak z ubraniami na ścianie wsch., półka z garnkiem, miotła
    x = XS1 - .03; Z.box('meblowe', (x - .015, .62, 1.20), (x + .01, 1.62, 1.27), uv='drewno', faza=.004); [Z.rurka('rdza', [(x - .01, a, 1.23), (x - .06, a, 1.21), (x - .065, a, 1.245)], .004, 6) for a in (.72, .92, 1.12, 1.32, 1.52)]
    for i, (a, w, h, mm) in enumerate(((1.10, .40, .74, 'sukno_nieb'), (1.34, .26, .66, 'posciel_szara'), (.84, .24, 1.0, 'sukno_turk'), (1.16, .30, 1.10, 'sukno_ciemne'), (.68, .20, .95, 'posciel_szara'))): zwis(Z, mm, (x - .16 + .030 * i, a - w / 2, 1.235 - .01 * i), (x - .16 + .030 * i, a + w / 2, 1.235 - .01 * i), h, 1.5, .050, .05, (60, 30), (-1, 0, 0), -.45, i)
    Z.box('deski', (XS1 - .20, 1.72, .78), (XS1 - .01, 2.50, .81), uv='drewno', faza=.005); [Z.box('deski', (XS1 - .16, a, .62), (XS1 - .01, a + .03, .78), uv='drewno') for a in (1.85, 2.35)]; naczynie(Z, 'zeliwo', (XS1 - .11, 2.02, .81), .075, .085, .13); naczynie(Z, 'emalia', (XS1 - .11, 2.28, .81), .06, .065, .10)
    Z.rurka('drewno_jasne2', [(6.98, 2.52, PS + .22), (7.10, 2.60, 1.02)], .012, 8, True)
    for i in range(70): a = g.normal(0, 1, 2); Z.rurka('pnacza', [(6.98, 2.52, PS + .26), (6.96 + .02 * a[0], 2.50 + .03 * a[1], PS + .12), (6.93 + .05 * a[0], 2.47 + .06 * a[1], PS + .005)], [.003, .002, .001], 3)


def buduj(Z):
    Z.kafel['drewno_jasne2'] = 1.2; Z.strefa = 'powloka'; powloka(Z); Z.strefa = 'pokoj'; pokoj(Z); Z.strefa = 'kuchnia'; kuchnia(Z); Z.strefa = 'sien'; sien(Z)


MATERIALY['drewno_jasne2'] = ('drewno_jasne', 1.2, None, .8, 0, '')
