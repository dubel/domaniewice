"""Rozjazd kadr ↔ render w pikselach przy 1920: płatki obrazu gradientu z kadru szukane w renderze z tej samej kamery (±40 px).

blad_kamer.py [katalog renderów] → tabela: mediana i 90. percentyl przesunięcia pewnych płatków, wspólne przesunięcie kadru, liczba płatków.
Mierzy razem kamerę, bryłę i położenie faktury. Płatek jest pewny, gdy korelacja > 0,45 i wyraźnie bije drugie najlepsze dopasowanie.
"""
import json, os, sys
import cv2, numpy as np
cv2.setNumThreads(2)
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); d = sys.argv[1] if len(sys.argv) > 1 else ROOT + '/build/porownania/web'; K = json.load(open(ROOT + '/build/kamery.json'))
P, S = 72, 20   # połowa płatka i zasięg szukania w px przy 960 (×2 = przy 1920)


def krawedzie(p):
    g = cv2.cvtColor(cv2.resize(cv2.imread(p), (960, 540), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32); g = cv2.GaussianBlur(np.log(g + 12), (0, 0), 1.6); m = np.hypot(cv2.Sobel(g, 5, 1, 0), cv2.Sobel(g, 5, 0, 1)); return np.minimum(m, np.percentile(m, 97))


wsz = []
for n, c in K.items():
    q = f'{d}/{n}.jpg'
    if not os.path.exists(q): continue
    A, B = krawedzie(ROOT + '/build/sfm/obrazy/' + c['klatka']), krawedzie(q); D = []; px = P // 2
    for y in range(px + S, 540 - px - S, 30):
        for x in range(px + S, 960 - px - S, 30):
            t = A[y - px:y + px, x - px:x + px]
            if t.std() < .35 * A.std(): continue
            r = cv2.matchTemplate(B[y - px - S:y + px + S, x - px - S:x + px + S], t, cv2.TM_CCOEFF_NORMED); _, v, _, (i, j) = cv2.minMaxLoc(r); r2 = r.copy(); r2[max(0, j - 5):j + 6, max(0, i - 5):i + 6] = -1
            if v > .45 and v - r2.max() > .06 and 0 < i < 2 * S and 0 < j < 2 * S: D.append(((i - S) * 2, (j - S) * 2))
    if len(D) < 6: print(f'{n:14s} za mało pewnych płatków ({len(D)})'); continue
    D = np.array(D); e = np.hypot(*D.T); m = np.median(D, 0); wsz.append((n, np.median(e))); print(f'{n:14s} mediana {np.median(e):5.1f} px  p90 {np.percentile(e, 90):5.1f}  wspólne ({m[0]:+.0f}, {m[1]:+.0f})  płatków {len(D)}')
