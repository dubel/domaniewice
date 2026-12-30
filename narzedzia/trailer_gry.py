"""Montaż dwóch trailerów trybu fabularnego: ujęcia nagrane w grze (Fabula/Film.cs) + muzyka, głos i napisy.

    trailer_gry.py kino|gra [--podglad]  ->  build/trailer_gry/1610-trailer.mp4 albo 1610-gameplay.mp4

Ujęcia: narzedzia/trailer_kino.json i trailer_gry.json, nagrania w build/trailer_gry/{kino,gra}/NAZWA.{mp4,f32}.
Cięcia leżą na siatce muzyki oblężenia (100 uderzeń na minutę, uderzenie 0,6 s). Muzyka: Sarabanda Griega (jak w trailer.py) i utwory z fabula_dzwieki.py.
Plan nie zdradza, kim są napastnicy: bez zbliżeń twarzy, treści zapisków i zakończeń."""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); CEL = ROOT + '/build/trailer_gry/'; SFX = ROOT + '/build/fabula/sfx/'; GLOS = ROOT + '/build/fabula/glos/'
GRIEG = ROOT + '/build/trailer/sarabanda.mp3'; SR, U = 48000, .6
SZER, SANS = '/usr/share/fonts/noto/NotoSerifDisplay-Light.ttf', '/usr/share/fonts/noto/NotoSans-Regular.ttf'
db = lambda x: 10 ** (x / 20)

# plan: (ujęcie albo None = czerń, od której sekundy nagrania, ile uderzeń, rozjaśnienie, ściemnienie)
# muzyka: (plik, od sekundy pliku, [(ujęcie+s, dB)...]); głos i efekty: (co, ujęcie, sekunda, dB); napisy: (ujęcie, od, do, [(tekst, stopień, y od środka, odstęp liter)])
FILMY = {
    'kino': dict(wynik='1610-trailer', W=2560, H=1072, kl=24, glosnosc=-3, dzien='k01_przejazd k02_droga k03_kapliczka k04_wierzba k05_gasnie k06_dom k07_sien k08_pokoj',
        plan=[(None, 0, 3, 0, 0), ('k01_przejazd', 0, 7, .8, .2), ('k02_droga', 0, 6, .2, .2), ('k03_kapliczka', 0, 6, .2, .2), ('k04_wierzba', 0, 7, .2, .3), ('k05_gasnie', 0, 9, .2, .5),
              ('k06_dom', 0, 7, .5, .3), ('k07_sien', 0, 6, .3, .3), ('k08_pokoj', 0, 6, .3, .3), ('k09_latarnia', 0, 7, .4, .3), ('k10_szafki', 0, 6, .3, .2), ('k11_tv', 0, 6, .2, .2), ('k12_plot', 0, 7, .3, 0),
              (None, 0, 4, 0, 0), ('k13_peka', 0, 9, 0, 0), ('k14_wylaza', 0, 8, 0, 0), ('k15_okno', 0, 6, 0, 0), ('k16_swiatla', 0, 8, 0, 0), ('k17_ogar', 0, 7, 0, 0), ('k18_benzyna', 0, 7, 0, 0), ('k19_krzyz', 0, 6, 0, 0), ('k20_dom_noc', 0, 10, 0, .8), ('tytul', 0, 11, 0, 0)],
        muzyka=[(GRIEG, 122.2, [('k01_przejazd', -1, -70), ('k01_przejazd', 1, -11), ('k05_gasnie', 0, -11), ('k05_gasnie', 3.5, -40), ('k05_gasnie', 5, -70)]),
                ('muz_wieczor', 4, [('k06_dom', -1, -70), ('k06_dom', 2, -9), ('k12_plot', 0, -5), ('k12_plot', 4.1, -8), ('k12_plot', 4.2, -70)]),
                ('muz_gra_dron', 0, [('k13_peka', 0, -4), ('k20_dom_noc', 5, -4), ('tytul', 0, -70)]),
                ('muz_szturm', 9.6, [('k14_wylaza', -.05, -70), ('k14_wylaza', 0, -6), ('k20_dom_noc', 0, -5), ('k20_dom_noc', .3, -70)]),
                ('muz_gra_smyki', 0, [('k15_okno', -2, -70), ('k15_okno', 0, -6), ('k20_dom_noc', 0, -4), ('k20_dom_noc', .5, -70)]),
                ('muz_gra_szal', 0, [('k16_swiatla', -.05, -70), ('k16_swiatla', 0, -9), ('k19_krzyz', 3, -6), ('k20_dom_noc', .3, -70)])],
        glos=[('intro1', 'k01_przejazd', .5, 0), ('intro2', 'k02_droga', .4, 0), ('intro3', 'k03_kapliczka', .2, 0), ('intro5', 'k04_wierzba', .3, 0), ('start2', 'k05_gasnie', 3.5, 0),
              ('dziwne7', 'k08_pokoj', .7, 0), ('dziwne4', 'k11_tv', 1.7, 0), ('dziwne9', 'k12_plot', .8, 0)],
        efekty=[('dzwon', 'k12_plot', 4.2, 2), ('stinger_1', 'k14_wylaza', 0, -6), ('stinger_2', 'k17_ogar', 0, -7), ('stinger_3', 'tytul', 0, -4), ('zegar_tik', 'tytul', 2.4, -4), ('zegar_tik', 'tytul', 3.6, -5), ('zegar_tik', 'tytul', 4.8, -7)],
        napisy=[('tytul', .05, 6.3, [('16:10', 230, -40, 26)]), ('tytul', 1.5, 6.3, [('Nie otwieraj po północy.', 46, 150, 4)])]),
    'gra': dict(wynik='1610-gameplay', W=1920, H=1080, kl=60, glosnosc=-1,
        plan=[('g1_auto', .1, 8, .5, 0), ('g2_sien', 0, 6, 0, 0), ('g3_kredens', 0, 5, 0, 0), ('g4_pies', 0, 7, 0, 0), ('g5_bagaznik', 0, 9, 0, 0), ('g6_deski', 0, 7, 0, 0), ('g7_piec', 0, 6, 0, 0),
              (None, 0, 3, 0, 0), ('g8_peka', 0, 9, 0, 0), ('g9_drzwi', 0, 4, 0, 0), ('g10_okno', 0, 10, 0, 0), ('g11_benzyna', 0, 8, 0, 0), ('g12_swiatla', 0, 8, 0, 0), ('g13_krzyz', 0, 7, 0, 0), ('g14_ogar', 0, 11, 0, 0), ('tytul', 0, 9, 0, 0)],
        muzyka=[('muz_dzien', 6, [('g1_auto', 0, -70), ('g1_auto', 1, -7), ('g5_bagaznik', 0, -7), ('g5_bagaznik', 2, -70)]),
                ('muz_wieczor', 6, [('g5_bagaznik', 0, -70), ('g5_bagaznik', 2, -5), ('g7_piec', 3.5, -5), ('g7_piec', 3.6, -70)]),
                ('muz_gra_dron', 0, [('g8_peka', 0, -4), ('g14_ogar', 6, -4), ('tytul', .2, -70)]),
                ('muz_gra_puls', 0, [('g8_peka', 1, -70), ('g8_peka', 4, -5), ('g14_ogar', 6.5, -5), ('tytul', 0, -70)]),
                ('muz_szturm', 9.6, [('g9_drzwi', -.05, -70), ('g9_drzwi', 0, -8), ('g14_ogar', 6.5, -6), ('tytul', 0, -70)]),
                ('muz_gra_smyki', 0, [('g10_okno', 0, -70), ('g10_okno', 2, -7), ('g14_ogar', 6.5, -5), ('tytul', 0, -70)]),
                ('muz_gra_szal', 0, [('g13_krzyz', -.05, -70), ('g13_krzyz', 0, -9), ('g14_ogar', 6.5, -7), ('tytul', 0, -70)])],
        glos=[('maska2', 'g1_auto', 1.0, 0), ('pies1', 'g4_pies', .4, 0), ('ogien1', 'g7_piec', .8, 0), ('swiatla1', 'g12_swiatla', 1.9, 0), ('ogar', 'g14_ogar', 1.4, 0)],
        efekty=[('dzwon', 'g7_piec', 3.6, 1), ('lomot_1', 'g9_drzwi', .25, 2), ('lomot_3', 'g9_drzwi', 1.0, 2), ('lomot_5', 'g9_drzwi', 1.6, 3), ('stinger_2', 'g14_ogar', 0, -8), ('stinger_3', 'tytul', 0, -4)],
        napisy=[('g1_auto', .6, 4.4, [('Auto zgasło o 16:10.', 52, 440, 1)]), ('g2_sien', .3, 3.4, [('Masz czas do zmroku.', 52, 440, 1)]), ('g4_pies', .3, 3.8, [('Znajdź sprzymierzeńca.', 52, 440, 1)]),
                ('g5_bagaznik', .3, 4.8, [('Przeszukaj wszystko.', 52, 440, 1)]), ('g6_deski', .3, 3.8, [('Zabij okna.', 52, 440, 1)]), ('g7_piec', .3, 3.3, [('Pilnuj ognia.', 52, 440, 1)]),
                ('g8_peka', -1.5, -.1, [('PÓŁNOC', 120, 0, 24)]), ('g9_drzwi', .1, 2.3, [('Broń wejść.', 52, 440, 1)]), ('g11_benzyna', .3, 4.4, [('Zastawiaj pułapki.', 52, 440, 1)]),
                ('g12_swiatla', .3, 4.4, [('Użyj świateł auta.', 52, 440, 1)]), ('g14_ogar', .2, 3.6, [('Nie każdy pies zostaje psem.', 52, 440, 1)]),
                ('tytul', .05, 5.0, [('16:10', 210, -40, 24)]), ('tytul', .9, 5.0, [('Przetrwaj do świtu.', 48, 130, 3)])]),
}


def czytaj(plik, filtr='anull', *wejscie):
    b = subprocess.run(['ffmpeg', '-v', 'error', *wejscie, '-i', plik, '-af', filtr, '-ar', str(SR), '-ac', '2', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(b, np.float32).reshape(-1, 2).astype(np.float64)


def zrob(nazwa, podglad):
    f = FILMY[nazwa]; W, H, kl, kat = f['W'], f['H'], f['kl'], CEL + nazwa + '/'
    if podglad: W, H = W // 2 // 2 * 2, H // 2 // 2 * 2
    od, t = {}, 0
    for u, _, ile, _, _ in f['plan']:
        if u: od[u] = t
        t += ile * U
    N = int(t * SR); KONIEC = t; wy = np.zeros((N, 2))

    def dodaj(cel, x, s, g):
        i = int(s * SR); x = x[max(0, -i):]; i = max(i, 0); x = x[:max(0, N - i)]; cel[i:i + len(x)] += x * db(g)

    # Dźwięk ujęć prosto z gry
    for u, a, ile, _, _ in f['plan']:
        if not u or u == 'tytul': continue
        probki = open(kat + u + '.txt').read().strip(); x = czytaj(kat + u + '.f32', 'anull', '-f', 'f32le', '-ar', probki, '-ac', '2')[int(a * SR):int((a + ile * U) * SR)].copy()
        z = min(len(x) // 2, SR // 25); x[:z] *= np.linspace(0, 1, z)[:, None]; x[-z:] *= np.linspace(1, 0, z)[:, None]; dodaj(wy, x, od[u], f['glosnosc'])
    # Głos na wierzchu, muzyka pod nim cichnie
    mowa = np.zeros((N, 2))
    for k, u, s, g in f['glos']: dodaj(mowa, czytaj(GLOS + k + '.ogg', 'loudnorm=I=-16:TP=-2'), od[u] + s, g)
    e = np.abs(mowa).max(1)[:N // 480 * 480].reshape(-1, 480).max(1) > .02; e = np.convolve(e, np.ones(35), 'same') > 0; e = np.convolve(np.pad(e.astype(float), 20, 'edge'), np.ones(41) / 41, 'valid')
    przygas = db(-6 * np.interp(np.arange(N) / 480, np.arange(len(e)), e))[:, None]
    for plik, skad, punkty in f['muzyka']:
        x = czytaj(plik if plik == GRIEG else SFX + plik + '.ogg', 'highpass=f=35,acompressor=threshold=-38dB:ratio=2.2:attack=60:release=900:knee=8,volume=15dB' if plik == GRIEG else 'anull')
        ts = [od[u] + s for u, s, _ in punkty]; a = max(0, int(ts[0] * SR)); b = min(N, int((ts[-1] + .01) * SR)); x = np.take(x, np.arange(b - a) + int(skad * SR), axis=0, mode='wrap')
        g = np.interp(np.arange(a, b) / SR, ts, [q for _, _, q in punkty]); wy[a:b] += x * np.where(g <= -60, 0, db(g))[:, None] * przygas[a:b]
    for k, u, s, g in f['efekty']: dodaj(wy, czytaj(SFX + k + '.ogg'), od[u] + s, g)
    wy += mowa; z = SR * 2; wy[-z:] *= np.linspace(1, 0, z)[:, None]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=14,aresample=48000', kat + 'dzwiek.wav'], input=wy.astype(np.float32).tobytes(), check=True)

    # Obraz: cięcia na sztywno, ściemnienia przez czerń
    we, fi, n, t = [], [], 0, 0
    for u, a, ile, wchodzi, schodzi in f['plan']:
        d = (round((t + ile * U) * kl) - round(t * kl)) / kl; t += ile * U # zaokrąglenia do klatki nie mogą się sumować
        if not u or u == 'tytul': we += ['-f', 'lavfi', '-t', f'{d:.4f}', '-i', f'color=black:s={W}x{H}:r={kl}']
        else: we += ['-ss', str(a), '-t', f'{d:.4f}', '-i', kat + u + '.mp4']
        x = f'[{n}:v]scale={W}:{H},setsar=1,fps={kl},trim=duration={d:.4f},setpts=PTS-STARTPTS'
        if u and u in f.get('dzien', '').split(): x += ',format=gbrp,eq=saturation=0.72:contrast=1.05:gamma=0.94,colorbalance=bs=0.03:bh=-0.03' # szary, chłodny dzień
        if wchodzi: x += f',fade=t=in:st=0:d={wchodzi}'
        if schodzi: x += f',fade=t=out:st={d - schodzi:.3f}:d={schodzi}'
        fi.append(x + f',format=yuv420p[v{n}]'); n += 1
    fi.append(''.join(f'[v{i}]' for i in range(n)) + f'concat=n={n}:v=1:a=0[film]'); po = 'film'; ile = n
    for i, (u, a, b, linie) in enumerate(f['napisy']):
        s = W / f['W']; warstwa = Image.new('L', (W, H), 0); r = ImageDraw.Draw(warstwa)
        for tekst, st, y, odstep in linie:
            k = ImageFont.truetype(SZER if nazwa == 'kino' or st > 60 else SANS, round(st * s)); szer = sum(k.getlength(c) + odstep * s for c in tekst) - odstep * s; x = (W - szer) / 2
            for c in tekst: r.text((x, H / 2 + y * s), c, 255, k, 'lm'); x += k.getlength(c) + odstep * s
        cien = warstwa.filter(ImageFilter.GaussianBlur(7 * s)).point(lambda q: min(255, q * 3)); m = np.asarray(warstwa, float) / 255; c = np.asarray(cien, float) / 255 * .8; alfa = m + c * (1 - m)
        kolor = np.array((243, 236, 223)); obraz = np.dstack([np.where(alfa > 0, m / np.maximum(alfa, 1e-6), 0) * q for q in kolor] + [alfa * 255]).round().astype(np.uint8); p = kat + f'napis{i}.png'; Image.fromarray(obraz, 'RGBA').save(p)
        t0, t1 = od[u] + a, od[u] + b; z = .12 if a < .1 else .35
        we += ['-loop', '1', '-framerate', str(kl), '-t', f'{t1 - t0:.3f}', '-i', p]
        fi.append(f'[{ile + i}:v]format=rgba,fade=t=in:st=0:d={z}:alpha=1,fade=t=out:st={t1 - t0 - .35:.3f}:d=0.35:alpha=1,setpts=PTS+{t0:.3f}/TB[n{i}]'); fi.append(f'[{po}][n{i}]overlay=eof_action=pass[o{i}]'); po = f'o{i}'
    fi.append(f'[{po}]format=yuv420p[wynik]'); wynik = CEL + f['wynik'] + ('-podglad' if podglad else '') + '.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *we, '-i', kat + 'dzwiek.wav', '-filter_complex', ';'.join(fi), '-map', '[wynik]', '-map', f'{ile + len(f["napisy"])}:a', '-t', f'{KONIEC:.3f}', '-c:v', 'libx264', '-preset', 'veryfast' if podglad else 'medium',
                    '-crf', '24' if podglad else '19', '-profile:v', 'high', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-metadata', 'title=16:10', wynik], check=True)
    print(wynik, f'{KONIEC:.1f} s'); print({k: round(v, 1) for k, v in od.items()})


if __name__ == '__main__':
    for x in [a for a in sys.argv[1:] if a[0] != '-'] or FILMY: zrob(x, '--podglad' in sys.argv)
