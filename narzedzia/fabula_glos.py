"""Głos narratora trybu fabularnego: Piper (pl_PL-mc_speech-medium, zbiór CC0) -> build/fabula/glos/<id>.ogg i build/fabula/glos.json {id: sekundy}.

Każda kwestia powstaje w kilku próbach; wygrywa ta, którą lokalny Whisper (small, CPU) rozumie najlepiej.
Wynik odsłuchu: build/fabula/kontrola/glos.json. Pierwsze uruchomienie zakłada build/fabula/venv i pobiera model głosu.
CZAS=1800 PAMIEC=8G narzedzia/lim.sh python narzedzia/fabula_glos.py [id...]      (bez argumentów: wszystkie)"""
import json, os, re, subprocess, sys, urllib.request, zlib

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); FAB = os.path.join(ROOT, 'build', 'fabula'); VENV = os.path.join(FAB, 'venv')
if os.path.abspath(sys.prefix) != VENV:      # wszystko chodzi we własnym venv
    if not os.path.exists(os.path.join(VENV, 'gotowe')):
        subprocess.run([sys.executable, '-m', 'venv', VENV], check=True)
        subprocess.run([os.path.join(VENV, 'bin', 'pip'), 'install', '-q', 'piper-tts==1.9.3', 'faster-whisper==1.2.1', 'numpy==2.6.0', 'scipy==1.18.1', 'pyloudnorm==0.2.0', 'matplotlib'], check=True); open(os.path.join(VENV, 'gotowe'), 'w').close()
    os.execv(os.path.join(VENV, 'bin', 'python'), [os.path.join(VENV, 'bin', 'python'), *sys.argv])
os.sched_setaffinity(0, sorted(os.sched_getaffinity(0))[:4])      # najwyżej 4 wątki, obok chodzi Blender i Unity

import difflib, warnings
import numpy as np, pyloudnorm
from scipy import signal
from scipy.ndimage import minimum_filter1d, uniform_filter1d
warnings.filterwarnings('ignore')
SR = 44100; MODEL = 'mc_speech'; PROB = 5
[os.makedirs(os.path.join(FAB, d), exist_ok=True) for d in ('glos', 'glosy', 'kontrola')]


def surowy(tekst, ile=1, tempo=1.15, zycie=.55, rytm=.5, ziarno=1):
    """Próby głosu: lista list zdań (float32, 44,1 kHz). Ziarno działa od założenia sesji, więc każda kwestia ma własną."""
    import onnxruntime as ort
    from piper import PiperVoice, SynthesisConfig
    p = os.path.join(FAB, 'glosy', MODEL + '.onnx')
    for k in ('', '.json'):
        if not os.path.exists(p + k): urllib.request.urlretrieve(f'https://huggingface.co/rhasspy/piper-voices/resolve/main/pl/pl_PL/{MODEL}/medium/pl_PL-{MODEL}-medium.onnx{k}', p + k)
    ort.set_seed(ziarno); v = PiperVoice.load(p); c = SynthesisConfig(length_scale=tempo, noise_scale=zycie, noise_w_scale=rytm)
    return [[signal.resample_poly(x.audio_float_array, 2, 1).astype(np.float64) for x in v.synthesize(tekst, syn_config=c)] for _ in range(ile)]


def obw(a, t): return np.sqrt(np.maximum(uniform_filter1d(a ** 2, max(1, int(t * SR))), 0))      # obwiednia skuteczna


def przytnij(a, przed=.06, po=.06, prog=-42):
    """Ucina ciszę na brzegach względem szczytu obwiedni."""
    e = obw(a, .01); i = np.flatnonzero(e > e.max() * 10 ** (prog / 20)); a = a[max(0, i[0] - int(przed * SR)):i[-1] + int(po * SR)].copy()
    n = min(int(.012 * SR), len(a) // 4); a[:n] *= np.linspace(0, 1, n); a[-n:] *= np.linspace(1, 0, n); return a


def polka(a, f, db, gora):
    """Półka tonowa (biquad RBJ)."""
    A = 10 ** (db / 40); w = 2 * np.pi * f / SR; c = np.cos(w) * (1 if gora else -1); al = np.sin(w) / 2 * np.sqrt(2); s = 1 if gora else -1; q = 2 * np.sqrt(A) * al
    b = [A * ((A + 1) + (A - 1) * c + q), -2 * s * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - q)]; m = [(A + 1) - (A - 1) * c + q, 2 * s * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - q]; return signal.lfilter(b, m, a)


def lufs(a):
    n = int(.8 * SR); b = a if len(a) >= n else np.concatenate([a] * (n // len(a) + 1)); return pyloudnorm.Meter(SR).integrated_loudness(b)


def ogranicz(a, db):
    """Limiter z wyprzedzeniem: szczyt nie przekracza db, bez przesteru."""
    s = 10 ** (db / 20); k = int(.004 * SR); m = np.abs(a) if a.ndim == 1 else np.abs(a).max(1); g = np.minimum(1, s / np.maximum(m, 1e-9)); g = uniform_filter1d(minimum_filter1d(g, 2 * k + 1), k); return a * (g if a.ndim == 1 else g[:, None])


def pisz(plik, a, q=5):
    a = np.asarray(a, np.float32); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', str(1 if a.ndim == 1 else a.shape[1]), '-i', '-', '-map_metadata', '-1', '-fflags', '+bitexact', '-c:a', 'libvorbis', '-q:a', str(q), plik], input=a.tobytes(), check=True)


def czytaj(plik, kan=1): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', plik, '-ac', str(kan), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).astype(np.float64).reshape(-1, kan).squeeze()


# styl: tempo, życie głosu, pauza między zdaniami [s], półtony, LUFS, półka góry [dB], pogłos
STYLE = dict(mysl=(1.18, .5, .42, -.8, -20, -5, .16), strach=(.92, .7, .16, .9, -17.5, -1.5, .10), wolno=(1.36, .42, .85, -1.3, -20.5, -6, .22))
def styl(i): return 'strach' if re.match(r'(polnoc[1-9]|drzwi|okno1|trafiony)', i) else 'wolno' if re.match(r'(twarz|koniec_)', i) else 'mysl'


# zapis tylko dla syntezatora, gdy pisownia go myli
WYMOWA = {}
# inne ziarno tam, gdzie zwycięska próba nie przeszła drugiego odsłuchu (Whisper medium)
ZIARNO = dict(drzwi1=5, koniec_odjazd1=4, klucz=1)
_ir = np.random.default_rng(5).normal(size=int(.28 * SR)) * np.exp(-np.arange(int(.28 * SR)) / SR / .045); _ir[:int(.006 * SR)] = 0; _ir = signal.sosfilt(signal.butter(2, (180, 3200), 'band', fs=SR, output='sos'), _ir); _ir /= np.sqrt((_ir ** 2).sum())


def obrob(zdania, st, los):
    """Skleja zdania z pauzami i robi z lektora myśl: niżej, bliżej, z powietrzem w głosie, przygaszona góra, mały ciemny pogłos."""
    tempo, _, pauza, ton, gl, gora, mokro = STYLE[st]; r = 2 ** (ton / 12); cale = []
    for k, z in enumerate(zdania): cale += ([np.zeros(int(pauza * los.uniform(.85, 1.2) * SR))] if k else []) + [przytnij(z, .03, .05)]
    a = np.concatenate(cale); a = signal.resample(a, int(len(a) / r)); a = signal.sosfilt(signal.butter(2, 70, 'high', fs=SR, output='sos'), a)
    e = obw(a, .02); a = a * (np.maximum(e, 1e-4) / e.max()) ** (-.22) * np.clip(e / e.max() / .01, 0, 1)      # lekka kompresja: półgłos ma równą głośność
    e = obw(a, .015); a += signal.sosfilt(signal.butter(2, (1500, 6000), 'band', fs=SR, output='sos'), los.normal(size=len(a))) * e * (.07 if st != 'strach' else .05)
    a = polka(polka(a, 190, 2.5, False), 4200, gora, True); a = np.pad(a, (0, len(_ir))); a = a + mokro * signal.fftconvolve(a, _ir)[:len(a)]
    a = przytnij(a); return ogranicz(a * 10 ** ((gl - lufs(a)) / 20), -2.2)


def norma(t):
    """Zapis do porównania z rozpoznaniem: bez interpunkcji, liczby słownie, pisownia sprowadzona do brzmienia."""
    t = t.lower().replace('16:10', 'szesnasta dziesięć').replace('16.10', 'szesnasta dziesięć').replace('16', 'szesnasta').replace('10', 'dziesięć').replace('5', 'pięć').replace('12', 'dwunasta'); t = re.sub(r'[^\w ]', ' ', t).replace('szesnastej', 'szesnasta')
    for a, b in (('rz', 'ż'), ('ó', 'u'), ('ch', 'h'), ('dź', 'ć'), ('w', 'f'), ('ż', 'sz'), ('z', 's'), ('d', 't'), ('g', 'k'), ('b', 'p')): t = t.replace(a, b)
    return ' '.join(t.split())


_w = None
def slysz(a):
    """Lokalne rozpoznanie mowy: (tekst, średni log prawdopodobieństwa)."""
    global _w
    if _w is None: from faster_whisper import WhisperModel; _w = WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=4, download_root=os.path.join(FAB, 'whisper'))
    s = list(_w.transcribe(np.pad(signal.resample_poly(a, 160, 441), 8000).astype(np.float32), language='pl', beam_size=5, condition_on_previous_text=False)[0]); return ' '.join(x.text.strip() for x in s), float(np.mean([x.avg_logprob for x in s])) if s else -5.


if __name__ == '__main__':
    K = json.load(open(os.path.join(ROOT, 'unity/Assets/Domaniewice/Fabula/Kwestie.json')))['kwestie']; J, R = os.path.join(FAB, 'glos.json'), os.path.join(FAB, 'kontrola', 'glos.json'); wybrane = sys.argv[1:]
    czasy, rap = (json.load(open(p)) if wybrane and os.path.exists(p) else {} for p in (J, R))
    for k in K:
        i, tekst = k['id'], k['tekst']
        if wybrane and i not in wybrane: continue
        st = styl(i); z = zlib.crc32(i.encode()) % 100000 + ZIARNO.get(i, 0); los = np.random.default_rng(z); naj = None
        for nr, zd in enumerate(surowy(WYMOWA.get(i, tekst), PROB, STYLE[st][0], STYLE[st][1], .5, z)):
            a = obrob(zd, st, los); t, lp = slysz(a); zg = difflib.SequenceMatcher(None, norma(tekst), norma(t)).ratio(); oc = zg + .25 * lp
            if naj is None or oc > naj[0]: naj = (oc, a, t, zg, lp, nr)
        _, a, t, zg, lp, nr = naj; pisz(os.path.join(FAB, 'glos', i + '.ogg'), a); czasy[i] = round(len(a) / SR, 3)
        rap[i] = dict(tekst=tekst, slyszane=t, zgodnosc=round(zg, 3), logprob=round(lp, 2), styl=st, lufs=round(lufs(a), 1), szczyt=round(20 * np.log10(np.abs(a).max()), 1)); print(f'{i:16}{czasy[i]:6.2f}s {zg:5.2f} {lp:5.2f} {rap[i]["lufs"]:6.1f} {rap[i]["szczyt"]:5.1f} | {tekst} | {t}', flush=True)
    kol = [k['id'] for k in K]; czasy = {i: czasy[i] for i in kol if i in czasy}; json.dump(czasy, open(J, 'w'), indent=1); json.dump(rap, open(R, 'w'), indent=1, ensure_ascii=False); print(len(czasy), 'kwestii,', round(sum(czasy.values()), 1), 's, średnia zgodność', round(np.mean([r['zgodnosc'] for r in rap.values()]), 3))
