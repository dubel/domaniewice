"""Bezlistne, wiszące pnącza (przekwitłe winobluszcze/powojniki) na froncie i szczycie płd., z narzutem na dach.

Pędy to rurki o przekroju trójkątnym (3 wierzchołki), grubość 2–9 mm, zwisają spod okapu i znad szczytu,
meandrują, rozgałęziają się. Gęstość według kadrów: szczyt płd. cały, front gęsto od narożnika płd.-zach. do okna
środkowego, rzadko nad oknem płn.; na dachu mata pędów przy narożniku płd.-zach.
"""
import math
import random

import bpy
import numpy as np


def _tube(path, r0, r1, sides=3):
    """path: (n,3) → wierzchołki i ściany rurki."""
    n = len(path)
    t = np.gradient(path, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    up = np.array([1.0, 0.3, 0.2])
    a = np.cross(t, up); a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-9
    b = np.cross(t, a)
    rad = np.linspace(r0, r1, n)[:, None]
    verts = []
    for s in range(sides):
        ang = 2 * math.pi * s / sides
        verts.append(path + rad * (np.cos(ang) * a + np.sin(ang) * b))
    V = np.stack(verts, 1).reshape(-1, 3)
    F = []
    for i in range(n - 1):
        for s in range(sides):
            s2 = (s + 1) % sides
            F.append((i * sides + s, i * sides + s2, (i + 1) * sides + s2, (i + 1) * sides + s))
    return V, F


class Vines:
    def __init__(self, seed=5):
        self.rnd = random.Random(seed)
        self.np = np.random.default_rng(seed)
        self.V, self.F, self.UV = [], [], []
        self.nv = 0

    def add(self, path, r0, r1):
        V, F = _tube(np.asarray(path, float), r0, r1)
        self.V.append(V)
        self.F += [tuple(i + self.nv for i in f) for f in F]
        self.nv += len(V)

    def hang(self, p0, out, along, length, wall_dist, ground, depth=0):
        """Pęd od p0 w dół. out: wektor od ściany (jednostkowy), along: wzdłuż ściany."""
        rnd = self.rnd
        seg = 0.07
        n = max(3, int(length / seg))
        pts = []
        p = np.array(p0, float)
        ph = rnd.uniform(0, 6.28)
        freq = rnd.uniform(1.5, 4.0)
        amp = rnd.uniform(0.02, 0.10)
        drift = rnd.uniform(-0.15, 0.15)
        d0 = wall_dist
        for i in range(n):
            z = p0[2] - i * seg
            if z < ground + 0.02:
                break
            s = i * seg
            lat = amp * math.sin(ph + s * freq * 6.28) + drift * s + 0.02 * rnd.uniform(-1, 1)
            dist = d0 + 0.03 * math.sin(ph * 1.7 + s * 3.0) + rnd.uniform(-0.005, 0.005)
            dist = max(0.008, dist)
            q = np.array([p0[0], p0[1], z]) + along * lat + out * dist
            pts.append(q)
        if len(pts) < 3:
            return
        r0 = rnd.uniform(0.003, 0.0075) * (0.6 if depth else 1.0)
        self.add(pts, r0, r0 * 0.45)
        # rozgałęzienia
        if depth < 2:
            for _ in range(rnd.randint(0, 3 - depth)):
                k = rnd.randrange(1, len(pts) - 1)
                self.hang(pts[k], out, along, length * rnd.uniform(0.25, 0.6), max(0.01, wall_dist + rnd.uniform(-0.02, 0.05)),
                          ground, depth + 1)

    def creep(self, p0, dirs, length, surf):
        """Pęd leżący na powierzchni (dach): surf(x,y) -> z."""
        rnd = self.rnd
        seg = 0.08
        pts = []
        x, y = p0
        ang = math.atan2(dirs[1], dirs[0])
        for i in range(int(length / seg)):
            ang += rnd.uniform(-0.35, 0.35)
            x += math.cos(ang) * seg; y += math.sin(ang) * seg
            pts.append((x, y, surf(x, y) + 0.012 + 0.01 * rnd.random()))
        if len(pts) > 3:
            r = rnd.uniform(0.002, 0.004)
            self.add(pts, r, r * 0.5)

    def object(self, name, material, collection):
        V = np.concatenate(self.V)
        me = bpy.data.meshes.new(name)
        me.from_pydata(V.tolist(), [], self.F)
        me.update()
        me.materials.append(material)
        ob = bpy.data.objects.new(name, me)
        collection.objects.link(ob)
        ob['uv_gotowe'] = True
        print(f'pnącza: {len(self.V)} pędów, {len(self.F) * 2} trójkątów')
        return ob


def cards(W, mat, coll):
    """Karty z alfą (kurtyna pędów) w dwóch warstwach przed frontem i szczytem płd."""
    L, D, g = W.L, W.D, W.GRUNT
    V, F, UV = [], [], []

    def quad(p0, p1, p2, p3, uv):
        i = len(V)
        V.extend([p0, p1, p2, p3]); F.append((i, i + 1, i + 2, i + 3)); UV.extend(uv)
    rnd = random.Random(3)
    # front: od y=-0,1 do y=4,4 (gęsto), pasy po 0,6 m z losowym przesunięciem UV
    for layer, (xo, y0, y1, zt) in enumerate(((-0.05, -0.12, 4.3, W.OKAP - 0.02), (-0.13, -0.15, 3.9, W.OKAP + 0.02),
                                             (-0.20, -0.2, 2.6, W.OKAP + 0.03))):
        y = y0
        while y < y1:
            w = rnd.uniform(0.45, 0.8)
            yb = min(y + w, y1)
            h = rnd.uniform(1.4, 2.2) if layer else (zt - 0.25)
            zb = max(g + 0.05, zt - h)
            u0 = rnd.uniform(0, 5)
            x = xo + rnd.uniform(-0.02, 0.02)
            quad((x, y, zb), (x, yb, zb), (x, yb, zt), (x, y, zt),
                 [(u0, 1 - (zt - zb) / 2.0), (u0 + (yb - y), 1 - (zt - zb) / 2.0), (u0 + (yb - y), 1), (u0, 1)])
            if yb >= y1:
                break
            y = yb - 0.08
    # szczyt płd.: pasy pionowe od krawędzi dachu w dół
    xr = D / 2
    s = (W.KALENICA - W.OKAP) / (xr + W.WYS_OKAPU)
    for layer, yo in enumerate((-0.05, -0.13)):
        x = -W.WYS_OKAPU
        while x < D + 0.1:
            w = rnd.uniform(0.35, 0.6)
            xb = min(x + w, D + 0.15)
            zt0 = W.KALENICA - abs(x - xr) * s - 0.04
            zt1 = W.KALENICA - abs(xb - xr) * s - 0.04
            zb = max(g + 0.05, min(zt0, zt1) - rnd.uniform(1.6, 3.0))
            u0 = rnd.uniform(0, 5)
            y = yo + rnd.uniform(-0.02, 0.02)
            vb = 1 - (max(zt0, zt1) - zb) / 2.2
            quad((x, y, zb), (xb, y, zb), (xb, y, zt1), (x, y, zt0),
                 [(u0, vb), (u0 + (xb - x), vb), (u0 + (xb - x), 1 - (max(zt0, zt1) - zt1) / 2.2), (u0, 1 - (max(zt0, zt1) - zt0) / 2.2)])
            if xb >= D + 0.15:
                break
            x = xb - 0.06
    me = bpy.data.meshes.new('pnacza_karty')
    me.from_pydata(V, [], F)
    uvl = me.uv_layers.new(name='UVMap')
    for i, l in enumerate(me.loops):
        uvl.data[i].uv = UV[l.vertex_index]
    me.materials.append(mat)
    ob = bpy.data.objects.new('pnacza_karty', me)
    coll.objects.link(ob)
    ob['uv_gotowe'] = True
    return ob


def build(W, mat, coll, roof_top):
    v = Vines(17)
    rnd = v.rnd
    L, D = W.L, W.D
    X, Y = np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
    g = W.GRUNT
    eave_x = -W.WYS_OKAPU + 0.12
    # front: gęstość od narożnika płd. (y=0) do ~y=4,2, potem rzadko
    def dens_front(y):
        if y < 0.0: return 1.3
        if y < 3.9: return 1.0
        if y < 4.6: return 0.45
        return 0.10
    y = -0.15
    while y < L:
        if rnd.random() < dens_front(y):
            length = rnd.uniform(0.9, 2.6) if y < 4 else rnd.uniform(0.4, 1.6)
            v.hang((rnd.uniform(-0.1, 0.0), y, W.OKAP + rnd.uniform(-0.05, 0.05)), -X, Y, length,
                   rnd.uniform(0.03, 0.18), g)
        y += 0.035
    # wiązki spod okapu (gęste kurtyny)
    for _ in range(140):
        y0 = rnd.uniform(-0.2, 3.9)
        v.hang((rnd.uniform(-0.25, -0.05), y0, W.OKAP + 0.02), -X, Y, rnd.uniform(0.3, 1.2), rnd.uniform(0.1, 0.3), g)
    # szczyt płd.: zwisają spod krawędzi dachu (połacie) i ze ściany
    def roof_edge_z(x):
        xr = D / 2
        s = (W.KALENICA - W.OKAP) / (xr + W.WYS_OKAPU)
        return W.KALENICA - abs(x - xr) * s
    x = -W.WYS_OKAPU
    while x < D + 0.15:
        for _ in range(2):
            ztop = roof_edge_z(x) - 0.05
            length = rnd.uniform(1.2, ztop - g)
            v.hang((x + rnd.uniform(-0.03, 0.03), rnd.uniform(-0.1, 0.0), ztop), -Y, X, length, rnd.uniform(0.03, 0.2), g)
        x += 0.03
    # dach: mata pędów od narożnika płd.-zach. w górę połaci frontowej
    def surf(x, y):
        return roof_top(x, y)
    for _ in range(260):
        p0 = (rnd.uniform(-0.3, 0.6), rnd.uniform(-0.1, 3.6))
        v.creep(p0, (rnd.uniform(0.3, 1.0), rnd.uniform(-0.6, 0.8)), rnd.uniform(0.6, 2.2), surf)
    for _ in range(80):
        p0 = (rnd.uniform(0.0, 1.8), rnd.uniform(-0.1, 0.5))
        v.creep(p0, (rnd.uniform(-0.2, 0.6), rnd.uniform(0.2, 1.0)), rnd.uniform(0.6, 1.8), surf)
    return v.object('pnacza', mat, coll)
