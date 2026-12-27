"""Deskowanie ścian: osobne deski z wypaczeniem i szczelinami + łątki (słupki konstrukcji sumikowo-łątkowej).

UV desek: każda deska dostaje jeden pas (deskę) z tekstury `deski` (Poly Haven weathered_brown_planks: 13 desek
w pionie, okres 157,6 px, pierwsza granica ~80 px od góry), długość: 1 jednostka UV = TILE m.
"""
import math
import random

import bmesh
from mathutils import Vector

ROWS = 13
ROW0, ROWP = 80.0, 157.6
TILE = 1.7


def row_v(k, margin=10.0):
    top = ROW0 + ROWP * (k % ROWS) + margin
    bot = ROW0 + ROWP * (k % ROWS + 1) - margin
    return 1.0 - (bot % 2048) / 2048.0, 1.0 - (top % 2048) / 2048.0


def add_board(bm, uvl, O, U, V, N, u0, u1, v0, v1, w0, w1, rnd, tilt=0.0, twist=0.0, kind='h'):
    """Deska jako prostopadłościan w układzie (U wzdłuż, V w poprzek, N na zewnątrz).
    tilt: obrót wokół osi deski (dolna krawędź odstaje), twist: opadanie końca (ugięcie)."""
    length = u1 - u0
    corners = []
    for (uu, vv, ww) in ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)):
        u = u0 + uu * length
        v = v0 + vv * (v1 - v0)
        w = w0 + ww * (w1 - w0)
        # wypaczenie: dolna krawędź odstaje o tilt*(wysokość), koniec deski opada o twist
        w += tilt * (1 - vv) * (v1 - v0)
        v += twist * uu
        corners.append(O + U * u + V * v + N * w)
    vs = [bm.verts.new(c) for c in corners]
    faces = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
    k = rnd.randrange(ROWS)
    va, vb = row_v(k)
    off = rnd.random() * 3.0
    flip = rnd.random() < 0.5
    for fi in faces:
        f = bm.faces.new([vs[i] for i in fi])
        for loop, vi in zip(f.loops, fi):
            uu = (0, 1, 1, 0, 0, 1, 1, 0)[vi]
            vv = (0, 0, 1, 1, 0, 0, 1, 1)[vi]
            if flip: uu = 1 - uu
            loop[uvl].uv = (off + uu * length / TILE, va + vv * (vb - va))
    return vs


def deskowanie(bm, uvl, O, U, V, N, span_u, span_v, holes=(), posts=(), seed=1, w=(0.0, 0.028),
               h_range=(0.13, 0.23), gap=(0.004, 0.012), vertical=False, post_w=(0.0, 0.04), clip=None):
    """Deskuje prostokąt span_u × span_v z otworami (u0,u1,v0,v1) i łątkami [(u0,u1)].
    vertical=True: deski pionowe (szczyt), wtedy U to oś pozioma, deski idą wzdłuż V.
    clip(u, v) -> górna granica v dla danego u (trójkąt szczytu)."""
    rnd = random.Random(seed)
    # łątki
    for (a, b) in posts:
        top = span_v[1]
        add_board(bm, uvl, O, V, U, N, span_v[0], top, a, b, post_w[0], post_w[1], rnd)
    # przedziały między łątkami
    cuts = sorted([span_u[0], span_u[1]] + [x for p in posts for x in p])
    segs = []
    pp = sorted(posts)
    edges = [span_u[0]] + [x for p in pp for x in p] + [span_u[1]]
    for i in range(0, len(edges) - 1, 2):
        if edges[i + 1] - edges[i] > 0.02:
            segs.append((edges[i], edges[i + 1]))
    if vertical:
        u = span_u[0]
        while u < span_u[1] - 0.02:
            wd = rnd.uniform(*h_range)
            u1 = min(u + wd, span_u[1])
            top = clip(0.5 * (u + u1)) if clip else span_v[1]
            if top > span_v[0] + 0.05:
                add_board(bm, uvl, O + U * 0, V, U, N, span_v[0], top, u, u1 - rnd.uniform(*gap), w[0], w[1] - rnd.uniform(0, 0.006),
                          rnd, tilt=rnd.uniform(-0.01, 0.03))
            u = u1
        # listwy kryjące szczeliny
        return
    v = span_v[0]
    while v < span_v[1] - 0.02:
        hh = rnd.uniform(*h_range)
        v1 = min(v + hh, span_v[1])
        g = rnd.uniform(*gap)
        for (a, b) in segs:
            # podziel deskę na kawałki omijające otwory
            parts = [(a, b)]
            for (h0, h1, k0, k1) in holes:
                if v1 - g <= k0 or v >= k1:
                    continue
                np_ = []
                for (p0, p1) in parts:
                    if h1 <= p0 or h0 >= p1:
                        np_.append((p0, p1)); continue
                    if h0 > p0: np_.append((p0, h0))
                    if h1 < p1: np_.append((h1, p1))
                parts = np_
            for (p0, p1) in parts:
                if p1 - p0 < 0.03:
                    continue
                tilt = rnd.uniform(-0.02, 0.06) if rnd.random() < 0.5 else rnd.uniform(-0.01, 0.015)
                twist = rnd.uniform(-0.006, 0.006)
                add_board(bm, uvl, O, U, V, N, p0, p1, v, v1 - g, w[0], w[1] - rnd.uniform(0, 0.008), rnd, tilt, twist)
        v = v1
