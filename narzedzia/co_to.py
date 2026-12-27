"""Co widać w danym pikselu odtworzonej kamery (1920x1080): materiał, punkt trafienia, odległość. co_to.py kamera u,v [u,v ...]"""
import json, os, sys
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); K = json.load(open(ROOT + '/build/kamery.json')); G = json.load(open(ROOT + '/build/dom/dom.gltf')); D = ROOT + '/build/dom/'; B = [np.fromfile(D + b['uri'], np.uint8) for b in G['buffers']]


def acc(i):
    a = G['accessors'][i]; v = G['bufferViews'][a['bufferView']]; t = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a['componentType']]; n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]
    return np.frombuffer(B[v['buffer']], t, a['count'] * n, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, n)


def promien(n, u, v):
    c = K[n]; F, U = np.array(c['przod']), np.array(c['gora']); R = np.cross(F, U); x0 = x = (u - 960) / c['f']; y0 = y = (v - 540) / c['f']
    for _ in range(5): q = 1 + c['k'] * (x * x + y * y); x, y = x0 / q, y0 / q
    d = F + R * x - U * y; return np.array(c['poz']), d / np.linalg.norm(d)


T = [(G['materials'][p['material']]['name'], acc(p['attributes']['POSITION'])[acc(p['indices']).ravel()].reshape(-1, 3, 3)[:, :, [0, 2, 1]] * (1, -1, 1)) for m in G['meshes'] for p in m['primitives']]
for s in sys.argv[2:]:
    o, d = promien(sys.argv[1], *map(float, s.split(','))); H = []
    for n, t in T:
        a, e, f = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]; h = np.cross(d, f); q = (e * h).sum(1); q = np.where(np.abs(q) < 1e-12, 1e-12, q); r = o - a; u = (r * h).sum(1) / q; w = np.cross(r, e); v = (w @ d) / q; z = (f * w).sum(1) / q; k = np.where((u >= 0) & (v >= 0) & (u + v <= 1) & (z > .01))[0]; H += [(z[i], n) for i in k]
    print(s, [(n, (o + d * z).round(2).tolist(), round(float(z), 2)) for z, n in sorted(H)[:4]])
