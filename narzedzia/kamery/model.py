"""Parametryczny model domu do odtwarzania kamer (osie umowne, Blender: +X wschód, +Y północ, +Z góra).

Początek: narożnik płd.-zach. (front x=0 × szczyt płd. y=0) na dolnej krawędzi podwaliny.
Okna frontu: W1 = lewe (północne), W2 = środkowe, W3 = prawe (kuchnia). Dla okna:
TL/TR/BL/BR patrząc z zewnątrz na front (lewo = północ), zewnętrzne krawędzie białej opaski.
"""
import numpy as np

# wartości startowe [m]; skala ustalana osobno (L ma prior 8 m tylko na start)
P0 = {
    'L': 8.0,                     # długość frontu (lico ściany, narożnik–narożnik)
    'D': 5.5,                     # głębokość części mieszkalnej (front → ściana tylna pod kalenicą)
    'He': 2.45,                   # wysokość dolnej krawędzi okapu frontu nad podwaliną
    'Hr': 4.6,                    # kalenica (wierzch papy) nad podwaliną
    'xr': 2.75,                   # położenie kalenicy od frontu
    'ox': 0.35, 'oy': 0.25,       # wysięg okapu przed front / przed szczyty
    'Hw': 2.25,                   # górna krawędź ściany frontu (pod okapem)
    'W1yN': 7.3, 'W1yS': 6.5, 'W1zb': 0.85, 'W1zt': 2.05,
    'W2yN': 5.6, 'W2yS': 4.6, 'W2zb': 0.80, 'W2zt': 2.05,
    'W3yN': 3.6, 'W3yS': 2.2, 'W3zb': 0.75, 'W3zt': 2.10,
    'Dsy': 0.0,                   # (rezerwa)
    'Ccx': 2.6, 'Ccy': 4.9, 'Cw': 0.52, 'Cd': 0.40, 'Ch': 5.4,   # komin: środek, szer. (wzdłuż Y), gł. (X), wierzch
    'Dw0': 6.2, 'Dw1': 7.0, 'Dwh': 1.95,                         # turkusowe drzwi w szczycie płd.: x od–do, wys.
    'A': 3.0,                     # głębokość przybudówki za ścianą tylną
    'Hb': 1.9,                    # okap przybudówki (tył)
    'Hbm': 2.6,                   # wysokość tylnej połaci nad ścianą tylną części mieszkalnej
}


def points(p):
    """Słownik nazwa → punkt 3D dla parametrów p (dict)."""
    L, D, He, Hr, xr, ox, oy = p['L'], p['D'], p['He'], p['Hr'], p['xr'], p['ox'], p['oy']
    if p.get('SYM'): xr = D / 2
    q = {
        'CSW': (0, 0, 0), 'CNW': (0, L, 0),
        'CSWt': (0, 0, p['Hw']), 'CNWt': (0, L, p['Hw']),
        'ESW': (-ox, -oy, He), 'ENW': (-ox, L + oy, He),
        'RS': (xr, -oy, Hr), 'RN': (xr, L + oy, Hr),  # xr nadpisywane przez D/2 gdy SYM
        'CSE': (D, 0, 0),                        # narożnik szczytu płd. / przybudówki na podwalinie
        'GSE': (D + p['A'], 0, 0),               # zewn. narożnik przybudówki (sień) na gruncie
        'ESE': (D + p['A'] + 0.30, -oy - 0.06, p['Hb']),  # narożnik okapu przybudówki (szczyt płd.)
        'ESB': (D + 0.15, -oy, p['Hbm']),          # narożnik okapu tylnej połaci głównej (szczyt płd.)
        'DTL': (p['Dw0'], 0, p['Dwh']), 'DTR': (p['Dw1'], 0, p['Dwh']),
        'DBL': (p['Dw0'], 0, 0.15), 'DBR': (p['Dw1'], 0, 0.15),
    }
    for i in (1, 2, 3):
        yN, yS, zb, zt = (p[f'W{i}{k}'] for k in ('yN', 'yS', 'zb', 'zt'))
        q[f'W{i}TL'] = (0, yN, zt); q[f'W{i}TR'] = (0, yS, zt)
        q[f'W{i}BL'] = (0, yN, zb); q[f'W{i}BR'] = (0, yS, zb)
    cx, cy, cw, cd, ch = p['Ccx'], p['Ccy'], p['Cw'], p['Cd'], p['Ch']
    # komin: 4 górne narożniki (z frontu: L = północ)
    q['KFL'] = (cx - cd / 2, cy + cw / 2, ch); q['KFR'] = (cx - cd / 2, cy - cw / 2, ch)
    q['KBL'] = (cx + cd / 2, cy + cw / 2, ch); q['KBR'] = (cx + cd / 2, cy - cw / 2, ch)
    return {k: np.array(v, float) for k, v in q.items()}
