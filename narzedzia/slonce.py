"""Położenie słońca nad domem 4 maja 2013 (dzień nagrań), w układzie bakera: --sun-az 0 = umowne południe, 90 = umowny wschód.
Strony świata w modelu są umowne: naprawdę trzeba je obrócić o 98,8° (pnie i siatka z LiDAR-u, blender/otoczenie.py).
Użycie: python3 narzedzia/slonce.py [godziny czasu letniego...]     → godzina, azymut geograficzny, --sun-az, --sun-el"""
import math
import sys

LAT, LON, DZIEN, STREFA, SKRET = 52.0, 19.8, 124, 2, 98.8


def slonce(godz):  # wzory NOAA, błąd poniżej 0,5°
    g = 2 * math.pi / 365 * (DZIEN - 1 + (godz - 12) / 24)
    rownanie = 229.18 * (.000075 + .001868 * math.cos(g) - .032077 * math.sin(g) - .014615 * math.cos(2 * g) - .040849 * math.sin(2 * g))
    d = (.006918 - .399912 * math.cos(g) + .070257 * math.sin(g) - .006758 * math.cos(2 * g) + .000907 * math.sin(2 * g)
         - .002697 * math.cos(3 * g) + .00148 * math.sin(3 * g))
    H, f = math.radians((godz * 60 + rownanie + 4 * LON - 60 * STREFA) / 4 - 180), math.radians(LAT)
    el = math.asin(math.sin(f) * math.sin(d) + math.cos(f) * math.cos(d) * math.cos(H))
    return math.degrees(math.atan2(math.sin(H), math.cos(H) * math.sin(f) - math.tan(d) * math.cos(f))) + 180, math.degrees(el)


for h in [float(x) for x in sys.argv[1:]] or [7, 13, 18, 19.25]:
    az, el = slonce(h)
    print(f'{int(h):02d}:{round(h % 1 * 60):02d}  azymut {az:5.1f}  --sun-az {(180 - az - SKRET + 180) % 360 - 180:6.1f}  --sun-el {el:4.1f}')
