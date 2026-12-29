"""Wnętrze: pokój, kuchnia, sień. Położenia mebli z kamer SfM (narzedzia/sfm/pokoj.py, kuchnia.py), ±10–20 cm; to, czego nie widać, opisane w docs/ZALOZENIA.md."""
import os

import numpy as np

import bryla as B
import telewizor
from lib import _Strefa, fbm1, model, nrm, rot, szum2
from zewnatrz import DRZWI_SK, OKNA, pr

W = B.WN; P0, PS, SU = B.PODLOGA, B.PODLOGA_SIEN, B.SUFIT; X0, X1, YK0, YK1, YP0, YP1 = (W[k] for k in ('x0', 'x1', 'yk0', 'yk1', 'yp0', 'yp1')); DP = (1.44, 2.28); HD = P0 + 1.84   # drzwi kuchnia → pokój
XS1, YS0, YS1 = B.XA - .13, .12, B.Y_SIEN - .06          # sień w świetle
MATERIALY = {
    'tap_kuchnia': ('tapeta_kuchnia', 1.38, None, .85, 0, ''), 'tap_pokoj': ('tapeta_pokoj', 1.06, None, .85, 0, ''), 'podl_kuchnia': ('podloga', 1.8, None, .8, 0, ''), 'podl_pokoj': ('podloga_pokoj', 1.7, None, .55, 0, ''),
    'sufit': ('sufit', 1.6, None, .92, 0, ''), 'sien_ciemne': ('sien_ciemne', .95, None, .8, 0, ''), 'sien_deski': ('sien', 1.15, None, .75, 0, ''), 'drzwi_biale': ('drzwi_biale', 1.4, None, .5, 0, ''), 'chodnik': ('chodnik', 1, None, .95, 0, ''), 'narzuta': ('narzuta', 1, None, .92, 0, ''),
    'pasy_zielone': ('pasy_zielone', .22, None, .93, 0, ''), 'mata': ('mata', 1, None, .95, 0, ''), 'orzech': ('orzech', 1.6, None, .38, 0, ''), 'meblowe': ('meblowe', 1.6, None, .33, 0, ''), 'boazeria': ('boazeria', 1.6, None, .4, 0, ''),
    'cerata': ('cerata', 1.4, None, .4, 0, ''), 'kafel_bialy': ('kafel_bialy', .6, None, .16, 0, ''), 'kafel_braz': ('kafel_braz', .7, None, .14, 0, ''), 'szklo_fakt': ('szklo_fakt', .4, None, .15, 0, ''), 'panterka': ('panterka', .55, None, .95, 0, ''),
    'plamy': ('plamy', 1, None, .9, 0, 'dwie alfa'), 'kilim': ('kilim', 1, None, .95, 0, ''), 'obraz_lodz': ('obraz_lodz', 1, None, .35, 0, ''), 'obraz_mb': ('obraz_mb', 1, None, .3, 0, ''),
    'krem': ('krem', 1.2, None, .4, 0, ''), 'krem_kr': ('krem_kr', .5, None, .5, 0, ''), 'drzwi_biale_kr': ('drzwi_biale_kr', .5, None, .5, 0, ''), 'plast_krem': ('plast_krem', .5, None, .4, 0, ''), 'plast_zolty': (None, 1, (.55, .42, .08), .4, 0, ''),
    'klepisko': ('klepisko', 1.6, None, .95, 0, ''), 'schodek': ('schodek', 1.1, None, .9, 0, ''), 'glosnik': ('glosnik', .12, None, .95, 0, ''), 'skala': ('skala', 1, None, .15, 0, ''), 'zarowka_kuchnia': (None, 1, (.10, .10, .10), .4, 0, ''), 'zarowka_pokoj': (None, 1, (.10, .10, .10), .4, 0, ''),
    # powierzchnie skrzydeł i wnęk, światło na wierzchołkach (lista WIERZCH w narzedzia/bake.sh)
    'krem_w': ('krem', 1.2, None, .4, 0, ''), 'krem_w_kr': ('krem_kr', .5, None, .5, 0, ''), 'orzech_w': ('orzech', 1.6, None, .38, 0, ''), 'jodelka_w': ('jodelka', 1, None, .32, 0, ''), 'meblowe_w': ('meblowe', 1.6, None, .33, 0, ''), 'szklo_fakt_w': ('szklo_fakt', .4, None, .15, 0, ''), 'szyba_w': (None, 1, (.75, .82, .80), .06, 0, 'szyba'), 'ciemne_w': (None, 1, (.018, .016, .014), 1, 0, ''),
    # pobrane modele: narzedzia/modele.py
    'trzonek': ('zarowka', 1, None, .4, 0, 'dwie'), 'banka_kuchnia': ('banka', 1, None, .1, 0, 'dwie alfa'), 'banka_pokoj': ('banka', 1, None, .1, 0, 'dwie alfa'), 'czajnik': ('czajnik', 1, None, .2, 0, 'dwie'), 'kubek': ('kubek', 1, None, .2, 0, ''), 'krzeslo': ('krzeslo', 1, None, .6, 0, ''), 'czajnik_pokr': ('czajnik_pokr', 1, None, .2, 0, 'dwie'),
    'garnek': ('garnek', 1, None, .2, 0, ''), 'garnek_pokr': ('garnek_pokr', 1, None, .3, 0, ''), 'termos': ('termos', 1, None, .35, 0, ''), 'lopata': ('lopata', 1, None, .7, 0, ''),
    'lodowka_a': ('lodowka_a', 1, None, .5, 0, ''), 'lodowka_b': ('lodowka_b', 1, None, .5, 0, ''), 'lodowka_wn_a': ('lodowka_a', 1, None, .5, 0, ''), 'lodowka_wn_b': ('lodowka_b', 1, None, .5, 0, ''), 'lodowka_polka': ('lodowka_polka', 1, None, .5, 0, 'alfa'),
    'emalia': ('emalia', .9, None, .2, 0, ''), 'emalia_nieb': (None, 1, (.035, .06, .17), .22, 0, ''), 'emalia_czerw': (None, 1, (.30, .012, .020), .16, 0, ''), 'emalia_jasnonieb': (None, 1, (.16, .34, .46), .25, 0, ''),
    'plyta_kuchni': (None, 1, (.030, .027, .025), .55, .3, ''), 'fajerka': (None, 1, (.19, .175, .16), .40, .45, 'dwie'), 'zeliwo': (None, 1, (.028, .025, .023), .55, .4, ''), 'chrom': (None, 1, (.48, .48, .47), .25, .25, ''), 'plast_czarny': (None, 1, (.014, .014, .015), .4, 0, ''), 'lustro': (None, 1, (.30, .28, .19), .12, 0, ''),
    'chlebak': (None, 1, (.60, .59, .55), .28, 0, ''), 'lampa': ('lampa', 1, None, .5, 0, 'dwie alfa'), 'banka_lampy': ('klosz', 1, None, .1, 0, 'dwie alfa'), **telewizor.MATERIALY,
    'posciel': ('plotno', .25, None, .95, 0, 'dwie'), 'posciel_szara': ('koc', .4, None, .95, 0, 'dwie'), 'sukno_ciemne': (None, 1, (.022, .025, .035), .95, 0, 'dwie'), 'sukno_nieb': (None, 1, (.40, .50, .60), .95, 0, 'dwie'), 'sukno_turk': (None, 1, (.10, .42, .42), .95, 0, 'dwie'),
    'sukno_roz': (None, 1, (.52, .27, .26), .95, 0, 'dwie'), 'zaslona_nieb': (None, 1, (.030, .055, .15), .92, 0, 'dwie'), 'recznik': (None, 1, (.58, .42, .36), .95, 0, 'dwie'), 'mata_nieb': ('mata_nieb', .5, None, .95, 0, ''),
    'sien_tynk': ('sien_tynk', 1.0, None, .9, 0, ''), 'koszula': ('koszula', .12, None, .93, 0, 'dwie'), 'koszula_jasna': ('koszula_jasna', .12, None, .93, 0, 'dwie'), 'dzins': ('dzins', .10, None, .95, 0, 'dwie'), 'zelazo': (None, 1, (.050, .034, .026), .7, .3, ''), 'plaszcz_ciemny': ('plaszcz_ciemny', .16, None, .95, 0, 'dwie'), 'kurtka_ziel': ('kurtka_ziel', .14, None, .9, 0, 'dwie'), 'plaszcz_braz': ('plaszcz_braz', .16, None, .95, 0, 'dwie'),
    'ubytki': ('ubytki', 1, None, .95, 0, 'alfa'), 'pajeczyny': ('pajeczyny', 1, None, .98, 0, 'dwie alfa'), 'cyna': (None, 1, (.215, .185, .160), .42, .15, 'dwie'),
    'platki': ('sien', .5, None, .7, 0, 'dwie'), 'platki_wapno': (None, 1, (.60, .61, .56), .9, 0, 'dwie'), 'lisc_suchy': (None, 1, (.17, .085, .045), .85, 0, 'dwie'), 'plast_ziel': (None, 1, (.03, .30, .16), .35, 0, ''),
    'kwiat_bialy': (None, 1, (.68, .60, .60), .8, 0, 'dwie'), 'kwiat_czerw': (None, 1, (.35, .02, .03), .8, 0, 'dwie'), 'lisc_szt': (None, 1, (.03, .09, .035), .7, 0, 'dwie'), 'szklo_waz': (None, 1, (.62, .66, .62), .08, 0, ''), 'papier': (None, 1, (.66, .62, .52), .9, 0, 'dwie'), 'skaj': (None, 1, (.20, .23, .15), .5, 0, ''),
    # kuchnia_meble.py; trzon: narzedzia/trzon.py
    'trzon': ('trzon', 1, None, .85, 0, ''), 'sadza': (None, 1, (.012, .011, .010), .95, 0, ''), 'wegiel': (None, 1, (.014, .013, .014), .42, 0, ''), 'plyta_rama': ('drzwiczki', .5, None, .8, 0, ''), 'drzwiczki': ('drzwiczki', .5, None, .55, .4, ''),
    'blacha_ciemna': ('blacha_ciemna', .9, None, .7, .2, ''), 'linoleum': ('linoleum', .9, None, .25, 0, ''), 'cerata_gran': (None, 1, (.012, .034, .055), .22, 0, 'dwie'), 'aluminium': (None, 1, (.42, .42, .42), .38, .4, 'dwie'), 'kratka': ('kratka', 1, None, .95, 0, 'dwie'),
    'wzor_nieb': ('wzor_nieb', .16, None, .18, 0, ''), 'pudelko_ziel': (None, 1, (.10, .32, .07), .6, 0, ''), 'pudelko_nieb': (None, 1, (.05, .16, .42), .6, 0, ''), 'plast_czerw': (None, 1, (.50, .02, .02), .4, 0, 'dwie'), 'teczka': (None, 1, (.022, .060, .036), .6, 0, ''), 'posciel_roz': ('posciel_roz', .45, None, .95, 0, 'dwie'),
    'stol_okragly': ('stol_okragly', 1, None, .5, 0, ''), 'misa': ('misa', 1, None, .3, 0, 'dwie'), 'kanka': ('kanka', 1, None, .6, 0, 'dwie'), 'wiadro_rdza': ('wiadro_rdza', 1, None, .6, 0, 'dwie'), 'wiadro_cynk': ('wiadro_cynk', 1, None, .6, 0, 'dwie'),
}
rng = np.random.default_rng(77); lin = np.linspace


def zarowka(Z, x, y, izba):
    """Goła żarówka na przewodzie: oprawka, gwint wkręcony do połowy, bańka w dół. Środek światła w bake'u: narzedzia/warianty.sh."""
    Z.rurka('plast_czarny', [(x, y, SU), (x, y, SU - .32)], .003, 5); Z.toczony('plast_czarny', (x, y, SU - .40), [(0, .09), (.012, .085), (.018, .05), (.018, 0), (.0155, .001), (.0155, .02)], 16)
    for c, m in (('trzonek', 'trzonek'), ('banka', 'banka_' + izba), ('zarnik', 'zarowka_' + izba)): model(Z, 'zarowka', c, m, (x, y, SU - .402), rot((1, 0, 0), 180))


def komora(Z, nazwa, mat, lo, hi, przod, polki=(), R=None, o=None, uv='swiat', krok=.05, opaska=None):
    """Wnętrze szafki za drzwiczkami (strefa wneka_<nazwa>, światło liczone przy otwartych: narzedzia/bake.sh): ściany lo..hi od środka i półki na wysokościach polki; przod = ściana z drzwiczkami;
    opaska = (y lica, szerokość): czoło ramy wokół otworu, bo rama wypalona przy zamkniętych drzwiczkach jest czarna.
    Zwraca kontekst strefy, w którym układa się zawartość."""
    lo, hi = np.array(lo, float), np.array(hi, float); st = _Strefa(Z, 'wneka_' + nazwa); k = dict(R=R, o=o, uv=uv, krok=krok)
    with st:
        for i, ax in enumerate('xyz'):
            for s in (0, 1):
                if '-+'[s] + ax == przod: continue
                a, b = lo.copy(), hi.copy(); a[i], b[i] = (hi[i], hi[i] + .004) if s else (lo[i] - .004, lo[i]); Z.box(mat, a, b, bez=[t for t in ('-x', '+x', '-y', '+y', '-z', '+z') if t != '+-'[s] + ax], **k)
        for z in polki: a, b = lo.copy(), hi.copy(); j = 'xy'.index(przod[1]); (b if przod[0] == '+' else a)[j] += -.025 if przod[0] == '+' else .025; a[2], b[2] = z - .014, z; Z.box(mat, a, b, faza=.002, **k)
        if opaska:
            y, e = opaska; y0, y1 = sorted((y, y - .001 if przod[0] == '+' else y + .001)); tyl = [t for t in ('-x', '+x', '-y', '+y', '-z', '+z') if t != przod]
            for a, b in (((lo[0] - e, lo[2] - e), (lo[0], hi[2] + e)), ((hi[0], lo[2] - e), (hi[0] + e, hi[2] + e)), ((lo[0], lo[2] - e), (hi[0], lo[2])), ((lo[0], hi[2]), (hi[0], hi[2] + e))): Z.box(mat, (a[0], y0, a[1]), (b[0], y1, b[1]), bez=tyl, **k)
    return st


def szafa(Z, f, Rs, o, w, G, H):
    """Fronty i wnętrze szafy w jej układzie: x wzdłuż frontu, y w głąb, z od podłogi; f przenosi punkty do izby."""
    bx = lambda m, lo, hi, **k: Z.box(m, o + lo, o + hi, R=Rs, o=o, uv='drewno', krok=.10, **k); w3, y0, z0, z1 = w / 3, -.004, .11, H - .008; osi = lambda p: [float(t) for t in (p[0], p[2], -p[1])]

    def drzwi(a, b, zam):      # rama, okleina w jodełkę z obu stron i zamek przy wolnej krawędzi
        bx('orzech_w', (a, y0, z0), (b, .017, z1), faza=.004); T_ = b - a
        for y, s in ((y0 - .0012, -1), (.0182, 1)):
            q, z = np.meshgrid(lin(a + .010, b - .010, 7), lin(z0 + .010, z1 - .010, 20)); Z.siatka('jodelka_w', f(np.stack([q, np.full_like(q, y), z], -1)), uvs=np.stack([(q - a) / T_, (z - z0) / T_], -1), na=Rs @ (0, s, 0))
        Z.toczony('chrom', f((zam, y0 - .001, .98)), [(.011, 0), (.010, .002), (.005, .003), (0, .003)], 14, Rs @ rot((1, 0, 0), 90)); bx('ciemne_w', (zam - .0015, y0 - .0052, .966), (zam + .0015, y0 - .0040, .982))
    with _Strefa(Z, 'szafa'):
        drzwi(.004, w3 - .002, .045); bx('orzech_w', (w3 - .010, .022, .10), (w3 + .010, G - .012, H)); bx('orzech_w', (.03, .022, .10), (w - .03, .034, z0 + .012)); bx('orzech_w', (.03, .022, H - .035), (w - .03, .034, H))
    for n, a, b, os_, kat, zam, start in (('szafa_srodek', w3 + .002, 2 * w3 - .002, w3 + .002, -96, 2 * w3 - .045, 1), ('szafa_prawe', 2 * w3 + .002, w - .004, w - .004, 86, 2 * w3 + .045, 0)):
        with Z.ruchome(n, f((os_, y0, 0)), kat, typ='szafa', wneka='szafa', start=start, srodek=osi(f(((a + b) / 2, 0, 1.0)))):
            drzwi(a, b, zam)
            if start: bx('zelazo', (b - .032, .0186, z1 - .15), (b - .016, .0215, z1 - .03)); Z.rurka('zelazo', f([(b - .024, .026, z1 - .15), (b - .024, .026, z1 + .004)]), .0035, 8, True)      # zasuwka od środka
    L = type('L', (), dict(kafel=Z.kafel, siatka=lambda s, m, P, uvs=None, na=None: Z.siatka(m, f(np.clip(P, (0, .040, 0), (w, .440, H))), uvs=uvs, na=Rs @ np.array(na, float)), rurka=lambda s, m, P, *a, **k: Z.rurka(m, f(P), *a, **k)))()
    xa, xb = w3 + .012, w - .032
    with komora(Z, 'szafa', 'orzech_w', o + (xa, .034, .102), o + (xb, G - .014, H - .002), '-y', R=Rs, o=o, uv='drewno', krok=.08, opaska=(o[1] + .0215, .018)):
        bx('orzech_w', (xa, .045, 1.52), (xb, G - .014, 1.54), faza=.002); L.rurka('chrom', [(xa, .235, 1.47), (xb, .235, 1.47)], .010, 10)
        #      materiał, x na drążku, długość, szerokość góra/dół, grubość, fałdy, skręt wieszaka [°]
        for i, (mm, x, h, w0, w1, gl, fa, sk) in enumerate((('sukno_turk', .065, .66, .30, .33, .085, 4, 16), ('plaszcz_braz', .150, 1.02, .31, .35, .100, 5, 10), ('koszula_jasna', .240, .78, .30, .31, .075, 6, 14), ('sukno_ciemne', .335, .80, .32, .34, .110, 4, 18), ('posciel_szara', .430, 1.05, .32, .35, .095, 5, 8),
                ('koszula', .530, .74, .30, .31, .080, 6, 15), ('plaszcz_ciemny', .640, 1.10, .32, .36, .125, 5, 12), ('sukno_roz', .745, .70, .28, .32, .085, 7, 17), ('dzins', .845, .92, .30, .30, .080, 3, 9), ('plaszcz_braz', .950, .98, .31, .35, .105, 4, 13))):
            c = np.array([xa + x, .235, 1.405]); Rk = rot((0, 0, 1), -.45 * sk); K = type('K', (), dict(kafel=Z.kafel, siatka=lambda s, m, P, uvs=None, na=None: L.siatka(m, (P - c) @ Rk.T + c, uvs=uvs, na=Rk @ np.array(na, float)), rurka=lambda s, m, P, *a, **k: L.rurka(m, (np.array(P) - c) @ Rk.T + c, *a, **k)))()
            ubranie(K, mm, c + (0, 0, .008), h, w0, w1, .82 * gl, fa, seed=i + 3, n=(72, 26), kant=.45); q = lin(0, np.pi * 1.35, 9)
            L.rurka('zelazo', np.concatenate([[c + (0, 0, .0)], c + np.stack([0 * q, -.016 * np.cos(q - np.pi * .35), .065 + .016 * np.sin(q - np.pi * .35)], -1)]), .0016, 5); K.rurka('meblowe_w', [c + (0, -w0 * .46, -.035), c + (0, -w0 * .2, -.004), c + (0, 0, .004), c + (0, w0 * .2, -.004), c + (0, w0 * .46, -.035)], .006, 7)
            if i in (0, 3, 6): rekaw(K, mm, [c + (0, -.125, -.030), c + (-.012, -.147, -.30), c + (-.004, -.137, -.545 - .06 * (i == 6))], (.052, .046, .037), seed=i)
        zwis(L, 'recznik', (xa + .10, .10, 1.482), (xa + .155, .10, 1.482), .30, 1, .010, .02, (14, 14), seed=5, norm=(0, -1, 0)); zwis(L, 'sukno_nieb', (xa + .18, .066, 1.484), (xa + .29, .066, 1.484), .46, 2, .012, .03, (22, 18), seed=8, norm=(0, -1, 0))
        for mm, x0_, x1_ in (('recznik', .10, .155), ('sukno_nieb', .18, .29)): q, y = np.meshgrid(lin(xa + x0_, xa + x1_, 8), lin(.066 if mm == 'sukno_nieb' else .10, .37, 12)); L.siatka(mm, np.stack([q, y, 1.484 + .012 * np.sin((y - .066) / .304 * np.pi)], -1), uvs=np.stack([q, y], -1), na=(0, 0, 1))      # przewieszone przez wieszaki
        for mm, x, z, l, h, sd in (('posciel_szara', .20, 1.60, .30, .12, 14), ('sukno_ciemne', .42, 1.61, .24, .13, 5), ('posciel', .74, 1.59, .36, .10, 6), ('sukno_nieb', .76, 1.68, .30, .07, 7), ('sukno_roz', .30, .18, .36, .15, 8), ('posciel_szara', .82, .17, .34, .13, 9)): poducha(Z, mm, f((xa + x, .235, z)), l, .30, h, Rs, 14, .04, sd)


def lodowka(Z, x, y, h):
    """Lodówka tyłem do ściany x, środek y, góra na h; drzwi w pozie zamkniętej, zawiasy po prawej (przy ścianie płn.). Wnętrze (strefa wneka_) dostaje światło z sond dopiero po otwarciu."""
    k = (h - P0) / 1.231; s = np.array([.975, 1.08, k]); R = rot((0, 0, 1), 90); o = np.array([x + .259 * s[1], y, P0 + .011 * k]); m = lambda c, mt, d=False: model(Z, 'lodowka', c, mt, o, R, s, d)
    przod = o[0] + .29 * s[1]; os_ = o + R @ (np.array([.2765, -.238, 0]) * s)
    m('korpus', 'lodowka_a'); m('okucia', 'lodowka_b')
    with Z.ruchome('lodowka', os_, 92, typ='lodowka', srodek=[przod - .03, .80, -y], przed=[przod + .35, .85, -y]): m('drzwi', 'lodowka_b'); m('drzwi_wn', 'lodowka_wn_b', True)
    s0, Z.strefa = Z.strefa, 'wneka_lodowka'; m('wneka_a', 'lodowka_wn_a', True); m('wneka_b', 'lodowka_wn_b'); m('polki', 'lodowka_polka'); Z.strefa = s0


def chlebak(Z, o):
    """Chlebak na lodówce, przodem na +X (kadry t0026.40–t0026.84): biały, z drewnianymi listwami na wierzchu, wzdłuż boków i pod spodem; o = tył dna na środku długości."""
    o = np.array(o, float); L2 = .195; an = lin(0, np.pi / 2, 15); pr = np.concatenate([[(0, 0), (0, .188)], [(.010, .196), (.125, .196)], np.stack([.125 + .125 * np.sin(an), .075 + .121 * np.cos(an)], -1)[1:], [(.250, .012), (.240, 0)]]); pr = pr + (0, .012)
    prof = lambda y, d=0.: np.stack([o[0] + pr[:, 0] + d * np.where(pr[:, 0] > .13, 1, 0), np.full(len(pr), o[1] + y), o[2] + pr[:, 1] + d], -1)
    Z.toczony('orzech', o + (.135, 0, 0), [(0, 0), (.186, 0), (.190, .004), (.188, .011), (0, .012)], 40)
    Z.siatka('chlebak', np.stack([prof(y) for y in lin(-L2, L2, 14)]).transpose(1, 0, 2), na=(1, 0, 1))
    for s in (-1, 1):
        A = prof(s * L2); A = np.concatenate([A, A[:1]]); m = A.mean(0) + (0, s * .012, 0); W = np.stack([A, m + (A - m) * .93 + (0, s * .012, 0), np.broadcast_to(m, A.shape)]); Z.siatka('chlebak', W, na=(0, s, 0))
        T_ = np.stack([prof(s * L2 - s * .010), prof(s * L2 - s * .010, .005), prof(s * L2 + s * .002, .005), prof(s * L2 + s * .002)])[:, 1:-2]; [Z.siatka('meblowe', T_[i:i + 2], na=n) for i, n in ((0, (0, -s, 0)), (1, (1, 0, 1)), (2, (0, s, 0)))]
    for i in range(4): Z.box('meblowe', o + (.004 + .032 * i, -L2 + .012, .206), o + (.032 + .032 * i, L2 - .012, .2175), uv='drewno', faza=.003)
    Z.box('meblowe', o + (.248, -.028, .052), o + (.268, .028, .084), uv='drewno', faza=.004); Z.box('ciemne', o + (.249, -L2 + .012, .040), o + (.2508, L2 - .012, .0425))
    poducha(Z, 'posciel_roz', o + (.075, -.160, .226), .12, .085, .022, seed=9, zg=.012, p=.6)


def plat(Z, mat, o, u, v, w, h, na, n=(2, 2), wyb=None, uvs=None, kr=1.0, uvo=(0, 0)):
    """Prostokątny płat o rogu o, osiach u,v; wyb(a,b)->przesunięcie wzdłuż na; uvs 'pelne' = 0..1, inaczej metry/kafel."""
    a, b = np.meshgrid(lin(0, w, n[0]), lin(0, h, n[1])); na = np.array(na, float); P = np.array(o, float) + a[..., None] * np.array(u, float) + b[..., None] * np.array(v, float)
    if wyb is not None: P = P + wyb(a, b)[..., None] * na
    t = Z.kafel.get(mat, 1.0); U = np.stack([a / w, b / h], -1) if uvs == 'pelne' else np.stack([a / t + uvo[0], b / t + uvo[1]], -1); Z.siatka(mat, P, uvs=U, na=na)


def sciana(Z, mat, os, poz, r, z, otw, na, fala=.007, krok=.12):
    """Ściana pod tapetą (nierówna, przy narożach płaska, żeby sąsiednie się stykały): os 0 = płaszczyzna x, 1 = płaszczyzna y; r zakres poziomy; otw [(r0,r1,z0,z1)]."""
    R = sorted({*r, *[q for o in otw for q in o[:2]]}); H = sorted({*z, *[q for o in otw for q in o[2:]]}); t = Z.kafel[mat]
    for a, b in zip(R, R[1:]):
        for c, d in zip(H, H[1:]):
            if a < r[0] - 1e-6 or b > r[1] + 1e-6 or c < z[0] - 1e-6 or d > z[1] + 1e-6 or any(o[0] <= a + 1e-6 and o[1] >= b - 1e-6 and o[2] <= c + 1e-6 and o[3] >= d - 1e-6 for o in otw): continue
            s, h = np.meshgrid(lin(a, b, max(2, int((b - a) / krok) + 1)), lin(c, d, max(2, int((d - c) / krok) + 1))); k = poz + (na[os]) * fala * np.clip(np.minimum(s - r[0], r[1] - s) / .24, 0, 1) * (szum2(s * 1.3, h * 2.6, 3 + os, 1.6, 3) * 2 + .25 * np.sin(h * 2 * np.pi / .19))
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


def materac(Z, mat, c, w, d, h, R=None, r=.055, wyp=.014, n=72):
    """Tapicerowany blok w×d×h o zaokrąglonych krawędziach; wzór (u) biegnie po obwodzie przekroju, więc prążki są równoległe do osi x."""
    R = np.eye(3) if R is None else np.asarray(R); T_ = Z.kafel[mat]; c = np.array(c, float); k = lin(0, np.pi / 2, 7); L_ = 2 * (d + h)
    def pierscien(i):      # przekrój cofnięty o i; początek obwodu na środku wierzchu
        a, b, q = d / 2 - i, h / 2 - i, max(r - i, 1e-4); W = [(0., b)]
        for (sx, sz), f in zip(((1, 1), (1, -1), (-1, -1), (-1, 1)), (90, 0, -90, -180)): W += [(sx * (a - q) + q * np.cos(np.radians(f - g)), sz * (b - q) + q * np.sin(np.radians(f - g))) for g in lin(0, 90, 7)]
        W = np.array(W + [(0., b)]); l = np.r_[0, np.cumsum(np.hypot(*np.diff(W, axis=0).T))]; t = lin(0, l[-1], n); return np.stack([np.interp(t, l, W[:, 0]), np.interp(t, l, W[:, 1])], -1)
    xs = np.r_[-w / 2 + r * (1 - np.sin(k)), lin(-w / 2 + r, w / 2 - r, 14)[1:-1], w / 2 - r * (1 - np.sin(k[::-1]))][:]; ins = np.r_[r * (1 - np.sin(k)), np.zeros(12), r * (1 - np.sin(k[::-1]))]; xs[:7] = -w / 2 + r * (1 - np.cos(k)); xs[-7:] = w / 2 - r * (1 - np.cos(k[::-1]))
    P = np.array([np.column_stack([np.full(n, x), pierscien(i)]) for x, i in zip(xs, ins)]); e = np.clip(1 - (2 * P[..., 0] / w) ** 4, 0, 1); P[..., 2] += np.sign(P[..., 2]) * wyp * e * np.clip(1 - (2 * P[..., 1] / d) ** 4, 0, 1) * (np.abs(P[..., 2]) > h / 2 - 1e-3); P[..., 1] += np.sign(P[..., 1]) * wyp * e * np.clip(1 - (2 * P[..., 2] / h) ** 4, 0, 1) * (np.abs(P[..., 1]) > d / 2 - 1e-3) * (h > d)
    P += (.0035 * szum2(P[..., 0] * 5, (P[..., 1] + P[..., 2]) * 5, 3, 1, 3))[..., None] * np.array([0, 0, 1]); U = np.stack(np.broadcast_arrays(lin(0, L_, n)[None] / T_, xs[:, None] / T_), -1); m = n // 2
    for a, b, na in ((0, m + 1, (0, 1, 0)), (m, n, (0, -1, 0))): Z.siatka(mat, P[:, a:b] @ R.T + c, uvs=U[:, a:b], na=R @ na)
    for s_, j in ((-1, 0), (1, -1)):
        y, z = np.meshgrid(lin(-d / 2 + r, d / 2 - r, 6), lin(-h / 2 + r, h / 2 - r, 4)); Z.siatka(mat, np.stack([np.full_like(y, s_ * w / 2), y, z], -1) @ R.T + c, uvs=np.stack([(y if h < d else z) / T_, z / T_ if h < d else y / T_], -1), na=R @ (s_, 0, 0))


def ubranie(Z, mat, c, h, w0, w1, gl, fald=5, seed=0, sciana=None, n=(96, 44), skos=.0, pochyl=.0, kant=1.0):
    """Ubranie na haku: zamknięty płat, wąski u góry, rozchodzący się w fałdy; c = punkt zawieszenia, szerokość wzdłuż y; kant < 1 = pełniejszy przekrój, gdy ubranie widać od brzegu."""
    q, t = np.meshgrid(lin(0, 2 * np.pi, n[0]), lin(0, 1, n[1])); ra = np.sqrt(np.clip(t / .26, 0, 1)); w = w0 + (w1 - w0) * (.70 * ra + .30 * t); g_ = gl * (.35 + .65 * ra)
    f = 1 + (.10 + .16 * t) * np.sin(fald * q + 2.2 * np.sin(2 * t + seed) + seed) + (.06 + .20 * t) * szum2(np.cos(q) * 1.6 + 5, np.sin(q) * 1.6 + t * 1.3, seed + 3, 1.4, 3) * 2; zm = .012 * szum2(q * 2.2 + t * 3, t * 5, seed + 9, 1, 4) * 2 + .010 * np.sin(9 * q + 7 * t + seed) * np.exp(-t * 4)
    y = c[1] + .5 * w * np.cos(q) * f + skos * t + .02 * np.sin(3 * t + seed); x = c[0] + .5 * g_ * np.sign(np.sin(q)) * np.abs(np.sin(q)) ** kant * f + zm; z = c[2] - h * t * (1 + pochyl * np.cos(q) + .10 * szum2(np.cos(q) * 1.3 + 2, np.sin(q) * 1.3, seed, 1, 2) * t) - .05 * np.abs(np.cos(q)) ** 2 * ra * (1 - t)
    if sciana is not None: x = np.minimum(x, sciana - .004 - .01 * (1 - np.abs(np.sin(q))))
    m = n[0] // 2; T_ = Z.kafel.get(mat, 1); U = np.stack([q / (2 * np.pi) * 2 * w1 / T_, t * h / T_], -1)
    for a, b, na in ((0, m + 1, (1, 0, 0)), (m, n[0], (-1, 0, 0))): Z.siatka(mat, np.stack([x, y, z], -1)[:, a:b], uvs=U[:, a:b], na=na)


def rekaw(Z, mat, P, ra, seed=0, n=26, boki=16):
    """Rękaw: rura po łamanej P o promieniach ra, ze zmarszczkami w poprzek."""
    P = np.array(P, float); t = lin(0, 1, n); s_ = lin(0, 1, len(P)); C = np.stack([np.interp(t, s_, P[:, i]) for i in range(3)], -1); C[1:-1] = (C[:-2] + 2 * C[1:-1] + C[2:]) / 4; rr = np.interp(t, lin(0, 1, len(ra)), ra); an = lin(0, 2 * np.pi, boki + 1)
    q, tt = np.meshgrid(an, t); f = rr[:, None] * (1 + .06 * np.sin(tt * 26 + 2.4 * np.sin(q + seed)) * np.sin(np.pi * tt) + .5 * szum2(np.cos(q) + 3, np.sin(q) + tt * 4, seed, 1.3, 3)); V = np.stack([C[:, None, 0] + .62 * f * np.sin(q), C[:, None, 1] + f * np.cos(q), np.repeat(C[:, None, 2], boki + 1, 1)], -1)
    l = np.linalg.norm(P[-1] - P[0]); U = np.stack([q / (2 * np.pi) * 2 * np.pi * max(ra) / Z.kafel.get(mat, 1), tt * l / Z.kafel.get(mat, 1)], -1); m = boki // 2
    for a, b, na in ((0, m + 1, (1, 0, 0)), (m, boki + 1, (-1, 0, 0))): Z.siatka(mat, V[:, a:b], uvs=U[:, a:b], na=na)


def deski(Z, mat, r, q, z, wzdl, szer=.15, gr=.02, odw=False):
    """Deski podłogi/sufitu: r zakres w poprzek, q wzdłuż (wzdl = 0: X, 1: Y); z = lico."""
    a = r[0]
    while a < r[1] - .01:
        b = min(a + szer * rng.uniform(.88, 1.15), r[1]); d = rng.uniform(-.0025, .0025); lo, hi = [0, 0, 0], [0, 0, 0]; i = 1 - wzdl; lo[i], hi[i] = a + .0015, b - .0015; lo[wzdl], hi[wzdl] = q
        lo[2], hi[2] = (z + d, z + gr) if odw else (z - gr, z + d); Z.box(mat, lo, hi, uv='drewno', faza=.003, bez=('+z',) if odw else ('-z',)); a = b


H_SK = 1.765     # wysokość otworu drzwi sień–kuchnia; skrzydło ma się obracać pod stropem sieni


def drzwi(Z, o, kat, sz, h, gr=.036, mat='drzwi_biale', klamka=1, zamek=0):
    """Skrzydło płycinowe: zawias w o, kierunek skrzydła = kat [°] w planie."""
    R = rot((0, 0, 1), kat); o = np.array(o, float); bx = lambda m, lo, hi, **k: Z.box(m, np.array(lo) + o, np.array(hi) + o, R=R, o=o, uv='drewno', **k); r = .115; zs = [0, .20, .78, .92, 1.36, 1.48, h - .11, h]
    for a in (0, sz - r): bx(mat, (a, -gr / 2, 0), (a + r, gr / 2, h), faza=.003)
    for a, b in ((zs[0], zs[1]), (zs[2], zs[3]), (zs[4], zs[5]), (zs[6], zs[7])): bx(mat, (r, -gr / 2, a), (sz - r, gr / 2, b), faza=.003)
    bx(mat, (sz / 2 - .05, -gr / 2, zs[1]), (sz / 2 + .05, gr / 2, zs[2]), faza=.003)
    for x0, x1, z0, z1 in ((r, sz / 2 - .05, zs[1], zs[2]), (sz / 2 + .05, sz - r, zs[1], zs[2]), (r, sz - r, zs[3], zs[4]), (r, sz - r, zs[5], zs[6])):
        bx(mat, (x0, -.007, z0), (x1, .007, z1)); bx(mat, (x0 + .03, -.012, z0 + .03), (x1 - .03, .012, z1 - .03), faza=.006)
    if zamek:      # nawierzchniowy: skrzynka z zasuwką od kuchni, rozeta z dziurką od sieni (kadry t0040–t0042)
        x1, zc = sz - .006, 1.40; bx('zelazo', (x1 - .100, -gr / 2 - .032, zc - .045), (x1, -gr / 2, zc + .045), faza=.004); bx('zelazo', (x1 - .112, -gr / 2 - .004, zc - .055), (x1, -gr / 2, zc + .055), faza=.0015)
        yk = -gr / 2 - .032; obr = lambda q: np.array(q) @ R.T + o; Z.toczony('chrom', obr((x1 - .066, yk, zc)), [(0, .016), (.010, .016), (.012, .010), (.007, .008), (.007, 0)], 16, R @ rot((1, 0, 0), 90)); bx('chrom', (x1 - .068, yk - .026, zc - .015), (x1 - .064, yk - .012, zc + .015), faza=.001)
        for a in (-.040, .040): Z.toczony('chrom', obr((x1 - .012, yk, zc + a * .8)), [(0, .0025), (.004, .001), (.0045, 0)], 8, R @ rot((1, 0, 0), 90))
        Z.toczony('zelazo', obr((x1 - .066, gr / 2, zc)), [(0, .005), (.018, .004), (.021, 0)], 20, R @ rot((1, 0, 0), -90)); bx('ciemne', (x1 - .0675, gr / 2 + .0045, zc - .010), (x1 - .0645, gr / 2 + .0055, zc + .006))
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


def krzeslo(Z, c, kat, zz=P0):
    """Krzesło z giętym oparciem (Sketchfab, docs/CREDITS.md), przód ku −y przed obrotem; zmniejszone do 0,45 m siedziska."""
    model(Z, 'krzeslo', 'korpus', 'krzeslo', (*c, zz), rot((0, 0, 1), kat), .86)


def kubek(Z, c, kat, h=.080):
    """Biały kubek emaliowany (Sketchfab, docs/CREDITS.md) dnem w c, ucho pod kątem kat."""
    model(Z, 'kubek', 'korpus', 'kubek', c, rot((0, 0, 1), kat), h)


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
    sciana(Z, k, 0, X0, (YK0, YK1), z, otK, (1, 0, 0)); sciana(Z, k, 1, YK0, (X0, X1), z, [], (0, 1, 0)); sciana(Z, k, 0, X1, (YK0, YK1), z, ds, (-1, 0, 0)); sciana(Z, k, 1, YK1, (X0, X1), z, dp + [(2.39, 2.81, P0, SU), (2.81, 3.54, P0, 1.50), (3.54, 3.67, P0, .80)], (0, -1, 0))      # za trzonem, piecem i ścianką
    sciana(Z, p, 0, X0, (YP0, YP1), z, otP, (1, 0, 0)); sciana(Z, p, 1, YP1, (X0, X1), z, [], (0, -1, 0)); sciana(Z, p, 0, X1, (YP0, YP1), z, [], (-1, 0, 0)); sciana(Z, p, 1, YP0, (X0, X1), z, dp, (0, 1, 0))
    Z.box('rdzen', (X0, YK1 + .03, P0), (DP[0] - .025, YP0 - .03, SU)); Z.box('rdzen', (DP[1] + .025, YK1 + .03, P0), (X1, YP0 - .03, SU)); Z.box('rdzen', (DP[0] - .03, YK1 + .03, HD + .025), (DP[1] + .03, YP0 - .03, SU))
    oscieza(Z, 1, B.Y_DZ, B.T_DZ + .012, DP, HD); oscieza(Z, 0, B.D - B.T / 2, B.T + .05, DRZWI_SK, P0 + H_SK); okna_od_srodka(Z, 'drzwi_biale')
    deski(Z, 'podl_kuchnia', (YK0 - .02, YK1 + .06), (X0 - .02, X1 + .1), P0, 0, .19); deski(Z, 'podl_pokoj', (YP0 - .06, YP1 + .02), (X0 - .02, X1 + .02), P0, 0, .16); Z.box('ciemne', (X0 - .02, YK0 - .02, P0 - .1), (X1 + .1, YP1 + .02, P0 - .012))
    # sufity: deski wzdłuż Y na belkach; belki bielone, przy ścianie płn. widać tylko dół
    for y0, y1 in ((YK0 - .02, YK1 + .02), (YP0 - .02, YP1 + .02)): deski(Z, 'sufit', (X0 - .02, X1 + .02), (y0, y1), SU + .015, 1, .17, .012, True); Z.box('ciemne', (X0 - .1, y0, SU + .024), (X1 + .02, y1, SU + .030))
    for y in (1.45, 4.35, 5.75, YP1 - .07): [Z.box('sufit', (a, y - .075, SU - .105), (b, y + .075, SU + .02), uv='drewno', faza=.012) for a, b in ((X0 - .01, 3.9), (3.9, X1 + .01))]
    # pokój: bielony pas nad tapetą do dołu belek i czarny przewód pod nim, dookoła (kadry t0245.84, t0231.80)
    for a, b in (((X0, YP0, 0), (X1, YP0 + .005, 0)), ((X0, YP1 - .005, 0), (X1, YP1, 0)), ((X0, YP0, 0), (X0 + .005, YP1, 0)), ((X1 - .005, YP0, 0), (X1, YP1, 0))):
        Z.box('sufit', (*a[:2], SU - .106), (*b[:2], SU + .02), uv='drewno'); Z.box('plast_czarny', (*a[:2], SU - .112), (*b[:2], SU - .106))
    # listwy przypodłogowe
    for a, b in (((X0, YP1 - .018, P0), (X1, YP1, P0 + .07)), ((X0, YP0, P0), (X0 + .018, YP1, P0 + .07)), ((X1 - .018, YP0, P0), (X1, YP1, P0 + .07)), ((X0, YK0, P0), (X1, YK0 + .018, P0 + .06)), ((X1 - .018, YK0, P0), (X1, DRZWI_SK[0] - .09, P0 + .06))): listwa(Z, a, b)
    # pajęczyny pod sufitem: na pasie nad tapetą i w narożnikach (kadry 107 s, 137 s; kuchnia 35 s)
    for o, u, na, dl, s in (((X0, YP1 - .012, SU - .30), (1, 0, 0), (0, -1, 0), X1 - X0, .1), ((X0 + .012, YP0, SU - .30), (0, 1, 0), (1, 0, 0), YP1 - YP0, .7), ((X1 - .012, YP1, SU - .30), (0, -1, 0), (-1, 0, 0), YP1 - YP0, .4), ((X0, YK0 + .016, SU - .32), (1, 0, 0), (0, 1, 0), X1 - X0, .55), ((X0 + .016, YK0, SU - .32), (0, 1, 0), (1, 0, 0), YK1 - YK0, .25), ((X1 - .016, YK0, SU - .32), (0, 1, 0), (-1, 0, 0), YK1 - YK0, .85)):
        P = np.array(o, float); u, na = np.array(u, float), np.array(na, float); q = lin(0, dl, 14); Q = np.stack([P + u * q[:, None] + na * w + (0, 0, h) for h, w in ((-.12, .0), (.14, .004), (.29, .035), (.315, .15))]); Z.siatka('pajeczyny', Q, uvs=np.stack([np.broadcast_to(q / 2 + s, (4, 14)), np.broadcast_to(np.array([0, .52, .82, 1])[:, None], (4, 14))], -1), na=na)


def listwa(Z, a, b):
    """Listwa przypodłogowa z kawałków przybitych na oko: każdy trochę wyżej, niżej albo odstaje od ściany."""
    a, b = np.array(a, float), np.array(b, float); os_ = int(np.argmax((b - a)[:2])); c = a[os_]
    while c < b[os_] - .02:
        d = min(c + rng.uniform(.9, 1.7), b[os_]); lo, hi = a.copy(), b.copy(); lo[os_], hi[os_] = c + .001, d - .001; hi[2] += rng.uniform(-.004, .005); n = np.zeros(3); n[1 - os_] = 1; Z.box('orzech', lo, hi, uv='drewno', faza=.004, R=rot((0, 0, 1), rng.uniform(-.25, .25)) @ rot(n, rng.uniform(-.25, .25))); c = d


def ryngraf(Z, o):
    """Cynowy ryngraf na łańcuszku (kadr 128 s); o = środek górnej krawędzi, przodem do −y."""
    v = lin(0, 1, 26); W2 = np.interp(v, [0, .06, .14, .35, .62, .80, .92, 1], [.027, .025, .0215, .0235, .0245, .018, .008, .0008]); u = lin(-1, 1, 23); U, V = np.meshgrid(u, v); X = U * W2[:, None]; zg = .075 * V - .006 * np.cos(U * np.pi * 1.5) * (V < .2) * (1 - V / .2); r = np.hypot(X / .013, (zg - .030) / .017)
    G = .003 + 1.7 * (.002 * np.exp(-((r - 1) / .16) ** 2) + .0028 * np.exp(-((X + .002) / .006) ** 2 - ((zg - .025) / .008) ** 2) + .0018 * np.exp(-((X - .004) / .004) ** 2 - ((zg - .033) / .006) ** 2) + .0016 * np.exp(-((zg - .053) / .0025) ** 2) * (np.abs(U) < .7) + .0006 * np.sin(X * 1900) * np.sin(zg * 1700)) - .003 * np.clip((np.abs(U) - .86) / .14, 0, 1)
    Z.siatka('cyna', np.stack([o[0] + X, o[1] - G, o[2] - zg], -1), na=(0, -1, 0))
    for s in (-1, 1):
        for k in range(9): p = np.array([o[0] + s * .025 * (1 - k / 9), o[1] - .003, o[2] + .003 + .034 * k / 9]); q = np.array([o[0] + s * .025 * (1 - (k + 1.15) / 9), o[1] - .003, o[2] + .003 + .034 * (k + 1.15) / 9]); Z.rurka('cyna', [p, q], .0011 + .0005 * (k % 2), 4)


def pokoj(Z):
    y = YP1 - .012
    # kilim na listwie, obraz, ryngraf
    x0, x1, zt, zb = .97, 3.08, 1.21, .50; plat(Z, 'kilim', (x0, y, zb), (1, 0, 0), (0, 0, 1), x1 - x0, zt - zb, (0, -1, 0), (70, 16), lambda a, b: .004 * np.sin(a * 23) * (1 - b / .7) + .006 * szum2(a * 3, b * 3, 4, 1, 3) + .006, 'pelne'); Z.box('orzech', (x0 - .03, YP1 - .032, zt - .012), (x1 + .03, YP1 - .006, zt + .012), uv='drewno', faza=.004)
    R = rot((1, 0, 0), 5); o = np.array([2.105, YP1 - .02, 1.80]); w, h = .455, .474
    plat(Z, 'obraz_lodz', o + R @ (-w, -.028, 0), (1, 0, 0), R @ (0, 0, 1), 2 * w, h, R @ (0, -1, 0), uvs='pelne'); Z.box('orzech', o + (-w, -.026, 0), o + (w, -.004, h), R=R, o=o, faza=.003)
    for a, b in (((-w - .004, -.040, -.004), (w + .004, -.022, .030)), ((-w - .004, -.040, h - .030), (w + .004, -.022, h + .004)), ((-w - .004, -.040, .03), (-w + .030, -.022, h - .03)), ((w - .030, -.040, .03), (w + .004, -.022, h - .03))): pass   # rama jest w teksturze; relief z normalnych
    ryngraf(Z, (2.08, YP1 - .014, 1.645))
    plat(Z, 'plamy', (2.36, YP1 - .016, 1.24), (1, 0, 0), (0, 0, 1), 1.0, 1.0, (0, -1, 0), uvs='pelne')
    # tapczan pod kilimem z narzutą i wałkiem
    Z.box('orzech', (1.10, 6.42, P0 + .10), (3.06, 7.18, P0 + .20), uv='drewno', faza=.006); [Z.box('orzech', (a, b, P0), (a + .05, b + .05, P0 + .11)) for a in (1.14, 2.98) for b in (6.46, 7.10)]
    zawin(Z, 'narzuta', (1.13, 3.05), (6.42, 7.19), P0 + .43, .24, uvs='pelne', fala=.010, seed=2); an = lin(0, np.pi * .5, 5); Z.box('orzech', (1.05, 6.40, P0 + .12), (1.09, 7.20, P0 + .50), R=rot((0, 1, 0), -9), faza=.006, uv='drewno')
    Rw = rot((1, 0, 0), 90); Z.toczony('skaj', (1.19, 7.19, P0 + .52), [(0, 0), (.055, .003), (.092, .03), (.10, .08), (.10, .70), (.092, .75), (.055, .777), (0, .78)], 26, Rw); Z.toczony('skaj', (1.19, 6.405, P0 + .52), [(0, .0), (.012, .004), (.014, .012), (0, .016)], 12, Rw)
    for k in range(10): q = k * np.pi / 5; Z.rurka('skaj', [(1.19 + .012 * np.cos(q), 6.408, P0 + .52 + .012 * np.sin(q)), (1.19 + .05 * np.cos(q), 6.402, P0 + .52 + .05 * np.sin(q)), (1.19 + .088 * np.cos(q), 6.425, P0 + .52 + .088 * np.sin(q))], .003, 5)
    # telewizor na stoliku (kadry 153802, 103 s): blender/telewizor.py
    tv = np.array([.60, 6.93, P0 + .90]); Rt = rot((0, 0, 1), 10); bx = lambda m, lo, hi, **k: Z.box(m, tv + lo, tv + hi, R=Rt, o=tv, **k); tr = lambda p: np.array(p, float) @ Rt.T + tv
    bx('meblowe', (-.42, -.18, -.026), (.42, .20, 0), uv='drewno', faza=.005); bx('meblowe', (-.31, -.13, -.44), (.31, .15, -.42), uv='drewno', faza=.004)
    for s in (-1, 1):
        for q in (-1, 1): Z.rurka('chrom', tr([(s * .36, q * .12, -.026), (s * .33, q * .13, -.42), (s * .37, q * .16, -.90)]), .011, 9, True)
        Z.rurka('chrom', tr([(s * .345, -.12, -.40), (s * .355, -.14, -.445), (s * .355, 0, -.455), (s * .355, .13, -.445), (s * .345, .12, -.40)]), .009, 8)
    s0, Z.strefa = Z.strefa, 'telewizor'; telewizor.buduj(Z, tv, Rt); Z.strefa = s0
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
    # zielona wersalka pod oknem W2, złożona w L: oparcie przy ścianie działowej (kadry t0227–t0229), prążki w poprzek siedziska
    Z.box('orzech', (X0 + .09, 3.22, P0 + .03), (1.165, 4.33, P0 + .19), uv='drewno', faza=.005); [Z.box('orzech', (a, b, P0), (a + .05, b + .05, P0 + .04)) for a in (X0 + .11, 1.09) for b in (3.26, 4.25)]
    materac(Z, 'pasy_zielone', (.5 * (X0 + 1.26), 3.80, P0 + .305), 1.18 - X0 - .08, 1.12, .23); materac(Z, 'pasy_zielone', (.5 * (X0 + 1.26), YP0 + .165, P0 + .615), 1.18 - X0 - .10, .17, .50, rot((1, 0, 0), 7), wyp=.010)
    for a, r, k in (((.62, 3.9), 20, .008), ((.70, 3.86), 40, .012), ((.66, 3.95), -15, .02)): Z.box('papier', (a[0] - .07, a[1] - .05, P0 + .435), (a[0] + .07, a[1] + .05, P0 + .435 + k), R=rot((0, 0, 1), r))
    # chodnik
    R = rot((0, 0, 1), 8.5); a, b = np.meshgrid(lin(0, 1.35, 30), lin(0, 2.7, 60)); P = np.stack([a, -b, P0 + .009 + .004 * szum2(a * 2.5, b * 2.5, 8, 1, 3) + .006 * np.exp(-((b - .9 - .2 * a) / .03) ** 2)], -1); Q = P @ R.T; Z.siatka('chodnik', Q + (.80, 6.36, 0) - (0, 0, 0), uvs=np.stack([a / 1.35, 1 - b / 2.7], -1), na=(0, 0, 1))
    # krzesła (pościel, torba i folia z nagrań pominięte: leżały tam tylko do wyprowadzki)
    krzeslo(Z, (2.02, 5.38), 104); krzeslo(Z, (2.72, 4.86), 100)
    wlacznik(Z, (1.27, YP0, P0 + 1.42), (0, 1, 0), 2); wlacznik(Z, (X1, 1.02, P0 + 1.42), (-1, 0, 0))
    # szafa ustawiona skośnie do narożnika (kadry 155–157 s): troje drzwi w jodełkę, środkowe odchylone; lewych tapczan nie pozwala otworzyć
    A, C = np.array([3.05, 6.86]), np.array([3.82, 5.30]); d = nrm(C - A); w = np.linalg.norm(C - A); kat = np.degrees(np.arctan2(d[1], d[0])); o = np.array([*A, P0]); Rs = rot((0, 0, 1), kat); bx = lambda m, lo, hi, **k: Z.box(m, o + lo, o + hi, R=Rs, o=o, uv=k.pop('uv', 'drewno'), **k); G, H = .46, 1.84; f = lambda p: np.array(p, float) @ Rs.T + o
    bx('orzech', (0, .02, 0), (.03, G, H)); bx('orzech', (w - .03, .02, 0), (w, G, H)); bx('orzech', (-.02, -.015, H), (w + .02, G + .02, H + .035), faza=.008); bx('orzech', (0, .0, 0), (w, G, .10), faza=.004); bx('orzech', (0, G - .012, .1), (w, G, H))
    szafa(Z, f, Rs, o, w, G, H)
    # pufa
    n = 36; q, zz = np.meshgrid(lin(0, 2 * np.pi, n + 1), lin(0, 1, 14)); rr = .235 * (1 - .10 * zz) * np.where(zz > .86, np.sqrt(np.clip(1 - ((np.maximum(zz, .86) - .86) / .14) ** 2, 0, 1)) * .25 + .75 * (zz < .995), 1) * (1 + .02 * np.sin(q * 7)); Z.siatka('panterka', np.stack([4.15 + rr * np.cos(q), 5.13 + rr * np.sin(q), P0 + .80 * zz], -1), uvs=np.stack([q * .235 / .55, zz * .8 / .55], -1)); Z.toczony('panterka', (4.15, 5.13, P0 + .795), [(.18, 0), (.12, .015), (0, .02)], 24)
    # koło rowerowe oparte o pufę (kadr 244 s)
    c = np.array([3.83, 5.11, P0 + .222]); n_ = nrm(np.array([-1, -.35, .24])); e1 = nrm(np.cross((0, 0, 1), n_)); e2 = np.cross(n_, e1); q = lin(0, 2 * np.pi, 49); kr = lambda r, d=0.: c + n_ * d + r * (np.cos(q)[:, None] * e1 + np.sin(q)[:, None] * e2)
    Z.rurka('opona', kr(.205), .016, 9); [Z.rurka('chrom', kr(.186, d), .0065, 6) for d in (-.007, .007)]; Z.rurka('chrom', [c - n_ * .035, c + n_ * .035], .012, 10, True)
    for k in range(28): a_ = k * 2 * np.pi / 28; b_ = a_ + (.55 if k % 4 < 2 else -.55); d = .024 * (-1) ** k; Z.rurka('chrom', [c + n_ * d + .012 * (np.cos(b_) * e1 + np.sin(b_) * e2), c + .182 * (np.cos(a_) * e1 + np.sin(a_) * e2)], .0011, 3)
    # na szafie: ciemny wazonik ze sztucznymi kwiatami i złożone płótno (kadr 156 s)
    v = f((.36, .20, H + .035)); Z.toczony('plast_czarny', v, [(0, 0), (.028, 0), (.036, .03), (.022, .075), (.026, .095), (.020, .09), (0, .05)], 16); gk = np.random.default_rng(8)
    for k in range(9): t = v + (gk.normal(0, .05), gk.normal(0, .05), gk.uniform(.15, .23)); Z.rurka('lisc_szt', [v + (0, 0, .07), t], .0018, 4); m_ = ('kwiat_czerw', 'sukno_turk', 'lisc_szt')[k % 3]; Z.toczony(m_, t, [(0, -.006), (.016, .0), (.021, .010), (.008, .006), (0, .008)], 9, rot(gk.normal(0, 1, 3), gk.uniform(0, 40)))
    poducha(Z, 'posciel', f((1.12, .24, H + .075)), .62, .34, .09, Rs, 20, .02, 31, .25)
    # łóżko przy ścianie wsch., mata, obraz
    Z.box('orzech', (3.52, 3.12, P0 + .14), (4.40, 4.86, P0 + .32), uv='drewno', faza=.006); [Z.box('orzech', (3.50, a, P0), (4.41, a + .035, P0 + h), uv='drewno', faza=.008) for a, h in ((3.09, .82), (4.86, .62))]; poducha(Z, 'sukno_ciemne', (3.96, 3.98, P0 + .40), .88, 1.74, .22, zg=.02, p=.18)
    poducha(Z, 'posciel', (3.95, 4.58, P0 + .58), .58, .46, .17, rot((1, 0, 0), -18), seed=11, zg=.05); a, b = np.meshgrid(lin(0, 1, 60), lin(0, 1, 60)); hh = .09 + .16 * np.clip(szum2(a * 3.2, b * 3.6, 21, 1, 4) + .35, 0, 1) * np.maximum(np.sin(np.pi * np.clip(a, 0, 1)), 0) ** .4 * np.maximum(np.sin(np.pi * b), 0) ** .4; X = 3.46 + .9 * a; Zz = P0 + .46 + hh - np.clip((.12 - a) / .12, 0, 1) ** 1.2 * .42; Z.siatka('posciel_szara', np.stack([X, 3.2 + 1.08 * b, Zz], -1), na=(0, 0, 1))
    plat(Z, 'mata', (X1 - .012, 4.90, .92), (0, -1, 0), (0, 0, 1), 1.72, .52, (-1, 0, 0), (40, 10), lambda a, b: .008 * szum2(a * 3, b * 4, 2, 1, 3) + .006, 'pelne'); Z.box('orzech', (X1 - .03, 3.16, 1.43), (X1 - .006, 4.92, 1.452), uv='drewno', faza=.004)
    R = rot((0, 1, 0), -4); o = np.array([X1 - .018, 4.02, 1.68]); w, h = .20, .515; plat(Z, 'obraz_mb', o + R @ (-.024, w, 0), (0, -1, 0), R @ (0, 0, 1), 2 * w, h, R @ (-1, 0, 0), uvs='pelne'); Z.box('orzech', o + (-.021, -w, 0), o + (-.002, w, h), R=R, o=o)
    # piec kaflowy
    x0, x1, y0, y1 = 2.42, 3.10, YP0 + .01, YP0 + .55; zz = P0 + .02; Z.box('zaprawa', (x0 + .015, y0, P0), (x1 - .015, y1 - .015, 1.92)); r = 0
    while zz < 1.85:
        h = .205 if r not in (0, 8) else .10; e = .018 if r in (0, 8) else 0
        for k in range(3): a, b = x0 - e + (x1 - x0 + 2 * e) * k / 3, x0 - e + (x1 - x0 + 2 * e) * (k + 1) / 3; Z.box('kafel_braz', (a + .002, y1 - .02, zz + .002), (b - .002, y1 + e, zz + h - .002), faza=.007)
        for xx, s in ((x0, -1), (x1, 1)):
            for k in range(2): a, b = y0 + (y1 - .02 - y0) * k / 2, y0 + (y1 - .02 - y0) * (k + 1) / 2; Z.box('kafel_braz', (min(xx + s * e, xx - s * .02), a + .002, zz + .002), (max(xx + s * e, xx - s * .02), b - .002, zz + h - .002), faza=.007)
        zz += h; r += 1
    Z.box('kafel_braz', (x0 - .03, y0, zz), (x1 + .03, y1 + .03, zz + .05), faza=.014); Z.box('zeliwo', (x0 + .24, y1 - .005, P0 + .32), (x0 + .46, y1 + .012, P0 + .56), faza=.006); Z.box('zeliwo', (x0 + .24, y1 - .005, P0 + .15), (x0 + .46, y1 + .012, P0 + .27), faza=.006)
    k_ = np.radians(98); o = (DP[1] - .01, YP0 + .02, P0 + .012)
    with Z.ruchome('drzwi_pokoj', o, 82, typ='drzwi', srodek=[o[0] + .42 * np.cos(k_), 1.05, -(o[1] + .42 * np.sin(k_))]): drzwi(Z, o, 98, DP[1] - DP[0] - .01, 1.82)
    # okrągły stół przed piecem, na nim złożona pierzyna (kadr 153802 206 s)
    c = np.array([2.92, 4.10, P0]); model(Z, 'stol_okragly', 'korpus', 'stol_okragly', c, rot((0, 0, 1), 28), np.array([.74, .74, .70])); R = rot((0, 0, 1), 12)
    for (dx, dy, dz), w, l, h, sd in (((.03, .02, .745), .60, .50, .13, 4), ((.05, .00, .835), .57, .47, .13, 9), ((.01, .03, .925), .54, .46, .12, 15)): poducha(Z, 'posciel_roz', c + (dx, dy, dz), w, l, h, R @ rot((1, .6, 0), 2.5 * (-1) ** sd), 44, .035, sd, .22)
    zarowka(Z, 2.75, 3.95, 'pokoj')


def kuchnia(Z):
    import kuchnia_meble; kuchnia_meble.buduj(Z)
    # stolik z ceratą i termosem
    x0, x1, y0, y1, zt = 3.77, 4.385, 2.42, 2.89, .84; [Z.box('meblowe', (a, b, P0), (a + .045, b + .045, zt), uv='drewno', faza=.004) for a in (x0 + .02, x1 - .065) for b in (y0 + .02, y1 - .065)]; Z.box('meblowe', (x0 + .02, y0 + .02, zt - .1), (x1 - .02, y1 - .02, zt), uv='drewno'); zawin(Z, 'cerata', (x0, x1), (y0, y1), zt + .006, .15, zao=.004, fala=.007, seed=3)
    model(Z, 'termos', 'korpus', 'termos', (4.02, 2.74, zt + .007), rot((0, 0, 1), 140), .92); Z.box('papier', (4.18, 2.60, zt + .01), (4.32, 2.66, zt + .035), R=rot((0, 0, 1), 24), faza=.003)
    Z.rurka('chrom', [(1.33, YK1 - .05, 2.13), (kuchnia_meble.KT[0], YK1 - .05, 2.13)], .008, 8, True)      # drążek nad drzwiami do pokoju
    # boazeria i leżanka w rogu płd.-zach.
    for a, b, os in ((X0, 2.58, 0), (YK0, 1.02, 1)):      # gładkie płyty okleinowane, nie deski (kadr 26 s)
        n = round((b - a) / .62)
        for i in range(n): p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n; Z.box('boazeria', (p + .001, YK0, P0), (q - .001, YK0 + .013, 1.13), uv='drewno', faza=.002) if os == 0 else Z.box('boazeria', (X0, p + .001, P0), (X0 + .013, q - .001, 1.13), uv='drewno', faza=.002)
    # nad kredensem podarta tapeta, na prawo od niego mały obrazek i dziura po gwoździu (kadr 35 s)
    plat(Z, 'ubytki', (3.62, YK0 + .017, SU - .62), (-1, 0, 0), (0, 0, 1), 1.6, .6, (0, 1, 0), uvs='pelne'); o = np.array([1.72, YK0 + .016, 2.02]); Z.box('orzech', o + (-.048, 0, 0), o + (.048, .018, .135), uv='drewno', faza=.005, R=rot((0, 1, 0), 2)); plat(Z, 'obraz_mb', o + (.034, .0188, .014), (-1, 0, 0), (0, 0, 1), .068, .106, (0, 1, 0), uvs='pelne')
    Z.box('plast_czarny', (X0, YK0, 1.13), (2.58, YK0 + .020, 1.142)); Z.box('plast_czarny', (X0, YK0, 1.13), (X0 + .020, 1.02, 1.142)); Z.box('orzech', (.55, YK0 + .02, P0 + .22), (2.45, .88, P0 + .36), uv='drewno', faza=.008); [Z.box('orzech', (a, b, P0), (a + .06, b + .06, P0 + .22)) for a in (.58, 2.36) for b in (.24, .80)]; poducha(Z, 'posciel_szara', (1.50, .54, P0 + .43), 1.88, .68, .17, zg=.02, p=.2)
    poducha(Z, 'mata_nieb', (2.0, .55, P0 + .56), .5, .42, .11, seed=4, zg=.05)
    # stół pod oknem, krzesło, lodówka
    x0, x1, y0, y1, zt = X0 + .07, .86, 1.16, 2.18, .88; [Z.box('meblowe', (a, b, P0), (a + .05, b + .05, zt - .02), uv='drewno', faza=.004) for a in (x0 + .03, x1 - .08) for b in (y0 + .03, y1 - .08)]; Z.box('meblowe', (x0 + .03, y0 + .03, zt - .12), (x1 - .03, y1 - .03, zt - .003), uv='drewno'); zawin(Z, 'cerata', (x0, x1), (y0, y1), zt, .20, zao=.004, fala=.010, seed=7); kubek(Z, (.62, 1.36, zt + .003), 150); kubek(Z, (.40, 1.50, zt + .003), 60); naczynie(Z, 'szklo_waz', (.48, 1.75, zt + .004), .03, .036, .10); naczynie(Z, 'emalia', (.60, 1.88, zt + .004), .06, .115, .02)
    h = P0 + 1.24; lodowka(Z, X0 + .06, 2.59, h)
    chlebak(Z, (.32, 2.57, h)); model(Z, 'lampa', 'korpus', 'lampa', (.385, 2.60, h + .2185), rot((0, 0, 1), 70), .0098); model(Z, 'lampa', 'klosz', 'banka_lampy', (.385, 2.60, h + .2185), rot((0, 0, 1), 70), .0098)
    # półeczka na białym, profilowanym wsporniku między lampą a ścianą płn.
    zz = lin(-.21, 0, 22); gl = .035 + .10 * ((zz + .21) / .21) ** 1.6 + .008 * np.sin(zz * 60); P = np.stack([np.stack([np.full(22, X0 + .004), np.full(22, y_), h + .40 + zz], -1) for y_ in (2.815, 2.85)] + [np.stack([X0 + gl, np.full(22, y_), h + .40 + zz], -1) for y_ in (2.85, 2.815)]); P = np.concatenate([P, P[:1]]); [Z.siatka('krem', P[i:i + 2], na=n_) for i, n_ in ((1, (0, 1, 0)), (2, (1, 0, 0)), (3, (0, -1, 0)))]
    Z.box('orzech', (X0 + .002, 2.745, h + .40), (X0 + .17, 2.905, h + .414), uv='drewno', faza=.003)
    # krzesło przy stole
    krzeslo(Z, (1.16, 1.62), 94)
    zarowka(Z, 2.3, 1.45, 'kuchnia')


def wlacznik(Z, o, na, klawisze=1):
    """Natynkowy włącznik z rurką przewodu do sufitu (kadr t0220.68); o = środek na ścianie, na = normalna ściany (oś x albo y)."""
    o, na = np.array(o, float), np.array(na, float); t = np.array([-na[1], na[0], 0.]); b = lambda c, w, h, g0, g1: np.sort([o + t * (c - w) + na * g0 - (0, 0, h), o + t * (c + w) + na * g1 + (0, 0, h)], 0)
    Z.box('plast_krem', *b(0, .041, .046, 0, .020), faza=.007); Z.box('plast_czarny', *b(0, .021, .029, .019, .0205))
    for k in range(klawisze): c = (k + .5) * .038 / klawisze - .019; Z.box('plast_krem', *b(c, .0185 / klawisze, .027, .018, .026), R=rot(t, 4 if k else -4), o=o + na * .02, faza=.002)
    Z.rurka('plast_krem', [o + na * .008 + (0, 0, .045), o + na * .008 + (0, 0, SU - .10 - o[2])], .008, 8)


def dach_sieni(x, y):
    """Spód deskowania nad sienią: spadek ku wschodowi tuż pod dachem przybudówki; nad łukiem drzwi do kuchni (x < 5,47) wyżej niż ich górna krawędź."""
    return np.interp(np.asarray(x, float), [B.D, 5.47, 6.0, XS1], [2.06, 1.94, 1.85, 1.40]) + 0 * np.asarray(y, float)


def sien(Z):
    """Sień wg kadrów t0018–t0021 i t0040–t0043: malowane bale, ścianka z desek z drzwiami do komórki, dwa betonowe stopnie z wykładziną, ubrania na haku."""
    xw = B.D + .012; m = 'sien_deski'; T_ = Z.kafel[m]; g = np.random.default_rng(14); D0, D1 = DRZWI_SK
    x_, y_ = np.meshgrid(lin(B.D - .02, XS1 + .02, 60), lin(YS0 - .03, YS1 + .03, 56)); Z.siatka('klepisko', np.stack([x_, y_, PS + .018 * szum2(x_ * 1.5, y_ * 1.5, 31, 1, 3) + .004 * szum2(x_ * 9, y_ * 9, 8, 1, 2) - .012 * np.exp(-((x_ - 5.35) / .35) ** 2 - ((y_ - .5) / .7) ** 2)], -1), na=(0, 0, 1)); Z.box('ciemne', (B.D, YS0 - .1, PS - .1), (XS1, YS1, PS - .012)); Z.box('beton', (4.95, .0, PS - .02), (5.70, YS0 + .02, PS + .012), uv='drewno', faza=.006)
    def bale(os, p, r, zf, na, otw=(), wyb=.020, wys=(.17, .23), seed=0):     # poziome bale: wybrzuszone, nierówne, z rowkami; zf(s) = górna krawędź
        gr = lambda k, s: H[k] + (.014 * (szum2(s * .8, 0 * s + k * 3.1, 7 + seed, 1, 2) - .1) if 0 < k < len(H) - 1 else 0 * s); H = [PS - .02]
        while H[-1] < 2.2: H.append(H[-1] + g.uniform(*wys))
        for k in range(len(H) - 1):
            sr = .5 * (H[k] + H[k + 1]); pr_ = wyb * g.uniform(.6, 1.25); R = sorted({r[0], r[1], *[q for o in otw if o[2] < sr < o[3] for q in o[:2]]}); uo = g.uniform(0, 1, 2)
            for a, b in zip(R, R[1:]):
                if any(o[0] <= a + 1e-6 and o[1] >= b - 1e-6 and o[2] < sr < o[3] for o in otw): continue
                s = lin(a, b, max(3, int((b - a) / .06))); lo, hi = gr(k, s) + .003, gr(k + 1, s) - .003; top = zf(s); q = np.array([0, .05, .14, .3, .5, .7, .86, .95, 1])[:, None]; z = lo + (hi - lo) * q
                if (top - lo).max() < .01: continue
                z = np.minimum(z, top); e = pr_ * (1 - (2 * q - 1) ** 6) + .016 * (szum2(s * 2.2 + k, z * 7, 3 + seed + k, 1, 4) - .1) * (1 - (2 * q - 1) ** 8); d = p + na[os] * (e - .004); Z.siatka(m, np.stack([d, np.broadcast_to(s, z.shape), z] if os == 0 else [np.broadcast_to(s, z.shape), d, z], -1), uvs=np.stack([np.broadcast_to(s, z.shape) / T_ + uo[0], (z - lo) / T_ + uo[1]], -1), na=na)
    fs = lambda x: lambda s: dach_sieni(np.full_like(s, x), s); fx = lambda y: lambda s: dach_sieni(s, np.full_like(s, y))
    bale(0, xw, (YS0, YS1), fs(xw), (1, 0, 0), [(D0 - .085, D1 + .085, P0 - .05, P0 + H_SK + .085)], .016, (.19, .26), 1); bale(0, XS1, (YS0, YS1), fs(XS1), (-1, 0, 0), seed=2); bale(1, YS0, (B.D, XS1), fx(YS0), (0, 1, 0), [(4.93, 5.72, PS - 1, 1.50)], seed=3)
    for x0, x1, y0, y1 in ((B.D, XS1, YS1 + .02, YS1 + .06),): Z.box('rdzen', (x0, y0, -.45), (x1, y1, 2.2))
    # ścianka do komórki: pionowe deski, w niej drzwi na zawiasach z żelaza
    def pion(x0, x1, y, zd, zg, mm=m, sz=(.13, .19)):
        a = x0
        while a < x1 - .02:
            b = min(a + g.uniform(*sz), x1); z = lin(zd, 1, 18); d = y - g.uniform(0, .008); w = np.array([a + .002, a + .006, .5 * (a + b), b - .006, b - .002]); wg = np.array([.014, 0, g.uniform(-.004, .003), 0, .014]); top = zg(w); Zz = zd + (top[:, None] - zd) * lin(0, 1, 18)[None]
            P = np.stack([w[:, None] + .003 * np.sin(Zz * 2 + a * 9), d + wg[:, None] + .004 * szum2(w[:, None] * 5, Zz * 2, 5, 1, 2), Zz], -1); Z.siatka(mm, P, uvs=np.stack([Zz / T_ + g.uniform(0, 1), (w[:, None] - a) / T_ + g.uniform(0, 1) + 0 * Zz], -1), na=(0, -1, 0)); a = b
    dk = (5.56, 6.34); zdk = 1.44; pion(B.D, dk[0], YS1, PS - .02, fx(YS1)); pion(dk[1], XS1, YS1, PS - .02, fx(YS1)); pion(dk[0] + .01, dk[1] - .01, YS1 + .004, PS + .02, lambda x: 0 * x + min(zdk, float(dach_sieni(dk[1], 0)) - .02)); hd = min(zdk, float(dach_sieni(dk[1], 0)) - .02)
    pion(dk[0], dk[1], YS1, hd + .03, fx(YS1))
    for a, b in ((dk[0] - .075, dk[0]), (dk[1], dk[1] + .075)): Z.box(m, (a, YS1 - .030, PS - .01), (b, YS1, hd + .05), uv='drewno', faza=.005)
    Z.box(m, (dk[0] - .075, YS1 - .032, hd - .005), (dk[1] + .075, YS1, hd + .06), uv='drewno', faza=.005); y = YS1 - .004
    for zz in (.12, 1.05): Z.box('zelazo', (dk[1] - .34, y - .008, zz), (dk[1] + .02, y, zz + .035), faza=.002); Z.toczony('zelazo', (dk[1] + .012, y - .012, zz - .01), [(0, 0), (.009, 0), (.009, .055), (0, .055)], 8)
    Z.rurka('zelazo', [(dk[0] + .07, y, .72), (dk[0] + .07, y - .035, .735), (dk[0] + .068, y - .042, .80), (dk[0] + .07, y - .042, .88), (dk[0] + .07, y - .035, .945), (dk[0] + .07, y, .96)], .006, 8); Z.rurka('zelazo', [(dk[0] + .11, y, .90), (dk[0] + .11, y - .03, .90), (dk[0] + .15, y - .045, .902), (dk[0] + .175, y - .042, .875), (dk[0] + .17, y - .040, .845)], .007, 8, True)
    Z.box('deski', (dk[0] - .08, y - .055, 1.20), (dk[0] + .12, y - .03, 1.238), R=rot((0, 1, 0), -16), uv='drewno', faza=.006); Z.rurka('zelazo', [(dk[0] + .05, y, .48), (dk[0] + .05, y - .03, .47), (dk[0] + .055, y - .035, .40), (dk[0] + .05, y - .015, .385)], .004, 6)
    # sufit z jednej strony dachu i żerdź pod nim
    x_, y_ = np.meshgrid(lin(B.D, XS1, 30), lin(YS0 - .02, YS1 + .02, 40)); Z.siatka('sien_ciemne', np.stack([x_, y_, dach_sieni(x_, y_) + .010 * (szum2(x_ * 1.4, y_ * 5, 4, 1, 3) - .1)], -1), uvs=np.stack([y_, x_], -1) / Z.kafel['sien_ciemne'], na=(0, 0, -1)); xs = lin(B.D, XS1, 9); zb = dach_sieni(xs, 0); [Z.siatka(m, np.stack([np.stack([xs, 1.36 + a + .006 * np.sin(xs * 3), zb + b], -1) for a, b in kr]), uvs=np.stack([np.stack([xs / T_, np.full(9, q)], -1) for q in (.31, .36)]), na=na) for kr, na in ((((-.034, 0), (-.030, -.062)), (0, -1, 0)), (((-.030, -.062), (.030, -.058)), (0, 0, -1)), (((.030, -.058), (.034, 0)), (0, 1, 0)))]; Z.rurka(m, [(XS1 - .05, YS0, 1.36), (XS1 - .045, 1.4, 1.35), (XS1 - .05, YS1, 1.36)], .042, 10)
    # wyoblony tynk u dołu ściany zach. i stopnie przed kuchnią
    ys = lin(YS0 + .01, D0 - .10, 30); q = np.array([(.030, .42), (.036, .33), (.050, .22), (.082, .12), (.14, .05), (.22, .004), (.27, -.02)]); P = np.stack([xw + q[:, :1] + .020 * (szum2(ys[None] * 3, q[:, 1:] * 8, 6, 1, 4) - .1), np.broadcast_to(ys, (len(q), 30)), PS + q[:, 1:] * (1 + .5 * (szum2(ys * 2.1, 0 * ys, 9, 1, 3) - .15)[None])], -1); Z.siatka('sien_tynk', P, uvs=np.stack([P[..., 1], P[..., 2] + P[..., 0]], -1), na=(1, 0, 1))
    s0, s1, sx1, sx2 = D0 - .10, 2.24, 4.95, 5.29
    for x1, y1, z0, z1 in ((sx2, s1, PS - .03, PS + .12), (sx1, D1 + .10, PS + .10, PS + .24)):       # beton: obłe, wykruszone krawędzie
        a, b = np.meshgrid(lin(0, 1, 34), lin(0, 1, 40)); X = B.D + (x1 - B.D) * a; Y = s0 + (y1 - s0) * b; kr = np.minimum(np.minimum((1 - a) * (x1 - B.D), b * (y1 - s0)), (1 - b) * (y1 - s0)); wk = .010 + .022 * np.clip(szum2(X * 5, Y * 5, 12, 1, 3) - .02, 0, 1); Zz = z1 - wk * np.clip(1 - kr / .035, 0, 1) ** 2 + .005 * szum2(X * 3, Y * 3, 2, 1, 3); Z.siatka('schodek', np.stack([X, Y, Zz], -1), na=(0, 0, 1))
        for mm, A, N in (('schodek', np.stack([X[:, -1], Y[:, -1], Zz[:, -1]], -1), (1, 0, 0)), ('sien_tynk', np.stack([X[0], Y[0], Zz[0]], -1), (0, -1, 0)), ('schodek', np.stack([X[-1], Y[-1], Zz[-1]], -1), (0, 1, 0))):
            t = lin(0, 1, 6)[:, None]; P = np.stack([np.broadcast_to(A[:, 0], (6, len(A))), np.broadcast_to(A[:, 1], (6, len(A))), A[:, 2] * (1 - t) + z0 * t], -1) + np.array(N) * (.006 * t + .010 * (szum2(A[:, 0] * 6 + A[:, 1] * 6, t * 2, 5, 1, 3) - .1))[..., None] * (t > 0)[..., None]; Z.siatka(mm, P, na=N)
    Z.box('drzwi_biale', (B.D - .01, D0 - .02, P0 - .11), (B.D + .05, D1 + .02, P0 + .012), uv='drewno', faza=.008)
    prof = np.array([(4.655, .252), (4.80, .250), (4.925, .249), (4.957, .236), (4.972, .19), (4.985, .145), (5.02, .131), (5.12, .128), (5.25, .128)]); l = np.r_[0, np.cumsum(np.hypot(*np.diff(prof, axis=0).T))]; t = lin(0, l[-1], 60); a, b = np.meshgrid(t, lin(0, 1, 44)); X, Zz = np.interp(a, l, prof[:, 0]), np.interp(a, l, prof[:, 1]); sk = np.clip(a / l[-1], 0, 1)
    br = np.minimum(np.minimum(b, 1 - b) * .56, np.minimum(a, l[-1] - a)); Z.siatka('mata_nieb', np.stack([X + .006 * szum2(a * 9, b * 3, 3, 1, 2) + .014 * (szum2(b * 7, 0 * b, 8, 1, 3) - .1) * sk ** 6 + .012 * np.exp(-((a - .36) / .05) ** 2), 1.30 + .56 * b + .035 * sk ** 2 * (b - .3) + .010 * szum2(a * 12, 0 * a, 5, 1, 2), PS + Zz + .005 + .012 * np.clip(szum2(a * 5, b * 4, 21, 1, 3), 0, 1) + .012 * np.exp(-br / .015) * np.clip(szum2(a * 6 + 9, b * 6, 23, 1, 2) * 3, 0, 1)], -1), uvs=np.stack([a, b * .56], -1) / Z.kafel['mata_nieb'], na=(.3, 0, 1))
    k_ = np.radians(14); o = (B.D + .035, D1 - .01, P0 + .012)
    with Z.ruchome('drzwi_kuchnia', o, -104, typ='drzwi', srodek=[o[0] + .42 * np.cos(k_), 1.05, -(o[1] + .42 * np.sin(k_))]): drzwi(Z, o, 14, D1 - D0 - .01, H_SK - .03, zamek=1)
    Z.box('zelazo', (B.D - .025, D0 - .001, P0 + 1.355), (B.D + .012, D0 + .003, P0 + 1.475), faza=.001)      # zaczep zamka w ościeżnicy
    # wiadra i kocioł z papierami
    naczynie(Z, 'emalia', (6.35, 1.88, PS + .004), .10, .135, .27, ucho=.5); naczynie(Z, 'emalia_jasnonieb', (6.30, 1.42, PS + .004), .15, .19, .20); [Z.rurka('emalia_jasnonieb', [(6.30 + s * .185, 1.36, PS + .16), (6.30 + s * .225, 1.38, PS + .165), (6.30 + s * .225, 1.46, PS + .165), (6.30 + s * .185, 1.48, PS + .16)], .006, 6) for s in (-1, 1)]
    for k, (dx, dy, dz, w) in enumerate(((0, 0, .20, .30), (-.05, .06, .255, .22), (.06, -.05, .25, .20))): poducha(Z, 'papier', (6.30 + dx, 1.42 + dy, PS + dz), w, w * .9, .10, rot((.3, .6, 1), 40 * k), seed=9 + k, zg=.05, n=30)
    naczynie(Z, 'emalia', (5.98, 1.02, PS + .004), .11, .15, .28, ucho=-.6); q = lin(0, 2 * np.pi, 33); Z.rurka('plast_zolty', np.stack([5.98 + .153 * np.cos(q), 1.02 + .153 * np.sin(q), np.full(33, PS + .288)], -1), .006, 6); naczynie(Z, 'emalia_czerw', (6.76, 1.98, PS + .004), .11, .15, .22); naczynie(Z, 'emalia_czerw', (6.96, .72, PS + .004), .11, .15, .24); model(Z, 'kanka', 'korpus', 'kanka', (6.96, 1.60, PS + .004), rot((0, 0, 1), 200)); model(Z, 'wiadro_cynk', 'korpus', 'wiadro_cynk', (6.62, 2.24, PS + .006), rot((0, 0, 1), 65))
    # ubrania: na haku pod żerdzią dwie koszule i kurtki, obok płaszcze na wieszaku
    xs = XS1 - .025; Z.rurka('zelazo', [(xs + .02, 1.30, 1.27), (xs - .07, 1.30, 1.26), (xs - .085, 1.30, 1.30)], .006, 6); Z.rurka('zelazo', [(xs + .02, .84, 1.16), (xs - .06, .84, 1.15), (xs - .07, .84, 1.18)], .005, 6)
    ubranie(Z, 'plaszcz_ciemny', (xs - .075, 1.42, 1.20), .98, .08, .32, .13, 4, 2, xs, pochyl=.05); ubranie(Z, 'kurtka_ziel', (xs - .13, 1.20, 1.20), .84, .07, .34, .13, 5, 6, xs); ubranie(Z, 'koszula', (xs - .13, 1.43, 1.25), .60, .09, .30, .12, 5, 1, xs, skos=.10, pochyl=.10); ubranie(Z, 'koszula_jasna', (xs - .20, 1.27, 1.28), .68, .08, .50, .15, 4, 4, xs, skos=-.05, pochyl=.12)
    rekaw(Z, 'koszula', [(xs - .15, 1.50, 1.14), (xs - .18, 1.60, .94), (xs - .17, 1.62, .74), (xs - .16, 1.60, .54)], (.060, .056, .046, .038, .046), 2); rekaw(Z, 'koszula_jasna', [(xs - .23, 1.10, 1.14), (xs - .27, 1.00, .92), (xs - .25, 1.01, .70), (xs - .24, 1.05, .56)], (.064, .058, .048, .040, .050), 5); rekaw(Z, 'kurtka_ziel', [(xs - .14, 1.06, 1.02), (xs - .16, 1.01, .72), (xs - .15, 1.03, .40)], (.055, .055, .05), 7)
    ubranie(Z, 'plaszcz_braz', (xs - .08, .90, 1.10), 1.06, .12, .34, .13, 4, 8, xs, pochyl=-.03); ubranie(Z, 'dzins', (xs - .13, .70, 1.06), .86, .12, .32, .14, 5, 9, xs); ubranie(Z, 'plaszcz_ciemny', (xs - .06, .50, 1.10), .85, .10, .26, .11, 5, 11, xs); Z.rurka('plast_ziel', [(xs - .20, .88, .92), (xs - .19, .84, 1.00), (xs - .17, .80, 1.08), (xs - .16, .75, 1.05), (xs - .16, .72, 1.00)], .007, 8)
    # półka z puszką, łopata w narożniku
    Z.box('deski', (XS1 - .19, 1.74, .80), (XS1 - .01, 2.56, .828), uv='drewno', faza=.006, R=rot((1, 0, 0), 1.2)); [Z.box('deski', (XS1 - .15, a, .66), (XS1 - .01, a + .03, .80), uv='drewno', faza=.004) for a in (1.88, 2.38)]; Z.toczony('rdza', (XS1 - .11, 2.36, .828), [(0, 0), (.055, 0), (.056, .008), (.053, .012), (.053, .125), (.056, .13), (.050, .132), (.049, .02), (0, .02)], 24); poducha(Z, 'papier', (XS1 - .11, 2.02, .845), .16, .13, .07, seed=17, zg=.03, n=22); naczynie(Z, 'emalia', (XS1 - .10, 1.86, .83), .035, .045, .08)
    model(Z, 'lopata', 'korpus', 'lopata', (6.99, 2.53, PS + .487), rot((0, 0, 1), -35) @ rot((1, 0, 0), -11), .97)
    # płatki farby i wapna pod ścianą, na stopniach i przy progu, kilka zeschłych liści
    for i in range(460):
        k = i % 4; x, y = (B.D + .20 + abs(g.normal(0, .22)), g.uniform(YS0 + .05, D0 - .1)) if k < 2 else (g.uniform(B.D + .3, 6.9), g.uniform(YS0 + .05, 2.6)) if k == 2 else (g.uniform(B.D + .06, sx2 - .03), g.choice([g.uniform(s0 + .02, 1.29), g.uniform(1.88, s1 - .04)]))
        zz = PS + .018 * float(szum2(x * 1.5, y * 1.5, 31, 1, 3)) + .010; st = s0 < y < s1 and x < sx2 - .01
        if st: zz = PS + (.248 if x < sx1 - .02 and y < D1 + .08 else .128)
        elif x < B.D + .30: zz += .02
        s_ = min(.022, .0035 + .004 * g.pareto(1.9)); an = np.sort(g.uniform(0, 6.28, 4)) if i % 3 else np.arange(4) * 1.57 + g.uniform(0, 1); lisc = i % 29 == 0; s_ = g.uniform(.016, .028) if lisc else s_; V = np.stack([x + s_ * np.cos(an), y + s_ * np.sin(an) * (.55 if lisc else 1), zz + s_ * g.uniform(0, .45, 4)], -1); mm = 'lisc_suchy' if lisc else 'platki' if g.random() < .6 else 'platki_wapno'; V = V if np.cross(V[1] - V[0], V[2] - V[0])[2] > 0 else V[::-1]; Z.faces(mm, [V])


def buduj(Z):
    Z.kafel['drewno_jasne2'] = 1.2; Z.strefa = 'powloka'; powloka(Z); Z.strefa = 'pokoj'; pokoj(Z); Z.strefa = 'kuchnia'; kuchnia(Z); Z.strefa = 'sien'; sien(Z)


MATERIALY['drewno_jasne2'] = ('drewno_jasne', 1.2, None, .8, 0, '')
