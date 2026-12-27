"""Wymiary domu w osiach umownych [m] (Blender: +X wschód, +Y północ, +Z góra).

Początek: narożnik płd.-zach. ściany frontu na dolnej krawędzi podwaliny (z = 0).
Źródło: dopasowanie kamer (narzedzia/kamery/solve.py --sym, L = 8 m) i docs/ZALOZENIA.md.
Cała scena skaluje się parametrem SKALA (np. 7.5/8 gdy front okaże się mieć 7,5 m).
"""
SKALA = 1.0

L = 8.00          # front (lico ściany narożnik–narożnik)
D = 3.75          # część mieszkalna (lico frontu → lico ściany tylnej)
A = 2.00          # przybudówka za ścianą tylną (sień, komórka, obora)
T = 0.18          # grubość ścian zewnętrznych (bale + deski)
TI = 0.12         # ściany wewnętrzne

GRUNT = -0.22     # poziom terenu przy ścianie (kamienie pod podwaliną widać na ~0,2 m)
POD = 0.20        # podwalina: wysokość (od z = 0)
PODLOGA = 0.30    # wierzch podłogi w części mieszkalnej
PODLOGA_SIEN = 0.12
SUFIT = 2.32      # spód sufitu (deski + belki)
SCIANA = 2.30     # wierzch ściany frontu (oczep), schowany pod okapem

OKAP = 2.34       # dolna krawędź okapu frontu
WYS_OKAPU = 0.36  # wysięg okapu przed front i tył
WYS_SZCZYT = 0.12 # wysięg dachu przed szczyty
KALENICA = 3.51   # wierzch kalenicy
OKAP_PRZYB = 1.65 # dolna krawędź okapu przybudówki (tył)
DACH_GR = 0.10

# okna frontu: (y_płn, y_płd, dół, góra) zewnętrznej krawędzi opaski
OKNA = {
    'W1': (7.01, 6.06, 0.73, 2.15),   # pokój, lewe
    'W2': (4.97, 3.96, 0.69, 2.11),   # pokój, środkowe
    'W3': (2.79, 1.75, 0.67, 2.08),   # kuchnia, prawe
}
OPASKA = 0.09     # szerokość opaski (otwór = opaska − 2×)

# ściany wewnętrzne
Y_DZIAL = 3.45    # oś ściany kuchnia | pokój
Y_POKOJ_PLN = 7.35  # wewnętrzna ściana płn. pokoju (patrz ZALOZENIA: pokój krótszy niż front)
Y_SIEN = 2.60     # oś ściany sień | komórka
Y_OBORA = 4.20    # oś ściany komórka | obora

# drzwi: (oś, od, do, wysokość)
DRZWI_ZEWN = (D + 0.45, D + 1.25, 1.85)           # turkusowe, w ścianie płd. przybudówki (x od–do)
DRZWI_SIEN_KUCHNIA = (1.05, 1.90, 1.85)           # w ścianie tylnej kuchni (y od–do)
DRZWI_KUCHNIA_POKOJ = (2.55, 3.35, 1.90)          # w ścianie działowej (x od–do)

KOMIN = (1.87, 3.45, 0.52, 0.40, 4.35)            # środek x, y, szer. (Y), gł. (X), wierzch

# stała do testu lustra: patrząc na front z zachodu, szczyt płd. (z drabiną) jest po prawej
