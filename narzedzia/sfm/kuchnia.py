"""Kamery kuchni i sieni (SfM wnętrza, model 4) w układzie domu. Skala z wysokości kamery 1,7 m (jak w pokoju) i kafli pieca; położenie ze ściany wsch. (próg) i lica komina. Niepewność ~10%.
Wejście: linie 'klatka oś wartość nazwa:u,v …'."""
import sys; sys.path.insert(0, 'narzedzia/sfm')
from uklad import *
z = nrm(np.array([.112, -.954, -.277]))  # pion: ościeża drzwi do sieni, krawędzie pieca
x = nrm(np.array([.067, -.118, .991]) - .3 * np.array([.945, .124, -.304])); x = nrm(x - z * (x @ z)); y = np.cross(z, x)
_c, _s = np.cos(np.radians(20)), np.sin(np.radians(20)); AX = np.array([[_c, -_s, 0], [_s, _c, 0], [0, 0, 1]]) @ np.stack([x, y, z]); S = .237  # +20°: próg i lico pieca wzdłuż Y
def model(dx=0.0): m = Model('build/sfm/wnetrze/m/4'); C0 = m.ray('e_d0/t0064.44.jpg', (960, 540))[0]; o = np.array([*(np.array([1.40 + dx, 2.12]) - S * (AX @ np.array(C0))[:2]), .14 + 6.7 * S]); m.A = AX.T; m.s = S; m.b = -AX.T @ o / S; return m
if __name__ == '__main__':
    m = model()
    for l in sys.stdin:
        t = l.split()
        if len(t) < 4: continue
        f, ax, v = t[:3]; n = np.eye(3)['xyz'.index(ax)]; print(f, f'{ax}={v}', '|', '  '.join(f"{k.split(':')[0]}:{m.plane(f + '.jpg', [float(a) for a in k.split(':')[1].split(',')], n, float(v)).round(2).tolist()}" for k in t[3:]), '| kam', (-m.cam(f + '.jpg')[0].T @ m.cam(f + '.jpg')[1]).round(2))
