"""Bezlistne pnącza: kurtyny pędów na froncie i szczycie, kłąb nad drzwiami, płożące na dachu. Rurki 3-boczne; światło per wierzchołek.

Gęstość wg ortofoto: front od narożnika płd. do okna W3 najgęściej, między oknami średnio, przy W1 rzadko; szczyt cały powyżej ~1,2 m bardzo gęsto.
"""
import numpy as np

import bryla as B
from lib import nrm


class Pedy:
    def __init__(self, seed): self.g = np.random.default_rng(seed); self.p = []

    def rurki(self, Z, mat='pnacza'):
        by = {}
        for P, r in self.p: by.setdefault(len(P), []).append((P, r))
        for n, l in by.items():
            P = np.array([q[0] for q in l]); r = np.array([q[1] for q in l]); t = nrm(np.gradient(P, axis=1)); ref = np.array([.37, .61, .33]); a = nrm(np.cross(t, ref)); b = np.cross(t, a)
            an = np.arange(4) * 2 * np.pi / 3; nr = a[:, :, None] * np.cos(an)[None, None, :, None] + b[:, :, None] * np.sin(an)[None, None, :, None]; V = P[:, :, None] + nr * r[:, :, None, None]
            ln = np.concatenate([np.zeros((len(l), 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1); of = self.g.uniform(0, 1, (len(l), 1, 1)); uv = np.stack([np.broadcast_to(ln[..., None] * .22 + of * 9, V.shape[:3]), np.broadcast_to(of + np.arange(4) * .016, V.shape[:3])], -1)
            i = np.arange(len(l) * n * 4).reshape(len(l), n, 4); F = np.stack([i[:, :-1, :-1], i[:, :-1, 1:], i[:, 1:, 1:], i[:, 1:, :-1]], -1).reshape(-1, 4); Z._put(mat, V, nr, uv, F)

    def zwis(self, p0, out, dl, gr, r0, sw=1.0, dno=None, lev=0, odst=.03):
        """Pęd zwisający od p0; out = na zewnątrz ściany, wzdłuż ściany = out × z."""
        g = self.g; n = max(4, int(dl / .085)); al = np.cross(out, (0, 0, 1.0)); s = np.linspace(0, dl, n); f = g.uniform(.6, 1.7, 3); ph = g.uniform(0, 6.28, 6)
        lat = sw * (.055 * np.sin(f[0] * s * 3 + ph[0]) + .028 * np.sin(f[1] * s * 8 + ph[1]) + .014 * np.sin(f[2] * s * 11 + ph[2])) + g.normal(0, .10) * s * sw; lat -= lat[0]
        d = odst + gr * np.abs(np.sin(.9 * s + ph[3])) * np.exp(-.4 * s) + .012 * np.sin(s * 9 + ph[4]) + g.normal(0, .003, n); z = p0[2] - s * g.uniform(.94, 1.0)
        P = np.stack([p0[0] + al[0] * lat + out[0] * d, p0[1] + al[1] * lat + out[1] * d, z], 1)
        if dno is not None:
            k = np.argmax(z < dno) if (z < dno).any() else n
            if k < 4: return
            P = P[:k]
        r = r0 * (1 - .7 * np.linspace(0, 1, len(P))); self.p.append((P, np.maximum(r, .0014)))
        if lev < 2:
            for _ in range(g.poisson(1.5 if lev == 0 else .5)):
                k = g.integers(1, len(P) - 2); self.zwis(P[k], out, dl * g.uniform(.15, .45), gr * .8, r0 * .55, sw * 1.6, dno, lev + 1, odst + g.uniform(.0, .03))

    def splot(self, c, roz, dl, r0, kier=None, n=14, opad=.0):
        """Kręty pęd w kłębie (nad drzwiami, pod okapem)."""
        g = self.g; p = c + g.normal(0, 1, 3) * roz; d = nrm(g.normal(0, 1, 3) + (0 if kier is None else np.array(kier) * 1.5)); P = [p]
        w = np.zeros(3)
        for _ in range(n - 1): w = w * .6 + g.normal(0, .26, 3); d = nrm(d + w + (0, 0, -opad)); P.append(P[-1] + d * dl / n)
        self.p.append((np.array(P), r0 * np.linspace(1, .4, n)))

    def pelz(self, fn, a, b, da, db, dl, r0, n=16, w=.02, gran=(-.16, 7.84)):
        """Pęd leżący na dachu: fn(a, b) → punkt; (a, b) parametry połaci, (da, db) kierunek."""
        g = self.g; q = np.array([a, b], float); d = np.array([da, db], float); Q = [q]
        for _ in range(n - 1): d = d + g.normal(0, .38, 2) * np.abs(d).max(); q = q + d * dl / n; Q.append(q)
        Q = np.array(Q); Q[:, 0] = np.clip(Q[:, 0], *gran); P = fn(Q[:, 0], np.clip(Q[:, 1], 0, 1.0)); P[:, 2] += w + np.abs(g.normal(0, .02, n)); self.p.append((P, r0 * np.linspace(1, .4, n)))


def buduj(Z):
    v = Pedy(17); g = v.g; W, S = np.array([-1.0, 0, 0]), np.array([0, -1.0, 0])
    gest = lambda y: np.interp(y, [-.2, 1.1, 1.3, 2.1, 2.35, 3.2, 3.4, 4.2, 4.5, 5.3, 5.6, 6.4, 6.6, 7.4], [1.1, 1.0, .45, .35, .95, .85, .35, .3, .50, .40, .10, .06, .10, .02])
    for y in np.arange(-.2, 7.4, .0058):                                   # front: spod okapu
        if g.random() < gest(y) * (.24 + 2.1 * abs(np.sin(y * 9.3 + 2 * np.sin(y * 3.1))) ** 2.2) * .85:
            szyba = any(a < y < b for a, b in ((1.24, 2.22), (3.38, 4.32), (5.5, 6.4)))
            v.zwis(np.array([g.uniform(-.10, 0), y, float(B.okapF(y)) - g.uniform(.04, .14)]), W, min(g.gamma(3.2, .42) * (.5 if szyba else 1.35 if y < 3.3 else .8), 2.7), g.uniform(.01, .10), .0021 + .0075 * g.random() ** 3, dno=-.24, sw=1.3)
    for _ in range(420):                                                    # poziomy splot pod okapem frontu
        y = g.uniform(-.2, 5.2) if g.random() < .85 else g.uniform(4, 7); v.splot(np.array([-.13, y, float(B.okapF(y)) - .11]), (.05, .1, .045), g.uniform(.4, 1.1), g.uniform(.0015, .0035), (0, g.choice([-1, 1]), -.1))
    def oddaj(cz):
        # kręte pędy nie mogą wejść w ścianę (front: x < 0, szczyt: y < 0), bo wyszłyby na tapecie po drugiej stronie
        for P, r in v.p if cz in ('front', 'szczyt') else (): k = 0 if cz == 'front' else 1; w = P[:, 1 - k] > -.02; P[w, k] = np.minimum(P[w, k], -.018 - r[w])
        s0, Z.strefa = Z.strefa, 'pnacza_' + cz; v.rurki(Z); ile.append(len(v.p)); v.p = []; Z.strefa = s0   # osobne siatki: niewidoczna strona domu nie jest rysowana
    ile = []; oddaj('front')
    dachz = lambda x: float(B.dach_front(0., (x + .24) / (B.XK + .24))[2] if x < B.XK else (B.dach_tyl(0., (x - B.XK) / (5.37 - B.XK))[2] if x < 5.3 else np.interp(x, [5.3, 6.0, 7.9], [2.12, 2.02, 1.42])))
    # szczyt: gęsty zwis z linii, która w środku jest niżej (deski szczytu widać od góry)
    linia = lambda x: min(dachz(x) - .07, np.interp(x, [-.25, .6, 1.4, 1.9, 2.5, 3.2, 4.2, 5.2, 6.2, 7.9], [2.35, 2.75, 3.05, 2.95, 2.45, 2.35, 2.45, 2.05, 1.9, 1.40]))
    for x in np.arange(-.28, 4.7, .0040):
        if g.random() > -.02 + 1.35 * abs(np.sin(x * 6.1 + 1.8 * np.sin(x * 2.3) + .6)) ** 2.4: continue
        dl = min(g.gamma(4, .33) * np.interp(x, [-.3, .8, 1.6, 2.4, 3.2, 4.6], [1.75, 1.0, .74, .66, .58, .55]), 2.9); v.zwis(np.array([x, g.uniform(-.10, 0), linia(x) - abs(g.normal(0, .16))]), S, dl, g.uniform(.03, .20), .0021 + .008 * g.random() ** 3, sw=1.35, dno=-.26, odst=.04)
    for x in np.arange(4.6, 7.8, .016): v.zwis(np.array([x, g.uniform(-.16, -.05), linia(x) - .03]), S, g.gamma(2, .22) + .1, g.uniform(.0, .05), g.uniform(.0014, .003), dno=-.3)
    for _ in range(1500):                                                   # kłąb na szczycie, najgrubszy nad drabiną i drzwiami
        x = np.clip(g.normal(3.1, 1.25), -.2, 5.6); z = np.interp(x, [0, 1.5, 3, 4.5, 5.6], [2.25, 2.35, 1.72, 1.65, 1.72]) + g.normal(0, .24); v.splot(np.array([x, -.12 - abs(g.normal(0, .07)), min(z, dachz(x) - .1)]), (.12, .03, .08), g.uniform(.4, 1.3), .0018 + .005 * g.random() ** 2.5, (g.choice([-1, 1]), 0, -.3), opad=.12)
    for x, z, dx, dl, r in ((.05, 2.3, .1, 2.45, .011), (.45, 2.5, -.1, 2.6, .010), (1.55, 2.7, .25, 2.4, .009), (2.7, 3.3, .1, 1.5, .009), (3.05, 2.75, -.35, 1.0, .008), (3.6, 2.9, .3, .9, .008)):   # grube pędy
        n = 26; s = np.linspace(0, 1, n); P = np.stack([x + dx * s + .05 * np.sin(s * 7 + x) + .02 * np.sin(s * 19), -.08 - .06 * np.sin(s * 5 + z) ** 2, z - dl * s], 1); v.p.append((P, r * np.linspace(1, .8, n)))
    oddaj('szczyt')
    for y, z0 in ((.25, .9), (.9, 1.3)): n = 16; s = np.linspace(0, 1, n); v.p.append((np.stack([-.06 - .03 * np.sin(s * 6), y + .1 * np.sin(s * 5), z0 - (z0 + .25) * s], 1), np.full(n, .008)))
    # dach frontowy: płat pędów od narożnika płd. w górę i wzdłuż okapu
    F = lambda a, b: B.dach_front(a, b)
    for _ in range(380):
        a = abs(g.normal(0, 1.35)) - .1; b = abs(g.normal(0, .26)) + .02; lim = np.interp(a, [0, 1, 2, 3.4, 4.4], [.75, .55, .42, .22, .05])
        if b < lim: v.pelz(F, a, b, g.normal(.8, .5), g.normal(.0, .22), g.uniform(.5, 1.5), g.uniform(.0016, .0042))
    for _ in range(60): v.pelz(F, g.uniform(7.0, 7.7), g.uniform(.85, 1), g.normal(0, .5), g.normal(0, .1), .8, .0025)
    oddaj('dach')
    # dach tylny: garby pędów wzdłuż pasa z ortofoto
    R = lambda a, b: B.dach_tyl(a, b)
    for _ in range(1700):
        a = g.uniform(-.1, 7.75); b = np.interp(a, [-.1, 1, 2, 2.9, 3.5, 4.6, 5.2, 5.7, 6.2, 7, 7.7], [.80, .68, .58, .55, .62, .66, .58, .36, .20, .10, .06]) + g.normal(0, .07 if a > 4.8 else .16); v.pelz(R, a, np.clip(b, .01, 1), g.normal(.7, .5), g.normal(-.02, .16), g.uniform(.25, .9), g.uniform(.0018, .0044), n=10, w=.015 + .09 * g.random() ** 2)
    T = lambda a, b: B.dach_przyb(a, b)
    for _ in range(900): v.pelz(T, g.uniform(-.1, 3.9), g.uniform(.05, .85), g.normal(.6, .6), g.normal(0, .3), g.uniform(.3, .9), g.uniform(.0018, .004), n=9, w=.015 + .06 * g.random() ** 2, gran=(-.16, 3.95))
    oddaj('tyl'); print('  pędów', ile)
