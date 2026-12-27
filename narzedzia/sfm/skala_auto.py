"""Skala sceny z samochodu: sztywny Renault Thalia (dane fabryczne) dopasowany do punktów w 4 klatkach; niewiadome: x, y, kurs, z, skala."""
import sys; sys.path.insert(0, 'narzedzia/sfm')
from uklad import *
d = Dom(); s0 = d.s
# układ auta: +a do przodu od osi tylnej, +l w lewo, z w górę od gruntu
AUTO = {'PL': (-.93, .26, .40), 'PR': (-.93, -.26, .40), 'LL': (-.80, .800, .80), 'LR': (-.80, -.800, .80), 'KT': (0, .755, .29), 'KP': (2.472, .755, .29)}
W = {'PL': 1, 'PR': 1, 'LL': .7, 'LR': .7, 'KT': .8, 'KP': .8}


def pts(p):
    x, y, th, z, s = p; c, q = np.cos(th), np.sin(th)
    return {n: np.array([x + (a * c - l * q) * s, y + (a * q + l * c) * s, z + h * s]) for n, (a, l, h) in AUTO.items()}


def res(p, ret=False):
    P = pts(p); r = []
    for n in AUTO:
        for f, uv in d.obs[n].items(): r.append((d.project(f, P[n])[0][0] - uv) * W[n])
    return np.concatenate(r)


best = None
for th in np.radians([-60, -30, 0, 30, 60]):
    r = least_squares(res, [7.5, -1.5, th, -.3, 1.0], loss='soft_l1', f_scale=5)
    if best is None or r.cost < best.cost: best = r
J = best.jac; cov = np.linalg.inv(J.T @ J) * (res(best.x) ** 2).mean()
print('x,y,kurs°,z,s', best.x.round(3), np.degrees(best.x[2]).round(1), 'błąd rms px', np.sqrt((res(best.x) ** 2).mean()).round(1))
print('1 m rzeczywisty =', best.x[4].round(3), 'm robocze ±', np.sqrt(cov[4, 4]).round(3), '→ skala =', round(s0 / best.x[4], 4))
print('front (CSW–CNW) =', round(7.601 / best.x[4], 2), 'm; okna szer.', round(1.07 / best.x[4], 2))
