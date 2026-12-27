"""Skala i orientacja z pni drzew z LiDAR-u (geo/punkty.csv). Pień = pionowa oś: przecięcie promieni w rzucie poziomym."""
import sys; sys.path.insert(0, 'narzedzia/sfm')
from uklad import *
d = Dom()
O = {'A': {'z_a2/t0027.70': (489, 895), 'z_a3/t0078.68': (1024, 895), 'z_b0/t0022.96': (1275, 410), 'z_a3/t0081.52': (1120, 559), 'z_a3/t0080.04': (1124, 410)},
     'B': {'z_a3/t0078.68': (215, 895), 'z_b0/t0022.96': (592, 410), 'z_a3/t0080.04': (249, 410)},
     'D': {'z_a3/t0069.64': (678, 529), 'z_a2/t0023.62': (1601, 596), 'z_a0/t0003.22': (497, 410), 'z_a2/t0025.18': (1446, 335), 'z_b0/t0007.08': (890, 149)}}
G = {'A': (36.1, 41.0), 'B': (37.0, 38.4), 'D': (38.4, 62.0)}
X = {}
for n, o in O.items():
    A = np.zeros((2, 2)); b = np.zeros(2); L = []
    for f, uv in o.items():
        C, r = d.ray(f + '.jpg', uv); u = r[:2] / np.linalg.norm(r[:2]); M = np.eye(2) - np.outer(u, u); A += M; b += M @ C[:2]; L.append((C[:2], u))
    X[n] = np.linalg.solve(A, b); print(n, X[n].round(2), 'odchyłki', [round(float((X[n] - C) @ np.array([-u[1], u[0]])), 2) for C, u in L])
for a, b in (('A', 'B'), ('A', 'D'), ('B', 'D')):
    r, g = np.linalg.norm(X[a] - X[b]), np.linalg.norm(np.subtract(G[a], G[b])); print(a, b, 'robocze', r.round(2), 'LiDAR', g.round(2), '→ skala', round(d.s * g / r, 3), '→ front', round(7.601 * g / r, 2))
