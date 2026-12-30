# Układa klipy „zombie” na szkielecie docelowym (czysty numpy, bez Blendera): retarget Mixamo + klucze i IK.
#   .venv/bin/python narzedzia/zombie/klipy.py [podgląd.png]   → build/zombie/klipy/_gotowe.npz, build/zombie/animacje.json
# Układ Blendera: z w górę, przód postaci = −Y, lewa ręka = +X. D = obrót kości od pozy spoczynkowej (oś świata).
import json
import os
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KL = os.path.join(REPO, "build", "zombie", "klipy")
FPS = 30


# ---- kwaterniony (w, x, y, z), działają na tablicach ----
def qn(q):
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


def qm(a, b):
    aw, ax, ay, az = np.moveaxis(np.asarray(a, float), -1, 0)
    bw, bx, by, bz = np.moveaxis(np.asarray(b, float), -1, 0)
    return np.stack([aw * bw - ax * bx - ay * by - az * bz, aw * bx + ax * bw + ay * bz - az * by,
                     aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw], -1)


def qi(q):
    return np.asarray(q) * np.array([1, -1, -1, -1.])


def qr(q, v):
    q, v = np.asarray(q, float), np.asarray(v, float)
    u = q[..., 1:]
    t = 2 * np.cross(u, v)
    return v + q[..., :1] * t + np.cross(u, t)


def qos(os_, kat):
    """obrót o kąt [stopnie] wokół osi; kąt może być tablicą"""
    o = np.asarray(os_, float)
    o = o / np.linalg.norm(o, axis=-1, keepdims=True)
    k = np.radians(np.asarray(kat, float))[..., None] / 2
    return np.concatenate([np.cos(k), np.sin(k) * o], -1)


def slerp(a, b, t):
    a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))
    t = np.asarray(t, float)
    t = t[..., None] if t.ndim else t
    d = (a * b).sum(-1, keepdims=True)
    b = np.where(d < 0, -b, b)
    d = np.clip(np.abs(d), 0, 1)
    th = np.arccos(d)
    s = np.sin(th)
    m = s < 1e-5
    s = np.where(m, 1, s)
    wa = np.where(m, 1 - t, np.sin((1 - t) * th) / s)
    wb = np.where(m, t, np.sin(t * th) / s)
    return qn(wa * a + wb * b)


def norm(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def minrot(a, b):
    a, b = np.broadcast_arrays(norm(np.asarray(a, float)), norm(np.asarray(b, float)))
    return qn(np.concatenate([1 + (a * b).sum(-1, keepdims=True) + 1e-9, np.cross(a, b)], -1))


def ramka(d, n):
    """macierz z osi: kierunek d i normalna n (ortogonalizowana)"""
    d = norm(np.asarray(d, float))
    n = np.asarray(n, float)
    n = norm(n - (n * d).sum(-1, keepdims=True) * d)
    return np.stack([d, n, np.cross(d, n)], -1)


def zmac(m):
    """macierz obrotu → kwaternion (dowolny kształt)"""
    m = np.asarray(m)
    f = m.reshape(-1, 3, 3)
    out = np.empty((len(f), 4))
    for i, r in enumerate(f):
        t = np.trace(r)
        if t > 0:
            s = np.sqrt(t + 1) * 2
            out[i] = (s / 4, (r[2, 1] - r[1, 2]) / s, (r[0, 2] - r[2, 0]) / s, (r[1, 0] - r[0, 1]) / s)
        else:
            k = int(np.argmax(np.diag(r)))
            a, b = (k + 1) % 3, (k + 2) % 3
            s = np.sqrt(max(1e-12, 1 + r[k, k] - r[a, a] - r[b, b])) * 2
            q = np.empty(4)
            q[0] = (r[b, a] - r[a, b]) / s
            q[1 + k] = s / 4
            q[1 + a] = (r[a, k] + r[k, a]) / s
            q[1 + b] = (r[b, k] + r[k, b]) / s
            out[i] = q
    return qn(out).reshape(m.shape[:-2] + (4,))


def obrot(d0, n0, d1, n1):
    """obrót przenoszący ramkę (d0, n0) na (d1, n1)"""
    return zmac(ramka(d1, n1) @ np.swapaxes(ramka(d0, n0), -1, -2))


# ---- szkielet docelowy ----
S = np.load(os.path.join(KL, "_szkielet.npz"))
K = [str(k) for k in S["kosci"]]
I = {k: i for i, k in enumerate(K)}
ROD = S["rodzic"]
RP, RQ = S["p"], S["q"]
SOLA = {"Left": S["sL"], "Right": S["sR"]}
POD = float(S["podeszwa"])
NB = len(K)
KOL = []  # kolejność od korzenia
while len(KOL) < NB:
    KOL += [i for i in range(NB) if i not in KOL and (ROD[i] < 0 or ROD[i] in KOL)]


def r(k):
    return RP[I[k]]


X, Yy, Z = np.eye(3)
DL, ZAW = {}, {}  # dłoń: kierunek, normalna wnętrza, w poprzek (mały→wskazujący); zawias łokcia
for s, zn in (("Left", 1), ("Right", -1)):
    d = norm(r(s + "HandMiddle1") - r(s + "Hand"))
    w = r(s + "HandIndex1") - r(s + "HandPinky1")
    DL[s] = (d, norm(np.cross(d, w)) * zn, norm(w))
    ZAW[s] = norm(np.cross(r(s + "ForeArm") - r(s + "Arm"), r(s + "Hand") - r(s + "ForeArm")))

# poza odniesienia: szkielet docelowy ustawiony jak T-poza Mixamo (obrót D od spoczynku)
REF = np.tile(np.array([1., 0, 0, 0]), (NB, 1))
for s, zn in (("Left", 1), ("Right", -1)):
    bok, hT = X * zn, np.cross(X * zn, -Yy)
    da, df = r(s + "ForeArm") - r(s + "Arm"), r(s + "Hand") - r(s + "ForeArm")
    ba = r(s + "Arm") - r(s + "Shoulder")
    REF[I[s + "Shoulder"]] = slerp([1, 0, 0, 0], minrot(ba, bok), 0.3)
    REF[I[s + "Arm"]] = obrot(da, ZAW[s], bok, hT)
    qh = obrot(DL[s][0], DL[s][1], bok, -Z)
    qz = obrot(df, ZAW[s], bok, hT)
    qf = obrot(df, qr(minrot(DL[s][0], df), DL[s][1]), bok, -Z)
    print(s, "skręt przedramienia względem zawiasu", round(float(np.degrees(2 * np.arccos(min(1, abs((qz * qf).sum()))))), 1))
    REF[I[s + "ForeArm"]] = slerp(qz, qf, 0.65)
    REF[I[s + "Hand"]] = qh
    for f in ("Index", "Middle", "Ring", "Pinky", "Thumb"):
        for j in (1, 2, 3):
            k = I[f"{s}Hand{f}{j}"]
            y = qr(RQ[k], Yy)
            cel = bok if f != "Thumb" else norm(np.array([.77 * zn, -.45, -.45]))
            pr = REF[ROD[k]] if j > 1 else qh
            y1 = qr(pr, y)
            REF[k] = qm(slerp([1, 0, 0, 0], minrot(y1, cel), 0.75 if f != "Thumb" else 0.6), pr)
    for a, b in (("UpLeg", "Leg"), ("Leg", "Foot")):
        REF[I[s + a]] = minrot(r(s + b) - r(s + a), np.array([0, 0, -1.]))


class Klip:
    """L: obroty względem rodzica (T, NB, 4) w osiach świata spoczynku; h: położenie bioder (T, 3)"""

    def __init__(self, L, h):
        self.L, self.h = qn(np.array(L, float)), np.array(h, float)

    def __len__(self):
        return len(self.h)

    def kopia(self):
        return Klip(self.L.copy(), self.h.copy())

    def fk(self):
        D = np.empty_like(self.L)
        P = np.empty(self.L.shape[:2] + (3,))
        for i in KOL:
            p = ROD[i]
            if p < 0:
                D[:, i], P[:, i] = self.L[:, i], self.h
            else:
                D[:, i] = qm(D[:, p], self.L[:, i])
                P[:, i] = P[:, p] + qr(D[:, p], RP[i] - RP[p])
        return D, P

    def ustaw(self, i, Di, D=None):
        """obrót świata kości i (dzieci idą za nią)"""
        D = self.fk()[0] if D is None else D
        p = ROD[i]
        self.L[:, i] = Di if p < 0 else qm(qi(D[:, p]), Di)

    def dodaj(self, kosc, os_, kat):
        """dodatkowy obrót kości w osiach świata (kąt w stopniach, skalar albo na klatkę)"""
        i = I[kosc]
        D, _ = self.fk()
        kat = np.broadcast_to(np.asarray(kat, float), (len(self),))
        self.ustaw(i, qm(qos(os_, kat), D[:, i]), D)
        return self

    def kregoslup(self, os_, kat, glowa=0.0):
        for k, w in (("Spine", .35), ("Spine1", .35), ("Spine2", .3)):
            self.dodaj(k, os_, np.asarray(kat, float) * w)
        if np.any(glowa):
            self.dodaj("Neck", os_, np.asarray(glowa, float) * .5)
            self.dodaj("Head", os_, np.asarray(glowa, float) * .5)
        return self

    def czas(self, t):
        """przepróbkowanie: t = tablica (ułamkowych) klatek źródła"""
        t = np.clip(np.asarray(t, float), 0, len(self) - 1)
        a = np.floor(t).astype(int)
        b = np.minimum(a + 1, len(self) - 1)
        u = t - a
        return Klip(slerp(self.L[a], self.L[b], np.repeat(u[:, None], NB, 1)), self.h[a] * (1 - u[:, None]) + self.h[b] * u[:, None])

    def tempo(self, n, f0=0, f1=None):
        return self.czas(np.linspace(f0, len(self) - 1 if f1 is None else f1, n))

    def miks(self, inny, w, kosci=None, biodra=True):
        """mieszanie z innym klipem (albo pozą o długości 1); w skalar lub na klatkę"""
        w = np.broadcast_to(np.asarray(w, float), (len(self),))
        idx = range(NB) if kosci is None else [I[k] for k in kosci]
        for i in idx:
            self.L[:, i] = slerp(self.L[:, i], np.broadcast_to(inny.L[:, i], (len(self), 4)), w)
        if biodra and kosci is None:
            self.h = self.h * (1 - w[:, None]) + inny.h * w[:, None]
        return self

    def glowa(self, pitch, roll=0.0, yaw=0.0, w=.8):
        """kierunek twarzy w świecie: pochylenie w dół, przechył, skręt [stopnie]; szyja bierze połowę drogi"""
        T = len(self)
        f = lambda v: np.broadcast_to(np.asarray(v, float), (T,))  # noqa: E731
        cel = qm(qm(qos(Z, f(yaw)), qos(X, f(pitch))), qos(Yy, f(roll)))
        for k, u in (("Neck", .5), ("Head", 1.)):
            D, _ = self.fk()
            self.ustaw(I[k], slerp(D[:, I[k]], cel, f(w) * u), D)
        return self

    def poza(self, f):
        return Klip(self.L[f:f + 1] if f != -1 else self.L[-1:], self.h[f:f + 1] if f != -1 else self.h[-1:])

    # ---- IK ----
    def ik(self, a, b, c, cel, biegun, w=1.0, noga=False):
        """dwukostne IK: koniec kości b (staw c) do celu (T, 3); biegun = kierunek zgięcia łokcia/kolana"""
        ia, ib, ic = I[a], I[b], I[c]
        stare = self.L[:, [ia, ib, ic]].copy()
        D, P = self.fk()
        A = P[:, ia]
        cel = np.broadcast_to(np.asarray(cel, float), A.shape)
        l1, l2 = np.linalg.norm(RP[ib] - RP[ia]), np.linalg.norm(RP[ic] - RP[ib])
        v = cel - A
        d = np.clip(np.linalg.norm(v, axis=-1, keepdims=True), abs(l1 - l2) + .02, (l1 + l2) * .995)
        v = norm(v)
        x = (l1 ** 2 - l2 ** 2 + d ** 2) / (2 * d)
        y = np.sqrt(np.maximum(l1 ** 2 - x ** 2, 0))
        bg = np.broadcast_to(np.asarray(biegun, float), A.shape)
        bg = norm(bg - (bg * v).sum(-1, keepdims=True) * v)
        M = A + v * x + bg * y
        C = A + v * d
        if noga == "zawias":  # duże ruchy: obrót z płaszczyzny kolana, bez przeskoków
            n = np.cross(bg, v)
            Da = obrot(np.broadcast_to(RP[ib] - RP[ia], A.shape), np.broadcast_to(X, A.shape), M - A, n)
            Db = obrot(np.broadcast_to(RP[ic] - RP[ib], A.shape), np.broadcast_to(X, A.shape), C - M, n)
        elif noga:
            Da = qm(minrot(P[:, ib] - A, M - A), D[:, ia])
            Db0 = qm(minrot(P[:, ib] - A, M - A), D[:, ib])
            Db = qm(minrot(qr(Db0, RP[ic] - RP[ib]), C - M), Db0)
        else:
            s = "Left" if a.startswith("Left") else "Right"
            n = np.cross(M - A, C - M)
            Da = obrot(np.broadcast_to(RP[ib] - RP[ia], A.shape), np.broadcast_to(ZAW[s], A.shape), M - A, n)
            Db = obrot(np.broadcast_to(RP[ic] - RP[ib], A.shape), np.broadcast_to(ZAW[s], A.shape), C - M, n)
        Dc = D[:, ic]
        self.ustaw(ia, Da)
        self.ustaw(ib, Db)
        if noga:
            self.ustaw(ic, Dc)
        w = np.broadcast_to(np.asarray(w, float), (len(self),))
        for j, i in enumerate((ia, ib, ic)):
            self.L[:, i] = slerp(stare[:, j], self.L[:, i], w)
        return self

    def reka(self, s, cel, biegun, palce=None, dlon=None, w=1.0):
        """IK ręki; palce = kierunek palców, dlon = normalna wnętrza dłoni (świat); skręt nadgarstka rozłożony na przedramię"""
        przed = self.L.copy()
        w = np.broadcast_to(np.asarray(w, float), (len(self),))
        self.ik(s + "Arm", s + "ForeArm", s + "Hand", cel, biegun)
        ih, ifo = I[s + "Hand"], I[s + "ForeArm"]
        D, _ = self.fk()
        T = len(self)
        if palce is None:
            Dh = qm(D[:, ifo], np.tile([1., 0, 0, 0], (T, 1)))
            self.ustaw(ih, Dh)
        else:
            pal = np.broadcast_to(np.asarray(palce, float), (T, 3))
            dl = np.broadcast_to(np.asarray(dlon, float), (T, 3))
            Dh = obrot(np.broadcast_to(DL[s][0], (T, 3)), np.broadcast_to(DL[s][1], (T, 3)), pal, dl)
            # skręt dłoni wokół osi przedramienia: 70 % bierze przedramię
            os_ = norm(qr(D[:, ifo], r(s + "Hand") - r(s + "ForeArm")))
            wzg = qm(Dh, qi(D[:, ifo]))
            wzg = np.where(wzg[:, :1] < 0, -wzg, wzg)
            kat = 2 * np.arctan2((wzg[:, 1:] * os_).sum(-1), wzg[:, 0])
            kat = np.unwrap(kat)
            if os.environ.get('SKRET'):
                print(s, np.degrees(kat[::6]).round().astype(int))
            self.ustaw(ifo, qm(qos(os_, np.degrees(kat) * .7), D[:, ifo]))
            self.ustaw(ih, Dh)
        for k in ("Arm", "ForeArm", "Hand"):
            i = I[s + k]
            self.L[:, i] = slerp(przed[:, i], self.L[:, i], w)
        return self

    def palce(self, s, zgiecie, rozrzut=0.0, kciuk=None):
        """zgięcie palców 0 (proste) … 1 (pięść), skalar albo na klatkę"""
        z = np.broadcast_to(np.asarray(zgiecie, float), (len(self),))
        zn = 1 if s == "Left" else -1
        os_ = -DL[s][2] * zn
        for nr, f in enumerate(("Index", "Middle", "Ring", "Pinky")):
            rozn = 1 + (nr - 1.5) * .12
            for j, kat in ((1, 62), (2, 95), (3, 62)):
                # od 0,6 w górę dłoń domyka się w pięść
                q = qos(os_, z * rozn * kat - (6 if j == 1 else 14) + np.clip((z - .6) / .4, 0, 1) * (30 if j == 1 else 22))
                if j == 1 and rozrzut:
                    q = qm(qos(DL[s][1], np.full(len(self), (1.5 - nr) * rozrzut * -zn)), q)
                self.L[:, I[f"{s}Hand{f}{j}"]] = q
        kc = z if kciuk is None else np.broadcast_to(np.asarray(kciuk, float), (len(self),))
        for j, kat in ((1, 18), (2, 28), (3, 45)):
            self.L[:, I[f"{s}HandThumb{j}"]] = qos(os_ * .5 + DL[s][0] * .75 * zn, kc * kat)
        return self

    # ---- stopy ----
    def podeszwy(self):
        D, P = self.fk()
        out = {}
        for s in ("Left", "Right"):
            f, t = I[s + "Foot"], I[s + "ToeBase"]
            q = SOLA[s]
            out[s] = np.stack([P[:, f] + qr(D[:, f], q[0] - RP[f]), P[:, t] + qr(D[:, t], q[1] - RP[t]),
                               P[:, t] + qr(D[:, t], q[2] - RP[t])], 1)
        return out

    def na_ziemi(self, dosun=True, ziemia=None):
        """stałe przesunięcie bioder, żeby niższa stopa stała na ziemi, potem IK podnosi to, co jeszcze pod ziemią"""
        z0 = POD if ziemia is None else ziemia
        sp = self.podeszwy()
        nis = np.minimum(sp["Left"][:, :, 2].min(1), sp["Right"][:, :, 2].min(1))
        if dosun:
            self.h[:, 2] -= np.median(nis) - z0
        for s in ("Left", "Right"):
            sp = self.podeszwy()[s]
            br = np.maximum(0, z0 - sp[:, :, 2].min(1))
            if br.max() > 1e-4:
                _, P = self.fk()
                cel = P[:, I[s + "Foot"]] + br[:, None] * Z
                self.noga(s, cel)
        return self

    def dlonie_nad_ziemia(self, w=1.0):
        """IK rąk podnosi dłonie, które weszły w ziemię"""
        for s, zn in (("Left", 1), ("Right", -1)):
            _, P = self.fk()
            palce = np.min([P[:, I[f"{s}Hand{f}3"], 2] for f in ("Index", "Middle", "Ring")], 0)
            br = np.maximum(0, POD + .03 - np.minimum(palce, P[:, I[s + "Hand"], 2]))
            if br.max() > 1e-3:
                self.ik(s + "Arm", s + "ForeArm", s + "Hand", P[:, I[s + "Hand"]] + br[:, None] * Z * 1.1, np.array([1. * zn, .3, .6]), np.clip(br / .03, 0, 1) * w)
        return self

    def noga(self, s, cel, w=1.0, biegun=None):
        D, P = self.fk()
        tryb = True if biegun is None else "zawias"
        if biegun is None:
            a, b, c = (P[:, I[s + k]] for k in ("UpLeg", "Leg", "Foot"))
            u = norm(c - a)
            biegun = (b - a) - ((b - a) * u).sum(-1, keepdims=True) * u + np.array([0, -.03, 0])
        return self.ik(s + "UpLeg", s + "Leg", s + "Foot", cel, biegun, w, noga=tryb)

    def stopa(self, s, pochyl, yaw=0.0):
        """stopa względem ziemi: pochylenie palcami w dół [stopnie], odchylenie na zewnątrz"""
        T = len(self)
        zn = 1 if s == "Left" else -1
        q = qm(qos(Z, np.broadcast_to(np.asarray(yaw, float) * zn, (T,))), qos(X, np.broadcast_to(np.asarray(pochyl, float), (T,))))
        self.ustaw(I[s + "Foot"], q)
        self.L[:, I[s + "ToeBase"]] = [1, 0, 0, 0]
        return self

    def w_miejscu(self):
        """zdejmuje poziomy ruch bioder; zwraca drogę (T, 2)"""
        d = self.h[:, :2] - RP[I["Hips"]][:2]
        self.h[:, :2] = RP[I["Hips"]][:2]
        return d


def zrodlo(n):
    """klip Mixamo przeniesiony na szkielet docelowy"""
    z = np.load(os.path.join(KL, n + ".npz"))
    k = [str(x) for x in z["kosci"]]
    T = len(z["q"])
    D = np.empty((T, NB, 4))
    for i in KOL:
        if K[i] not in k:  # brak kości w źródle: idzie za rodzicem
            D[:, i] = D[:, ROD[i]]
            continue
        j = k.index(K[i])
        D[:, i] = qm(qm(z["q"][:, j], qi(z["rq"][j])), REF[i])
    L = D.copy()
    for i in range(NB):
        if ROD[i] >= 0:
            L[:, i] = qm(qi(D[:, ROD[i]]), D[:, i])
    h0 = z["rp"][k.index("Hips")]
    sk = r("Hips")[2] / h0[2]
    h = r("Hips") + (z["p"][:, k.index("Hips")] - h0) * sk
    return Klip(L, h)


# ---- pomocnicze przebiegi ----
def ss(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def okno(t, a, b, c, d):
    """0 → 1 między a i b, 1 → 0 między c i d"""
    return ss((t - a) / max(b - a, 1e-6)) * (1 - ss((t - c) / max(d - c, 1e-6)))


def klucze(t, czasy, wart):
    """gładka interpolacja kluczy (Catmull-Rom, monotoniczny czas)"""
    c, w = np.asarray(czasy, float), np.asarray(wart, float)
    if w.ndim == 1:
        return klucze(t, c, w[:, None])[:, 0]
    m = np.zeros_like(w)
    m[1:-1] = (w[2:] - w[:-2]) / (c[2:] - c[:-2])[:, None]
    # bez przeregulowania na lokalnych ekstremach
    for j in range(w.shape[1]):
        for i in range(1, len(c) - 1):
            if (w[i, j] - w[i - 1, j]) * (w[i + 1, j] - w[i, j]) <= 0:
                m[i, j] = 0
    t = np.clip(np.asarray(t, float), c[0], c[-1])
    i = np.clip(np.searchsorted(c, t, side="right") - 1, 0, len(c) - 2)
    dt = c[i + 1] - c[i]
    u = ((t - c[i]) / dt)[:, None]
    dt = dt[:, None]
    return (2 * u ** 3 - 3 * u ** 2 + 1) * w[i] + (u ** 3 - 2 * u ** 2 + u) * dt * m[i] + (-2 * u ** 3 + 3 * u ** 2) * w[i + 1] + (u ** 3 - u ** 2) * dt * m[i + 1]


def fala(T, cykle, faza=0.0, n=None):
    """sinus zamknięty w pętli T klatek (ostatnia = pierwsza)"""
    return np.sin(2 * np.pi * (np.arange(T) / (T - 1) * cykle + faza))


def szum(T, ziarno, cykle=(1, 2, 3, 5)):
    g = np.random.default_rng(ziarno)
    return sum(fala(T, c, g.random()) / (1 + i * .7) for i, c in enumerate(cykle)) / 1.8


def rece_w_dol(k, zgL=18, zgR=26, przod=(6, 12), bok=(9, 11), kolys=None):
    """bezwładnie zwisające ręce: kąty od pionu w stopniach; kolys (T, 2) dodaje wymach w przód"""
    T = len(k)
    kolys = np.zeros((T, 2)) if kolys is None else kolys
    D, P = k.fk()
    for j, (s, zn, zg) in enumerate((("Left", 1, zgL), ("Right", -1, zgR))):
        a = np.radians(przod[j] + kolys[:, j])
        b = np.radians(bok[j])
        d1 = np.stack([np.full(T, np.sin(b)) * zn, -np.sin(a), -np.cos(a)], -1)
        a2 = a + np.radians(zg)
        d2 = np.stack([np.full(T, np.sin(b * .2)) * zn, -np.sin(a2), -np.cos(a2)], -1)
        A = P[:, I[s + "Arm"]]
        l1, l2 = np.linalg.norm(r(s + "ForeArm") - r(s + "Arm")), np.linalg.norm(r(s + "Hand") - r(s + "ForeArm"))
        cel = A + norm(d1) * l1 + norm(d2) * l2
        k.reka(s, cel, np.array([.35 * zn, 1, 0]), palce=norm(d2 + np.array([0, -.12, 0])), dlon=np.array([-zn, .35, 0.]))
        k.palce(s, .33 + .1 * j, 3)
    return k


RECE = [k for k in K if any(x in k for x in ("Shoulder", "Arm", "Hand"))]
NOGI = [k for k in K if any(x in k for x in ("Leg", "Foot", "Toe"))]
GORA = [k for k in K if k not in NOGI and k != "Hips"]
G = {}
UW = {}
DROGA = {}


def zapisz(n, k, petla, uwagi="", droga=None):
    if not petla:  # palce stóp: źródła potrafią przeskoczyć o ponad 90° w jednej klatce
        for s in ("Left", "Right"):
            q = k.L[:, I[s + "ToeBase"]]
            q = q * np.where(q[:, :1] < 0, -1, 1)
            for _ in range(4):
                q = norm(np.concatenate([q[:1], (q[:-2] + 2 * q[1:-1] + q[2:]) / 4, q[-1:]]))
            pol = np.clip(np.linalg.norm(q[:, 1:], axis=-1), 1e-9, 1)
            gr = np.minimum(pol, np.sin(np.radians(25)))
            k.L[:, I[s + "ToeBase"]] = np.concatenate([np.sqrt(1 - gr ** 2)[:, None], q[:, 1:] * (gr / pol)[:, None]], 1)
    G[n], UW[n] = k, (petla, uwagi)
    if droga is not None:
        DROGA[n] = droga


# ---- idle: chwiejne stanie ----
k = zrodlo("DrunkIdle").tempo(271)
T = len(k)
k.miks(k.poza(0), .35)
k.kregoslup(X, 7 + 2 * fala(T, 2), 14 + 5 * fala(T, 3, .2))
k.glowa(9 + 5 * fala(T, 3, .2), 14 + 4 * fala(T, 2, .4), 5 * fala(T, 1), .85)
rece_w_dol(k, bok=(14, 12), kolys=np.stack([4 * fala(T, 2, .1), 5 * fala(T, 3, .6)], -1) + 3 * np.stack([szum(T, 1), szum(T, 2)], -1))
k.na_ziemi()
k.w_miejscu()
zapisz("idle", k, True, "chwiejne stanie, głowa przekrzywiona")
STOI = k.poza(0)

# ---- stoi_spokojnie ----
k = zrodlo("BreathingIdle").tempo(241)
k.palce("Left", .16, 2).palce("Right", .16, 2)
k.na_ziemi()
k.w_miejscu()
zapisz("stoi_spokojnie", k, True, "wyprostowany, spokojny oddech; zakończenie „Wpuść ich”")

# ---- chod1: kuśtyka, ręce zwisają ----
k = zrodlo("InjuredWalking").tempo(49)
T = len(k)
k.dodaj("Hips", Yy, 3 * fala(T, 1, .1))
k.kregoslup(X, 13 + 3 * fala(T, 2, .1), 9 + 4 * fala(T, 2, .3))
k.glowa(12 + 4 * fala(T, 2, .3), -15 + 4 * fala(T, 1, .3), 0, .85)
k.dodaj("Spine2", Yy, 5 * fala(T, 1, .25))
rece_w_dol(k, 22, 14, przod=(10, 4), kolys=np.stack([9 * fala(T, 1, .55), 13 * fala(T, 1, .05)], -1))
k.na_ziemi()
k.w_miejscu()
zapisz("chod1", k, True, "powłóczysty, kuleje, ręce zwisają")

# ---- chod2: pijany krok, ręce wyciągnięte przed siebie ----
k = zrodlo("DrunkWalk").tempo(103)
T = len(k)
k.miks(Klip(np.tile(slerp(k.L.mean(0) / np.linalg.norm(k.L.mean(0), axis=-1, keepdims=True), k.L.mean(0), 0)[None], (T, 1, 1)), k.h), .3,
       kosci=["Spine", "Spine1", "Spine2", "Neck", "Head"])
k.kregoslup(X, 8, 4)
k.glowa(8 + 5 * szum(T, 6), 11 + 5 * szum(T, 5), 6 * szum(T, 8), .8)
_, P = k.fk()
for s, zn, wys, zas in (("Left", 1, 1.30, .47), ("Right", -1, 1.17, .40)):
    A = P[:, I[s + "Arm"]]
    nr = 3 if zn > 0 else 7
    cel = np.stack([A[:, 0] - zn * (.02 - .03 * szum(T, nr)), A[:, 1] - zas - .035 * szum(T, nr + 1), wys + .05 * szum(T, nr + 2) + (A[:, 2] - A[:, 2].mean()) * .6], -1)
    k.reka(s, cel, np.array([.7 * zn, .25, -1]), palce=norm(np.stack([np.full(T, -.12 * zn), np.full(T, -1.), -.28 + .15 * szum(T, nr + 3)], -1)),
           dlon=np.array([-.25 * zn, -.2, -1]))
    k.palce(s, .3 + .06 * szum(T, nr + 4), 6)
k.na_ziemi()
k.w_miejscu()
zapisz("chod2", k, True, "zataczanie, ręce wyciągnięte")

# ---- bieg: kaleki, szybki ----
k = zrodlo("InjuredRun").tempo(20)
T = len(k)
k.kregoslup(X, 4, 0)
k.glowa(4, 12, 0, .75)
for s in ("Left", "Right"):
    k.palce(s, .42, 5)
k.na_ziemi()
k.w_miejscu()
zapisz("bieg", k, True, "kaleki bieg, jedna noga ciągnie")

# ---- wali: łomotanie oburącz w drzwi, dwa uderzenia na pętlę ----
T = 37
t = np.arange(T) / (T - 1)
k = Klip(np.repeat(zrodlo("animhook").poza(0).L, T, 0), np.repeat(zrodlo("animhook").poza(0).h, T, 0))
bic = []  # wymach 0 (zamach) … 1 (uderzenie), lewa i prawa lekko rozjechane
for faza in (.0, .02):
    u = (t * 2 + faza) % 1
    bic.append(klucze(u, [0, .16, .3, .62, .86, 1], [.55, 1, .93, .12, 0, .55]))
sr = (bic[0] + bic[1]) / 2
prosto = zrodlo("BreathingIdle").poza(0)
k.miks(prosto, .75, kosci=["Spine", "Spine1", "Spine2", "Neck", "Head"])
k.h[:, 1] += -.05 * sr
k.kregoslup(X, 2 + 15 * sr, 6 + 6 * sr)
k.glowa(4 + 12 * sr, 9 * fala(T, 1), 0, .8)
k.dodaj("Spine2", Z, 5 * fala(T, 1, .1))
_, P = k.fk()
for s, zn, b in (("Left", 1, bic[0]), ("Right", -1, bic[1])):
    A = P[:, I[s + "Arm"]]
    c0 = np.array([zn * .24, -.17, 1.60])
    c1 = np.array([zn * .15, -.52, 1.37 + .03 * zn])
    cel = c0 + (c1 - c0) * b[:, None] + np.array([0, 0, .09]) * (np.sin(np.pi * b))[:, None]
    pal = norm(np.array([0, .1, 1.]) * (1 - b[:, None]) + np.array([0, -.75, .7]) * b[:, None])
    k.reka(s, cel, np.array([.75 * zn, .1, -1]), palce=pal, dlon=np.array([-.35 * zn, -1, -.1]))
    k.palce(s, 1.0, kciuk=1.2)
stoL, stoR = STOI, None
k.na_ziemi()
k.w_miejscu()
zapisz("wali", k, True, "oburącz; uderzenia w t = 0,08 i 0,58 pętli; pięści ok. 0,55 m przed osią postaci na wys. ok. 1,4 m")

# ---- atak: zamach prawą i chwyt ----
k = zrodlo("animhook").tempo(31)
T = len(k)
t = np.arange(T) / (T - 1)
k.miks(STOI, .75 * (1 - okno(t, 0, .28, .72, 1)), kosci=GORA)
k.kregoslup(X, 12 * okno(t, .15, .45, .6, 1), 0)
k.glowa(6, 14 * (1 - okno(t, 0, .3, .7, 1)) - 6 * okno(t, 0, .3, .7, 1), 0, .8)
_, P = k.fk()
w = okno(t, .12, .42, .62, .98)
A = P[:, I["LeftArm"]]
k.reka("Left", A + np.array([-.06, -.46, .02]), np.array([.8, .1, -1]), palce=np.array([-.25, -1, .15]), dlon=np.array([-.6, 0, -.8]), w=w)
for s in ("Left", "Right"):
    k.palce(s, .34 - .22 * okno(t, .1, .35, .42, .5) + .3 * okno(t, .45, .58, .7, 1), 7)
k.na_ziemi()
k.w_miejscu()
zapisz("atak", k, False, "trafienie ok. t = 0,5 s, zasięg ok. 0,8 m")

# ---- trafiony ----
z = zrodlo("HeadHit")
k = z.czas(klucze(np.arange(22) / 21, [0, .25, 1], [0, 7, 26]))
T = len(k)
t = np.arange(T) / (T - 1)
k.miks(STOI, 1 - .85 * okno(t, 0, .18, .45, 1), kosci=GORA)
for s in ("Left", "Right"):
    k.palce(s, .33, 4)
k.na_ziemi()
k.w_miejscu()
zapisz("trafiony", k, False, "głowa i tułów odrzucone w tył, powrót do stania")

# ---- pada: upadek w tył ----
z = zrodlo("StandingReactDeathBackward")
k = z.czas(klucze(np.arange(61) / 60, [0, .12, .45, 1], [6, 16, 60, 100]))
T = len(k)
t = np.arange(T) / (T - 1)
k.miks(STOI, .8 * (1 - ss(t / .12)), kosci=GORA)
for s in ("Left", "Right"):
    k.palce(s, .3, 5)
k.na_ziemi(dosun=False)
zapisz("pada", k, False, "kończy leżąc na plecach (nogi w stronę gracza)", k.w_miejscu())
LEZY = k.poza(-1)

# ---- wstaje: z pleców ----
z = zrodlo("GettingUpBack")
k = z.czas(klucze(np.arange(91) / 90, [0, .2, .8, 1], [70, 98, 166, 186]))
T = len(k)
t = np.arange(T) / (T - 1)
k.miks(LEZY, 1 - ss(t / .16), biodra=False)
k.miks(STOI, ss((t - .62) / .38), kosci=GORA)
k.miks(STOI, ss((t - .8) / .2), kosci=NOGI + ["Hips"])
hz = k.h[:, 2].copy()
k.h[:, 2] = hz * (1 - ss((t - .8) / .2)) + STOI.h[0, 2] * ss((t - .8) / .2)
w = 1 - ss(t / .16)
k.h[:, 2] = k.h[:, 2] * (1 - w) + LEZY.h[0, 2] * w
for s in ("Left", "Right"):
    k.palce(s, .3, 5)
k.na_ziemi(dosun=False)
zapisz("wstaje", k, False, "zaczyna w pozie końcowej „pada”, kończy w pozie „idle”", k.w_miejscu())

# ---- pelznie: podciąga się na rękach, nogi wloką się ----
z = zrodlo("RifleProneForward")
k = z.tempo(61)
T = len(k)
t = np.arange(T) / (T - 1)
k.miks(k.poza(0), .55, kosci=NOGI)
k.dodaj("Spine2", Z, 9 * fala(T, 1, .0))
k.glowa(2 + 4 * fala(T, 2), 10 + 6 * fala(T, 1, .2), 8 * fala(T, 1, .5), .75)
VP = .30
ZAKRES = VP * (T - 1) / FPS * .5  # podpór trwa pół cyklu z każdej strony plus zakładka
_, P = k.fk()
for s, zn, f in (("Left", 1, 0.), ("Right", -1, .5)):
    u = (t + f) % 1
    # podpór 0–0,6: dłoń cofa się z prędkością VP; potem przenosi się w przód
    dl = VP * (T - 1) / FPS
    y = np.where(u < .6, -.62 + dl * u, 0)
    u2 = np.clip((u - .6) / .4, 0, 1)
    y = np.where(u >= .6, (-.62 + dl * .6) + (-dl * .6) * ss(u2), y)
    zz = POD + .035 + np.where(u >= .6, .13 * np.sin(np.pi * u2), 0)
    A = P[:, I[s + "Arm"]].mean(0)
    cel = np.stack([np.full(T, A[0] + zn * .05), A[1] + y + .12, zz], -1)
    k.reka(s, cel, np.array([.9 * zn, .2, .55]), palce=np.stack([np.full(T, -.1 * zn), np.full(T, -1.), -.12 - .5 * np.sin(np.pi * u2)], -1),
           dlon=np.array([0, 0, -1.]))
    k.palce(s, .22 + .25 * (u < .6) * np.sin(np.pi * np.clip(u / .6, 0, 1)), 6)
k.na_ziemi(dosun=False)
k.w_miejscu()
zapisz("pelznie", k, True, "na brzuchu, podciąga się na rękach")

# ---- wylazi: z dziury, dłonie na krawędzi, podciągnięcie, wstanie ----
T = 103
t = np.arange(T) / FPS
gs = zrodlo("GettingUpStomach")
wisi = zrodlo("BreathingIdle").poza(0)
cz = klucze(t, [0, 1.4, 1.75, 2.25, 2.7, 3.4], [77, 77, 92, 124, 158, 176])
k = gs.czas(cz)
w = 1 - ss((t - .7) / .75)
k.miks(wisi, w, biodra=False)
zb = klucze(t, [0, .3, .65, 1.05, 1.45, 1.75], [-.98, -.95, -.66, -.30, .10, .30])
wz = ss((t - 1.45) / .3)
k.h[:, 2] = zb * (1 - wz) + k.h[:, 2] * wz
k.h[:, 1] = klucze(t, [0, .6, 1.4, 1.9, 2.5, 3.4], [0, -.02, -.22, -.42, -.70, -.78])
k.h[:, 0] = r("Hips")[0]
k.dodaj("Hips", X, 24 * okno(t, .5, 1.05, 1.15, 1.55))
k.kregoslup(X, 0, -26 * okno(t, 0, .2, 1.6, 2.2))
k.dodaj("LeftUpLeg", X, -32 * okno(t, .6, 1.1, 1.25, 1.75))
k.miks(STOI, ss((t - 2.55) / .8), kosci=[x for x in K if x != "Hips"])
k.miks(STOI, ss((t - 2.55) / .8), kosci=["Hips"], biodra=False)
wz = ss((t - 2.7) / .7)
k.h[:, 2] = k.h[:, 2] * (1 - wz) + STOI.h[0, 2] * wz
for s, zn, op in (("Left", 1, 0.), ("Right", -1, .22)):
    # chwyt krawędzi: dłoń wyłania się, spada na brzeg i zostaje
    cel = klucze(t, [0, .18 + op, .32 + op, .42 + op, 3.4],
                 [(zn * .17, -.16, -.20), (zn * .22, -.20, .20), (zn * .25, -.42, .10), (zn * .25, -.44, POD + .035), (zn * .25, -.44, POD + .035)])
    w = 1 - ss((t - (1.95 + op * .5)) / .35)
    k.reka(s, cel, np.array([1. * zn, .25, .1]), palce=np.array([-.12 * zn, -1, -.1]), dlon=np.array([0, -.05, -1.]), w=w)
    k.palce(s, .34 + .12 * okno(t, .4 + op, .6 + op, 1.8, 2.2), 7)
kk = k.kopia().na_ziemi(dosun=False)
k.miks(kk, ss((t - 1.6) / .3))
zapisz("wylazi", k, False, "start: cały pod ziemią, tylko dłonie sięgają brzegu; brzeg dziury ok. 0,44 m przed osią startu; koniec w pozie „idle”", k.w_miejscu())

# ---- przez_okno: parapet 0,8 m ----
T = 67
t = np.arange(T) / FPS
PAR_Y, PAR_Z = -.55, .80
k = Klip(np.repeat(STOI.L, T, 0), np.repeat(STOI.h, T, 0))
hz0 = STOI.h[0, 2]
k.h[:, 1] = klucze(t, [0, .35, .8, 1.15, 1.55, 2.2], [0, -.10, -.42, -.80, -1.08, -1.20])
k.h[:, 2] = klucze(t, [0, .35, .8, 1.15, 1.55, 1.85, 2.2], [hz0, hz0 - .03, 1.03, 1.02, .80, .84, hz0])
poch = klucze(t, [0, .35, .8, 1.15, 1.5, 2.2], [0, 24, 48, 44, 34, 0])
k.dodaj("Hips", X, poch * .55)
k.kregoslup(X, poch * .75, -poch * .55)
k.dodaj("Hips", Z, klucze(t, [0, .5, .9, 1.4, 2.2], [0, -8, -24, 10, 0]))
for s, zn, op in (("Right", -1, 0.), ("Left", 1, .42)):
    x = zn * .11
    # stopa: odbicie, nad parapet, w dół po drugiej stronie
    st = STOI.fk()[1][0, I[s + "Foot"]]
    kc = -1.20 + (st[1] - RP[I["Hips"]][1])
    z1 = st[2]
    if s == "Right":  # prowadząca: kolano w górę, nad parapetem przed biodrami
        cel = klucze(t, [0, .28, .50, .70, .92, 1.20, 2.2],
                     [tuple(st), tuple(st), (x * 1.5, -.33, .72), (x * 1.7, PAR_Y - .02, 1.03), (x * 1.6, PAR_Y - .32, .84), (st[0], kc, z1), (st[0], kc, z1)])
    else:  # zakroczna: zostaje za biodrami, przeciągnięta po parapecie
        cel = klucze(t, [0, .72, 1.02, 1.30, 1.52, 1.78, 2.2],
                     [tuple(st), tuple(st), (x * 1.8, PAR_Y + .24, .96), (x * 2.2, PAR_Y - .02, 1.01), (x * 1.9, PAR_Y - .32, .72), (st[0], kc, z1), (st[0], kc, z1)])
    u = okno(t, .32 + op, .55 + op, .85 + op, 1.15 + op * .9)[:, None]
    bg = np.array([.12 * zn, -1, .2]) * (1 - u) + np.array([.9 * zn, -.6, .5]) * u
    k.noga(s, cel, biegun=bg)
    k.stopa(s, klucze(t, [0, .28 + op, .42 + op, .7 + op, 1.1 + op * .9, 1.25 + op * .9, 2.2], [0, 0, 40, 35, 15, 0, 0]), 8)
for s, zn, a, b in (("Left", 1, .12, 1.25), ("Right", -1, .25, 1.5)):
    cel = np.array([zn * .30, PAR_Y + .02, PAR_Z + .035])
    k.reka(s, cel, np.array([.9 * zn, .6, .5]), palce=np.array([-.05 * zn, -1, -.1]), dlon=np.array([0, 0, -1.]), w=okno(t, a, a + .3, b, b + .4))
    k.palce(s, .3, 6)
kk = k.kopia().na_ziemi(dosun=False)
k.miks(kk, ss((t - 1.6) / .3))
zapisz("przez_okno", k, False, "parapet: góra 0,80 m, oś 0,55 m przed postacią, głębokość do 0,25 m", k.w_miejscu())

# ---- trafienia z boku i w brzuch ----
def lustro(k):
    """lewa ↔ prawa; w osiach świata odbicie względem płaszczyzny YZ"""
    para = [I[("Right" + n[4:]) if n.startswith("Left") else ("Left" + n[5:]) if n.startswith("Right") else n] for n in K]
    return Klip(k.L[:, para] * np.array([1, 1, -1, -1.]), k.h * np.array([-1, 1, 1.]))


def trafienie(nazwa_, zr, klatki, uwagi, odbij=False):
    k = zrodlo(zr).czas(klucze(np.arange(24) / 23, [0, .25, 1], klatki))
    if odbij:
        k = lustro(k)
    T = len(k)
    t = np.arange(T) / (T - 1)
    k.miks(STOI, 1 - .92 * okno(t, 0, .16, .5, 1), kosci=GORA)
    k.miks(STOI, 1 - okno(t, 0, .2, .6, 1), kosci=NOGI + ["Hips"])
    for s in ("Left", "Right"):
        k.palce(s, .33, 4)
    k.na_ziemi()
    k.w_miejscu()
    zapisz(nazwa_, k, False, uwagi)


trafienie("trafiony_l", "SideHit", [0, 8, 29], "tułów złożony w bok, jedna strona")
trafienie("trafiony_p", "SideHit", [0, 8, 29], "tułów złożony w bok, druga strona", True)
trafienie("trafiony_brzuch", "BigStomachHit", [0, 12, 42], "zgięty wpół")

# ---- pada_przod: osuwa się na kolana i na twarz ----
k = zrodlo("DeathFromTheFront").czas(klucze(np.arange(58) / 57, [0, .15, .6, 1], [4, 22, 64, 92]))
T = len(k)
t = np.arange(T) / (T - 1)
k.miks(STOI, .8 * (1 - ss(t / .14)), kosci=GORA)
for s in ("Left", "Right"):
    k.palce(s, .3, 5)
k.na_ziemi(dosun=False).dlonie_nad_ziemia()
zapisz("pada_przod", k, False, "kończy leżąc na brzuchu", k.w_miejscu())
LEZY_B = k.poza(-1)

# ---- wstaje_brzuch ----
k = zrodlo("GettingUpStomach").czas(klucze(np.arange(97) / 96, [0, .25, .8, 1], [58, 88, 160, 190]))
T = len(k)
t = np.arange(T) / (T - 1)
k.h[:, :2] -= k.h[:1, :2] - RP[I["Hips"]][:2]
k.miks(LEZY_B, 1 - ss(t / .2), biodra=False)
w = 1 - ss(t / .2)
k.h[:, 2] = k.h[:, 2] * (1 - w) + LEZY_B.h[0, 2] * w
k.miks(STOI, ss((t - .62) / .38), kosci=GORA)
k.miks(STOI, ss((t - .8) / .2), kosci=NOGI)
wz = ss((t - .8) / .2)
k.h[:, 2] = k.h[:, 2] * (1 - wz) + STOI.h[0, 2] * wz
k.L[:, I["Hips"]] = slerp(k.L[:, I["Hips"]], np.repeat(STOI.L[:, I["Hips"]], T, 0), wz)
for s in ("Left", "Right"):
    k.palce(s, .3, 5)
k.na_ziemi(dosun=False).dlonie_nad_ziemia()
zapisz("wstaje_brzuch", k, False, "zaczyna w pozie końcowej „pada_przod” i „przez_okno2”, kończy w pozie „idle”", k.w_miejscu())

# ---- bark: rzuca się na drzwi całym ciałem, jedno uderzenie na pętlę ----
T = 43
t = np.arange(T) / (T - 1)
b = klucze(t, [0, .22, .42, .50, .58, .80, 1], [.35, 0, .45, 1, .94, .5, .35])  # 0 odchylony … 1 w drzwiach
k = Klip(np.repeat(STOI.L, T, 0), np.repeat(STOI.h, T, 0))
k.h[:, 1] += .10 - .34 * b
k.h[:, 2] -= .03 + .05 * b
k.dodaj("Hips", Z, 34 + 6 * b)
k.kregoslup(X, 4 + 16 * b, 8)
k.dodaj("Spine2", Z, 16)
k.dodaj("Spine1", Yy, -5 + 12 * b)
k.glowa(10 + 14 * b, -12 - 8 * b, 24 * (1 - b), .8)
st = STOI.fk()[1][0]
for s, zn, dy in (("Left", 1, -.02), ("Right", -1, .30)):
    k.noga(s, np.repeat((st[I[s + "Foot"]] + np.array([zn * .05, dy, 0]))[None], T, 0))
rece_w_dol(k, 34, 40, przod=(16, 10), bok=(16, 14), kolys=np.stack([-26 * b + 12, 22 * b - 8], -1))
k.na_ziemi(dosun=False)
k.w_miejscu()
zapisz("bark", k, True, "barkiem w drzwi; uderzenie w t = 0,50 pętli")

# ---- przez_okno2: przewala się brzuchem przez parapet i spada na podłogę ----
T = 79
t = np.arange(T) / FPS
k = Klip(np.repeat(STOI.L, T, 0), np.repeat(STOI.h, T, 0))
poch = klucze(t, [0, .35, .75, 1.15, 1.55, 1.95, 2.25, 2.6], [0, 22, 62, 88, 122, 112, 92, 90])
k.dodaj("Hips", X, poch)
for s, op in (("Left", 0.), ("Right", .12)):  # nogi stoją na ziemi, potem wloką się za tułowiem
    k.dodaj(s + "UpLeg", X, -poch * (1 - ss((t - .35 - op) / .55)) - 24 * okno(t, 1.35, 1.6, 1.8, 2.15))
    k.dodaj(s + "Leg", X, 46 * okno(t, .8 + op, 1.15 + op, 1.5 + op, 2.1))
k.kregoslup(X, 12 * okno(t, .2, .6, .9, 1.3) - 10 * okno(t, 1.6, 1.9, 2.1, 2.5), -34 * okno(t, .5, .9, 1.3, 1.7) + 26 * okno(t, 1.4, 1.7, 1.9, 2.2))
k.h[:, 1] = klucze(t, [0, .35, .75, 1.15, 1.55, 1.95, 2.25, 2.6], [0, -.06, -.20, -.44, -.72, -1.05, -1.22, -1.25])
k.h[:, 2] = klucze(t, [0, .35, .75, 1.15, 1.55, 1.85, 2.10, 2.25, 2.6], [hz0, hz0 - .02, .99, .97, .90, .55, .24, .17, LEZY_B.h[0, 2]])
wz = ss((t - 1.95) / .4)
k.miks(LEZY_B, wz, biodra=False)
for s, zn, op in (("Left", 1, 0.), ("Right", -1, .14)):
    cel = klucze(t, [0, .30 + op, 1.10, 1.42 + op, 1.75, 2.6],
                 [(zn * .30, PAR_Y + .04, PAR_Z + .035), (zn * .30, PAR_Y + .02, PAR_Z + .035), (zn * .30, PAR_Y - .06, PAR_Z + .035), (zn * .22, -1.20, .35), (zn * .26, -1.42, POD + .035), (zn * .26, -1.62, POD + .035)])
    k.reka(s, cel, np.array([.9 * zn, .4, .5]), palce=np.array([-.05 * zn, -1, -.2]), dlon=np.array([0, -.1, -1.]), w=okno(t, .08 + op, .32 + op, 1.95, 2.35))
    k.palce(s, .28, 6)
k.dlonie_nad_ziemia(ss((t - 1.6) / .25))
for _ in range(6):  # podparcie i lądowanie przeskakują łokciem między klatkami
    for i in [I[x] for x in RECE]:
        q = k.L[:, i]
        q = q * np.where(np.cumprod(np.concatenate([[1.], np.sign((q[1:] * q[:-1]).sum(-1))]))[:, None] < 0, -1, 1)
        k.L[1:-1, i] = norm(q[:-2] + 2 * q[1:-1] + q[2:])
zapisz("przez_okno2", k, False, "parapet jak w „przez_okno”, tylko do środka; kończy leżąc na brzuchu 1,25 m dalej", k.w_miejscu())

# ---- plonie: konwulsje, zasłania twarz ----
T = 46
k = zrodlo("InjuredHurtingIdle").tempo(T, 100, 100)
b = zrodlo("InjuredHurtingIdle")
k = b.czas(66 + 14 * (1 - np.cos(2 * np.pi * np.arange(T) / (T - 1))) / 2)
k.miks(STOI, .55, kosci=["Spine", "Spine1", "Spine2", "Neck", "Head"])
dr = np.stack([sum(fala(T, c, g) for c, g in ((7, .1 * i), (11, .37 * i), (4, .21 * i))) / 3 for i in range(6)], -1)
k.kregoslup(X, 6 * dr[:, 0], 0)
k.kregoslup(Z, 14 + 5 * dr[:, 2] + 6 * fala(T, 1), 0)
k.glowa(26 + 9 * dr[:, 1], 14 + 9 * dr[:, 3], 22 + 6 * dr[:, 4], .9)
_, P = k.fk()
D, _ = k.fk()
gl = P[:, I["Head"]] + qr(D[:, I["Head"]], np.array([0, -.10, .10]))
prz = qr(D[:, I["Head"]], np.array([0, -1., 0]))
for s, zn, dz, da, i in (("Right", -1, .05, .13, 4), ("Left", 1, -.03, .19, 5)):
    bok = qr(D[:, I["Head"]], X)
    cel = gl + prz * da + bok * zn * .085 + Z * dz + .018 * dr[:, [i]] * np.array([1, 1, 1.])
    k.reka(s, cel, np.array([.9 * zn, -.1, -1]), palce=norm(-bok * zn * .75 + Z * .7 + .12 * dr[:, [i - 1]] * prz), dlon=prz * .8 + Z * .2)
    k.palce(s, .28 + .12 * dr[:, i], 9)
k.na_ziemi()
k.w_miejscu()
zapisz("plonie", k, True, "zasłania twarz, drgawki; pętla")


# ---- domknięcie pętli, prędkości, zapis ----
def predkosc(k):
    """prędkość cofania stopy w podporze [m/s]"""
    v = []
    for s in ("Left", "Right"):
        sp = k.podeszwy()[s]
        for j in (0, 1):
            z, y = sp[:, j, 2], sp[:, j, 1]
            dy = np.gradient(y) * FPS
            v += list(dy[(z < POD + .02) & (dy > .05)])
    return float(np.median(v)) if v else 0.0


def kontrola(n, k, petla):
    """najniższy punkt podeszwy, największy obrót kości między klatkami i na styku pętli"""
    sp = k.podeszwy()
    z = min(sp[s][:, :, 2].min() for s in sp) - POD

    def kat(a, b):
        return np.degrees(2 * np.arccos(np.clip(np.abs((a * b).sum(-1)), 0, 1)))
    kr = kat(k.L[1:], k.L[:-1])
    i = np.unravel_index(kr.argmax(), kr.shape)
    t = f"{n:15s} podeszwa min {z * 100:6.1f} cm, skok {kr.max():5.1f}° ({K[i[1]]} kl. {i[0]})"
    if petla:
        t += f", styk {kat(k.L[-1], k.L[0]).max():.2f}°, biodra {np.abs(k.h[-1] - k.h[0]).max() * 1000:.2f} mm"
    print(t)


info, wy = {}, {}
for n, k in G.items():
    petla, uw = UW[n]
    if petla:
        # różnica końców rozłożona na cały klip
        T = len(k)
        rampa = np.arange(T) / (T - 1)
        for i in range(NB):
            br = qm(qi(k.L[-1, i]), k.L[0, i])
            k.L[:, i] = qm(k.L[:, i], slerp(np.tile([1., 0, 0, 0], (T, 1)), np.tile(br, (T, 1)), rampa))
        k.h += rampa[:, None] * (k.h[0] - k.h[-1])
    kontrola(n, k, petla)
    # ciągłość znaku i obrót w osiach kości
    q = qm(qm(qi(RQ)[None], k.L), RQ[None])
    for f in range(1, len(q)):
        q[f] = np.where((q[f] * q[f - 1]).sum(-1, keepdims=True) < 0, -q[f], q[f])
    wy[n + "_q"] = q
    wy[n + "_h"] = k.h
    v = {"chod1": 1, "chod2": 1, "bieg": 1}.get(n) and predkosc(k)
    if n == "pelznie":
        v = VP
    info[n] = dict(klatek=len(k), sekund=round((len(k) - 1) / FPS, 3), petla=petla, predkosc_m_s=round(v, 2) if v else 0.0, uwagi=uw)
    if n in DROGA:
        d = DROGA[n]
        # układ Unity: x = −x, z = −y
        krok = [*range(0, len(d), 3)] + ([len(d) - 1] if (len(d) - 1) % 3 else [])
        info[n]["droga_xz_m"] = [round(-float(d[-1, 0] - d[0, 0]), 3), round(-float(d[-1, 1] - d[0, 1]), 3)]
        info[n]["droga_klucze_t_x_z"] = [[round(f / FPS, 3), round(-float(d[f, 0] - d[0, 0]), 3), round(-float(d[f, 1] - d[0, 1]), 3)] for f in krok]
np.savez_compressed(os.path.join(KL, "_gotowe.npz"), nazwy=np.array(list(G)), **wy)
json.dump(info, open(os.path.join(REPO, "build", "zombie", "animacje.json"), "w"), ensure_ascii=False, indent=1)
for n, i in info.items():
    print(n, {a: b for a, b in i.items() if a not in ("uwagi", "droga_klucze_t_x_z")})

if len(sys.argv) > 1:
    from PIL import Image, ImageDraw
    PARY = [(i, ROD[i]) for i in range(NB) if ROD[i] >= 0]
    W, N, H = 150, 12, 170
    im = Image.new("RGB", (W * N + 90, len(G) * H), (20, 20, 24))
    d = ImageDraw.Draw(im)
    kat = np.radians(35)
    for w_, (n, k) in enumerate(G.items()):
        _, P = k.fk()
        sp = k.podeszwy()
        y0 = w_ * H + H - 12
        d.text((4, w_ * H + 60), n, fill=(255, 255, 255))
        d.line([(90, y0), (im.width, y0)], fill=(80, 80, 80))
        for c in range(N):
            f = round(c * (len(k) - 1) / (N - 1))
            dx = DROGA[n][f] if n in DROGA else np.zeros(2)

            def pr(q):
                return (90 + c * W + W / 2 + (-(q[1]) * np.cos(kat) + q[0] * np.sin(kat)) * 80, y0 - (q[2] - POD) * 80)
            for i, p in PARY:
                kol = (255, 140, 90) if "Left" in K[i] else (110, 170, 255) if "Right" in K[i] else (230, 230, 230)
                d.line([pr(P[f, i]), pr(P[f, p])], fill=kol, width=3 if "Hand" not in K[i][5:] else 1)
            h = P[f, I["Head"]]
            for s in ("Left", "Right"):
                q = sp[s][f]
                d.line([pr(q[0]), pr(q[1]), pr(q[2])], fill=(90, 220, 90))
            d.text((92 + c * W, w_ * H + 2), str(f), fill=(140, 140, 140))
    im.save(sys.argv[1])
