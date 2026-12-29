"""Mapy wysokości do reliefu w wersji Unity: build/tekstury/{n}_wysokosc.png (0 = dno, 1 = wierzch), powtarzalne jak tekstura.

Normalne są gradientem wysokości, więc wysokość to ich całka (Frankot i Chellappa, w dziedzinie częstotliwości).
Zdjęcia ścian nie mają normalnych: tam zagłębienia to poziome, ciemne szpary i spękania bali.
Użycie: .venv/bin/python narzedzia/wysokosci.py [nazwa...]
"""
import os, sys
import cv2
import numpy as np

TEKSTURY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'build/tekstury')
# nazwa: okres tekstury w metrach (do wypisania głębokości), najdłuższa zachowana fala w metrach (dłuższe to pochyłość, nie relief)
NORMALNE = {'kora': (0.75, 0.25), 'deski': (1.7, 0.2), 'stodola': (15.8, 0.3), 'cegla_pojed': (0.51, 0.15), 'cegla_komin': (0.5, 0.15), 'ziemia': (2.4, 0.3), 'sien': (1.15, 0.2), 'klepisko': (1.6, 0.3), 'kamien_brama': (1.0, 0.4), 'gruz_beton': (0.92, 0.2)}
DETAL = {'detal_ziemia': (1.1, 0.25)}
ZDJECIA = {'orto_front': 8.3, 'orto_wejscie': 5.12}  # szerokość w metrach


def calka(gx, gy, okres, fala):
    h, w = gx.shape
    u, v = np.meshgrid(np.fft.fftfreq(w) * 2 * np.pi, np.fft.fftfreq(h) * 2 * np.pi)
    q = u * u + v * v; q[0, 0] = 1
    H = (-1j * u * np.fft.fft2(gx) - 1j * v * np.fft.fft2(gy)) / q
    prog = 2 * np.pi * okres / w / fala
    H *= 1 - np.exp(-q / prog ** 2)
    return np.fft.ifft2(H).real * okres / w  # w metrach


def zapisz(n, z):
    a, b = np.percentile(z, [1, 99])
    cv2.imwrite(f'{TEKSTURY}/{n}_wysokosc.png', (np.clip((z - a) / (b - a), 0, 1) * 65535).astype(np.uint16))
    print(f'{n}: {z.shape[1]}x{z.shape[0]}, głębokość {1000 * (b - a):.1f} mm')


if __name__ == '__main__':
    for n, (okres, fala) in {**NORMALNE, **DETAL}.items():
        if sys.argv[1:] and n not in sys.argv[1:]: continue
        if n in DETAL:
            m = cv2.imread(f'{TEKSTURY}/{n}.png')[..., ::-1].astype(np.float32) / 127.5 - 1
            nx, ny, nz = -m[..., 1], -m[..., 2], 1  # nachylenia zamiast normalnych: n - (U·G + V·B), V w górę obrazu
        else:
            m = cv2.imread(f'{TEKSTURY}/{n}_normal.jpg')[..., ::-1].astype(np.float32) / 127.5 - 1
            nx, ny = m[..., 0], m[..., 1]; nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0.05, 1))
        zapisz(n, calka(-nx / nz, ny / nz, okres, fala))  # zielony kanał rośnie w górę obrazu
    for n, szer in ZDJECIA.items():
        if sys.argv[1:] and n not in sys.argv[1:]: continue
        l = np.log(cv2.GaussianBlur(cv2.imread(f'{TEKSTURY}/{n}_kolor.jpg', 0), (0, 0), 1).astype(np.float32) + 8)
        r = int(0.04 * l.shape[1] / szer) | 1  # szpary do 4 cm: ile ciemniej niż nad i pod nimi
        rysy = cv2.morphologyEx(l, cv2.MORPH_CLOSE, np.ones((r, 1), np.uint8)) - l
        rysy = cv2.morphologyEx(rysy, cv2.MORPH_OPEN, np.ones((1, int(0.12 * l.shape[1] / szer)), np.uint8))  # krótsze niż 12 cm to prześwity między sfotografowanymi pędami
        cv2.imwrite(f'{TEKSTURY}/{n}_wysokosc.png', (np.clip(1 - cv2.GaussianBlur(rysy, (0, 0), 1) / 0.9, 0, 1) * 65535).astype(np.uint16)); print(n, l.shape)
