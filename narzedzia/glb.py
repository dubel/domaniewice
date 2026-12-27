"""Odczyt pobranych plików .glb bez Blendera: siatki jako tablice numpy i osadzone obrazy."""
import json, os, struct
import cv2
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); SRC = os.path.join(ROOT, 'build', 'modele')


class Glb:
    def __init__(self, plik):
        self.b = open(os.path.join(SRC, plik), 'rb').read(); n = struct.unpack('<I', self.b[12:16])[0]; self.j = json.loads(self.b[20:20 + n]); self.o = 28 + n

    def _tab(self, i):
        a = self.j['accessors'][i]; v = self.j['bufferViews'][a['bufferView']]; t = np.dtype({5126: '<f4', 5123: '<u2', 5125: '<u4'}[a['componentType']]); k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]
        w = t.itemsize * k; s = v.get('byteStride') or w; o = self.o + v.get('byteOffset', 0) + a.get('byteOffset', 0); q = np.frombuffer(self.b, np.uint8, s * (a['count'] - 1) + w, o)
        return np.frombuffer(np.lib.stride_tricks.as_strided(q, (a['count'], w), (s, 1)).tobytes(), t).reshape(-1, k)

    def siatki(self, swiat=True):
        """{nazwa węzła: (V, N, UV, F)} w osiach Blendera; swiat=False: bez macierzy węzłów (surowe jednostki)."""
        wy = {}
        def macierz(n):
            if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
            x, y, z, w = n.get('rotation', (0, 0, 0, 1)); M = np.eye(4); M[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(n.get('scale', (1, 1, 1)))
            M[:3, 3] = n.get('translation', (0, 0, 0)); return M
        def idz(i, M):
            n = self.j['nodes'][i]; M = M @ macierz(n)
            if 'mesh' in n:
                for p in self.j['meshes'][n['mesh']]['primitives']:
                    V, N, U, F = (self._tab(k).astype(float) for k in (p['attributes']['POSITION'], p['attributes']['NORMAL'], p['attributes']['TEXCOORD_0'], p['indices'])); F = F.astype(int).reshape(-1, 3)
                    if swiat:
                        A = M[:3, :3]; V = V @ A.T + M[:3, 3]; N = N @ np.linalg.inv(A); V, N = (np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1) for q in (V, N))
                        if np.linalg.det(A) < 0: F = F[:, ::-1]
                    k = n['name'].split('_')[0]; wy[n['name'] if k in wy else k] = (V, N / np.linalg.norm(N, axis=1, keepdims=True).clip(1e-9), np.stack([U[:, 0], 1 - U[:, 1]], 1), F)
            for c in n.get('children', []): idz(c, M)
        for i in self.j['scenes'][self.j.get('scene', 0)]['nodes']: idz(i, np.eye(4))
        return wy

    def obraz(self, i):
        v = self.j['bufferViews'][self.j['images'][i]['bufferView']]; im = cv2.imdecode(np.frombuffer(self.b, np.uint8, v['byteLength'], self.o + v.get('byteOffset', 0)), cv2.IMREAD_UNCHANGED)
        return im
