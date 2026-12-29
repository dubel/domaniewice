"""Telewizor „Lazuryt 102” (Warszawskie Zakłady Telewizyjne, koniec lat 60.): wymiary i układ frontu ze zdjęć zachowanych egzemplarzy, położenie z nagrania.

Układ własny: x w prawo, y w głąb (front w −y), z w górę od blatu stolika. Światło ma na wierzchołkach (narzedzia/bake.sh: WIERZCH), więc duże ściany
są pocięte, a po zmianie kształtu wystarcza narzedzia/podmien.sh telewizor zamiast pełnego bake'u."""
import numpy as np
from lib import nrm, rot

MATERIALY = {
    'tv_politura': ('tv_politura', 1.3, None, .2, 0, ''), 'tv_ramka': ('tv_ramka', .5, None, .4, 0, ''), 'tv_panel': ('tv_panel', .064, None, .4, 0, ''), 'tv_listwa': ('tv_listwa', 1, None, .35, 0, ''),
    'tv_maska': (None, 1, (.098, .083, .090), .07, 0, ''), 'tv_ekran': (None, 1, (.125, .150, .120), .05, 0, ''), 'tv_czarny': (None, 1, (.012, .012, .013), .32, 0, ''), 'tv_srebro': (None, 1, (.46, .46, .45), .28, .25, ''),
}
lin = np.linspace; X, Z0, Z1, G = .334, .027, .428, .44      # połowa szerokości, dół i góra kremowego frontu, wierzch skrzynki
PRZOD = -.172; OKNO = (-.297, .149, .050, .403); EKRAN = (-.069, .2255, .187, .1455)      # okno ramki x0, x1, z0, z1; środek i połówki kineskopu


def buduj(Zb, o, R):
    """o: punkt na blacie pod środkiem telewizora, R: obrót."""
    o = np.array(o, float); tr = lambda P: np.asarray(P, float) @ R.T + o; na = lambda *v: R @ np.array(v, float)

    def siatka(m, P, n, uvs=None): Zb.siatka(m, tr(P), uvs=uvs, na=na(*n))

    def bryla(m, lo, hi, r=.002, kom=.045, uv=None, bez=()):
        """Prostopadłościan o zaokrąglonych krawędziach, ściany pocięte co kom metrów; uv 'drewno' = słoje wzdłuż najdłuższego boku."""
        lo, hi = np.array(lo, float), np.array(hi, float); r = min(r, (hi - lo).min() * .49); t = Zb.kafel.get(m, 1.0); dl = np.argsort(-(hi - lo))
        os_ = [np.concatenate([[lo[k], lo[k] + r * .42, lo[k] + r], lin(lo[k] + r, hi[k] - r, max(2, int(np.ceil((hi[k] - lo[k]) / kom)) + 1))[1:-1], [hi[k] - r, hi[k] - r * .42, hi[k]]]) for k in range(3)]
        for a in range(3):
            u, v = (a + 1) % 3, (a + 2) % 3; A, B = np.meshgrid(os_[u], os_[v])
            for s in (0, 1):
                if '-+'[s] + 'xyz'[a] in bez: continue
                P = np.zeros((*A.shape, 3)); P[..., a] = (lo, hi)[s][a]; P[..., u] = A; P[..., v] = B; Q = np.clip(P, lo + r, hi - r); N = nrm(P - Q); P = Q + r * N
                if uv == 'drewno': e, f = sorted((u, v), key=lambda k: list(dl).index(k)); U = np.stack([P[..., e], P[..., f] + (P[..., a] if a != dl[2] else 0)], -1) / t
                else: U = np.stack([P[..., 0] + (P[..., 1] if a == 0 else 0), P[..., 2] + (P[..., 1] if a == 2 else 0)], -1) / t
                i = np.arange(A.size).reshape(A.shape); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); Zb._put(m, tr(P), N @ R.T, U, F[:, ::1 if s else -1])

    # Skrzynka: politurowane deski, z przodu widać tylko krawędzie górnej i dolnej
    bryla('tv_politura', (-X - .001, PRZOD + .004, Z1), (X + .001, .190, G), .003, uv='drewno'); bryla('tv_politura', (-X - .001, PRZOD + .004, .013), (X + .001, .190, Z0), .003, uv='drewno')
    for s in (-1, 1): bryla('tv_politura', (min(s * X, s * (X - .012)), PRZOD + .044, Z0), (max(s * X, s * (X - .012)), .190, Z1), .001, uv='drewno', bez=('-z', '+z'))
    bryla('tv_czarny', (-X + .012, .176, Z0), (X - .012, .182, Z1), .001, .12)
    for x in (-.29, .29):
        for y in (-.135, .155): Zb.toczony('tv_czarny', tr((x, y, 0)), [(0, 0), (.012, 0), (.014, .002), (.012, .013)], 14)
        bryla('tv_czarny', (x - .115 if x > 0 else x - .02, .105, G), (x + .02 if x > 0 else x + .115, .150, G + .0022), .001)      # kratki wentylacyjne z tyłu wierzchu
        for k in range(20): x1 = (x - .108 if x > 0 else x - .013) + .0063 * k; bryla('tv_czarny', (x1, .109, G + .002), (x1 + .0026, .146, G + .0052), .0008, .05, bez=('-z',))

    # Ramka kineskopu: cztery boki łączone na ucios; profil od boku przez wałek krawędzi po skos do maski
    x0, x1, z0, z1 = OKNO; X0, X1 = -X, .1815; gl = PRZOD + .040
    pr = np.array([(0, .044), (0, .006), (.0007, .0025), (.0025, .0007), (.0055, 0), (.0085, .0004), (.0105, .0022), (.30, .0135), (.60, .0245), (1, .040)])      # (wcięcie: do 7. punktu w metrach, dalej jako część reszty boku; głębokość)
    for (A0, A1), (B0, B1), n in (((X0, Z1), (x0, z1), 0), ((X1, Z1), (x1, z1), 1), ((X1, Z0), (x1, z0), 2), ((X0, Z0), (x0, z0), 3)):
        (C0, C1), (D0, D1) = [((X1, Z1), (x1, z1)), ((X1, Z0), (x1, z0)), ((X0, Z0), (x0, z0)), ((X0, Z1), (x0, z1))][n]; w = []
        for k, (d, g) in enumerate(pr):
            wc = lambda a, b: a + (b - a) * d if k == 9 else a + np.sign(b - a) * (.0105 + (abs(b - a) - .0105) * d if k >= 7 else d)
            p, q = [wc(A0, B0), wc(A1, B1)], [wc(C0, D0), wc(C1, D1)]
            t = lin(0, 1, 13)[:, None]; e = np.array(p) * (1 - t) + np.array(q) * t; w.append(np.stack([e[:, 0], np.full(13, PRZOD + g), e[:, 1]], -1))
        P = np.array(w); c = np.array([(x0 + x1) / 2, PRZOD - .2, (z0 + z1) / 2]); siatka('tv_ramka', P, c - P.reshape(-1, 3).mean(0), uvs=np.stack([P[..., 0] + .3 * P[..., 1], P[..., 2] + P[..., 1]], -1) / .5)

    # Maska za szybą ochronną (stąd gładka) z otworem na kineskop, ścianka otworu i wypukły ekran o beczkowatych bokach
    cx, cz, hx, hz = EKRAN; an = lin(0, 2 * np.pi, 145); ca, sa = np.cos(an), np.sin(an); kw = 1 / np.maximum(np.abs(ca), np.abs(sa)); ow = (np.abs(ca) ** 3.5 + np.abs(sa) ** 3.5) ** (-1 / 3.5)
    ob = lambda k, d=0.: np.stack([cx + k * (hx + d) * ca * ow, cz + k * (hz + d) * sa * ow], -1); pro = np.stack([(x0 + x1) / 2 + ((x1 - x0) / 2 + .002) * ca * kw, (z0 + z1) / 2 + ((z1 - z0) / 2 + .002) * sa * kw], -1)
    pl = lambda q, y: np.stack([q[:, 0], np.broadcast_to(y, len(q)), q[:, 1]], -1); siatka('tv_maska', np.array([pl(pro * (1 - q) + ob(1, .003) * q, gl) for q in lin(0, 1, 8)]), (0, -1, 0))
    W = np.array([pl(ob(1, d), gl + g) for d, g in ((.003, 0), (.0012, .0006), (.0004, .003), (0, .016))]); srodek = np.array([cx, 0, cz]); N = nrm(np.cross(np.gradient(W, axis=1), np.gradient(W, axis=0))); N *= np.sign(((srodek - W) * N).sum(-1)[2:].mean())
    i = np.arange(4 * 145).reshape(4, 145); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); q = W.reshape(-1, 3); q = q[F]; odwr = (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * N.reshape(-1, 3)[F[:, 0]]).sum() < 0; Zb._put('tv_czarny', tr(W), N @ R.T, np.zeros((4, 145, 2)), F[:, ::-1] if odwr else F)
    a, b = np.meshgrid(lin(-1, 1, 33), lin(-1, 1, 25)); a[12, 16] = 1e-6; m = np.maximum(np.abs(a), np.abs(b)); d = np.hypot(a, b); e = (np.abs(a / d) ** 3.5 + np.abs(b / d) ** 3.5) ** (-1 / 3.5); a, b = a / d * e * m, b / d * e * m      # kwadrat siatki rozciągnięty na obły obrys, bez zagęszczenia w środku
    P = np.stack([cx + 1.004 * hx * a, gl + .0015 + .0125 * (.55 * a * a + .45 * b * b) / .8, cz + 1.004 * hz * b], -1); siatka('tv_ekran', P, (0, -1, 0), np.stack([(a + 1) / 2, (b + 1) / 2], -1))

    # Panel: prążkowany plastik, listwa z napisem, kratka głośnika, gałki, klawisze
    bryla('tv_panel', (.1845, PRZOD, Z0), (X, PRZOD + .044, Z1), .0025, .035, bez=('+y',)); bryla('tv_czarny', (.1805, PRZOD + .006, Z0), (.1855, PRZOD + .044, Z1), .0005, .08)
    lz0, lz1 = .0997, Z1 - .0004; bryla('tv_srebro', (.1987, PRZOD - .0016, lz0), (.2046, PRZOD + .001, lz1), .0006, .05); bryla('tv_czarny', (.2046, PRZOD - .0014, lz0), (.2312, PRZOD + .001, lz1), .0005, .05)
    a, b = np.meshgrid(lin(.2047, .2311, 3), lin(lz0 + .0003, lz1 - .0003, 13)); siatka('tv_listwa', np.stack([a, np.full_like(a, PRZOD - .0017), b], -1), (0, -1, 0), np.stack([(a - .2046) * 6000 / 512, 1 - (lz1 - b) * 6000 / 2048], -1))
    ka, kb, ile = .2474, .3110, 48; h = (.4228 - .0986) / ile; prz = np.array([(.30, 0), (.32, -.0024), (.38, -.0034), (.50, -.0036), (.80, -.0014), (.93, 0)])      # żeberko: stroma dolna krawędź, łagodna górna
    for k in range(ile):
        z = .0986 + h * k; xs = lin(ka, kb, 5); P = np.stack([np.stack([xs, np.full(5, PRZOD + g), np.full(5, z + h * q)], -1) for q, g in prz]); U = np.full((*P.shape[:2], 2), .0125 * .5); siatka('tv_panel', P, (0, -1, 0), U)
        siatka('tv_czarny', np.stack([np.stack([lin(ka, kb, 3), np.full(3, PRZOD - .0008), np.full(3, z + h * q)], -1) for q in (.02, .27)]), (0, -1, 0))      # szczelina pod żeberkiem
        for s, x in ((-1, ka), (1, kb)): W = np.stack([np.stack([np.full(6, x), PRZOD + prz[:, 1] * q, z + h * prz[:, 0]], -1) for q in (0, 1)]); siatka('tv_panel', W, (s, 0, 0), np.full((2, 6, 2), .0125 * .5))
    Rg = R @ rot((1, 0, 0), 90)
    for k, z in enumerate((.255, .2037, .1515)):
        c = np.array([.2185, PRZOD - .0014, z]); Zb.toczony('tv_czarny', tr(c), [(.0086, 0), (.0086, .0010), (.0068, .0014), (.0068, .0165), (.0071, .0172), (.0071, .0185), (.0064, .0190), (0, .0190)], 24, Rg)
        q = lin(0, 2 * np.pi, 25); P = np.stack([np.stack([c[0] + r * np.cos(q), np.full(25, c[1] - .01915), c[2] + r * np.sin(q)], -1) for r in (.0001, .0065)]); siatka('tv_listwa', P, (0, -1, 0), np.stack([(380 + (P[..., 0] - c[0]) / .0068 * 78) / 512, 1 - (80 + 176 * k - (P[..., 2] - c[2]) / .0068 * 78) / 2048], -1))
    for k in range(4): x = .2048 + .0243 * k; bryla('tv_czarny', (x - .0012, PRZOD - .0006, .0550), (x + .0197, PRZOD + .001, .0760), .0004, .05); bryla('tv_czarny', (x, PRZOD - .0125, .0565), (x + .0185, PRZOD, .0745), .0012, .02)
    for z in (.075, .385): Zb.toczony('tv_srebro', tr((X, PRZOD + .022, z)), [(.0045, 0), (.0042, .0009), (0, .0013)], 14, R @ rot((0, 1, 0), 90))      # wkręty w boku panelu
