"""Kamery pokoju (SfM wnętrza, model 0) w układzie domu. Osie z płaszczyzn (podłoga, ściana płn.), skala i położenie z okna W1 i ściany zach.
Klatki d1–d3 (ściana z obrazem) mają dryf ~0,4 m w Y względem klatek z drzwi: grupa 'p' przesunięta tak, by ściana płn. wypadła w y=7,27."""
import sys; sys.path.insert(0, 'narzedzia/sfm')
from uklad import *
AX = np.stack([[.992, -.001, .125], [-.125, .083, .989], [-.011, -.997, .082]]); AX = np.linalg.svd(AX)[0] @ np.linalg.svd(AX)[2]; S = .44
def model(grupa):
    m = Model('build/sfm/wnetrze/m/0'); o = np.array([.18 + 4.03 * S, 5.47 - .88 * S if grupa == 'd' else 7.27 - 6.13 * S, .07 + 3.88 * S]); m.A = AX.T; m.s = S; m.b = -AX.T @ o / S; return m
if __name__ == '__main__':
    M = {g: model(g) for g in 'dp'}
    for l in open(sys.argv[1]) if len(sys.argv) > 1 else sys.stdin:
        t = l.split()
        if len(t) < 5: continue
        g, f, ax, v = t[:4]; m = M[g]; n = np.eye(3)['xyz'.index(ax)]
        if f + '.jpg' not in m.im: print('brak', f); continue
        print(f, f'{ax}={v}', '|', '  '.join(f"{k.split(':')[0]}:{m.plane(f + '.jpg', [float(a) for a in k.split(':')[1].split(',')], n, float(v)).round(2).tolist()}" for k in t[4:]), '| kam', (-m.cam(f + '.jpg')[0].T @ m.cam(f + '.jpg')[1]).round(2))
