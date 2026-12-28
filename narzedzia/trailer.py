"""Montaż trailera: ujęcia z build/trailer (narzedzia/trailer.mjs), dźwięk, napisy → build/trailer/domaniewice-trailer.mp4.

Muzyka: E. Grieg, Suita „Z czasów Holberga” op. 40, II. Sarabanda, United States Marine Chamber Orchestra (domena publiczna),
pobierana do build/trailer/sarabanda.mp3. Pozostałe dźwięki to nagrania CC0 ze spaceru (build/dzwieki)."""
import json, os, subprocess, sys, urllib.request
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); T = ROOT + '/build/trailer/'; D = ROOT + '/build/dzwieki/'
MUZYKA = 'https://upload.wikimedia.org/wikipedia/commons/2/20/Grieg%27s_Suite_for_Strings%2C_Op._40%2C_%22From_Holberg%E2%80%99s_Time%22_-_II._Sarabande_-_Chamber_Orchestra_-_United_States_Marine_Band.mp3'
R, KONIEC, PRZENIKANIE, W, H = 48000, 129.2, 1.0, 2560, 1072
UJECIA = json.load(open(ROOT + '/narzedzia/trailer.json'))
OD = {u['nazwa']: u['od'] for u in UJECIA}
START_MUZYKI, W_FILMIE = 122.2, 4.0  # od środka części pierwszej; powtórka drugiej (136,4 s) trafia na ujęcie 01_mgla; frazy wyznaczają cięcia w trailer.json
db = lambda x: 10 ** (x / 20)


def czytaj(plik, filtr='anull'):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', plik, '-af', filtr, '-ar', str(R), '-ac', '2', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(b, np.float32).reshape(-1, 2).astype(np.float64)


def obwiednia(punkty):
    """[(sekunda, dB)] → wzmocnienie próbka po próbce; poniżej −60 dB cisza"""
    t, g = zip(*punkty); x = np.interp(np.arange(int(KONIEC * R)) / R, t, g); return np.where(x <= -60, 0, db(x))[:, None]


def dzwiek():
    if not os.path.exists(T + 'sarabanda.mp3'):
        z = urllib.request.Request(MUZYKA, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(z, timeout=60) as r, open(T + 'sarabanda.mp3', 'wb') as f: f.write(r.read())
    wy = np.zeros((int(KONIEC * R), 2)); N = len(wy)
    # Nagranie ma ogromną dynamikę: łagodna kompresja, żeby ciche frazy nie ginęły w głośnikach laptopa
    m = czytaj(T + 'sarabanda.mp3', 'highpass=f=35,acompressor=threshold=-38dB:ratio=2.2:attack=60:release=900:knee=8,volume=15dB')[int(START_MUZYKI * R):]
    a = int(W_FILMIE * R); m = m[:N - a]; m[:R // 2] *= np.linspace(0, 1, R // 2)[:, None]
    wy[a:a + len(m)] += m * obwiednia([(0, 0), (123.7, 0), (126.7, -70)])[a:a + len(m)]
    petla = lambda plik: np.resize(czytaj(D + plik), (N, 2))
    wy += petla('petla.ogg') * obwiednia([(0, -70), (1.5, -6), (26.2, -7), (40.2, -7), (45.2, -16), (80.2, -17), (81.7, -8), (85.2, -12), (87.2, -70), (89.2, -70), (91.2, -13), (94.2, -20), (96.2, -70),
                                          (112.2, -70), (114.2, -10), (122.2, -9), (126.2, -16), (129, -70), (129.2, -70)])
    wy += petla('deszcz.ogg') * obwiednia([(0, -70), (85.2, -70), (86.7, -9), (89.7, -10), (91.2, -70), (94.5, -70), (96.2, -8), (101.2, -10), (103.2, -70), (129.2, -70)])
    o = OD['06_ogien'] + 1.9; wy += petla('ogien.ogg') * obwiednia([(0, -70), (o, -70), (o + 1.5, -9), (o + 5, -10), (o + 6.5, -70), (129.2, -70)])
    zd, kr = czytaj(D + 'zdarzenia.ogg'), czytaj(D + 'kroki.ogg'); indeks = json.load(open(D + 'indeks.json')); indeks = {**indeks['zdarzenia'], **indeks['kroki']}

    def graj(t, nazwa, nr, g, pan=0.0, tempo=1.0, ile=None):
        od, dl = indeks[nazwa][nr]; zr = kr if nazwa in json.load(open(D + 'indeks.json'))['kroki'] else zd
        x = zr[int(od * R):int((od + (ile or dl)) * R)]; k = np.arange(0, len(x) - 1, tempo); x = np.stack([np.interp(k, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)
        z = min(len(x), R // 5); x[-z:] *= np.linspace(1, 0, z)[:, None]; i = int(t * R); x = x[:N - i]
        wy[i:i + len(x)] += x * db(g) * np.array([1 - max(pan, 0), 1 + min(pan, 0)])
    graj(OD['00a_tory'] + .8, 'pociag', 0, -9, -.2, 1, 11)
    d, k = OD['04a_drzwi'], OD['04b_sien']
    graj(d + 1.4, 'drzwi', 0, -11, .2); graj(k + .7, 'drzwi', 2, -13, -.3)
    for i, t in enumerate(np.arange(k + .9, k + 7.7, .82)): graj(t, 'klepisko' if t < k + 5 else 'drewno', i % 8, -17, .1 * (-1) ** i)
    o = OD['06_ogien'] + 1.6; graj(o, 'zawias', 0, -15, .1, 1.6, 1.2)
    f = OD['09_firanka'] + 1.0; graj(f, 'zawias', 1, -14, 0, 1.2, 2.0)
    b = OD['12_burza']; graj(b + 2.1, 'grzmot', 0, -7, .3, .95, 7); graj(b + 5.1, 'grzmot', 2, -11, -.3, .92, 9)
    graj(OD['15_zarowka'] + 1.98, 'pstryk', 0, -4, .2)
    szczyt = np.abs(wy).max(); print('szczyt przed limiterem', round(szczyt, 2))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(R), '-ac', '2', '-i', '-', '-af', 'loudnorm=I=-17:TP=-1.5:LRA=18,aresample=48000', T + 'dzwiek.wav'], stdin=subprocess.PIPE)
    p.communicate(wy.astype(np.float32).tobytes())


FONT = '/usr/share/fonts/noto/NotoSerif%s.ttf'  # Display ma w małym stopniu niewidoczne cienkie kreski
# (od, do, [(tekst, krój, rozmiar, rozstrzelenie, y od środka)])
NAPISY = [
    (0.9, 4.6, [('Tego domu już nie ma.', 'Display-LightItalic', 62, 2, 0)]),
    (27.8, 32.8, [('Zostały nagrania z maja 2013 roku.', 'Display-Italic', 56, 2, 400)]),
    (121.4, 128.6, [('DOMANIEWICE', 'Display-Light', 128, 44, -40), ('spacer po domu, którego już nie ma', 'Display-LightItalic', 46, 2, 78)]),
    (123.6, 128.6, [('dubel.dev/domaniewice', '-Light', 34, 6, 250), ('muzyka: Edvard Grieg, Sarabanda z Suity „Z czasów Holberga”, United States Marine Chamber Orchestra', '-Light', 22, 1, 460)]),
]


def napisy():
    for i, (_, do, l) in enumerate(NAPISY):
        tlo = ['(', '-size', f'{W}x340', 'gradient:#0000-#000c', ')', '-gravity', 'south', '-composite'] if do < UJECIA[-1]['do'] and l[0][4] > 0 else []  # przyciemniony dół pod napisem na obrazie
        c = ['magick', '-size', f'{W}x{H}', 'xc:none', *tlo, '-gravity', 'center', '-fill', '#f3ecdf']
        cien = [a for t, k, r, s, y in l for a in ('-font', FONT % k, '-pointsize', str(r), '-kerning', str(s), '-annotate', f'+{s // 2}{y:+d}', t)]
        subprocess.run([*c, *cien, '(', '+clone', '-background', 'black', '-shadow', '70x7+0+0', ')', '+swap', '-background', 'none', '-layers', 'merge', '-gravity', 'center', '-extent', f'{W}x{H}', T + f'napis{i}.png'], check=True)


def montaz():
    we, f = [], []
    for u in UJECIA: we += ['-i', T + u['nazwa'] + '.mp4']
    n = len(UJECIA); po = 'k0'
    for i, u in enumerate(UJECIA): f.append(f'[{i}:v]' + (f'format=gbrp,{u["kolor"]},' if 'kolor' in u else '') + f'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1[k{i}]')
    for i in range(1, n):
        f.append(f'[{po}][k{i}]xfade=transition=fade:duration={PRZENIKANIE}:offset={UJECIA[i]["od"] - UJECIA[0]["od"]}[x{i}]'); po = f'x{i}'
    k = UJECIA[-1]['do']; s = UJECIA[0]['od']
    f.append(f'[{po}]fade=t=in:st=0:d=2.2,fade=t=out:st={k - s - 2.6}:d=2.4,tpad=start_duration={s}:stop_duration={KONIEC - k}:color=black,fps=30,format=yuv420p[film]'); po = 'film'
    for i, (a, b, _) in enumerate(NAPISY):
        we += ['-loop', '1', '-framerate', '30', '-t', str(KONIEC), '-i', T + f'napis{i}.png']
        f.append(f'[{n + i}:v]format=rgba,fade=t=in:st={a}:d=1.1:alpha=1,fade=t=out:st={b - 1.1}:d=1.1:alpha=1[n{i}]'); f.append(f'[{po}][n{i}]overlay=enable=between(t\\,{a}\\,{b}):shortest=0[o{i}]'); po = f'o{i}'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *we, '-i', T + 'dzwiek.wav', '-filter_complex', ';'.join(f), '-map', f'[{po}]', '-map', f'{n + len(NAPISY)}:a', '-t', str(KONIEC),
                    '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-profile:v', 'high', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-c:a', 'aac', '-b:a', '256k',
                    '-movflags', '+faststart', '-metadata', 'title=Domaniewice', T + 'domaniewice-trailer.mp4'], check=True)


if __name__ == '__main__':
    for krok in sys.argv[1:] or ['dzwiek', 'napisy', 'montaz']: globals()[krok]()
