"""Geometria sceny jako tablice numpy, zbierane po materiałach (jedna siatka na materiał i strefę = jeden draw call).

Osie: +X wschód, +Y północ, +Z góra. UV: 'swiat' (rzut w osiach świata, kafel z TEX), 'drewno' (u wzdłuż najdłuższego boku),
'orto:<nazwa>' (rzut na ortofoto z build/orto/<nazwa>.json) albo podane wprost.
"""
import json
import math
import os

import bpy
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
TEXDIR = os.path.join(ROOT, 'build', 'tekstury')
nrm = lambda a: a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12)
_ORTO = {}


def orto_uv(name, P):
    if name not in _ORTO:
        _ORTO[name] = json.load(open(os.path.join(ROOT, 'build', 'orto', name + '.json')))
    j = _ORTO[name]; P = np.asarray(P, float)
    if name == 'front': u, v = -P[..., 1], P[..., 2]
    elif name in ('szczyt', 'wejscie'): u, v = P[..., 0], P[..., 2]
    elif name == 'tyl': u, v = P[..., 1], P[..., 2]
    else: raise KeyError(name)
    return np.stack([(u - j['u0']) / (j['u1'] - j['u0']), (v - j['v0']) / (j['v1'] - j['v0'])], -1)


def rot(axis, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); x, y, z = nrm(np.array(axis, float))
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s], [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


class _Strefa:
    def __init__(self, Z, n): self.Z, self.n = Z, n
    def __enter__(self): self.s = self.Z.strefa; self.Z.strefa = self.n
    def __exit__(self, *a): self.Z.strefa = self.s


class Zbior:
    """Zbiór trójkątów/czworokątów po (strefa, materiał)."""

    def __init__(self, seed=1):
        self.d = {}; self.strefa = 'dom'; self.g = np.random.default_rng(seed); self.kafel = {}; self.starte = set(); self.ruch = []

    def _put(self, mat, V, N, UV, F):
        b = self.d.setdefault((self.strefa, mat), dict(V=[], N=[], UV=[], F=[], n=0)); F = np.asarray(F)
        b['V'].append(np.asarray(V, float).reshape(-1, 3)); b['N'].append(np.asarray(N, float).reshape(-1, 3)); b['UV'].append(np.asarray(UV, float).reshape(-1, 2)); b['F'].append(F + b['n']); b['n'] += len(b['V'][-1])

    def ruchome(self, nazwa, os, kat, **opis):
        """Kontekst: geometria idzie do osobnej strefy, którą spacer obraca wokół pionowej osi. kat = obrót [°] od stanu z nagrania
        do drugiego położenia (drzwi: zamknięte, okna: otwarte). Metadane trafiają do ruch.json w osiach three."""
        x, y, z = map(float, os); self.ruch.append(dict(nazwa=nazwa, os=[x, z, -y], kat=float(kat), **opis)); return _Strefa(self, 'ruch_' + nazwa)

    def _uv(self, mode, mat, P, n, dims=None, L=None):
        """P: (4,3) wierzchołki ściany w świecie, n normalna; L: lokalne współrzędne (4,3) i dims dla 'drewno'."""
        if isinstance(mode, str) and mode.startswith('orto:'): return orto_uv(mode[5:], P)
        t = self.kafel.get(mat, 1.0)
        if mode == 'drewno':
            a = int(np.argmax(dims)); o = [i for i in range(3) if i != a]; q = L if L is not None else P; b = o[0] if np.ptp(q[:, o[0]]) > np.ptp(q[:, o[1]]) else o[1]
            if np.ptp(q[:, a]) < 1e-9: a, b = o
            return np.stack([q[:, a] / t + self._ofs[0], q[:, b] / t + self._ofs[1]], 1)
        ax = int(np.argmax(np.abs(n))); u, v = [(1, 2), (0, 2), (0, 1)][ax]; return np.stack([P[:, u], P[:, v]], 1) / t

    def faces(self, mat, polys, uv='swiat', uvs=None):
        """Płaskie wielokąty (3–4 wierzchołki) o wspólnej normalnej."""
        for i, P in enumerate(polys):
            P = np.asarray(P, float); n = nrm(np.cross(P[1] - P[0], P[2] - P[0])); u = uvs[i] if uvs is not None else self._uv(uv, mat, P, n)
            F = [[0, 1, 2, 3]] if len(P) == 4 else [[0, 1, 2, 2]]
            self._put(mat, P, np.repeat(n[None], len(P), 0), u, F)

    def box(self, mat, lo, hi, uv='swiat', R=None, o=None, faza=0.0, bez=(), warp=None, krok=None):
        """Prostopadłościan lo..hi, obrócony macierzą R wokół punktu o; faza = ścięcie krawędzi [m]; bez = pominięte ściany ('-x','+z'…); krok = siatka płaskich ścian [m], gdy światło ma siedzieć na wierzchołkach."""
        lo, hi = np.minimum(lo, hi).astype(float), np.maximum(lo, hi).astype(float); d = hi - lo; c = min(faza, d.min() * .45); self._ofs = self.g.uniform(0, 7, 2)
        o_ = (lo + hi) / 2 if o is None else np.array(o, float)
        def tr(P):
            Q = P if warp is None else warp(P)
            return Q if R is None else (Q - o_) @ R.T + o_
        polys = []
        for ax in range(3):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            for s in (0, 1):
                if ('-+'[s] + 'xyz'[ax]) in bez: continue
                q = []
                for (a, b) in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    p = np.zeros(3); p[ax] = hi[ax] if s else lo[ax]; p[u] = (hi[u] - c) if a else (lo[u] + c); p[v] = (hi[v] - c) if b else (lo[v] + c); q.append(p)
                polys.append(q if s else q[::-1])
        plaskie = len(polys)
        if c > 0:
            for ax in range(3):
                u, v = (ax + 1) % 3, (ax + 2) % 3
                for su in (0, 1):
                    for sv in (0, 1):
                        U, V = (hi if su else lo)[u], (hi if sv else lo)[v]; iu, iv = (-c if su else c), (-c if sv else c)
                        a0, a1 = lo[ax] + c, hi[ax] - c; q = []
                        for a, w in ((a0, 0), (a1, 0), (a1, 1), (a0, 1)):
                            p = np.zeros(3); p[ax] = a; p[u] = U + (iu if w else 0); p[v] = V + (0 if w else iv); q.append(p)
                        q = np.array(q); m = (lo + hi) / 2; n = np.cross(q[1] - q[0], q[2] - q[0]); polys.append(q if n @ (q.mean(0) - m) > 0 else q[::-1])
            for k in range(8):
                s = [(k >> i) & 1 for i in range(3)]; C = np.where(s, hi, lo); I = np.where(s, -c, c)
                q = np.array([C + I * (1, 1, 0) * (1, 1, 1) if 0 else [C[0], C[1] + I[1], C[2] + I[2]], [C[0] + I[0], C[1], C[2] + I[2]], [C[0] + I[0], C[1] + I[1], C[2]]])
                m = (lo + hi) / 2; n = np.cross(q[1] - q[0], q[2] - q[0]); polys.append(q if n @ (q.mean(0) - m) > 0 else q[::-1])
        for i, q in enumerate(polys):
            m_ = mat + '_kr' if i >= plaskie and mat in self.starte else mat   # lakier ściera się na krawędziach
            q = np.array(q, float); P = tr(q); n = nrm(np.cross(P[1] - P[0], P[2] - P[0]))
            if krok and i < plaskie:
                a, b = (np.linspace(0, 1, max(1, int(np.ceil(np.linalg.norm(q[k] - q[0]) / krok))) + 1) for k in (1, 3)); a, b = np.meshgrid(a, b); h, w = a.shape; q = (q[0] + a[..., None] * (q[1] - q[0]) + b[..., None] * (q[3] - q[0])).reshape(-1, 3)
                P = tr(q); j = np.arange(h * w).reshape(h, w); self._put(m_, P, np.repeat(n[None], h * w, 0), self._uv(uv, mat, P, n, d, q), np.stack([j[:-1, :-1], j[:-1, 1:], j[1:, 1:], j[1:, :-1]], -1).reshape(-1, 4)); continue
            u = self._uv(uv, mat, P, n, d, q)
            self._put(m_, P, np.repeat(n[None], len(P), 0), u, [[0, 1, 2, 3]] if len(P) == 4 else [[0, 1, 2, 2]])

    def siatka(self, mat, P, uv='swiat', uvs=None, odwroc=False, na=None):
        """Gładka powierzchnia z siatki punktów P (h, w, 3); normalne z różnic. uvs (h,w,2) albo tryb. na = kierunek, w który ma patrzeć."""
        P = np.asarray(P, float); h, w = P.shape[:2]; N = nrm(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
        i = np.arange(h * w).reshape(h, w); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
        if na is not None: odwroc = float((N * np.asarray(na, float)).sum(-1).mean()) < 0
        if odwroc: N = -N; F = F[:, ::-1]
        if uvs is None:
            if uv.startswith('orto:'): uvs = orto_uv(uv[5:], P)
            else:
                t = self.kafel.get(mat, 1.0); ax = int(np.argmax(np.abs(N.reshape(-1, 3)).mean(0))); a, b = [(1, 2), (0, 2), (0, 1)][ax]; uvs = P[..., [a, b]] / t
        self._put(mat, P, N, uvs, F)

    def rurka(self, mat, P, r, boki=8, dekiel=False):
        P = np.asarray(P, float); r = np.broadcast_to(np.asarray(r, float), (len(P),)); t = nrm(np.gradient(P, axis=0)); ref = np.array([.12, .2, 1.0]) if abs(t[0][2]) < .8 else np.array([1.0, .1, .1])
        a = nrm(np.cross(t, ref)); b = np.cross(t, a); an = np.linspace(0, 2 * math.pi, boki + 1); nr = a[:, None] * np.cos(an)[None, :, None] + b[:, None] * np.sin(an)[None, :, None]
        V = P[:, None] + nr * r[:, None, None]; ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); T = self.kafel.get(mat, 1.0)
        uv = np.stack(np.broadcast_arrays(ln[:, None] / T, an[None] * max(r.mean(), .004) / T), -1); i = np.arange(len(P) * (boki + 1)).reshape(len(P), -1)
        self._put(mat, V, nr, uv, np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4))
        if dekiel:
            for k, s in ((0, -1), (-1, 1)):
                R = V[k, :-1]; m = R.mean(0); self.faces(mat, [np.array([m, R[j], R[(j + 1) % boki]][::s]) for j in range(boki)])

    def toczony(self, mat, c, prof, boki=20, R=None, uv=None):
        """Bryła obrotowa: prof [(r, z)...] wokół osi z w punkcie c."""
        prof = np.array(prof, float); an = np.linspace(0, 2 * math.pi, boki + 1); d = np.gradient(prof, axis=0); n2 = nrm(np.stack([d[:, 1], -d[:, 0]], 1))
        V = np.stack([prof[:, 0, None] * np.cos(an), prof[:, 0, None] * np.sin(an), np.repeat(prof[:, 1, None], boki + 1, 1)], -1); N = np.stack([n2[:, 0, None] * np.cos(an), n2[:, 0, None] * np.sin(an), np.repeat(n2[:, 1, None], boki + 1, 1)], -1)
        if R is not None: V = V @ R.T; N = N @ R.T
        T = self.kafel.get(mat, 1.0); ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]); UV = np.stack(np.broadcast_arrays(an[None] / (2 * math.pi) * max(1, round(2 * math.pi * prof[:, 0].max() / T)), ln[:, None] / T), -1)
        i = np.arange(len(prof) * (boki + 1)).reshape(len(prof), -1); self._put(mat, V + np.array(c, float), N, UV, np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4))

    def pliki(self, mats, coll=None):
        """Tworzy obiekty Blendera."""
        coll = coll or bpy.context.scene.collection; tot = 0
        for (st, m), b in self.d.items():
            V, N, UV, F = (np.concatenate(b[k]) for k in ('V', 'N', 'UV', 'F')); tri = F[:, 2] == F[:, 3]; T = np.concatenate([F[:, [0, 1, 2]], F[~tri][:, [0, 2, 3]]])
            a = V[T[:, 1]] - V[T[:, 0]]; c = V[T[:, 2]] - V[T[:, 0]]; T = T[np.linalg.norm(np.cross(a, c), axis=1) > 1e-10]; tot += len(T)
            me = bpy.data.meshes.new(f'{st}_{m}'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(T.size); me.loops.foreach_set('vertex_index', T.ravel().astype(np.int32))
            me.polygons.add(len(T)); me.polygons.foreach_set('loop_start', np.arange(0, T.size, 3)); me.uv_layers.new(name='UVMap').data.foreach_set('uv', UV[T.ravel()].ravel()); me.polygons.foreach_set('use_smooth', np.ones(len(T), bool))
            me.update(); me.normals_split_custom_set(nrm(N)[T.ravel()].tolist()); me.materials.append(mats(m)); ob = bpy.data.objects.new(f'{st}_{m}', me); coll.objects.link(ob)
        return tot


def fbm1(x, seed, base=1.0, okt=4):
    """Gładki szum 1D/ND po współrzędnej skalarnej (interpolacja kosinusowa)."""
    x = np.asarray(x, float); s = np.zeros_like(x); a = 1.0; t = 0
    for k in range(okt):
        q = x * base * 2 ** k + 17.3 * k; i = np.floor(q).astype(int); f = q - i; f = f * f * (3 - 2 * f)
        h = lambda n: np.modf(np.sin((n + seed * 57.31 + k * 13.1) * 127.1) * 43758.5453)[0]
        s += a * (np.abs(h(i)) * (1 - f) + np.abs(h(i + 1)) * f); t += a; a *= .5
    return s / t - .5


def szum2(x, y, seed=0, base=1.0, okt=4):
    x, y = np.asarray(x, float), np.asarray(y, float); s = np.zeros(np.broadcast(x, y).shape); a = 1.0; t = 0
    for k in range(okt):
        X, Y = x * base * 2 ** k + 5.2 * k, y * base * 2 ** k + 1.7 * k; i, j = np.floor(X).astype(int), np.floor(Y).astype(int); f, g = X - i, Y - j; f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
        h = lambda a_, b_: np.abs(np.modf(np.sin(a_ * 127.1 + b_ * 311.7 + seed * 74.7 + k * 19.19) * 43758.5453)[0])
        s += a * ((h(i, j) * (1 - f) + h(i + 1, j) * f) * (1 - g) + (h(i, j + 1) * (1 - f) + h(i + 1, j + 1) * f) * g); t += a; a *= .5
    return s / t - .5


def model(Z, plik, czesc, mat, o, R=np.eye(3), skala=1, dwustr=False):
    """Część pobranego modelu (narzedzia/modele.py): R i skala wokół zera modelu, potem przesunięcie o; dwustr = także odwrócone ściany."""
    d = np.load(os.path.join(ROOT, 'build', 'modele', plik + '.npz')); V, N, U, F = (d[f'{czesc}_{k}'] for k in 'VNUF'); V = V * skala @ np.asarray(R).T + np.array(o, float); N = N / skala @ np.asarray(R).T
    for s in (1, -1)[:1 + dwustr]: Z._put(mat, V, N * s, U, np.concatenate([F[:, ::s], F[:, ::s][:, 2:]], 1))
