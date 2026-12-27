"""Tekstura trzonu komina w kuchni: ściana z zamurowaną wyczystką wyprostowana z kadru 153802 61,6 s (bez ludzi), reszta to tapeta kuchni.

Atlas 1 mm/px w metrach: u 0–0,46 lico południowe (od okna do pieca), 0,46–0,76 bok zachodni, 0,76–1,06 bok wschodni nad płytą; v od podłogi do sufitu.
Wyjście: build/tekstury/trzon_{kolor,mr,normal}.jpg
"""
import sys; sys.path[:0] = ['narzedzia/sfm', 'narzedzia']
import cv2, numpy as np
import kuchnia
sys.argv = [sys.argv[0], '-']      # tekstury.py przy imporcie liczy tylko podane nazwy: tu żadnej
from tekstury import fbm, l2s, normal_from_height, s2l, save

H, SZ = 2240, (460, 300, 300); W = sum(SZ); T = 1.38   # kafel tapety jak w wnetrze.py
m = kuchnia.model(); kl = 'e_d0/t0061.60.jpg'; foto = cv2.imread('build/sfm/obrazy/' + kl.replace('e_', 'w_'))
# lico trzonu w układzie modelu kuchni: narożnik przy piecu i narożnik od okna na podłodze (kadr 61,08 s)
A = np.array([2.588, 2.851, .14]); u = np.array([-1., .09, 0]); u /= np.linalg.norm(u); szer = .447
uu, zz = np.meshgrid((np.arange(SZ[0])[::-1] + .5) / SZ[0] * szer, (np.arange(H)[::-1] + .5) / 1000); X = A + uu[..., None] * u; X[..., 2] = .14 + zz
q, g = m.project(kl, X.reshape(-1, 3)); q = q.reshape(H, SZ[0], 2).astype(np.float32); f = cv2.remap(foto, q[..., 0], q[..., 1], cv2.INTER_CUBIC); h, w = foto.shape[:2]
w_kadrze = ((q[..., 0] > 4) & (q[..., 0] < w - 4) & (q[..., 1] > 4) & (q[..., 1] < h - 4) & (zz < .66 + .05 * fbm(H, SZ[0], 4, 6, 11))).astype(np.uint8); w_kadrze[-2:] = 0
f = s2l(np.clip(f, 0, 255) / 255.)[..., ::-1].astype(np.float32)

tap = s2l(cv2.imread('build/tekstury/tapeta_kuchnia_kolor.jpg') / 255.)[..., ::-1].astype(np.float32)
def tapeta(x0, n):
    x = ((x0 + np.arange(n) / 1000) / T % 1 * tap.shape[1]).astype(np.float32); y = ((1 - (np.arange(H)[::-1] / 1000 + .14) / T % 1) * tap.shape[0]).astype(np.float32); return cv2.remap(tap, *np.meshgrid(x, y), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
wy = np.concatenate([tapeta(a, n) for a, n in zip((.2, .9, 1.3), SZ)], 1)

# światło kadru: jasno od okna, ciemno w głębi; wyrównanie do średniej tapety, barwa z całej powierzchni nieuszkodzonej
d = cv2.erode(w_kadrze, np.ones((5, 5), np.uint8)); czysta = (d > 0) & (zz > .55) & (uu > .10); lum = f @ np.array([.2126, .7152, .0722], np.float32)
ocena = np.where(d > 0, np.clip(lum, 0, np.percentile(lum[czysta], 90)), 0); rozm = cv2.GaussianBlur(ocena, (0, 0), 70) / cv2.GaussianBlur((d > 0).astype(np.float32), (0, 0), 70).clip(1e-3); cel = np.median(tap.reshape(-1, 3), 0) * 1.05
f = f / rozm[..., None].clip(.02); f = f * (cel / np.median(f[czysta], 0)); f = np.clip(cel * (f / cel).clip(1e-4) ** .82, 0, .5)   # kadr ma twardszy kontrast niż albedo; cienie doda bake
maska = cv2.GaussianBlur(cv2.erode(cv2.copyMakeBorder(d, 0, 0, 30, 0, cv2.BORDER_CONSTANT, value=0), np.ones((31, 31), np.uint8)).astype(np.float32), (0, 0), 9)[:, 30:]; maska[:, -60:] = np.maximum(maska[:, -60:], cv2.GaussianBlur((d > 0).astype(np.float32), (0, 0), 3)[:, -60:]); maska = np.clip(maska, 0, 1)[..., None]
wy[:, :SZ[0]] = wy[:, :SZ[0]] * (1 - maska) + f * maska

# narożniki przemalowane jaśniejszym błękitem, brzeg pędzla nierówny
farba = np.array(s2l(np.array([112, 156, 178]) / 255.), np.float32); y = np.arange(H); sz = lambda s: 34 + 26 * (fbm(H, 8, 4, 5, s)[:, 0] - .5) * 2
x = np.arange(W)[None]; szum = fbm(H, W, 4, 40, 4)
for x0, zn, s in ((0, 1, 1), (SZ[0], -1, 2), (SZ[0], 1, 3), (W, -1, 5), (SZ[0] + SZ[1] + SZ[2], -1, 6)):
    od = (x - x0) * zn; a = np.clip((sz(s)[:, None] - od) / 7 + .5, 0, 1) * (od >= 0) * .85
    if s == 2: a[:, :SZ[0]] *= np.where(zz > .50, 1 - .75 * maska[..., 0] * np.clip((zz - .50) / .03, 0, 1), 1)      # odprysk przy płycie zostaje
    a = a[..., None]; wy = wy * (1 - a) + farba * (.88 + .24 * szum[..., None]) * a
# relief z jasności uszkodzeń: szczelina i ubytek wgłębne, poza kadrem tylko papier
l = wy @ np.array([.2126, .7152, .0722], np.float32); gl = cv2.GaussianBlur(l, (0, 0), 1.6) - cv2.GaussianBlur(l, (0, 0), 14); r = np.zeros((H, W), np.float32); r[:, :SZ[0]] = maska[..., 0] * np.clip((.56 - zz) / .12, 0, 1)
hgt = .5 + gl * (.3 + 1.1 * r) + .05 * fbm(H, W, 3, 200, 7)
save('trzon', wy, normal_from_height(hgt, 3.2), .80 + .08 * szum); print('trzon', wy.shape, 'cel', cel.round(3))
