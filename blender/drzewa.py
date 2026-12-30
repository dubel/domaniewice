"""Drzewa: rekurencyjne rozgałęzianie, rurki o malejącej liczbie boków, drobne młode liście (początek maja).

Zwraca siatki numpy (V, N, UV, F) osobno dla kory (pień i konary), gałązek i liści. Bez zależności od Blendera poza add().
"""
import math

import bpy
import numpy as np


def _norm(a):
    return a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-9)


def kepy(g, p, h, w=.006, ile=9):
    """Kępy trawy: z każdego punktu wyrasta kilka pochylonych źdźbeł (dwa zwężane czworokąty) wysokości ok. h. Zwraca wierzchołki, normalne, uv i ściany dla materiału zdzbla."""
    n = len(p) * ile; q = np.repeat(np.asarray(p, float), ile, 0) + np.stack([g.normal(0, .035, n), g.normal(0, .035, n), np.zeros(n)], 1); H = np.repeat(h, ile) * g.uniform(.45, 1.15, n); a = g.uniform(0, 2 * math.pi, n); b = a + g.uniform(-1, 1, n) + math.pi / 2
    s = np.stack([np.cos(a), np.sin(a), 0 * a], 1) * (w * g.uniform(.6, 1.4, n) * (1 + H))[:, None]; d = np.stack([np.cos(b), np.sin(b), 0 * a], 1) * (g.uniform(.15, .75, n) * H)[:, None]; H = np.array([0, 0, 1.]) * H[:, None]
    V = np.stack([q - s, q + s, q + d * .3 + H * .6 - s * .7, q + d * .3 + H * .6 + s * .7, q + d + H - s * .08, q + d + H + s * .08], 1); N = _norm(_norm(np.cross(s, d * .3 + H * .6)) + (0, 0, .9))[:, None].repeat(6, 1); u = np.repeat(g.random(n), 6).reshape(n, 6); v = np.broadcast_to(np.array([0, 0, .6, .6, 1, 1.]) * .96 + .02, (n, 6)); i = np.arange(n * 6).reshape(n, 6)
    return V, N, np.stack([u, v], -1), np.concatenate([i[:, [0, 1, 3, 2]], i[:, [2, 3, 5, 4]]])


class Geo:
    def __init__(self):
        self.V, self.N, self.UV, self.F = [], [], [], []
        self.n = 0

    def tube(self, P, R, sides, vscale=1.0, uoff=0.0, bump=None):
        P = np.asarray(P, float); R = np.asarray(R, float); n = len(P)
        t = _norm(np.gradient(P, axis=0))
        ref = np.array([0.31, 0.95, 0.08]) if abs(t[0][2]) > .8 else np.array([0.05, 0.1, 1.0])
        a = _norm(np.cross(t, ref)); b = np.cross(t, a)
        ang = np.linspace(0, 2 * math.pi, sides + 1)
        c, s = np.cos(ang)[None, :, None], np.sin(ang)[None, :, None]
        nr = a[:, None] * c + b[:, None] * s
        r = R[:, None, None]
        if bump is not None:
            r = r * bump[:, :, None]
        V = P[:, None] + nr * r
        ln = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        circ = max(2 * math.pi * float(R.mean()), .02)
        rep = max(1, round(circ / .9)) if sides > 5 else circ / .9
        uv = np.stack(np.broadcast_arrays(ang[None] / (2 * math.pi) * rep + uoff, ln[:, None] * vscale), -1)
        i = np.arange(n * (sides + 1)).reshape(n, sides + 1) + self.n
        F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
        self.V.append(V.reshape(-1, 3)); self.N.append(nr.repeat(1, 0).reshape(-1, 3)); self.UV.append(uv.reshape(-1, 2)); self.F.append(F)
        self.n += n * (sides + 1)

    def quads(self, C, U, W, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
        """Karty: środek dołu C, półszerokość U, wysokość W (tablice nx3)."""
        C, U, W = (np.asarray(x, float) for x in (C, U, W)); n = len(C)
        V = np.stack([C - U, C + U, C + U + W, C - U + W], 1); N = _norm(np.cross(U, W))[:, None].repeat(4, 1)
        self.V.append(V.reshape(-1, 3)); self.N.append(N.reshape(-1, 3)); self.UV.append(np.tile(np.array(uv, float), (n, 1)))
        self.F.append(np.arange(n * 4).reshape(n, 4) + self.n); self.n += n * 4

    def add(self, name, material, collection):
        if not self.n:
            return None
        V, F, UV, N = np.concatenate(self.V), np.concatenate(self.F), np.concatenate(self.UV), np.concatenate(self.N)
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel())
        me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel())
        me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', UV[F.ravel()].ravel())
        me.update(); me.validate()
        me.normals_split_custom_set_from_vertices(_norm(N).tolist())
        me.materials.append(material)
        ob = bpy.data.objects.new(name, me); collection.objects.link(ob); ob['uv_gotowe'] = True
        return ob


# poziomy: (liczba, długość wzgl. rodzica, kąt°, grawitacja, segmenty, boki); drobniejsze gałązki i liście są na kartach
# karta: (kwadrat atlasu 'galazki': 0 lipa, 1 klon, 2 śliwa w kwiecie, 3 krzew; długość karty w m; ile na końcowej gałęzi)
GATUNKI = {
    'lipa': dict(h=19.0, r=.50, start=.24, lean=.02, wob=.05, poz=[(15, .55, 52, .25, 10, 7), (9, .50, 46, .0, 6, 4), (8, .50, 42, -.25, 4, 3)], karta=(0, 1.15, 3)),
    'klon': dict(h=12.0, r=.42, start=.16, lean=.05, wob=.07, poz=[(9, .62, 48, .30, 9, 7), (8, .50, 48, .05, 6, 4), (7, .50, 45, -.10, 4, 3)], karta=(1, .95, 3)),
    'jablon': dict(h=3.4, r=.13, start=.38, lean=.2, wob=.16, poz=[(9, .95, 72, -.10, 9, 6), (10, .5, 55, .05, 6, 4)], karta=(3, .62, 4)),
    'sliwa': dict(h=3.6, r=.10, start=.26, lean=.12, wob=.13, poz=[(9, .85, 55, .10, 8, 6), (9, .5, 50, .05, 5, 4)], karta=(2, .72, 5)),
    'krzak': dict(h=1.6, r=.02, start=.05, lean=.2, wob=.12, poz=[(16, .8, 38, .1, 6, 3), (4, .5, 40, .1, 3, 3)], karta=(3, .55, 2)),
}


def drzewo(kind, seed, base=(0, 0, 0), skala=1.0, r=None, h=None, lean=None, gest=1.0, blizniak=None, podstawa=1.0, min_z=0.0):
    K = dict(GATUNKI[kind]); g = np.random.default_rng(seed); pien, gal, lisc = Geo(), Geo(), Geo()
    H = (h or K['h']) * skala; R0 = (r or K['r']) * skala; base = np.array(base, float)
    kierunek = np.array([*(lean if lean is not None else g.normal(0, K['lean'], 2)), 1.0])
    LP, LD = [], []

    def grow(p, d, L, rad, lev, grav, n, wob):
        P = [np.array(p, float)]; d = _norm(np.array(d, float)); st = L / n
        for i in range(n):
            d = _norm(d + g.normal(0, wob, 3) + np.array([0, 0, grav * .22])); P.append(P[-1] + d * st)
        t = np.linspace(0, 1, n + 1); rr = rad * (1 - t * .82) if lev else rad * ((1 - t) ** .75 * .92 + .08)
        return np.array(P), np.maximum(rr, .0022 * skala)

    def dzieci(P, R, lev, L):
        if lev >= len(K['poz']): return
        cnt, lr, ang, grav, n, sides = K['poz'][lev]; k = len(P) - 1; st = K['start'] if lev == 0 else .18
        cnt = max(2, int(round(cnt * (gest if lev else 1) * g.uniform(.85, 1.15)))); az = g.uniform(0, 6.28)
        for q in range(cnt):
            t = st + (1 - st) * (q + g.uniform(.1, .9)) / cnt; i = min(int(t * k), k - 1); f = t * k - i; p = P[i] * (1 - f) + P[i + 1] * f
            d = _norm(P[i + 1] - P[i]); az += 2.4 + g.normal(0, .35); u = _norm(np.cross(d, (.3, .5, .8))); v = np.cross(d, u); a = math.radians(ang * g.uniform(.7, 1.25))
            dd = d * math.cos(a) + (u * math.cos(az) + v * math.sin(az)) * math.sin(a)
            l = L * lr * (1.15 - .55 * t) * g.uniform(.7, 1.25); rad = np.interp(t, np.linspace(0, 1, k + 1), R) * g.uniform(.45, .65); rad = min(rad, l * .028 + .004)
            P2, R2 = grow(p, dd, l, rad, lev + 1, grav, n, .07 + .045 * lev)
            if P2[-1][2] < base[2] + min_z: continue
            (pien if lev == 0 else gal).tube(P2, R2, sides, 1.0, g.uniform(0, 3)); dzieci(P2, R2, lev + 1, l)
            if lev >= len(K['poz']) - 2:
                m = K['karta'][2] if lev == len(K['poz']) - 1 else 1
                for e in range(m):      # pierwsza karta przedłuża gałąź, reszta odchodzi na boki
                    j = len(P2) - 1 if e == 0 else int(g.integers(max(1, len(P2) // 3), len(P2))); LP.append(P2[j]); LD.append(_norm(_norm(P2[j] - P2[j - 1]) + g.normal(0, .12 if e == 0 else .55, 3) + (0, 0, -.12)))

    def trzon(b, kier, HH, RR, seg):
        T, Q = grow(b - np.array([0, 0, .25]), kier, HH, RR, 0, .35, seg, K['wob']); t = np.linspace(0, 1, seg + 1)
        s = 20 if RR > .2 else 9; an = np.linspace(0, 2 * math.pi, s + 1)
        # zagęszczony pień: nabiegi korzeniowe i nierówny przekrój
        m = seg * 6; tt = np.linspace(0, 1, m + 1); T2 = np.stack([np.interp(tt, t, T[:, k]) for k in range(3)], 1); T2 = np.stack([np.convolve(np.pad(T2[:, k], 4, mode='edge'), np.ones(9) / 9, 'valid') for k in range(3)], 1); T2[0] = T[0]
        Q2 = np.interp(tt, t, Q); z = tt * HH
        nab = podstawa * .75 * np.exp(-z / (RR * 1.6)); fal = sum(np.sin(an * k + g.uniform(0, 6.28)) * w for k, w in ((3, .06), (5, .045), (2, .05)))
        kor = np.maximum(0, np.sin(an * 5 + g.uniform(0, 6.28))) ** 1.5
        B = 1 + fal[None] * 1.0 + nab[:, None] * (.45 + .9 * kor[None]) + g.normal(0, .012, (m + 1, s + 1)); B[:, -1] = B[:, 0]
        pien.tube(T2, Q2, s, 1.0, 0, B); dzieci(T, Q, 0, HH)
    seg = 16 if H > 6 else 8; trzon(base, kierunek, H, R0, seg)
    if blizniak is not None:   # drugi pień zrośnięty u podstawy: (dx, dy, pochylenie x, y, skala)
        dx, dy, lx, ly, sk = blizniak; trzon(base + (dx, dy, 0), np.array([lx, ly, 1.0]), H * sk, R0 * sk, seg)
    if LP:
        kw, dl, _ = K['karta']; u0, v1 = .5 * (kw % 2), 1 - .5 * (kw // 2); LP, LD = np.array(LP), _norm(np.array(LD)); s = dl * skala ** .5 * g.uniform(.65, 1.25, (len(LP), 1)); U = _norm(np.cross(LD, g.normal(0, 1, LD.shape))) * g.choice([-1, 1], (len(LP), 1))
        lisc.quads(LP - LD * s * .02, U * s * .5, LD * s, uv=((u0, v1), (u0 + .5, v1), (u0 + .5, v1 - .5), (u0, v1 - .5)))
        # normalne na zewnątrz korony: karta oświetlona jak kawałek bryły, nie jak kartka
        c = np.array([*LP[:, :2].mean(0), np.percentile(LP[:, 2], 30)]); V = lisc.V[-1]; lisc.N[-1] = _norm(_norm(V - c) + (0, 0, .5))
    return pien, gal, lisc
