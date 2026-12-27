"""Wymiary i powierzchnie domu [m] w układzie domu (numpy, bez Blendera). Źródło: SfM + ortofoto (narzedzia/sfm), skala: docs/ZALOZENIA.md.

Początek: narożnik płd.-zach. ściany na dole podwaliny. Front x=0, szczyt płd. y=0, +Z góra.
"""
import numpy as np

L, D = 7.45, 4.60            # front, szerokość szczytu (część mieszkalna)
XA = 7.40                    # lico ściany tylnej przybudówki (sień, komórka, obora)
T = 0.16                     # grubość ścian zewnętrznych
Y_SIEN, Y_KOM = 2.75, 4.00   # sień | komórka | obora
XK, YK0, YK1 = 2.40, -0.12, 7.82   # kalenica; zasięg dachu wzdłuż Y
PODLOGA, PODLOGA_SIEN = 0.14, -0.22
SUFIT = 2.38
Y_DZ, T_DZ = 2.98, 0.12      # oś i grubość ściany kuchnia | pokój
WN = dict(x0=T + .02, x1=D - T - .02, yk0=T + .02, yk1=Y_DZ - T_DZ / 2, yp0=Y_DZ + T_DZ / 2, yp1=L - T - .02)   # wnętrza w świetle ścian


def grunt(x, y):
    """Wysokość terenu: przy froncie −0,22…−0,30, z tyłu −0,45; dalej prawie płasko."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    g = -.22 - .012 * np.clip(y, -8, 14) - .035 * np.clip(x, 0, 7.4) + .0 * x
    # wzniesienie przy drzewach od płn.-zach. (ziemia przy pniach)
    g = g + .10 * np.exp(-(((x + 4.2) / 2.6) ** 2 + ((y - 6.8) / 2.4) ** 2)) - .02 * np.clip(-x - 4, 0, 8) * .3
    return g


kalen = lambda y: 4.07 - .024 * np.clip(y, -1, 9) - .035 * np.sin(np.pi * np.clip(y / 7.4, 0, 1))
okapF = lambda y: 2.42 - .009 * y - .015 * np.sin(np.pi * y / 7.4) + .008 * np.sin(y * 5.1)


def dach_front(y, t):
    """Połać frontowa; t=0 okap (x=−0,24), t=1 kalenica. Zwraca (x, y, z) wierzchu papy."""
    y, t = np.broadcast_arrays(np.asarray(y, float), np.asarray(t, float)); x = -.24 + (XK + .24) * t
    z = okapF(y) + (kalen(y) - okapF(y)) * t - .035 * np.sin(np.pi * t) * (1 + .4 * np.sin(y * 1.7)); return np.stack([x, y, z], -1)


def okap_tyl_x(y):
    """Zasięg połaci tylnej: nad sienią łączy się z dachem przybudówki, dalej urwany okap."""
    return 5.37 - .22 * np.clip((y - 3.4) / .8, 0, 1)


def dach_tyl(y, t):
    """Połać tylna; t=0 kalenica, t=1 okap (x≈5,37 → 5,15)."""
    y, t = np.broadcast_arrays(np.asarray(y, float), np.asarray(t, float)); xe = okap_tyl_x(y); x = XK + (xe - XK) * t
    ze = 2.15 - .30 * np.clip((y - 2.8) / 1.6, 0, 1) - .10 * np.clip((y - 5) / 2.5, 0, 1); z = kalen(y) + (ze - kalen(y)) * t - .05 * np.sin(np.pi * t)
    # nad pokojem połać leży na końcach belek stropu, więc nie schodzi poniżej nich (belki są na nagraniu proste), a załamuje się dopiero za ścianą
    z = z + (.10 + .115 * np.clip((y - 3.6) / 3.6, 0, 1)) * np.clip((y - 3.0) / .8, 0, 1) * 6.75 * t ** 2 * (1 - t); return np.stack([x, y, z], -1)


def dach_z(x, y):
    """Wysokość wierzchu dachu od strony tylnej (x > kalenica) nad punktem (x, y)."""
    x, y = np.asarray(x, float), np.asarray(y, float); q = dach_tyl(y, np.clip((x - XK) / (okap_tyl_x(y) - XK), 0, 1))[..., 2]; r = np.array([np.interp(a, *dach_przyb(np.full(24, b), np.linspace(0, 1, 24))[:, [0, 2]].T) for a, b in zip(x.ravel(), y.ravel())]).reshape(x.shape)
    return np.where((x > 5.2) & (y < 4.05), r, q)


def dach_przyb(y, t):
    """Dach przybudówki nad sienią i komórką (y −0,16…~4,0); t=0 pod okapem połaci tylnej, t=1 okap z mchem."""
    y, t = np.broadcast_arrays(np.asarray(y, float), np.asarray(t, float)); a = dach_tyl(y, 1.0); x0, z0 = a[..., 0] - .15, a[..., 2] - .06
    xe = 7.92 - .28 * np.clip((y - 2.6) / 1.2, 0, 1); ze = 1.42 - .02 * y - .10 * np.clip((y - 2.7) / 1.0, 0, 1); x = x0 + (xe - x0) * t
    z = z0 + (ze - z0) * t + .10 * np.sin(np.pi * np.clip(t * 1.25, 0, 1)) - .03 * np.sin(np.pi * t) ** 2; return np.stack([x, y, z], -1)
