"""Dźwięki zdarzeń i muzyka trybu fabularnego: wszystko z syntezy, głosy z Pipera (ten sam narrator co w fabula_glos.py) -> build/fabula/sfx/<nazwa>.ogg i build/fabula/sfx.json.

Najpierw fabula_glos.py (szepty są zrobione z jego kwestii). Pętle liczone są na okręgu: szum, modulacje i pogłos zawijają się, więc na styku nie ma szwu.
Kontrola liczbowa i widma: build/fabula/kontrola/.
CZAS=1800 PAMIEC=8G narzedzia/lim.sh python narzedzia/fabula_dzwieki.py [nazwa...]      (bez argumentów: wszystkie)"""
import json, os, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fabula_glos import FAB, ROOT, SR, czytaj, lufs, obw, ogranicz, pisz, polka, przytnij, surowy      # tu też przejście do venv
import numpy as np
from scipy import signal
from scipy.ndimage import gaussian_filter1d, uniform_filter1d
OUT, KON = os.path.join(FAB, 'sfx'), os.path.join(FAB, 'kontrola'); [os.makedirs(d, exist_ok=True) for d in (OUT, KON)]
PI2 = 2 * np.pi; N = lambda s: int(round(s * SR)); czas = lambda s: np.arange(N(s)) / SR


# ---------- klocki ----------
def pasmo(n, lo, hi, los, stromo=4):
    """Szum w paśmie lo..hi Hz o łagodnych zboczach, odchylenie 1; z natury zapętlony (widmo na okręgu)."""
    f = np.fft.rfftfreq(n, 1 / SR); a = np.fft.irfft(np.fft.rfft(los.normal(size=n)) / np.sqrt((1 + (lo / np.maximum(f, 1e-3)) ** stromo) * (1 + (f / hi) ** stromo)), n); return a / a.std()


def fala(n, hz, los, moc=1.):
    """Powolna losowa modulacja 0..1 o najwyższej częstotliwości hz, zapętlona."""
    k = max(1, int(hz * n / SR)); s = np.zeros(n // 2 + 1, complex); s[1:k + 1] = los.normal(size=k) + 1j * los.normal(size=k); a = np.fft.irfft(s, n); a = (a - a.min()) / np.ptp(a); return a ** moc


def filtr(a, typ, f, rzad=2, kolo=False):
    s = signal.butter(rzad, f, typ, fs=SR, output='sos'); return signal.sosfilt(s, np.concatenate([a, a]), axis=0)[len(a):] if kolo else signal.sosfilt(s, a, axis=0)


def szczyty(a, lista, kolo=False):
    """Bank rezonansów (formanty): lista (Hz, dobroć, waga)."""
    w = 0
    for f, q, g in lista: b, m = signal.iirpeak(f, q, fs=SR); w = w + g * (signal.lfilter(b, m, np.concatenate([a, a]))[len(a):] if kolo else signal.lfilter(b, m, a))
    return w


def dodaj(w, s, t, g=1., kolo=False):
    """Domiesza s do w od sekundy t (kolo: nadmiar wraca na początek)."""
    i = int(t * SR)
    if kolo: np.add.at(w, (i + np.arange(len(s))) % len(w), g * s)
    elif i < len(w): s = s[:len(w) - i]; w[i:i + len(s)] += g * s
    return w


def mody(lista, dl, los, rozrzut=.03):
    """Drgania własne po uderzeniu: (Hz, waga, tłumienie 1/s)."""
    t = czas(dl); return sum(g * np.sin(PI2 * f * los.uniform(1 - rozrzut, 1 + rozrzut) * t) * np.exp(-t * d * los.uniform(.9, 1.1)) for f, g, d in lista)


def stuk(dl, lo, hi, zanik, los, atak=.0008): t = czas(dl); return pasmo(len(t), lo, hi, los) * np.exp(-t / zanik) * np.clip(t / atak, 0, 1)
def tapniecie(dl, f0, f1, zjazd, zanik): t = czas(dl); return np.sin(PI2 * np.cumsum(f1 + (f0 - f1) * np.exp(-t / zjazd)) / SR) * np.exp(-t / zanik) * np.clip(t / .002, 0, 1)      # ton opadający f0 -> f1
def obwiednia(t, *p): return np.interp(t, p[::2], p[1::2])      # łamana: czas, wartość, ...
def norm(a): return a / max(1e-9, np.abs(a).max())


def pogloska(t60, los, ciemno=3500, wczesne=.3, przed=.008):
    """Odpowiedź pomieszczenia: rzadkie odbicia i gasnący szum, góra gaśnie szybciej."""
    n = N(t60 * 1.1); t = np.arange(n) / SR; a = pasmo(n, 90, ciemno, los) * np.exp(-6.9 * t / t60) * .6 + pasmo(n, 90, ciemno * 2.2, los) * np.exp(-6.9 * t / t60 * 2.2) * .5; a *= np.clip((t - przed) / .01, 0, 1)
    for _ in range(9): dodaj(a, np.hanning(24) * 9, los.uniform(przed, przed + .05), los.choice([-1, 1]) * wczesne * los.uniform(.3, 1))
    return a / np.sqrt((a ** 2).sum())


def poglos(a, ir, mokro, ogon=None, kolo=False):
    if kolo: n = len(a); h = np.zeros(n); np.add.at(h, np.arange(len(ir)) % n, ir); return a + mokro * np.fft.irfft(np.fft.rfft(a) * np.fft.rfft(h), n)
    k = N(ogon) if ogon is not None else len(ir); b = np.pad(a, (0, k)); return b + mokro * signal.fftconvolve(b, ir)[:len(b)]


def przeciagnij(a, ile, okno=2048):
    """Rozciąga w czasie bez zmiany wysokości (wokoder fazowy)."""
    h = okno // 4; f = np.fft.rfft(np.lib.stride_tricks.sliding_window_view(np.pad(a, okno), okno)[::h] * np.hanning(okno), axis=1); poz = np.arange(0, len(f) - 2, 1 / ile); faza = np.angle(f[0]); wyn = np.zeros(len(poz) * h + okno); om = PI2 * h * np.arange(okno // 2 + 1) / okno
    for i, p in enumerate(poz):
        k = int(p); u = p - k; m = (1 - u) * np.abs(f[k]) + u * np.abs(f[k + 1]); wyn[i * h:i * h + okno] += np.fft.irfft(m * np.exp(1j * faza), okno) * np.hanning(okno); d = np.angle(f[k + 1]) - np.angle(f[k]) - om; faza = faza + om + d - PI2 * np.round(d / PI2)
    return wyn / 1.5


def przestroj(a, poltony):
    """Zmienia wysokość razem z formantami; poltony: liczba albo przebieg na długości nagrania."""
    r = 2 ** (np.asarray(poltony, float) / 12); r = np.full(len(a), float(r)) if r.ndim == 0 else np.interp(np.linspace(0, 1, len(a)), np.linspace(0, 1, len(r)), r); t = np.concatenate([[0], np.cumsum(1 / r)]); return np.interp(np.arange(int(t[-1])), t[:-1], a)


def szeptem(a, los, okno=1024):
    """Ten sam głos bez strun: widmo mowy wygładzone po częstotliwości, faza losowa."""
    h = okno // 4; r = np.lib.stride_tricks.sliding_window_view(np.pad(a, okno), okno)[::h] * np.hanning(okno); m = gaussian_filter1d(np.abs(np.fft.rfft(r, axis=1)), 5, axis=1); w = np.zeros(len(r) * h + okno); s = np.fft.irfft(m * np.exp(1j * los.uniform(0, PI2, m.shape)), okno, axis=1) * np.hanning(okno)
    for i, x in enumerate(s): w[i * h:i * h + okno] += x
    w = w[okno:okno + len(a)]; w = np.pad(w, (0, len(a) - len(w))); return w * np.sqrt((a ** 2).mean() / max(1e-12, (w ** 2).mean()))


_glos = {}
def glos(tekst, tempo, ziarno, zycie=.7):
    """Głos narratora prosto z Pipera, bez obróbki."""
    k = (tekst, tempo, ziarno)
    if k not in _glos: _glos[k] = norm(np.concatenate([przytnij(z, .01, .03) for z in surowy(tekst, 1, tempo, zycie, .5, ziarno)[0]]))
    return _glos[k].copy()


def pad(n, tony, los, szer=.006, jasno=1.2, harm=14, formant=None):
    """Miękkie, chóralne brzmienie (PADsynth): każda składowa to garb widma o losowej fazie, więc pętla jest idealna. tony: (Hz, waga)."""
    f = np.fft.rfftfreq(n, 1 / SR); m = np.zeros(len(f)); df = f[1]
    for f0, g in tony:
        for h in range(1, harm + 1):
            c = f0 * h; b = max(c * szer, df * .8); i0, i1 = int(max(1, (c - 4 * b) / df)), int((c + 4 * b) / df) + 2; w = g / h ** jasno * (1 if formant is None else sum(q * np.exp(-((c - x) / s) ** 2) for x, s, q in formant)); m[i0:i1] += w * np.exp(-.5 * ((f[i0:i1] - c) / b) ** 2) / np.sqrt(b / df)
    a = np.fft.irfft(m * np.exp(1j * los.uniform(0, PI2, len(f))), n); return a / a.std()


# ---------- zombie ----------
def rzez(a, los, hz=(25, 40), sila=.6):
    """Chrypa: nieregularna modulacja 25-40 Hz jak drżące fałdy przedsionkowe."""
    n = len(a); f = hz[0] + (hz[1] - hz[0]) * fala(n, 5, los); p = np.cumsum(f) / SR + .12 * fala(n, 30, los); return a * (1 - sila + sila * (.5 + .5 * np.cos(PI2 * p)) ** 1.5 * 1.6)


def jekliwy(tekst, z, ton, tempo, roz, oddech=.35, sila=.55, luk=(0, 1, -1.5, -3), hz=(25, 40)):
    los = np.random.default_rng(z); a = przeciagnij(glos(tekst, tempo, z), roz); a = przestroj(a, np.asarray(luk) + ton); a = norm(a); n = len(a); c = np.tanh(rzez(a, los, hz, sila) * 1.8); pod = norm(przestroj(a, -5))[:n]; pod = np.pad(pod, (0, n - len(pod)))      # drugi, niższy rejestr pod spodem
    b = szeptem(a, los); b = filtr(b, 'high', 500); w = c + .35 * rzez(pod, los, (18, 26), .8) + oddech * 2.2 * b; w = szczyty(w, ((420, 1.2, .9), (850, 1.5, .8), (2300, 2.5, .45))) + .45 * w; return norm(filtr(filtr(w, 'low', 5200), 'high', 65))


def wydech(dl, los, f=((520, 2, 1), (1150, 3, .7), (2500, 4, .4)), ksz=(0, 0, .15, 1, .5, .6, 1, 0)):
    t = czas(dl); return norm(szczyty(pasmo(len(t), 250, 5000, los), f)) * obwiednia(t / dl, *ksz) ** 1.5


JEKI = (('Uuu.', -7, 2.2, 1.5), ('Ooo.', -6, 2.0, 1.4), ('Yyy.', -8, 2.0, 1.5), ('Aaa.', -7, 1.9, 1.6), ('Eee. Ooo.', -9, 1.6, 1.2), ('Mmm. Aaa.', -5, 1.8, 1.2))
def jek(i):
    los = np.random.default_rng(100 + i); a = jekliwy(*(JEKI[i][0], 100 + i, JEKI[i][1], JEKI[i][2], JEKI[i][3]), oddech=los.uniform(.2, .35), sila=.42, luk=((0, 1.5, 0, -3), (-1, 1, 1, -4), (0, 0, -1, -2), (1, 2, -1, -4), (0, 1, 0, -2), (-2, 0, 1, -3))[i]); a = a * np.clip(np.linspace(0, 6, len(a)), 0, 1) * np.clip(np.linspace(4, 0, len(a)), 0, 1)
    w = np.zeros(len(a) + N(.55)); dodaj(w, a, .0); dodaj(w, filtr(wydech(.6, los), 'low', 1800), len(a) / SR - .22, .20); return poglos(w, pogloska(.35, los), .18)


def warkot(i):
    los = np.random.default_rng(200 + i); a = jekliwy(('Raaa!', 'Hrrra!', 'Graaa!')[i], 200 + i, (-6, -4, -7)[i], 1.5, 1.25, .5, .8, ((-3, 2, 3, -4), (0, 4, 1, -5), (-2, 0, 3, -2))[i], (32, 55)); a = np.tanh(2.2 * a) * obwiednia(np.linspace(0, 1, len(a)), 0, .5, .25, 1, .7, .9, 1, 0); return poglos(a, pogloska(.35, los), .18)


def wrzask(i):
    los = np.random.default_rng(300 + i); g = jekliwy(('Aaaa!', 'Eeaaa!')[i], 300 + i, (4, 6)[i], 2.4, 1.7, .3, .3, ((-2, 3, 4, 2, 3, -1, -7), (0, 4, 2, 5, 1, -3, -9))[i], (55, 85)); d = jekliwy('Ooo.', 310 + i, -6, 2.4, 1.6, .5, .8); n = max(len(g), len(d)); w = np.zeros(n); dodaj(w, g, 0); dodaj(w, d, 0, .22); w = np.tanh(1.3 * norm(polka(w, 2000, 5, True)))
    e = obwiednia(np.linspace(0, 1, n), 0, .2, .06, 1, .75, .85, 1, 0); syk = pasmo(n, 2500, 9000, los) * (.05 + .2 * (los.random(n // 60 + 1) ** 8).repeat(60)[:n]); return poglos((w + .45 * syk) * e, pogloska(.6, los), .3)


def szept(i):
    """Kwestie narratora wspak, na siebie, pół szeptem pół głosem: słychać, że to on."""
    los = np.random.default_rng(400 + i); ids = (('zapis5', 'twarz2', 'start3', 'wpusc1'), ('koniec_wpusc2', 'zapis1', 'dziwne10', 'twarz3'), ('zapis4', 'koniec_zostan2', 'petla3', 'wpusc2'))[i]; w = np.zeros(N(4.2))
    for k, x in enumerate(ids): a = norm(czytaj(os.path.join(FAB, 'glos', x + '.ogg'))); a = a[::-1] if k != 3 else a; s = norm(szeptem(a, los)); m = (.55, .3, .15, .25)[k]; dodaj(w, norm(filtr(s * (1 - m) + a * m, 'high', 160)), (0, .5, 1.1, 1.5)[k], (1, .7, .55, .5)[k])
    t = czas(4.2); return poglos(w * np.clip(t / .15, 0, 1) * np.clip((4.2 - t) / 1.2, 0, 1), pogloska(1.3, los, 5000), .45, 1.)


def kroki_powloczyste(i):
    los = np.random.default_rng(500 + i); d = .55 + .12 * i; t = czas(d); n = len(t); z = np.repeat(los.random(n // 70 + 1) ** 2, 70)[:n]; w = np.zeros(N(d + .45)); dodaj(w, norm(pasmo(n, 350, 3200, los) * uniform_filter1d(.25 + z, 90) * obwiednia(t / d, 0, 0, .25, .8, .6, 1, .9, .5, 1, 0) * (.6 + .4 * fala(n, 12, los))), 0, .55)
    dodaj(w, norm(tapniecie(.3, 95, 58, .03, .06) + .35 * stuk(.3, 120, 900, .03, los)), d - .08, 1); return dodaj(w, stuk(.3, 700, 3000, .05, los), d - .02, .05)


def pada_cialo(i):
    los = np.random.default_rng(600 + i); w = np.zeros(N(1.6))
    for t0, g, f in ((.0, .55, 90), (.16 + .05 * i, 1, 70), (.42 + .04 * i, .35, 110), (.60, .15, 140)): dodaj(w, norm(tapniecie(.45, f * 1.7, f * .75, .03, .09) + .5 * stuk(.45, 90, 700, .05, los)), t0, g)
    n = N(1.); dodaj(w, pasmo(n, 500, 4000, los) * obwiednia(czas(1.), 0, .3, .2, 1, .45, .5, 1, 0) * fala(n, 18, los), 0, .10); return poglos(w, pogloska(.4, los, 1800), .25)


# ---------- drzwi ----------
DRZWI = ((62, 1., 13), (97, .9, 15), (148, .8, 19), (214, .6, 24), (305, .45, 32), (430, .3, 42), (610, .2, 60), (870, .12, 80))
KLAMKA = ((1130, .5, 45), (1870, .8, 60), (2650, 1, 70), (3720, .7, 85), (5150, .4, 110), (6900, .2, 140))
def grzechot(ile, dl, los, zanik=.12):
    w = np.zeros(N(dl + .2))
    for _ in range(ile): t = los.exponential(zanik); dodaj(w, norm(mody(KLAMKA, .09, los, .10)), min(t, dl), np.exp(-t / zanik) * los.uniform(.3, 1))
    return norm(w)


def skrzyp(d, f, los, nier=.35):
    """Tarcie zrywami: impulsy o chwiejnych odstępach przez rezonanse; f: Hz, nier: nierówność."""
    n = N(d); w = np.zeros(n); x = 0.; bieg = .55 + .9 * fala(n, 7, los); moc = np.sin(np.pi * np.arange(n) / n) ** .8 * fala(n, 9, los, .7)
    while x < n - 1: w[int(x)] += moc[int(x)] * los.uniform(.4, 1); x += SR / (f * bieg[int(x)]) * (1 + nier * los.normal() * .5 if los.random() > .06 else los.uniform(2, 6))
    return norm(szczyty(w + .02 * pasmo(n, 500, 4000, los) * moc, ((f * 2.3, 5, 1), (f * 4.7, 7, .8), (f * 8.1, 9, .45), (f * 13, 9, .2))))


def drewno(los, moc=1., dl=.8): return norm(mody([(f * los.uniform(.92, 1.08), g, d) for f, g, d in DRZWI], dl, los) * 1. + .9 * np.pad(stuk(.12, 100, 2600, .012, los), (0, N(dl) - N(.12))) + .5 * tapniecie(dl, 110, 48, .03, .10) * moc)


def lomot(i):
    los = np.random.default_rng(700 + i); w = np.zeros(N(1.1)); dodaj(w, drewno(los), 0)
    if i in (1, 3): dodaj(w, drewno(los), (.19, .27)[i // 2], .75)      # dwa uderzenia jedno po drugim
    dodaj(w, grzechot(9 + 2 * i, .5, los), .012, .24); dodaj(w, stuk(.5, 300, 2500, .10, los, .02), .02, .05); return poglos(np.tanh(1.5 * w), pogloska(.55, los, 2600), .33)


def trzask_deski(los, dl=.5, ile=26, skala=.05):
    """Pękające włókna: seria krótkich impulsów, każdy pobudza suchy rezonans deski."""
    w = np.zeros(N(dl + .2)); f0 = los.uniform(380, 620)
    for k in range(ile): t = los.exponential(skala) if k else 0; dodaj(w, norm(mody(((f0, 1, 90), (f0 * 2.3, .8, 130), (f0 * 4.1, .6, 200), (f0 * 7.3, .35, 320)), .07, los, .25) + .8 * stuk(.07, 900, 8000, .004, los, .0003)), min(t, dl), np.exp(-t / skala * .6) * los.uniform(.3, 1) if k else 1)
    return norm(w)


def pekniecie(i): los = np.random.default_rng(800 + i); w = np.zeros(N(1.)); dodaj(w, trzask_deski(los, .45, 18 + 6 * i, .04 + .02 * i), 0); dodaj(w, tapniecie(.3, 190, 95, .02, .035), 0, .3); return poglos(np.tanh(1.3 * w), pogloska(.5, los), .25)


def wylamanie(i):
    los = np.random.default_rng(900 + i); w = np.zeros(N(2.9)); dodaj(w, drewno(los, 1.5, 1.), 0, 1.); dodaj(w, trzask_deski(los, .7, 60, .13), .01, .75); dodaj(w, grzechot(16, .7, los, .2), .02, .3); p = .62 + .14 * i
    dodaj(w, norm(tapniecie(.9, 95, 40, .04, .16) + .8 * stuk(.9, 70, 1400, .05, los) + .4 * mody(DRZWI, .9, los)), p, 1.1); dodaj(w, drewno(los), p + .13, .4); dodaj(w, stuk(.8, 200, 3000, .16, los, .03), p, .12)      # płasko na podłogę, z podmuchem
    for _ in range(30): dodaj(w, norm(mody(((los.uniform(500, 1500), 1, 60), (los.uniform(1700, 3200), .5, 90)), .09, los)), p + .1 + min(los.exponential(.26), 1.), los.uniform(.05, .22))
    return poglos(np.tanh(1.4 * w), pogloska(.8, los, 2800), .35, .7)


def szyba(i):
    los = np.random.default_rng(1000 + i); w = np.zeros(N(2.4)); dodaj(w, stuk(.2, 700, 11000, .012, los, .0003), 0, .8); dodaj(w, tapniecie(.2, 260, 130, .02, .04), 0, .4)
    for k in range(150):
        t = los.exponential(.10) if k < 70 else .38 + .07 * i + los.exponential(.22); f = 10 ** los.uniform(3.3, 4.02); s = mody(((f, 1, 25 + f / 180), (f * 1.52, .6, 40 + f / 130), (f * 2.31, .3, 60 + f / 100)), .22, los) + .5 * np.pad(stuk(.01, 3000, 12000, .002, los, .0002), (0, N(.22) - N(.01))); dodaj(w, s, t, los.uniform(.05, .4) * np.exp(-max(0, t - .5) / .6))
    return poglos(np.tanh(.9 * w), pogloska(.5, los, 6000), .22, .4)


def mlotek(i): los = np.random.default_rng(1100 + i); u = 1 + .09 * i; w = np.zeros(N(.55)); dodaj(w, norm(mody(((2350 * u, 1, 38), (3890 * u, .7, 55), (5930 * u, .45, 75), (8200 * u, .2, 110)), .4, los, .01)), 0, .42); dodaj(w, norm(mody(((165 * u, 1, 38), (290 * u, .8, 48), (520 * u, .5, 70), (980 * u, .3, 110)), .35, los) + .7 * np.pad(stuk(.05, 300, 6000, .004, los, .0003), (0, N(.35) - N(.05)))), 0, 1); return poglos(np.tanh(1.3 * w), pogloska(.4, los), .22, .3)


def sypie_pyl(i):
    los = np.random.default_rng(1200 + i); d = 1.5 + .4 * i; w = np.zeros(N(d + .15))
    for _ in range(420): t = min(los.exponential(.38), d); dodaj(w, stuk(.02, 1500 * los.uniform(.5, 1.5), 7000, los.uniform(.001, .005), los, .0003), t, los.uniform(.05, 1) ** 3)
    n = N(d); return dodaj(w, pasmo(n, 900, 6000, los) * np.exp(-czas(d) / .4) * np.clip(czas(d) / .04, 0, 1), 0, .05)


# ---------- walka ----------
def zamach(i):
    los = np.random.default_rng(1300 + i); d = .42 + .05 * i; t = czas(d) / d; n = len(t); w = 0
    for k, f in enumerate((260, 480, 850, 1500)): w = w + pasmo(n, f * .8, f * 1.25, los, 8) * np.exp(-((t - (.42 + .035 * k)) / (.20 - .025 * k)) ** 2) * (1, 1, .7, .4)[k]
    return w * np.sin(np.pi * t) ** .7


STAL = ((437, .8, 7), (1046, 1, 9), (1893, .8, 12), (2967, .7, 16), (4310, .4, 24), (5870, .25, 34))
def lopata_cialo(i): los = np.random.default_rng(1400 + i); w = np.zeros(N(.75)); dodaj(w, norm(tapniecie(.4, 150, 62, .025, .07) + .7 * stuk(.4, 120, 1100, .03, los)), 0, 1); dodaj(w, stuk(.2, 400, 2600, .035, los, .01), .015, .10); dodaj(w, norm(mody([(f, g, d * 2.4) for f, g, d in STAL], .6, los, .04)), .002, .13); return poglos(np.tanh(1.5 * w), pogloska(.35, los, 2200), .18, .25)
def lopata_sciana(i):
    los = np.random.default_rng(1500 + i); w = np.zeros(N(1.5)); dodaj(w, norm(mody(STAL, 1.2, los, .04)), 0, .7); dodaj(w, stuk(.2, 300, 9000, .008, los, .0003), 0, .7); dodaj(w, tapniecie(.3, 170, 80, .02, .05), 0, .6)
    for _ in range(45): dodaj(w, stuk(.03, 900, 5000, .004, los, .0004), .08 + los.exponential(.22), los.uniform(.02, .16))
    return poglos(np.tanh(1.2 * w), pogloska(.5, los), .25, .3)


CHOR = ((620, 180, 1), (1080, 200, .8), (2600, 420, .32), (3300, 500, .28), (5400, 1100, .12)); AKORD = ((146.83, .7), (220, 1), (293.66, 1), (369.99, .8), (440, .6), (587.33, .35))
def chor(n, los): return pad(n, AKORD, los, .005, .35, 26, CHOR)
def krzyz_swiatlo():
    """Pętla 4 s; jasność rośnie bez końca (złudzenie Sheparda: kolejne garby widma wędrują w górę i wchodzą jeden za drugim)."""
    los = np.random.default_rng(1600); n = N(4); t = np.arange(n) / n; w = chor(n, los); w = w * (1 + .22 * np.sin(PI2 * 22 * t) * (.5 + .5 * fala(n, 3, los)))
    K, H = 2016, 504; h = np.sqrt(np.hanning(K + 1)[:K]); F = np.fft.rfft(np.lib.stride_tricks.sliding_window_view(np.concatenate([w, w[:K]]), K)[:n:H] * h, axis=1); fr = np.maximum(np.fft.rfftfreq(K, 1 / SR), 20); o = np.zeros(n)      # n dzieli się przez H, więc okna domykają okrąg
    for j in range(len(F)): u = (j * H / n + np.arange(2) / 2) % 1; g = .22 + sum(3.5 * np.sin(np.pi * x) ** 2 * np.exp(-(np.log2(fr / (350 * 2 ** (4 * x))) / .5) ** 2) for x in u); np.add.at(o, (j * H + np.arange(K)) % n, np.fft.irfft(F[j] * g, K) * h)
    for _ in range(46): f = los.choice((1174.7, 1480, 1760, 2349.3, 2960, 3520)); dodaj(o, mody(((f, 1, 7), (f * 2.01, .3, 12)), .6, los, .003) * np.clip(czas(.6) / .03, 0, 1), los.uniform(0, 4), .10 * los.uniform(.3, 1) * o.std() * 3, True)
    return poglos(o, pogloska(1.6, los, 6000), .28, kolo=True)


def krzyz_zapal():
    los = np.random.default_rng(1610); n = N(2.6); t = czas(2.6); w = chor(n, los) / 3; j = np.clip(t / .7, 0, 1); w = filtr(w, 'low', 1200) * (1 - j) + w * j; w = w * np.clip(t / .45, 0, 1) ** 1.6 * np.exp(-np.maximum(t - .8, 0) / .55); w += .30 * pasmo(n, 300, 3500, los) * obwiednia(t, 0, .15, .10, 1, .5, .3, 1.4, 0) * (.6 + .4 * fala(n, 25, los)) + .5 * tapniecie(2.6, 140, 70, .05, .16)
    for _ in range(26): f = los.choice((1174.7, 1760, 2349.3, 2960, 3520, 4699)); dodaj(w, mody(((f, 1, 8),), .5, los, .003), los.uniform(.15, 1.3), .06)
    return poglos(w, pogloska(1.6, los, 6000), .4, .6)


def krzyz_gasnie():
    los = np.random.default_rng(1620); n = N(2.2); t = czas(2.2); w = przestroj(chor(N(3), los) / 3, np.linspace(0, -9, 64))[:n]; j = np.exp(-t / .35); w = (w * j + filtr(w, 'low', 700) * (1 - j)) * np.exp(-t / .55); w += .22 * pasmo(n, 1500, 7000, los) * np.exp(-t / .4) * np.clip(t / .05, 0, 1) * (.4 + .6 * fala(n, 30, los)); return poglos(w, pogloska(1.2, los, 3500), .4, .5)


def ogien(n, los, trzaskow=20, duzo=1.):
    """Ogień: niski ciąg, łopot płomieni i trzaski; zapętlony."""
    lop = .45 + .55 * fala(n, 9, los) * fala(n, 2, los, .5); w = pasmo(n, 45, 260, los) * (.6 + .4 * fala(n, 4, los)) * duzo + .55 * pasmo(n, 260, 1400, los) * lop + .13 * pasmo(n, 1400, 6000, los) * lop ** 2
    for _ in range(trzaskow): dodaj(w, stuk(.04, 900, 8000, los.uniform(.001, .006), los, .0002), los.uniform(0, n / SR), 3 * los.uniform(.1, 1) ** 2, True)
    return w


def zar():
    los = np.random.default_rng(1630); n = N(4); return ogien(n, los, 34, .5) * .5 + .5 * pasmo(n, 2500, 8000, los) * .12 * (.5 + .5 * fala(n, 6, los)) + .25 * filtr(chor(n, los), 'low', 380, kolo=True) * (.6 + .4 * np.sin(PI2 * 2 * np.arange(n) / n))


# ---------- groza ----------
def stinger(i):
    los = np.random.default_rng(1700 + i); d = (1.7, 1.3, 2.1)[i]; n = N(d); t = np.linspace(0, 1, n); g = t ** 2.6
    if i == 0: r = sum(przestroj(pad(N(d * 1.6), ((f, 1),), los, .004, .9, 12), np.linspace(-1, 5 + k * .4, 64))[:n] for k, f in enumerate((311, 329.6, 349.2, 466, 494))) / 3      # smyczkowy klaster w górę
    elif i == 1: r = 2 * norm(sum(np.sin(PI2 * np.cumsum(f * (1 + .012 * fala(n, 9, los) + .10 * t)) / SR + los.uniform(0, 6)) * (.4 + .6 * fala(n, 11, los)) for f in (523, 741, 1103, 1187, 1741, 2350, 2491)))      # smyczek po blasze
    else: a = norm(jekliwy('Aaaa.', 1702, -2, 2.4, 2.2, .6, .3)); a = np.pad(a, (0, max(0, n - len(a))))[:n]; r = 2.4 * (a[::-1] + .7 * np.pad(norm(przestroj(a, 1)), (0, n))[:n][::-1]) + .5 * pad(n, ((116.5, 1), (123.5, 1), (174.6, .6)), los, .006, .8)      # głos wspak
    r = r / r.std() * g + .5 * pasmo(n, 500, 5000, los) * g ** 1.6; w = np.zeros(N(d + 2.2)); dodaj(w, r * np.clip((1 - t) * d / .02, 0, 1), 0, .16)
    u = norm(tapniecie(2.2, 105, 34, .07, .5) + .75 * stuk(2.2, 45, 420, .12, los, .002) + .4 * stuk(2.2, 400, 3500, .03, los) + .45 * norm(mody(((87, 1, 2.2), (131, .8, 2.6), (196, .7, 3), (277, .6, 3.6), (415, .4, 4.5), (622, .25, 6)), 2.2, los))); dodaj(w, u, d); return poglos(w, pogloska(2.4, los, 2600), .38, 1.)


def dudnienie():
    los = np.random.default_rng(1800); n = N(8); w = pasmo(n, 22, 55, los) * (.55 + .45 * fala(n, 1.5, los)) + .8 * pasmo(n, 50, 130, los) * (.35 + .65 * fala(n, 6, los)) + .38 * pasmo(n, 130, 420, los) * (.2 + .8 * fala(n, 11, los))
    for _ in range(60): dodaj(w, norm(stuk(.12, 180, 1500, .02, los)), los.uniform(0, 8), los.uniform(.05, .5), True)
    for _ in range(5): dodaj(w, tapniecie(.8, 80, 36, .05, .2), los.uniform(0, 8), 1.8, True)
    return np.tanh(w / 4) * 3


def rozdarcie():
    los = np.random.default_rng(1900); d = 7.6; n = N(d); t = czas(d); w = (pasmo(n, 24, 110, los) + .4 * pasmo(n, 110, 500, los) * (.3 + .7 * fala(n, 9, los))) * obwiednia(t, 0, .05, 2.2, .55, 2.45, .15, 2.52, .8, 5, .45, d, 0) * .42
    for _ in range(38): x = 2.5 * los.random() ** .55; dodaj(w, trzask_deski(los, .3, 9, .04) if los.random() < .45 else norm(stuk(.3, 90, 2500, .025, los)), x, .2 + .7 * (x / 2.5) ** 2 * los.uniform(.4, 1))      # skorupa pęka coraz gęściej
    dodaj(w, norm(tapniecie(3., 120, 28, .12, .8) + .9 * stuk(3., 40, 700, .22, los, .003) + .5 * stuk(3., 500, 5000, .06, los)), 2.5, 2.6); dodaj(w, norm(tapniecie(2., 90, 32, .1, .5) + .6 * stuk(2., 50, 900, .1, los)), 3.05, .8)
    dodaj(w, ogien(N(5.05), los, 60) * obwiednia(czas(5.05), 0, 0, .25, 1, 1.2, .75, 2.6, .8, 5.05, 0), 2.55, .22)
    for _ in range(40): dodaj(w, norm(tapniecie(.2, los.uniform(150, 420), los.uniform(70, 140), .02, .03) + .6 * stuk(.2, 300, 3500, .012, los)), 3 + los.exponential(1.1), los.uniform(.04, .28))
    return poglos(np.tanh(w), pogloska(2.6, los, 2200), .35, .6)


def pieklo():
    los = np.random.default_rng(2000); n = N(10); w = ogien(n, los, 40, 1.2) * .5 + .5 * pasmo(n, 28, 80, los) * (.5 + .5 * fala(n, 1.5, los)); g = np.zeros(n)
    for k in range(16): a = jek(k % 6) if k % 4 else wrzask(k // 4 % 2); dodaj(g, przestroj(a, los.uniform(-3, 3)), k * .625 + los.uniform(-.2, .2) + .2, los.uniform(.4, 1), True)
    return w + 1.6 * (poglos(filtr(filtr(g, 'low', 1600, kolo=True), 'high', 180, kolo=True), pogloska(3, los, 1800), 1.2, kolo=True))


def serce():
    """Cztery uderzenia co 0,9 s: przy jednym Vorbis gubi próbki i pętla kuleje."""
    los = np.random.default_rng(2100); w = np.zeros(N(3.6)); u = lambda f, g: norm(tapniecie(.35, f * 1.7, f, .025, .055) + .28 * stuk(.35, 70, 260, .035, los, .004)) * g
    for k in range(4): dodaj(w, u(52, 1), .02 + .9 * k, 1, True); dodaj(w, u(64, 1), .31 + .9 * k, .62, True)
    return filtr(np.tanh(1.6 * w), 'low', 420, kolo=True)


def dzwon():
    """Dzwon z oddali: hum, pryma, tercja mała, kwinta, nominał; każdy ton rozdwojony, więc dudni."""
    los = np.random.default_rng(2200); f = 196.; d = 8.; t = czas(d); w = np.zeros(len(t))
    for r, g, z in ((.5, .7, 5.2), (1, 1, 3.6), (1.19, .9, 3.), (1.5, .35, 1.9), (2, .85, 1.8), (2.52, .3, 1.), (3.01, .35, .8), (4.05, .25, .5), (5.3, .12, .3)): b = los.uniform(.25, .9) / 2; w += g * (np.sin(PI2 * (f * r - b) * t) + .3 * np.sin(PI2 * (f * r + b) * t + 1)) * np.exp(-t / z)
    w = w * np.clip(t / .004, 0, 1) + 1.2 * stuk(d, 300, 2500, .02, los); return filtr(poglos(w * np.clip((d - t) / 1.5, 0, 1), pogloska(3.5, los, 1800, przed=.05), .9, .8), 'low', 1700)


def kroki_strych(i):
    los = np.random.default_rng(2300 + i); w = np.zeros(N(1.3)); b = lambda g: norm(mody(((58, 1, 14), (93, .9, 17), (141, .7, 22), (207, .45, 30), (330, .2, 45)), .6, los, .06) + .5 * tapniecie(.6, 90, 50, .03, .08)) * g
    dodaj(w, b(.8), 0); dodaj(w, b(1), .11 + .02 * i); w = filtr(w, 'low', 520); k = .34 + .05 * i; dodaj(w, filtr(skrzyp(k, 110 + 25 * i, los, .5), 'low', 1300), .20, .20)      # deska skrzypi po kroku
    for _ in range(14): dodaj(w, stuk(.02, 1200, 4500, .002, los), .1 + los.exponential(.3), .02)
    return poglos(w, pogloska(.6, los, 1100), .4, .3)


def prad(i):
    los = np.random.default_rng(2400 + i); d = (1.9, 2.4)[i]; t = czas(d); n = len(t); b = sum(np.sin(PI2 * 100 * h * t + los.uniform(0, 6)) / h ** .55 for h in (1, 2, 3, 4, 5, 7, 9, 12, 16, 21)); br = np.repeat(los.random(n // 1500 + 1) > np.linspace(.15, .85, n // 1500 + 1), 1500)[:n].astype(float); br = uniform_filter1d(br, 90) * obwiednia(t / d, 0, .7, .3, 1, .8, .7, 1, 0); w = .32 * norm(b) * br + .10 * pasmo(n, 2500, 8000, los) * br * fala(n, 40, los)
    for x in np.flatnonzero(np.abs(np.diff((br > .3).astype(int)))) / SR: dodaj(w, stuk(.05, 800, 10000, .003, los, .0002), x, los.uniform(.15, .5))
    dodaj(w, norm(stuk(.12, 300, 7000, .008, los, .0003) + .8 * mody(((420, 1, 60), (1350, .6, 90)), .12, los)), d - .16, 1); return poglos(w, pogloska(.4, los), .2, .3)


def cisza_pisk(): t = czas(6.); return (np.sin(PI2 * 5870 * t) + .5 * np.sin(PI2 * 5873.1 * t) + .22 * np.sin(PI2 * 7340 * t) * (.6 + .4 * np.sin(PI2 * .7 * t))) * obwiednia(t, 0, .02, .25, 1, 2, .6, 6, 0) ** 1.6


# ---------- auto ----------
def rozrusznik(d, los, slabnie=.25):
    """Zębnik i wirnik zwalniające na każdym sprężaniu, tłoki sapią przy ok. 200 obr./min."""
    t = czas(d); n = len(t); spr = 6.8 * (1 - slabnie * (t / d) ** 1.5); p = np.cumsum(spr) / SR; o = .5 + .5 * np.cos(PI2 * p); v = 1 - .17 * o; f = 262 * (spr / 6.8) * v * np.clip(.5 + t / .12, 0, 1); ph = np.cumsum(f) / SR; w = signal.sawtooth(PI2 * ph) * .35 + .5 * np.sin(PI2 * 2 * ph) + .35 * np.sin(PI2 * 3.03 * ph) + .2 * np.sin(PI2 * 7 * ph); w = filtr(filtr(w, 'low', 3200), 'high', 180) * (.45 + .55 * o)
    w += .32 * pasmo(n, 900, 4500, los) * (.2 + .8 * o ** 3) + 1. * pasmo(n, 55, 240, los) * o ** 4 + .5 * np.sin(PI2 * 7 * p) * o; return w * np.clip(t / .02, 0, 1) * np.clip((d - t) / .05, 0, 1)


ZATRZASK = ((310, .8, 40), (720, 1, 55), (1480, .7, 80), (2700, .5, 110))
def klik(los, g=1.): return norm(mody(ZATRZASK, .15, los, .06) + .6 * np.pad(stuk(.05, 600, 7000, .003, los, .0003), (0, N(.15) - N(.05)))) * g


def motor(obr, los, kolo=False):
    """Silnik czterocylindrowy 1,4: impuls wydechu co pół obrotu, każdy cylinder trochę inny; obr: przebieg obrotów na minutę."""
    n = len(obr); p = np.cumsum(obr / 60 * 2) / SR; k = np.flatnonzero(np.diff(np.floor(p)) > 0) if not kolo else (np.arange(round(p[-1])) * n / round(p[-1])).astype(int); w = np.zeros(n + (0 if kolo else SR)); cyl = (1., .82, .94, .76); ileq = len(k)
    for j, i in enumerate(k):
        o = obr[min(i, n - 1)]; g = cyl[j % 4] * los.uniform(.88, 1.1); s = mody(((58, .5, 26), (96, .8, 32), (165, .9, 40), (290, .7, 52), (520, .4, 75), (890, .18, 110)), .16, los, .015) + .30 * stuk(.16, 150, 1800, .02, los, .002); dodaj(w, s, i / SR, g * (o / 850) ** .25, kolo); dodaj(w, stuk(.02, 1800, 6500, .0025, los, .0004), i / SR + 9 / o, .10 * los.uniform(.5, 1), kolo); dodaj(w, stuk(.02, 1200, 5000, .002, los, .0004), i / SR + 19 / o, .06 * los.uniform(.5, 1), kolo)
    w = w[:n]; h = 2 * PI2 * np.cumsum(obr / 60) / SR; return w + .10 * np.sin(3 * h) * (obr / 850) ** .5 + .05 * np.sin(5.5 * 2 * h / 2 if not kolo else 5 * h) + .045 * pasmo(n, 500, 3500, los) * (obr / 850)


def rozrusznik_nie(): los = np.random.default_rng(2500); w = np.zeros(N(2.75)); dodaj(w, klik(los), 0, .6); dodaj(w, rozrusznik(2.35, los, .42), .05, .42); dodaj(w, klik(los), 2.42, .5); dodaj(w, tapniecie(.3, 90, 50, .04, .08), 2.42, .5); return poglos(w, pogloska(.3, los, 2500), .15, .2)
def rozrusznik_tak():
    los = np.random.default_rng(2510); w = np.zeros(N(2.6)); dodaj(w, klik(los), 0, .6); dodaj(w, rozrusznik(.95, los, .05), .05, .42); t = czas(1.75); o = 350 + 1750 * np.clip(t / .35, 0, 1) * np.exp(-np.maximum(t - .4, 0) / .45); o = np.maximum(o, 500 + 350 * np.clip(t / .2, 0, 1)); dodaj(w, np.tanh(2 * norm(motor(o, los))) * np.clip(t / .06, 0, 1), .85, 1.); return poglos(w * np.clip((2.6 - czas(2.6)) / .25, 0, 1), pogloska(.3, los, 2500), .15, .1)
def silnik(): los = np.random.default_rng(2520); n = N(112 / (850 / 30)); f = 850 * (1 + .012 * (fala(n, 1.5, los) - .5)); return poglos(motor(f * (112 / (f.sum() / 30 / SR)), los, True), pogloska(.25, los, 2500), .15, kolo=True)


def odjazd():
    los = np.random.default_rng(2530); d = 6.4; t = czas(d); n = len(t); o = obwiednia(t, 0, 900, .3, 1500, 1.9, 2900, 2.1, 1900, 3.8, 3000, 4., 2100, d, 2700); w = norm(motor(o, los)); z = np.repeat(los.random(n // 110 + 1) ** 3, 110)[:n]; w += (.18 * pasmo(n, 700, 5000, los) * (.2 + 1.6 * z) + .10 * pasmo(n, 80, 500, los)) * obwiednia(t, 0, 0, .3, 1, 2.5, .7, d, .3)      # żwir pod kołami
    m = np.clip(t / d, 0, 1); b, c = filtr(w, 'low', 1400), filtr(w, 'low', 450); w = (w * (1 - m) ** 2 + 2 * b * m * (1 - m) + c * m ** 2) / (1 + 5 * m ** 1.5); return poglos(w * np.clip((d - t) / 1.4, 0, 1) ** 1.3, pogloska(1.4, los, 1800), .3, .2)


# ---------- intro: jazda i awaria ----------
def jazda():
    """Pętla auta w drodze przy ok. 40 km/h: silnik, opony na łatanym asfalcie i powietrze. Prędkość robi wysokość odtwarzania."""
    los = np.random.default_rng(2540); n = N(420 / (2400 / 30)); f = 2400 * (1 + .010 * (fala(n, 1.2, los) - .5)); w = .8 * norm(motor(f * (420 / (f.sum() / 30 / SR)), los, True)); w += .085 * pasmo(n, 90, 700, los) * (.6 + .8 * fala(n, 3, los)) + .03 * pasmo(n, 900, 3800, los) * (.7 + .6 * fala(n, 6, los))
    for _ in range(9): dodaj(w, tapniecie(.16, 85, 48, .03, .05), los.uniform(0, n / SR), los.uniform(.10, .28), True)
    return np.tanh(1.2 * filtr(w, 'low', 4200, kolo=True))


def stukanie():
    """Pętla: panewka albo korbowód. Twarde, nierówne uderzenia metalu o metal, co kilka jedno opuszczone."""
    los = np.random.default_rng(2550); d = 3.2; w = np.zeros(N(d)); ile = 26
    for i in range(ile):
        if i % 9 == 5: continue
        g = los.uniform(.55, 1) * (1.25 if i % 4 == 0 else 1); s = norm(mody(((410, 1, 70), (960, .8, 95), (1730, .5, 130), (2950, .25, 190), (180, .7, 50)), .12, los)) + .5 * stuk(.12, 600, 4500, .006, los); dodaj(w, s, (i + los.normal(0, .06)) * d / ile % d, g, True)
    return poglos(w, pogloska(.2, los, 3500), .15, kolo=True)


def syk_pary():
    los = np.random.default_rng(2560); d = 4.5; t = czas(d); n = len(t); o = obwiednia(t, 0, 0, .05, 1, .5, .75, 1.4, .5, 3, .2, d, 0) * (.7 + .5 * fala(n, 9, los)); return (pasmo(n, 2600, 9000, los) + .35 * pasmo(n, 500, 2200, los)) * o


def gasnie():
    """Silnik traci obroty, dławi się, łapie jeszcze raz i staje; potem stuka stygnący metal."""
    los = np.random.default_rng(2570); d = 5.2; t = czas(d); o = obwiednia(t, 0, 1150, .5, 700, .8, 880, 1.25, 420, 1.45, 560, 1.95, 170, 2.1, 60, d, 60); g = obwiednia(t, 0, 1, 1.7, 1, 2.0, .4, 2.08, 0, d, 0); w = norm(motor(o, los)) * g
    dodaj(w, tapniecie(.5, 70, 34, .06, .14), 2.0, .8); dodaj(w, norm(mody(BLACHA, .6, los)), 2.02, .35)
    for x in (2.9, 3.35, 4.1, 4.6): dodaj(w, mody(((2300, 1, 60), (3900, .5, 90)), .12, los), x, .07)
    return poglos(w, pogloska(.35, los, 2500), .15, .2)


def przejazd_tory():
    """Dwie osie przez dwie szyny."""
    los = np.random.default_rng(2580); w = np.zeros(N(1.5))
    for x in (0, .13, .25, .38): dodaj(w, tapniecie(.3, 120, 46, .03, .07) + .5 * stuk(.3, 120, 1800, .025, los) + .25 * norm(mody(BLACHA, .3, los)), x + .02, los.uniform(.75, 1))
    return poglos(w, pogloska(.5, los, 2200), .2, .2)


BLACHA = ((71, 1, 12), (118, .9, 14), (187, .7, 18), (296, .5, 22), (468, .35, 30), (810, .2, 42), (1320, .12, 60))
def maska_otwarcie(): los = np.random.default_rng(2600); w = np.zeros(N(1.9)); dodaj(w, klik(los), 0, .8); dodaj(w, norm(mody(BLACHA, .5, los)), .015, .5); dodaj(w, skrzyp(.95, 190, los), .35, .42); dodaj(w, klik(los), 1.42, .45); dodaj(w, norm(mody(KLAMKA, .1, los)), 1.47, .15); return poglos(w, pogloska(.3, los, 2500), .15, .2)
def maska_zamkniecie(): los = np.random.default_rng(2610); w = np.zeros(N(1.1)); dodaj(w, norm(mody(BLACHA, .8, los) + .8 * tapniecie(.8, 130, 55, .03, .09) + .7 * stuk(.8, 100, 3000, .018, los)), 0, 1); dodaj(w, klik(los), .012, .45); dodaj(w, klik(los), .09, .2); return poglos(np.tanh(1.4 * w), pogloska(.4, los, 2500), .22, .3)
def drzwi_auta(i):
    los = np.random.default_rng(2620 + i)
    if i == 0: w = np.zeros(N(1.2)); dodaj(w, klik(los), 0, .5); dodaj(w, klik(los), .09, .9); dodaj(w, norm(mody(BLACHA, .3, los)), .09, .35); dodaj(w, skrzyp(.6, 240, los), .28, .16)      # otwarcie
    else: w = np.zeros(N(.9)); dodaj(w, norm(tapniecie(.6, 140, 62, .03, .08) + .5 * mody(BLACHA, .6, los) + .6 * stuk(.6, 90, 1800, .02, los)), 0, 1); dodaj(w, klik(los), .018, .4)      # zatrzaśnięcie
    return poglos(np.tanh(1.3 * w), pogloska(.35, los, 2500), .2, .3)


def przelacznik_auta(): los = np.random.default_rng(2630); w = np.zeros(N(.35)); dodaj(w, norm(mody(((900, 1, 160), (2100, .6, 220), (4300, .25, 320)), .08, los)), 0, .7); dodaj(w, klik(los), .004, .5); dodaj(w, klik(los), .052, .25); return w      # dźwigienka przy kierownicy, potem przekaźnik
def bagaznik_otwarcie(): los = np.random.default_rng(2632); w = np.zeros(N(1.7)); dodaj(w, klik(los), 0, .9); dodaj(w, norm(mody(BLACHA, .4, los)), .012, .45); dodaj(w, skrzyp(.8, 160, los), .22, .30); dodaj(w, .5 * tapniecie(.3, 110, 60, .03, .06), 1.06, .6); return poglos(w, pogloska(.35, los, 2600), .16, .3)
def bagaznik_zamkniecie(): los = np.random.default_rng(2634); w = np.zeros(N(1.)); dodaj(w, norm(tapniecie(.7, 120, 52, .03, .10) + .6 * mody(BLACHA, .7, los) + .6 * stuk(.7, 90, 2400, .02, los)), 0, 1); dodaj(w, klik(los), .02, .5); return poglos(np.tanh(1.3 * w), pogloska(.4, los, 2500), .2, .35)


def klucz_metal(i):
    los = np.random.default_rng(2640 + i); w = np.zeros(N(1.1)); s = lambda: norm(mody(((1240, .5, 22), (2310, 1, 26), (3680, .8, 34), (5420, .5, 46), (7700, .3, 70)), .35, los, .05))
    for t, g in (((0, .8), (.07, .35), (.34, 1), (.42, .3)), ((0, .5), (.12, .5), (.24, .55), (.36, .6), (.52, 1)))[i]: dodaj(w, s(), t, g * .8); dodaj(w, klik(los), t, g * .5)
    return poglos(w, pogloska(.35, los), .15, .3)


# ---------- psy, sąsiedzi, drobiazgi ----------
def psi(f0, d, los, szum=.25, formanty=((620, 3, 1), (1350, 4, .7), (2700, 5, .35)), harm=22):
    """Psi głos: ton krtaniowy o przebiegu f0 (łamana na długości d) przepuszczony przez pysk."""
    n = N(d); x = np.linspace(0, 1, n); f = np.interp(x, np.linspace(0, 1, len(f0)), f0) * (1 + .03 * (fala(n, 40, los) - .5)); fi = np.cumsum(f) / SR; a = sum(np.sin(PI2 * h * fi + los.uniform(0, 6)) / h ** .9 * (f * h < 9000) for h in range(1, harm)); a = norm(a) + szum * pasmo(n, 300, 6000, los) * .5
    return norm(szczyty(np.tanh(1.6 * a), formanty) + .25 * a)


def szczek(i):
    """Jeden, dwa albo trzy szczeknięcia średniego kundla."""
    los = np.random.default_rng(3500 + i); w = np.zeros(N(1.5)); x = .01; b = los.uniform(.92, 1.1)
    for k in range((1, 2, 3, 2)[i]):
        d = los.uniform(.13, .18); a = psi(np.array((330, 560, 500, 300)) * b * los.uniform(.95, 1.06), d, los, .45); m = np.linspace(0, 1, len(a)); dodaj(w, a * np.clip(m / .08, 0, 1) * (1 - m) ** .8, x, los.uniform(.8, 1)); dodaj(w, tapniecie(.1, 190, 110, .02, .03), x, .3); x += los.uniform(.26, .42)
    return poglos(w, pogloska(.5, los, 3000), .22, .3)


def skomlenie(i):
    los = np.random.default_rng(3520 + i); w = np.zeros(N(1.5)); x = .01
    for k in range(2 + i): d = los.uniform(.22, .38); a = psi(np.array((820, 1180, 1050, 640)) * los.uniform(.9, 1.1), d, los, .08, ((1100, 3, 1), (2400, 4, .5)), 7); dodaj(w, a * np.sin(np.pi * np.linspace(0, 1, len(a))) ** .7, x, los.uniform(.6, 1)); x += d + los.uniform(.05, .16)
    return poglos(w, pogloska(.4, los), .15, .2)


def warczenie(i):
    los = np.random.default_rng(3540 + i); d = 1.9 + .4 * i; a = psi(np.array((82, 96, 104, 92, 76)) * (1 - .1 * i), d, los, .7, ((300, 2, 1), (720, 3, .8), (1900, 4, .35)), 40); a = rzez(a, los, (24, 38), .75); return poglos(norm(a) * obwiednia(np.linspace(0, 1, len(a)), 0, 0, .12, .6, .6, 1, 1, 0), pogloska(.35, los, 2600), .15, .2)


def wycie(i):
    los = np.random.default_rng(3560 + i); d = 4.2 + i; k = 1 - .16 * i; a = psi(np.array((210, 330, 455, 470, 462, 440, 380, 250)) * k, d, los, .05, ((480, 4, 1), (980, 5, .5), (2200, 5, .12)), 9); a = a * obwiednia(np.linspace(0, 1, len(a)), 0, 0, .1, .7, .3, 1, .75, .8, 1, 0); return poglos(a, pogloska(3.2, los, 2200), .9, 2.2)


def dyszenie():
    """Zziajany pies: szybkie, płytkie wdechy i wydechy, pętla."""
    los = np.random.default_rng(3580); T = 2.4; w = np.zeros(N(T))
    for k in range(8): x = k * T / 8; dodaj(w, wydech(.13, los, ((900, 2, 1), (2300, 3, .8), (4200, 4, .5)), (0, 0, .3, 1, 1, 0)), x, .9 * los.uniform(.8, 1), True); dodaj(w, wydech(.12, los, ((1500, 2, 1), (3300, 3, .8)), (0, 0, .5, 1, 1, 0)), x + .155, .5 * los.uniform(.8, 1), True)
    return w


def pukanie(i): los = np.random.default_rng(3600 + i); w = np.zeros(N(1.6)); [dodaj(w, norm(mody(((172, 1, 34), (318, .8, 44), (560, .5, 60), (1080, .3, 90)), .3, los, .02) + .5 * stuk(.3, 300, 4000, .006, los)), .02 + k * (.23 if i == 0 else .30) + los.uniform(-.01, .01), (.8, 1, .9, .7)[k]) for k in range(3 + i)]; return poglos(w, pogloska(.7, los, 2200), .35, .4)
def zapalniczka(): los = np.random.default_rng(3620); w = np.zeros(N(.9)); dodaj(w, klik(los), 0, .5); [dodaj(w, stuk(.09, 2500, 11000, .018, los, .002), .09 + .16 * k, (.7, 1)[k]) for k in (0, 1)]; dodaj(w, pasmo(N(.5), 200, 1800, los) * obwiednia(czas(.5), 0, 0, .04, 1, .5, 0), .29, .10); return w
def wydmuch(): los = np.random.default_rng(3630); w = np.zeros(N(3.2)); dodaj(w, wydech(.9, los, ((1400, 2, 1), (3600, 3, .7)), (0, 0, .6, .7, 1, 0)), .05, .35); dodaj(w, wydech(1.5, los, ((700, 2, 1), (1700, 3, .7), (3000, 3, .4)), (0, 0, .15, 1, .5, .6, 1, 0)), 1.5, 1); return w
def lanie():
    """Benzyna z kanistra na beton: bulgot szyjki i plusk."""
    los = np.random.default_rng(3640); T = 3.; n = N(T); t = czas(T); w = .35 * pasmo(n, 900, 7000, los) * (.5 + .5 * fala(n, 14, los))
    for x in np.arange(.1, 2.7, .27): dodaj(w, tapniecie(.2, 210 + 90 * x / T, 330 + 160 * x / T, .05, .05), x + los.uniform(-.04, .04), .8)
    for _ in range(140): f = los.uniform(900, 4200); dodaj(w, tapniecie(.03, f, f * 1.25, .01, .006), los.uniform(.1, 2.8), .25 * los.random() ** 2)
    return poglos(w * obwiednia(t, 0, 0, .15, 1, 2.6, .9, T, 0), pogloska(.4, los), .2, .2)
def zajecie(): los = np.random.default_rng(3650); T = 1.8; n = N(T); t = czas(T); return poglos(pasmo(n, 40, 900, los) * obwiednia(t, 0, 0, .10, 1, .35, .6, T, 0) ** 1.4 + .5 * tapniecie(T, 95, 38, .12, .25) + .25 * pasmo(n, 900, 5000, los) * obwiednia(t, 0, 0, .14, 1, .5, .2, T, 0), pogloska(.6, los, 2600), .25, .4)
def latarnia():
    """Brzęczenie starej oprawy sodowej, pętla."""
    los = np.random.default_rng(3660); T = 4.; t = czas(T); return norm(sum(np.sin(PI2 * 100 * h * t + los.uniform(0, 6)) / h ** .8 for h in (1, 2, 3, 4, 5, 7, 9, 12, 16, 22))) * (.7 + .3 * fala(N(T), 6, los)) + .1 * pasmo(N(T), 3000, 9000, los)


# ---------- interfejs ----------
def menu_ruch(): los = np.random.default_rng(2700); return norm(mody(((520, 1, 95), (1240, .7, 130), (2900, .3, 200)), .09, los)) + .5 * stuk(.09, 1500, 7000, .002, los, .0003)
def menu_wybor():
    los = np.random.default_rng(2710); w = np.zeros(N(1.1)); dodaj(w, klik(los), 0, .8); dodaj(w, tapniecie(.3, 160, 70, .02, .06), 0, .8); dodaj(w, klik(los), .055, .5); t = czas(1.); b = norm(sum(np.sin(PI2 * 100 * h * t + los.uniform(0, 6)) / h ** .7 for h in (1, 2, 3, 4, 6, 8, 11, 15))); g = obwiednia(t, 0, 1, .04, .1, .09, .9, .12, .2, .16, 1, .4, .6, 1, 0); return poglos(dodaj(w, b * g, .06, .26), pogloska(.7, los, 3500), .25, .4)


def kartka(i):
    los = np.random.default_rng(2720 + i); d = .75 + .2 * i; n = N(d); t = czas(d) / d; w = .28 * pasmo(n, 1200, 7500, los) * (fala(n, 14, los) ** 2) * np.sin(np.pi * t) ** .6
    for _ in range(110): x = los.beta(2, 2.4) * d * .93; f = los.uniform(1200, 5200); dodaj(w, stuk(.03, f * .7, f * 1.7, los.uniform(.0015, .008), los, .0004), x, los.uniform(.05, 1) ** 2.2)
    return w


def podnies(i): los = np.random.default_rng(2730 + i); n = N(.35); w = np.zeros(N(.6)); dodaj(w, pasmo(n, 500, 4500, los) * np.sin(np.pi * czas(.35) / .35) ** 1.2 * (.3 + .7 * fala(n, 22, los)), 0, .16); dodaj(w, norm(mody(((180 + 40 * i, 1, 42), (410 + 60 * i, .7, 60), (930, .4, 90)), .2, los) + .4 * np.pad(stuk(.04, 500, 5000, .003, los), (0, N(.2) - N(.04)))), .10 + .04 * i, 1); return w
def zegar_tik(): los = np.random.default_rng(2740); w = norm(mody(((2850, .7, 170), (4700, .5, 230), (1350, .8, 120), (420, 1, 70), (235, .7, 60)), .16, los, .01)) + .5 * stuk(.16, 2000, 9000, .0012, los, .0002); return poglos(w, pogloska(.25, los), .2, .1)


# ---------- oddechy bohatera ----------
def oddech_szybki():
    """Cztery zdyszane oddechy: wdech jaśniejszy, wydech niższy z cieniem głosu."""
    los = np.random.default_rng(2800); T = 3.8; w = np.zeros(N(T))
    for k in range(4):
        x = k * T / 4 + los.uniform(-.03, .03) + .05; dodaj(w, wydech(.36, los, ((900, 2, .6), (1900, 3, 1), (3400, 4, .6)), (0, 0, .5, .8, .8, 1, 1, 0)), x, .55 * los.uniform(.85, 1), True); dodaj(w, wydech(.46, los, ((560, 2, 1), (1250, 3, .9), (2600, 4, .4)), (0, 0, .12, 1, .5, .55, 1, 0)), x + .42, los.uniform(.85, 1), True)
        h = norm(szeptem(glos('Ha.', 1.3, 2800 + k), los)); dodaj(w, h[:N(.5)] * np.linspace(1, 0, len(h[:N(.5)])), x + .42, .5, True)
    return w


def stekniecie(i):
    los = np.random.default_rng(2810 + i); a = przestroj(glos(('Yh!', 'Ach!', 'Uh!')[i], .95, 2810 + i, .8), np.array((1, 2, -2)) - .5); a = norm(rzez(a, los, (40, 60), .25)); a = a * np.clip(np.linspace(5, 0, len(a)), 0, 1); w = np.zeros(len(a) + N(.35)); dodaj(w, a, 0); dodaj(w, szeptem(a, los), .0, .45); dodaj(w, wydech(.4, los), max(0, len(a) / SR - .12), .22); return poglos(w, pogloska(.25, los), .12, .15)


# ---------- muzyka (stereo) ----------
def nuta(f, d, los, sila=1., rozstroj=.005):
    """Rozstrojone pianino: trzy struny na dźwięk, nieharmoniczne alikwoty, stuk młoteczka."""
    t = czas(d); w = np.zeros(len(t)); B = 4e-4 * (f / 220) ** 1.2
    for s in (-1, .15, .9):
        for h in range(1, 15):
            q = f * (1 + s * rozstroj) * h * np.sqrt(1 + B * h * h)
            if q < 9000: w += np.sin(PI2 * q * t + los.uniform(0, 6)) * (.7 if h == 1 else 1) / h ** (1.5 - .35 * sila) * np.exp(-t * (.55 + .28 * h) * (f / 220) ** .5) * (1 if h % 7 else .3)
    return (w * np.clip(t / .003, 0, 1) + .5 * stuk(d, 150, 1800, .015, los)) * np.clip((d - t) / .4, 0, 1) * sila / 3


HZ = lambda m: 440 * 2 ** ((m - 69) / 12)
def szer(a, b): return np.stack([a, b], 1)
def panor(w, s, t, g=1., p=0., kolo=True):
    for k in (0, 1): c = w[:, k].copy(); dodaj(c, s, t + (.0004 * abs(p) if (p > 0) == (k == 0) else 0), g * np.cos((p * (1 if k else -1) + 1) * np.pi / 4 - np.pi / 4) , kolo); w[:, k] = c
    return w
def sala(w, los, t60, mokro, ciemno=3500, kolo=True): return np.stack([poglos(w[:, k], pogloska(t60, los, ciemno), mokro, 0, kolo)[:len(w)] for k in (0, 1)], 1)
def dwa(n, tony, los, *a, **k): return szer(pad(n, tony, los, *a, **k), pad(n, tony, los, *a, **k))      # szeroki pad: różne fazy w kanałach
def fale2(n, hz, los, m=1.): return szer(fala(n, hz, los, m), fala(n, hz, los, m))


def muz_menu():
    los = np.random.default_rng(3000); D = 80; n = N(D); w = .075 * dwa(n, ((HZ(26), .6), (HZ(38), .9), (HZ(45), .55), (HZ(50), .3)), los, .004, 1.3) * (.6 + .4 * fale2(n, .12, los)) + .022 * dwa(n, ((HZ(62), 1), (HZ(65), .7), (HZ(69), .5), (HZ(76), .3)), los, .006, 1.6, 8) * fale2(n, .15, los, 1.6) + .010 * szer(pasmo(n, 250, 1400, los), pasmo(n, 250, 1400, los)) * fale2(n, .2, los); s = np.zeros((n, 2))
    for t, m, g in ((2, 69, .9), (4.4, 65, .7), (6.8, 64, .75), (13, 62, .8), (20, 69, .8), (22.4, 65, .65), (24.8, 70, .8), (31, 69, .5), (33.6, 57, .7), (42, 74, .7), (44.4, 72, .6), (46.8, 65, .7), (49.2, 64, .55), (55, 62, .75), (55.1, 50, .5), (63, 77, .4), (65.4, 76, .45), (70, 61, .6), (73, 62, .55)): panor(s, nuta(HZ(m) * los.uniform(.996, 1.004), 6.5, los, g), t + los.uniform(-.06, .06), .34 * g, los.uniform(-.4, .4))
    for t, m in ((10, 93), (28, 86), (38, 88), (60, 81), (76, 87)): panor(s, mody(((HZ(m), 1, .9), (HZ(m) * 2.76, .3, 2), (HZ(m) * 1.004, .8, 1)), 5, los, .002) * np.clip(czas(5) / .25, 0, 1) * np.clip((5 - czas(5)) / 1, 0, 1), t, .018, los.choice([-.7, .7]))      # szkło
    return sala(w, los, 2, .2) + sala(s, los, 5.5, 1.1, 2600)


def muz_wieczor():
    los = np.random.default_rng(3100); D = 60; n = N(D); t = np.arange(n) / n; w = .11 * dwa(n, ((HZ(28), .7), (HZ(28) * 1.012, .6), (HZ(40), .8), (HZ(40) * 1.009, .5), (HZ(47), .4)), los, .0025, 1.15) * (.6 + .4 * fale2(n, .15, los)); w += .030 * dwa(n, ((HZ(64), 1), (HZ(65), .9), (HZ(71), .4)), los, .004, 1.3, 10) * (np.sin(np.pi * ((t * 2) % 1)) ** 3)[:, None] * fale2(n, .3, los, .7); w += .016 * szer(pasmo(n, 180, 900, los), pasmo(n, 180, 900, los)) * fale2(n, .25, los); s = np.zeros((n, 2))
    for x in np.arange(0, 60, 3.75): panor(s, tapniecie(1.2, 62, 41, .05, .25), x, .13, 0)      # bardzo wolny, głuchy puls
    for x, f in ((8, 517), (23, 691), (37, 463), (50, 613)): d = 5; q = czas(d); m = len(q); panor(s, norm(sum(np.sin(PI2 * np.cumsum(f * r * (1 + .008 * fala(m, 5, los))) / SR) * fala(m, 7, los) for r in (1, 1.47, 2.09, 2.71, 3.4))) * np.sin(np.pi * q / d) ** 2, x, .05, los.uniform(-.8, .8))      # smyczek po metalu
    return sala(w, los, 2.5, .25) + sala(s, los, 5, 1.1, 2400)


def muz_szturm():
    """100 uderzeń na minutę, 20 taktów = 48 s; bębny, deski, blacha i niski pomruk, zero melodii."""
    los = np.random.default_rng(3200); D = 48; n = N(D); B = .6; t = np.arange(n) / SR; s = np.zeros((n, 2)); c = np.zeros((n, 2))
    def bum(f, z): return norm(tapniecie(1., f * 2.1, f, .035, z) + .5 * stuk(1., 70, 900, .03, los) + .3 * mody(((f * 2.3, 1, 12), (f * 3.6, .6, 16)), 1., los, .02))
    for takt in range(20):
        cz = takt // 4; x = takt * 4 * B
        for b, g in ((0, 1), (1.5, .55), (2, .8), (3.5, .6)) if cz != 2 else ((0, 1), (.75, .6), (1.5, .7), (2.5, .8), (3.25, .65)): panor(s, bum(49, .28), x + b * B, .55 * g * los.uniform(.93, 1.05))
        if cz >= 1:
            for b, g in ((.5, .4), (1, .8), (1.75, .4), (2.75, .5), (3, .85), (3.25, .35)): panor(s, bum(83 + 14 * (b % 1 > 0), .13), x + b * B, .30 * g * los.uniform(.85, 1.1), (-.5, .5)[int(b * 4) % 2])
        for k in range(16): panor(s, norm(mody(((640, 1, 120), (1480, .6, 160)), .08, los, .03) + .4 * stuk(.08, 1500, 7000, .003, los)), x + k * B / 4, (.030 + .012 * cz) * (1.7 if k % 4 == 0 else 1.2 if k % 4 == 2 else .8) * los.uniform(.8, 1.15), .6 * (-1) ** k)      # równy tykot desek
        if cz >= 2 or takt % 4 == 3: panor(c, norm(mody([(f * .62, g, d * .6) for f, g, d in STAL], 1.6, los, .05) + .5 * stuk(1.6, 300, 5000, .02, los)), x + (3 if takt % 2 else 1) * B, .12, .3)
        if takt % 4 == 3:
            for k in range(8): panor(s, bum(70 + 6 * k, .12), x + (2 + k / 4) * B, .16 + .035 * k, -.6 + .17 * k)      # przejście
    r = dwa(n, ((HZ(26), 1), (HZ(27), .8), (HZ(38), .6), (HZ(44), .35)), los, .003, .9, 16) * (.030 + .040 * np.abs(np.sin(np.pi * t / B)) ** 1.5 * (.5 + .5 * np.clip((t % 48) / 24, 0, 1) * np.clip((48 - t) / 4, 0, 1)))[:, None]; w = sala(s, los, 1.1, .30, 2600) + sala(c, los, 2.2, .7) + r + .02 * szer(pasmo(n, 300, 2500, los), pasmo(n, 300, 2500, los)) * (((t / (4 * B)) % 4 / 4) ** 3)[:, None]; return np.tanh(1.15 * w)


def akordy(n, uklad, los, g=1., narost=1.6, **k):
    """Kolejne akordy padów z długim przenikaniem: (początek, koniec, nuty MIDI)."""
    w = np.zeros((n, 2)); t = np.arange(n) / SR
    for a, b, nuty in uklad: w += g * dwa(n, [(HZ(m), 1 / (1 + .25 * j)) for j, m in enumerate(nuty)], los, .004, 1.5, 10, **k) / np.sqrt(len(nuty)) * (np.clip((t - a + narost) / (2 * narost), 0, 1) * np.clip((b + narost - t) / (2 * narost), 0, 1))[:, None] ** .8
    return w


# Warstwy rozgrywki: ta sama długość i tempo co muz_szturm (20 taktów, 48 s), grają równo, a gra ścisza i podgłaśnia je według napięcia (Fabula/MuzykaGry.cs)
BIT, TAKTY = .6, 20
def obrzeze(n, los): return szer(pasmo(n, 200, 1500, los), pasmo(n, 200, 1500, los))


def muz_gra_dron():
    """Napięcie bez rytmu: D i Es ocierające się o siebie, oddychające powoli."""
    los = np.random.default_rng(3210); n = N(48); w = .10 * dwa(n, ((HZ(26), 1), (HZ(38), .8), (HZ(45), .35)), los, .003, 1.15) * (.65 + .35 * fale2(n, .12, los)); w += .040 * dwa(n, ((HZ(39), .8), (HZ(51), .6), (HZ(63), .25)), los, .004, 1.3) * fale2(n, .10, los, 1.8); w += .018 * dwa(n, ((HZ(69), 1), (HZ(70), .8), (HZ(76), .4)), los, .005, 1.5, 8) * fale2(n, .15, los, 2.2)
    return sala(w + .008 * obrzeze(n, los) * fale2(n, .3, los), los, 3, .35)


def muz_gra_puls():
    """Krótkie, stłumione ósemki na strunach D, co cztery takty krok w górę i z powrotem; pod spodem uderzenie serca."""
    los = np.random.default_rng(3220); n = N(48); s = np.zeros((n, 2))
    def szarp(m, g):
        d = .42; t = czas(d); f = HZ(m); a = sum(np.sin(PI2 * f * h * t * (1 + 1e-4 * h * h) + los.uniform(0, 6)) / h ** 1.1 * np.exp(-t * (7 + 3.2 * h)) for h in range(1, 16)); return (norm(a) + .25 * stuk(d, 200, 2500, .006, los)) * g
    for takt in range(TAKTY):
        x = takt * 4 * BIT; dno = (38, 38, 39, 36, 38)[takt // 4]
        for k, (m, g) in enumerate(((0, 1), (0, .45), (12, .5), (0, .55), (0, .85), (7, .45), (1, .6), (0, .5))): panor(s, szarp(dno + m, g * los.uniform(.9, 1.05)), x + k * BIT / 2 + los.uniform(-.004, .004), .30, .35 * (-1) ** k)
        for b in (0, .45): panor(s, tapniecie(.8, 74, 40, .04, .16), x + b, .34 * (1 if b == 0 else .7), 0); panor(s, tapniecie(.8, 74, 40, .04, .16), x + 2 * BIT + b, .24 * (1 if b == 0 else .7), 0)
    return sala(s, los, 1.4, .30, 2600)


def muz_gra_smyki():
    """Tremolo wysokich smyków, klaster rozszerza się przez cztery takty i urywa."""
    los = np.random.default_rng(3230); n = N(48); t = np.arange(n) / SR; w = np.zeros((n, 2)); drga = lambda hz: .45 + .55 * np.abs(np.sin(np.pi * hz * t + .8 * fala(n, 3, los)))
    for j, (m, od) in enumerate(((74, 0), (75, 0), (77, .25), (80, .45), (81, .6), (86, .75))):
        faza = (t % (16 * BIT)) / (16 * BIT); g = np.clip((faza - od) / .18, 0, 1) * np.clip((1 - faza) / .02, 0, 1) * (.4 + .6 * faza); w += .030 * dwa(n, ((HZ(m), 1),), los, .0045, .95, 12) * (g * drga(6.5 + .7 * j))[:, None]
    s = np.zeros((n, 2))
    for takt in range(TAKTY):      # wiolonczele szarpią na raz i na „i” przed trójką
        for b, m in ((0, 50), (1.5, 51), (3, 50), (3.5, 53)):
            d = .34; q = czas(d); a = norm(sum(np.sin(PI2 * HZ(m) * h * q + los.uniform(0, 6)) / h ** .8 for h in range(1, 20))) * np.clip(q / .012, 0, 1) * (1 - q / d) ** .7 + .12 * stuk(d, 800, 6000, .03, los, .008); panor(s, a, (takt * 4 + b) * BIT, .13, los.choice([-.4, .3]))
    return sala(w, los, 2.6, .45) + sala(s, los, 1.8, .4)


def muz_gra_szal():
    """Gdy są już w domu: niskie rogi, chór i werbel na wszystkie szesnastki. Motyw rogów to cztery nuty z menu."""
    los = np.random.default_rng(3240); n = N(48); t = np.arange(n) / SR; s = np.zeros((n, 2)); c = np.zeros((n, 2))
    def rog(m, d):
        q = czas(d); f = HZ(m); a = 0; e = np.clip(q / .09, 0, 1) * np.clip((d - q) / .25, 0, 1)
        for r in (.997, 1.003): a = a + sum(np.sin(PI2 * f * r * h * q + los.uniform(0, 6)) / h ** (1.9 - .9 * e) for h in range(1, 22))
        return np.tanh(1.5 * norm(a)) * e
    for cz in range(5):
        x = cz * 16 * BIT
        for b, m, d in ((0, 45, 3.4), (4, 41, 3.4), (8, 40, 3.4), (12, 38, 3.6)):
            for o, g, p in ((0, .17, -.3), (-12, .20, .1), (7, .07, .4)): panor(c, rog(m + o, d * BIT), x + b * BIT, g, p)
    for takt in range(TAKTY):
        for k in range(16): panor(s, norm(stuk(.12, 900, 8000, .022, los, .001) + .5 * tapniecie(.12, 260, 190, .01, .03)), (takt * 4 + k / 4) * BIT, (.075 if k % 4 == 0 else .05 if k % 4 == 3 else .028) * los.uniform(.8, 1.1), .25)
        for b in (0, 1, 2, 3): panor(s, norm(tapniecie(.9, 120, 44, .03, .20) + .4 * stuk(.9, 60, 900, .03, los)), (takt * 4 + b) * BIT, .30, 0)
    w = .040 * dwa(n, ((HZ(62), 1), (HZ(63), .7), (HZ(69), .6)), los, .006, .35, 26, CHOR) * (.4 + .6 * ((t % (16 * BIT)) / (16 * BIT)))[:, None]
    return np.tanh(1.1 * (sala(s, los, 1.0, .25, 3000) + sala(c, los, 2.4, .5) + sala(w, los, 3, .5)))


def muz_dzien():
    """Popołudnie: prawie cisza, daleki pad i kilka nut rozstrojonego pianina."""
    los = np.random.default_rng(3110); D = 72; n = N(D); s = np.zeros((n, 2)); w = akordy(n, ((4, 20, (45, 52, 57)), (22, 38, (41, 48, 57)), (40, 56, (43, 50, 58)), (58, 70, (45, 52, 55))), los, .040, 3.)
    for x, m, g in ((3, 69, .7), (5.6, 64, .6), (13, 72, .5), (15.4, 71, .55), (24, 69, .65), (26.6, 65, .5), (34, 67, .5), (43, 70, .55), (45.6, 69, .5), (48.2, 62, .6), (60, 64, .6), (62.5, 69, .4)): panor(s, nuta(HZ(m) * los.uniform(.997, 1.003), 6.5, los, g), x + los.uniform(-.06, .06), .22 * g, los.uniform(-.4, .4))
    return sala(w, los, 3, .4) + sala(s, los, 5, 1., 2600)


def muz_swit():
    los = np.random.default_rng(3300); D = 41; n = N(D); t = np.arange(n) / SR; w = akordy(n, ((0, 8, (35, 47, 54, 62)), (8, 16, (31, 47, 55, 62)), (16, 24, (38, 50, 57, 66)), (24, 31, (33, 49, 57, 64)), (31, 41, (38, 50, 57, 62, 66))), los, .085); s = np.zeros((n, 2))
    for x, m, g in ((2, 66, .6), (4, 69, .7), (5, 71, .7), (8.2, 74, .8), (11, 71, .6), (13, 69, .6), (16.2, 66, .75), (19, 69, .6), (21, 64, .6), (24.2, 61, .6), (26, 64, .65), (28, 69, .6), (31.2, 66, .75), (31.25, 50, .5), (34, 62, .5)): panor(s, nuta(HZ(m), 6, los, g, .0025), x + los.uniform(-.04, .04), .15 * g, los.uniform(-.35, .35), False)
    w += .006 * szer(pasmo(n, 2500, 7000, los), pasmo(n, 2500, 7000, los)) * fale2(n, .4, los); return (sala(w, los, 2.5, .3, kolo=False) + sala(s, los, 4.5, .9, 3200, False)) * (np.clip(t / 2, 0, 1) * np.clip((D - t) / 6, 0, 1) ** 1.4)[:, None]


def muz_koniec():
    """Motyw z menu, tym razem domknięty, na końcu jednak zostaje rozstrojona seksta."""
    los = np.random.default_rng(3400); D = 42; n = N(D); t = np.arange(n) / SR; w = akordy(n, ((0, 9, (26, 38, 45, 53)), (9, 18, (34, 46, 53, 62)), (18, 26, (31, 43, 50, 58)), (26, 32, (33, 45, 52, 57)), (32, 42, (26, 38, 45, 57))), los, .09); s = np.zeros((n, 2))
    for x, m, g in ((1, 69, .8), (3.4, 65, .7), (5.8, 64, .7), (8.6, 62, .8), (12, 69, .7), (14.4, 65, .6), (16.8, 70, .7), (19.6, 69, .6), (22, 67, .6), (24.4, 62, .6), (26.6, 64, .7), (29, 61, .6), (32.2, 62, .85), (32.25, 50, .6), (36, 70, .3)): panor(s, nuta(HZ(m) * los.uniform(.997, 1.003), 6.5, los, g), x + los.uniform(-.05, .05), .17 * g, los.uniform(-.35, .35), False)
    return (sala(w, los, 2.5, .3, kolo=False) + sala(s, los, 5, 1., 2600, False)) * (np.clip(t / .8, 0, 1) * np.clip((D - t) / 6, 0, 1) ** 1.4)[:, None]


# nazwa: (funkcja, liczba wariantów albo 0, pętla)
SPIS = dict(jek=(jek, 6, 0), warkot=(warkot, 3, 0), wrzask=(wrzask, 2, 0), szept=(szept, 3, 0), kroki_powloczyste=(kroki_powloczyste, 3, 0), pada_cialo=(pada_cialo, 2, 0),
            lomot=(lomot, 5, 0), pekniecie=(pekniecie, 3, 0), wylamanie=(wylamanie, 2, 0), szyba=(szyba, 2, 0), mlotek=(mlotek, 3, 0), sypie_pyl=(sypie_pyl, 2, 0),
            zamach=(zamach, 3, 0), lopata_cialo=(lopata_cialo, 3, 0), lopata_sciana=(lopata_sciana, 2, 0), krzyz_swiatlo=(krzyz_swiatlo, 0, 1), krzyz_zapal=(krzyz_zapal, 0, 0), krzyz_gasnie=(krzyz_gasnie, 0, 0), zar=(zar, 0, 1),
            stinger=(stinger, 3, 0), dudnienie=(dudnienie, 0, 1), rozdarcie=(rozdarcie, 0, 0), pieklo=(pieklo, 0, 1), serce=(serce, 0, 1), dzwon=(dzwon, 0, 0), kroki_strych=(kroki_strych, 3, 0), prad=(prad, 2, 0), cisza_pisk=(cisza_pisk, 0, 0),
            rozrusznik_nie=(rozrusznik_nie, 0, 0), rozrusznik_tak=(rozrusznik_tak, 0, 0), silnik=(silnik, 0, 1), odjazd=(odjazd, 0, 0), jazda=(jazda, 0, 1), stukanie=(stukanie, 0, 1), syk_pary=(syk_pary, 0, 0), przelacznik_auta=(przelacznik_auta, 0, 0), bagaznik_otwarcie=(bagaznik_otwarcie, 0, 0), bagaznik_zamkniecie=(bagaznik_zamkniecie, 0, 0), gasnie=(gasnie, 0, 0), przejazd_tory=(przejazd_tory, 0, 0), maska_otwarcie=(maska_otwarcie, 0, 0), maska_zamkniecie=(maska_zamkniecie, 0, 0), drzwi_auta_otwarcie=(lambda: drzwi_auta(0), 0, 0), drzwi_auta_zamkniecie=(lambda: drzwi_auta(1), 0, 0), klucz_metal=(klucz_metal, 2, 0),
            szczek=(szczek, 4, 0), skomlenie=(skomlenie, 2, 0), warczenie=(warczenie, 2, 0), wycie=(wycie, 2, 0), dyszenie=(dyszenie, 0, 1), pukanie=(pukanie, 2, 0), zapalniczka=(zapalniczka, 0, 0), wydmuch=(wydmuch, 0, 0), lanie=(lanie, 0, 0), zajecie=(zajecie, 0, 0), latarnia=(latarnia, 0, 1),
            menu_ruch=(menu_ruch, 0, 0), menu_wybor=(menu_wybor, 0, 0), kartka=(kartka, 2, 0), podnies=(podnies, 2, 0), zegar_tik=(zegar_tik, 0, 0), oddech_szybki=(oddech_szybki, 0, 1), stekniecie=(stekniecie, 3, 0),
            muz_menu=(muz_menu, 0, 1), muz_wieczor=(muz_wieczor, 0, 1), muz_szturm=(muz_szturm, 0, 1), muz_dzien=(muz_dzien, 0, 1), muz_gra_dron=(muz_gra_dron, 0, 1), muz_gra_puls=(muz_gra_puls, 0, 1), muz_gra_smyki=(muz_gra_smyki, 0, 1), muz_gra_szal=(muz_gra_szal, 0, 1), muz_swit=(muz_swit, 0, 0), muz_koniec=(muz_koniec, 0, 0))
GLOSNOSC = dict(muz_dzien=-26, muz_gra_dron=-24, muz_gra_puls=-20, muz_gra_smyki=-20, muz_gra_szal=-15, muz_menu=-20, muz_wieczor=-22, muz_szturm=-15, muz_swit=-19, muz_koniec=-19)      # muzyka: LUFS; reszta: szczyt -1 dBFS


def wykoncz(nazwa, a, petla):
    a = filtr(a - a.mean(0), 'high', 22, kolo=bool(petla)); szczyt = 10 ** (-1.4 / 20)      # zapas na kodek
    if nazwa in GLOSNOSC: return ogranicz(a * 10 ** ((GLOSNOSC[nazwa] - lufs(a)) / 20), -1.4)
    if not petla: e = obw(a, .003); i = np.flatnonzero(e > e.max() * 10 ** (-38 / 20)); j = np.flatnonzero(e > e.max() * 10 ** (-58 / 20)); a = a[max(0, i[0] - N(.002)):j[-1] + 1].copy(); k = min(N(.0015), len(a)); a[:k] *= np.linspace(0, 1, k); k = min(N(.06), len(a) // 3); a[-k:] *= np.linspace(1, 0, k) ** 1.5
    return a * szczyt / np.abs(a).max()


def zapisz(p, a, muz, petla):
    """Koduje, mierzy to, co wyszło z Vorbisa, i koryguje wzmocnienie: szczyt po dekodowaniu -1 dBFS (muzyka: najwyżej tyle)."""
    cel = 10 ** (-1.05 / 20); naj = None
    for _ in range(7):
        pisz(p, a, 6 if muz else 5); b = czytaj(p, 2 if muz else 1); k = cel / np.abs(b).max()
        if naj is None or abs(k - 1) + (k < .994) < naj[0]: naj = (abs(k - 1) + (k < .994), a)
        if (k >= 1 and muz) or abs(k - 1) < .006: break
        a = a * (1 + (k - 1) * .9)
    else: pisz(p, naj[1], 6 if muz else 5); b = czytaj(p, 2 if muz else 1)
    if abs(len(b) - len(a)) > (0 if petla else 1500): print('UWAGA', p, len(a), '->', len(b))      # poniżej sekundy ffmpeg gubi albo dokłada ciszę na końcu, pętli to nie wolno
    return b


def widmo(nazwa, a):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    b = a if a.ndim == 1 else a.mean(1); f, t, s = signal.spectrogram(b, SR, nperseg=2048 if len(b) > 9000 else 256, noverlap=(1536 if len(b) > 9000 else 192)); s = 10 * np.log10(s + 1e-14); fig, (x, y) = plt.subplots(2, 1, figsize=(7, 4), height_ratios=(1, 3), sharex=True); x.plot(np.arange(len(b))[::max(1, len(b) // 20000)] / SR, b[::max(1, len(b) // 20000)], lw=.4); x.set_ylim(-1, 1); x.set_title(nazwa); y.pcolormesh(t, f, s, vmin=s.max() - 80, vmax=s.max(), cmap='magma'); y.set_yscale('log'); y.set_ylim(30, 20000); fig.tight_layout(); fig.savefig(os.path.join(KON, nazwa + '.png'), dpi=70); plt.close(fig)


if __name__ == '__main__':
    wybrane = sys.argv[1:]; J, R = os.path.join(FAB, 'sfx.json'), os.path.join(KON, 'sfx.json'); idx, rap = (json.load(open(p)) if wybrane and os.path.exists(p) else {} for p in (J, R))
    for nazwa, (fun, ile, petla) in SPIS.items():
        if wybrane and nazwa not in wybrane: continue
        pliki, dl = [], []
        for i in range(max(1, ile)):
            x = f'{nazwa}_{i + 1}' if ile else nazwa; p = os.path.join(OUT, x + '.ogg'); b = zapisz(p, wykoncz(nazwa, fun(i) if ile else fun(), petla), nazwa[:4] == 'muz_', petla); widmo(x, b); pliki.append(x + '.ogg'); dl.append(round(len(b) / SR, 3)); m = b if b.ndim == 1 else b.mean(1)
            sr = np.abs(np.fft.rfft(m)) ** 2; fr = np.fft.rfftfreq(len(m), 1 / SR); r = dict(s=dl[-1], szczyt=round(float(20 * np.log10(np.abs(b).max())), 2), lufs=round(float(lufs(b)), 1), stala=round(float(np.abs(b.mean(0)).max()), 5), srodek_hz=round(float((sr * fr).sum() / sr.sum())), pod100=round(float(sr[fr < 100].sum() / sr.sum()), 2), start_ms=round(float(np.flatnonzero(np.abs(m) > .05 * np.abs(m).max())[0] / SR * 1000), 1))
            if petla: d = np.abs(np.diff(m)); k = N(.05); r['szew'] = round(float(abs(m[0] - m[-1]) / np.percentile(d, 99)), 2); r['szew_db'] = round(float(20 * np.log10((m[:k].std() + 1e-6) / (m[-k:].std() + 1e-6))), 1)
            rap[x] = r; print(f'{x:20}', r, flush=True)
        idx[nazwa] = dict(plik=pliki if ile else pliki[0], sekund=dl if ile else dl[0], petla=bool(petla))
    idx = {k: idx[k] for k in SPIS if k in idx}; json.dump(idx, open(J, 'w'), indent=1); json.dump(rap, open(R, 'w'), indent=1); print(len(idx), 'dźwięków,', sum(len(v['plik']) if isinstance(v['plik'], list) else 1 for v in idx.values()), 'plików')
