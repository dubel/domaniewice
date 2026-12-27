"""Wpasowuje model tyłu (t_*) w układ domu przez podobieństwo na wspólnych punktach; zapisuje A,b,s do punkty_tyl.json."""
import sys; sys.path.insert(0, 'narzedzia/sfm')
from uklad import *
P = ROOT / 'narzedzia/sfm/punkty_tyl.json'; j = json.load(open(P)); m = Model(j['model'])
X = {}
for n, o in j['punkty'].items():
    x, e, a = m.triangulate(o); X[n] = x; print(f'{n:4s} błąd px', e.round(1), f'kąt {a:.1f}')
f = Dom(); ant = f.triangulate({'z_a2/t0025.18.jpg': [1081, 238], 'z_b0/t0010.20.jpg': [1318, 443], 'z_a1/t0009.94.jpg': [1488, 104]}); print('ANT front', ant[0].round(2), ant[1].round(1))
T = {'RS': ((2.39, -.09, 4.05), 1), 'RN': ((2.38, 7.8, 3.93), .5), 'ANT': (ant[0], .3), 'KSE': ((2.66, 2.51, 4.55), 1), 'KNE': ((2.66, 2.90, 4.55), 1), 'SSE': ((7.41, .0, -.42), .6)}
from scipy.spatial.transform import Rotation as Rt
S = np.array([X[n] for n in T]); D = np.array([v[0] for v in T.values()]); w = np.array([v[1] for v in T.values()])
def umeyama(S, D, w):
    w = w / w.sum(); ms, md = w @ S, w @ D; C = (D - md).T @ (w[:, None] * (S - ms)); U, s, Vt = np.linalg.svd(C); E = np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))]); R = U @ E @ Vt
    k = (s * np.diag(E)).sum() / (w @ ((S - ms) ** 2).sum(1)); return k, R, md - k * R @ ms
k, R, t = umeyama(S, D, w)
# drobne doprecyzowanie: reprojekcja punktów domu we wszystkich klatkach tyłu
m.A, m.s, m.b = R.T, k, -R.T @ t / k
for n in X: print(n, 'w układzie domu', (k * R @ X[n] + t).round(2), 'cel', np.round(T[n][0], 2) if n in T else '')
j['A'], j['b'], j['s'] = m.A.tolist(), m.b.tolist(), float(m.s); json.dump(j, open(P, 'w'), indent=0)
