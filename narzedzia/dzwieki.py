"""Dźwięki spaceru z BigSoundBank (Joseph Sardin, CC0): pobiera oryginały do build/dzwieki_src i tnie je do build/dzwieki.

petla.ogg       wiejski świt z ptakami, zapętlony bez szwu (kwiecień)      deszcz.ogg   deszcz, pętla
ogien.ogg       palenisko, pętla: niski ciąg kotła i rzadkie trzaski z kominka
kroki.ogg       pojedyncze kroki i skrzypnięcia jeden za drugim              zdarzenia.ogg pies, koty, pociąg, drzwi, zawiasy okien, lodówka, włącznik, grzmoty;
                zapałka, dmuchnięcie, szkło i porcelana są syntetyczne (funkcje niżej)
indeks.json     {plik: {nazwa: [[początek, długość], ...]}}
.venv/bin/python narzedzia/dzwieki.py"""
import json, os, subprocess, urllib.request
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); SRC, OUT = (os.path.join(ROOT, 'build', d) for d in ('dzwieki_src', 'dzwieki')); [os.makedirs(d, exist_ok=True) for d in (SRC, OUT)]; SR = 48000


def czytaj(nr, filtr='anull', kan=1):
    p = os.path.join(SRC, nr + '.ogg')
    if not os.path.exists(p): urllib.request.urlretrieve(f'https://bigsoundbank.com/UPLOAD/ogg/{nr}.ogg', p)
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-af', filtr, '-ac', str(kan), '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(r, np.float32).reshape(-1, kan).copy()


def pisz(nazwa, a, q=4): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', str(a.shape[1]), '-i', '-', '-c:a', 'libvorbis', '-q:a', str(q), os.path.join(OUT, nazwa + '.ogg')], input=np.clip(a, -1, 1).astype(np.float32).tobytes(), check=True)
def glosno(a, db): return a * 10 ** (db / 20) / max(1e-6, np.sqrt((a ** 2).mean()))
def szczyt(a, v): return a * v / max(1e-6, np.abs(a).max())


def brzegi(a, we=.004, wy=.05):
    a = a.copy(); n, m = int(we * SR), int(min(wy, len(a) / SR / 2) * SR); a[:n] *= np.linspace(0, 1, n)[:, None]; a[-m:] *= np.linspace(1, 0, m)[:, None] ** 2; return a


def petla(a, t0, t1, z=3.0):
    """Wycinek zapętlony: ostatnie z sekund przenika się z początkiem (stała moc)."""
    b = a[int(t0 * SR):int((t1 + z) * SR)]; n = int(z * SR); k = np.linspace(0, np.pi / 2, n)[:, None]; w = b[:len(b) - n].copy(); w[:n] = w[:n] * np.sin(k) + b[-n:] * np.cos(k); return w


def kroki(a, ile, odst=.30, dl=.42, przed=.015):
    """Początki kroków: skoki obwiedni; bierze te o głośności najbliższej medianie, żeby seria była równa."""
    n = 240; e = np.sqrt((a[:len(a) // n * n, 0].reshape(-1, n) ** 2).mean(1)); e = np.convolve(e, np.ones(3) / 3, 'same'); prog = np.percentile(e, 82); t, ost = [], -9
    for i in range(3, len(e) - int(dl * SR / n)):
        if e[i] > prog and e[i] > 1.8 * e[i - 3] and (i * n / SR - ost) > odst: t.append(i * n / SR); ost = t[-1]
    w = [a[int((x - przed) * SR):][:int(dl * SR)] for x in t if x > przed]; g = np.array([np.sqrt((x ** 2).mean()) for x in w]); o = np.argsort(np.abs(np.log(g / np.median(g))))[:ile]; return [w[i] for i in sorted(o)]


def sklej(plik, grupy, kan=1):
    poz, cale, idx = .05, [np.zeros((int(.05 * SR), kan), np.float32)], {}
    for nazwa, lista in grupy.items():
        for a in lista: idx.setdefault(nazwa, []).append([round(poz, 4), round(len(a) / SR, 4)]); cale += [a, np.zeros((int(.08 * SR), kan), np.float32)]; poz += (len(a) + int(.08 * SR)) / SR
    pisz(plik, np.concatenate(cale)); return idx


def pasmo(n, lo, hi, los):
    """n próbek szumu w paśmie lo..hi Hz o łagodnych zboczach."""
    f = np.fft.rfftfreq(n, 1 / SR); return np.fft.irfft(np.fft.rfft(los.normal(size=n)) / np.sqrt((1 + (lo / np.maximum(f, 1)) ** 4) * (1 + (f / hi) ** 4)), n)


def zapalka(z):
    """Potarcie o draskę (ziarnisty zgrzyt), zapłon siarki i cichnący syk."""
    los = np.random.default_rng(z); n = int(1.25 * SR); t = np.arange(n) / SR; k = los.uniform(.20, .26); ob = lambda a, b, c: np.clip((t - a) / b, 0, 1) * np.exp(-np.maximum(t - a - b, 0) / c)
    ziarna = np.repeat(los.random(n // 90 + 1) ** 3, 90)[:n]; tarcie = pasmo(n, 1800, 6500, los) * (.25 + 2.2 * ziarna) * np.clip(t / .05, 0, 1) * np.clip((k + .05 - t) / .05, 0, 1)
    plomien = pasmo(n, 500, 3800, los) * ob(k, .035, .13) * 2.6 + pasmo(n, 120, 700, los) * ob(k + .02, .06, .10) * 3 + pasmo(n, 1500, 5000, los) * ob(k + .05, .10, .30) * .35
    trzask = pasmo(n, 2500, 9000, los) * np.convolve((los.random(n) < 14 / SR) * np.exp(-t / .5) * 3, np.exp(-np.arange(400) / 70), 'full')[:n]
    return brzegi(szczyt((tarcie / np.abs(tarcie).max() * .55 + plomien / np.abs(plomien).max() + trzask / max(1e-6, np.abs(trzask).max()) * .15)[:, None], .7), .004, .2)


def dmuch(z):
    los = np.random.default_rng(z); n = int(.55 * SR); t = np.arange(n) / SR; o = np.clip(t / .07, 0, 1) * np.exp(-np.maximum(t - .12, 0) / .10); return brzegi(szczyt(((pasmo(n, 250, 1400, los) + .25 * pasmo(n, 1500, 5000, los)) * o)[:, None], .6), .01, .15)


def stuk(tony, tlum, los, dl=.6):
    """Uderzenie w szkło lub porcelanę: gasnące drgania własne, wyższe gasną szybciej."""
    t = np.arange(int(dl * SR)) / SR; return sum(a * np.sin(2 * np.pi * f * los.uniform(.985, 1.015) * t + los.uniform(0, 6)) * np.exp(-t * tlum * (f / tony[0][0]) ** .8) for f, a in tony) * np.clip(t / .0006, 0, 1)


def szklo(z): los = np.random.default_rng(z); return brzegi(szczyt(stuk(((1730, 1), (2890, .55), (4310, .35), (6120, .18)), 34, los)[:, None], .5), .0005, .1)      # cienki klosz oparty o blaszany kołnierz


def brzek(z):
    los = np.random.default_rng(z); w = np.zeros(int(.8 * SR)); o = 0
    for i in range(los.integers(3, 6)): s = stuk([(f * los.uniform(.85, 1.2), a) for f, a in ((2350, 1), (3720, .6), (5480, .4), (7900, .15))], los.uniform(26, 48), los, .45) * .75 ** i * los.uniform(.5, 1); w[o:o + len(s)] += s[:len(w) - o]; o += int(los.uniform(.02, .085) * SR)
    return brzegi(szczyt(w[:, None], .5), .0005, .1)


drewno = [brzegi(szczyt(x, .7)) for x in kroki(czytaj('0165', 'highpass=f=45,lowpass=f=5200'), 10)]
beton = [brzegi(szczyt(x, .5)) for x in kroki(czytaj('0514', 'highpass=f=70,lowpass=f=7500'), 10, dl=.30)]
trawa = [brzegi(szczyt(x, .35), .02, .12) for x in kroki(czytaj('0854', 'highpass=f=150'), 8, odst=.6, dl=.5, przed=.06)]
zwir = kroki(czytaj('0085', 'highpass=f=900,lowpass=f=6000'), 8, odst=.25, dl=.30); tep = kroki(czytaj('0165', 'highpass=f=40,lowpass=f=420'), 8, dl=.30)
gleba = [brzegi(szczyt(a, .6) + szczyt(zwir[i % len(zwir)], .10)) for i, a in enumerate(tep)]      # klepisko: głuche tąpnięcie bez rezonansu desek i odrobina ziaren
skrzyp = [brzegi(szczyt(czytaj(n, 'highpass=f=120'), .4), .01, .08) for n in ('3051', '3054')]
idx = {'kroki': sklej('kroki', dict(drewno=drewno, beton=beton, trawa=trawa, klepisko=gleba, skrzyp=skrzyp))}
p = czytaj('2954', 'highpass=f=150'); d = [brzegi(szczyt(p[int(a * SR):int(b * SR)], .8), .01, .5) for a, b in ((.0, 2.4), (2.45, 5.0), (8.1, 10.9), (11.8, 14.6))]
poc = brzegi(szczyt(czytaj('3341', 'highpass=f=50,lowpass=f=1500'), .8), 5, 7); koty = [brzegi(szczyt(czytaj(n, 'highpass=f=200'), .6), .02, .08) for n in ('0494', '1472', '1898')]; wytnij = lambda n, a, b, hp=100: brzegi(szczyt(czytaj(n, f'highpass=f={hp}')[int(a * SR):int(b * SR)], .6), .03, .25)
drzwi = [wytnij(*x) for x in (('3205', 0, 3.2), ('3206', 2.0, 4.6), ('3207', 2.9, 5.7), ('3208', .8, 3.4), ('3209', .2, 2.9), ('3210', .8, 3.5))]; zawias = [wytnij(*x, 220) for x in (('1159', .3, 2.75), ('1159', 3.9, 6.45), ('1160', .15, 2.6), ('1160', 4.0, 6.7), ('0305', 0, 1.6))]      # drzwi i lżejsze zawiasy okien
lod = czytaj('1158', 'highpass=f=60,afftdn=nr=14:nf=-48'); lodowka = lambda czasy, przed, po: [brzegi(szczyt(lod[int((t - przed) * SR):int((t + po) * SR)], .7), .04, .25) for t in czasy]      # puszczająca uszczelka i domknięcie, każde po pięć razy
grzmoty = [brzegi(szczyt(czytaj(n, 'highpass=f=28')[int(a * SR):int(b * SR)], .9), .01, 4) for n, a, b in (('2718', .35, 17), ('3179', .1, 13.5), ('3180', 0, 12.5), ('3182', .4, 19))]
idx['zdarzenia'] = sklej('zdarzenia', dict(grzmot=grzmoty, pies=d, kot=koty, pociag=[poc], drzwi=drzwi, zawias=zawias, lodowka_otw=lodowka((2.52, 11.27, 18.47, 27.02, 36.87), .22, .8), pstryk=[brzegi(szczyt(czytaj('0052', 'highpass=f=90')[int((t - .02) * SR):int((t + .22) * SR)], .7), .003, .08) for t in (.23, 1.295, 2.29, 3.19)], zapalka=[zapalka(i) for i in range(3)], dmuch=[dmuch(i) for i in range(3)], szklo=[szklo(i) for i in range(4)], brzek=[brzek(i) for i in range(4)], lodowka_zam=lodowka((7.3, 15.15, 21.72, 30.62, 41.18), .3, .55)))
pisz('petla', glosno(petla(czytaj('0999', 'highpass=f=320,highpass=f=320', 2), 8, 98), -27)); pisz('deszcz', glosno(petla(czytaj('1019', 'highpass=f=120', 2), 95, 135), -25))
ciag = czytaj('1127', 'highpass=f=85,highpass=f=85,equalizer=f=330:t=q:w=0.7:g=11,lowpass=f=1400', 2); trzask = czytaj('0031', 'highpass=f=350,lowpass=f=9000,afftdn=nr=18:nf=-50', 2); n = min(len(ciag), len(trzask)); pisz('ogien', petla(glosno(ciag[:n], -26) + .5 * np.tanh(glosno(trzask[:n], -31) * 2), 4, 50))      # węgiel: głównie ciąg, trzaska mało
json.dump(idx, open(os.path.join(OUT, 'indeks.json'), 'w'), indent=1); print({k: {n: len(v) for n, v in g.items()} for k, g in idx.items()}); os.system(f'ls -la {OUT}')
