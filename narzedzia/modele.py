"""Pobrane modele (Sketchfab CC BY 4.0 i Poly Haven CC0, autorzy w docs/CREDITS.md) w postaci dla wnetrze.py: części jako tablice numpy i przerobione tekstury.

build/modele/{light_bulb,old_fridge,old_kettle_with_lid,soviet_enamel_mug,old_wooden_chair}.glb -> build/modele/{zarowka,lodowka,czajnik,kubek,krzeslo}.npz, build/tekstury/{lodowka_a,lodowka_b,lodowka_polka,czajnik,czajnik_pokr,zarowka,banka}_*
Osie modeli: +Z góra, front lodówki −Y. Jednostki: metry (czajnik jeszcze nieprzeskalowany).
.venv/bin/python -I narzedzia/modele.py"""
import json, os, struct
import cv2
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); SRC, TEX = (os.path.join(ROOT, 'build', d) for d in ('modele', 'tekstury'))
s2l = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
l2s = lambda c: np.where(np.clip(c, 0, 1) <= .0031308, np.clip(c, 0, 1) * 12.92, 1.055 * np.clip(c, 1e-9, 1) ** (1 / 2.4) - .055)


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


class Gltf(Glb):
    """Poly Haven: .gltf z osobnym .bin i teksturami (narzedzia/pobierz_modele.py)."""
    def __init__(self, nazwa):
        self.d = os.path.join(SRC, nazwa); self.j = json.load(open(os.path.join(self.d, nazwa + '.gltf'))); self.b = open(os.path.join(self.d, nazwa + '.bin'), 'rb').read(); self.o = 0; self.n = nazwa

    def mapy(self):
        k, a, n = (cv2.imread(os.path.join(self.d, 'textures', f'{self.n}_{m}_1k.jpg')) for m in ('diff', 'arm', 'nor_gl')); return s2l(k.astype(np.float32) / 255)[..., ::-1], a, n


def wytnij(s, k):
    """Część siatki: trójkąty z maską k, bez nieużywanych wierzchołków."""
    V, N, U, F = s; F = F[k]; u, i = np.unique(F, return_inverse=True); return V[u], N[u], U[u], i.reshape(-1, 3)


def polacz(*s):
    o = np.cumsum([0] + [len(x[0]) for x in s]); return tuple(np.concatenate([x[k] for x in s]) for k in range(3)) + (np.concatenate([x[3] + o[i] for i, x in enumerate(s)]),)


def zapisz(nazwa, czesci):
    np.savez(os.path.join(SRC, nazwa + '.npz'), **{f'{c}_{k}': v for c, s in czesci.items() for k, v in zip('VNUF', s)}); print(nazwa, {c: len(s[3]) for c, s in czesci.items()})


mniej = lambda im, bok: cv2.resize(im, (bok, bok), interpolation=cv2.INTER_AREA)


def tekstura(nazwa, kolor, mr, normalna, alfa=False):
    if alfa: cv2.imwrite(os.path.join(TEX, nazwa + '_kolor.png'), kolor)
    else: cv2.imwrite(os.path.join(TEX, nazwa + '_kolor.jpg'), kolor[..., :3], [cv2.IMWRITE_JPEG_QUALITY, 93])
    mr = mr.copy(); mr[..., 2] = 255; mr[..., 0] = mr[..., 0] * .35      # pełny metal w ciemnej izbie nie ma czego odbijać i czernieje
    for k, im in (('_mr', mr), ('_normal', normalna)): cv2.imwrite(os.path.join(TEX, nazwa + k + '.jpg'), im[..., :3], [cv2.IMWRITE_JPEG_QUALITY, 93])


def lodowka():
    g = Glb('old_fridge.glb'); s = g.siatki(); V, N, U, F = s['Box028']; c = V[F].mean(1); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True).clip(1e-12)
    # Skorupa z zewnątrz; ościeże i komora to „wnęka”: przy zamkniętych drzwiach zasłonięte, więc bez światła w lightmapie
    skorupa = ((np.abs(c[:, 0]) > .29) & (n[:, 0] * c[:, 0] > 0)) | ((c[:, 2] > 1.2) & (n[:, 2] > .3)) | ((c[:, 2] < .07) & (n[:, 2] < -.3)) | ((c[:, 1] > .24) & (n[:, 1] > .3))
    P = polacz(s['Object007'], s['Object008'])      # ruszt ma własny wycinek tekstury z alfą
    zapisz('lodowka', dict(korpus=wytnij(s['Box028'], skorupa), okucia=polacz(*[s[k] for k in ('Box037', 'Cylinder010', 'Cylinder013', 'Cylinder014', 'Cylinder015')]),
        wneka_a=polacz(wytnij(s['Box028'], ~skorupa), *[s[k] for k in ('Box029', 'Box030', 'Box036', 'Box039', 'Object006', 'Cylinder009', 'Cylinder011', *(f'Box0{i}' for i in (38, 40, 41, 42, 43, 44, 45, 46)))]),
        wneka_b=s['Cylinder012'], polki=(P[0], P[1], np.stack([(P[2][:, 0] * 2048 - 1536) / 416, 1 - ((1 - P[2][:, 1]) * 2048 - 610) / 300], 1), P[3]), drzwi=polacz(s['Box031'], s['Box035']), drzwi_wn=polacz(*[s[k] for k in ('Box032', 'Box033', 'Box034', 'Box047', 'Object005')])))
    for nazwa, i in (('lodowka_a', 0), ('lodowka_b', 3)):
        kol, mr, nor = (g.obraz(i + k) for k in range(3)); kol = kol.astype(np.float32); mr = mr.copy(); nor = nor.copy()
        if nazwa == 'lodowka_b':   # zdjęte magnesy: kolor i szorstkość z czystego lakieru obok, relief naklejek wygładzony
            x0, x1, y0, y1, d = 262, 706, 2520, 2932, 415; m = np.zeros(kol.shape[:2], np.float32); m[y0:y1, x0:x1] = 1; m = cv2.GaussianBlur(m, (0, 0), 9)[..., None]; m[y0 + 24:y1 - 20, x0 + 24:x1 - 24] = 1
            for im in (kol, mr): im[:] = im * (1 - m) + np.roll(im, d, 0) * m
            a, b = nor[y0:y1, x0 - 12:x0].mean(1), nor[y0:y1, x1:x1 + 12].mean(1); t = np.linspace(0, 1, x1 - x0)[None, :, None]; nor[y0:y1, x0:x1] = cv2.GaussianBlur((a[:, None] * (1 - t) + b[:, None] * t).astype(np.float32), (0, 0), 7).round()
        ao = mr[..., 2:3].astype(np.float32) / 255; kol[..., :3] = l2s(s2l(kol[..., :3] / 255) * np.maximum(ao, .3) ** .8) * 255; tekstura(nazwa, mniej(kol[..., :3], 2048), mniej(mr, 2048), mniej(nor, 2048))
        if i == 0: tekstura('lodowka_polka', mniej(kol, 2048)[610:910, 1536:1952], mniej(mr, 2048)[610:910, 1536:1952], mniej(nor, 2048)[610:910, 1536:1952], True)


def czajnik():
    """Czerwona emalia: jasność i rdza z oryginału, pałąk zostaje stalowy."""
    g = Glb('old_kettle_with_lid.glb'); s = g.siatki(); K, L = s['Cylinder.001'], s['Cylinder.003']; L = (L[0] - (0, 0, L[0][:, 2].min() - .598), *L[1:]); zapisz('czajnik', dict(korpus=K, pokrywka=L))
    for nazwa, i, bok in (('czajnik', 0, 1024), ('czajnik_pokr', 3, 512)):
        kol, mr, nor = (g.obraz(i + k) for k in range(3)); c = s2l(mniej(kol[..., :3], bok).astype(np.float32) / 255)[..., ::-1]; mr = mniej(mr, bok).copy(); l = c @ np.array([.2126, .7152, .0722], np.float32)
        rdza = np.clip((c.max(-1) - c.min(-1)) / c.max(-1).clip(1e-4) * 2.2 - .95, 0, 1); h, w = l.shape; yy, xx = np.mgrid[0:h, 0:w] / float(bok); palak = (xx > .925) & (yy < .615) if i == 0 else np.zeros_like(l, bool)
        emalia = np.array([.33, .010, .014]) * np.clip(l / np.percentile(l, 70), .12, 1.15)[..., None] ** .8; wy = emalia * (1 - rdza[..., None]) + c * np.array([.42, .32, .28]) * rdza[..., None]; wy[palak] = c[palak] * .35      # odpryski przy krawędziach ciemne jak w kadrach
        r = mr[..., 1].astype(np.float32) / 255; r = np.where(palak, r, (.13 + .25 * np.clip(r - .35, 0, 1)) * (1 - rdza) + .8 * rdza); mr[..., 1] = (r * 255).astype(np.uint8); mr[..., 0] = np.where(palak, 200, 0); tekstura(nazwa, (l2s(wy)[..., ::-1] * 255).astype(np.uint8), mr, mniej(nor, bok))


def zarowka():
    """Surowe metry modelu: gwint w dół, bańka w górę; żarnik wydzielony po obszarze tekstury świecenia."""
    g = Glb('light_bulb.glb'); s = {k: v for k, v in zip(('banka', 'trzonek'), g.siatki(False).values())}; T = s['trzonek']; u = T[2][T[3]].mean(1); z = (u[:, 0] > .86) & (u[:, 1] > .60) & (u[:, 1] < .78)
    zapisz('zarowka', dict(banka=s['banka'], trzonek=wytnij(T, ~z), zarnik=wytnij(T, z)))
    mr, nor = (mniej(g.obraz(i), 1024) for i in (1, 3)); tekstura('zarowka', mniej(g.obraz(4), 1024), mr, nor); tekstura('banka', mniej(g.obraz(0), 1024), mr, nor, True)


bgr = lambda c: (l2s(c)[..., ::-1] * 255).astype(np.uint8)


def poly_haven():
    """Garnek w granatowej emalii z brązową pokrywką i termos brązowy z białym kubkiem, jak na nagraniach; łopata i opona bez zmian."""
    g = Gltf('pot_enamel_01'); s = g.siatki(False); P, B = (tuple(np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1) if i < 2 else q for i, q in enumerate(s[k])) for k in sorted(s, key=lambda k: s[k][0][:, 1].min(), reverse=True))
    r = np.hypot(*P[0][:, :2].T).max(); ucha = (np.hypot(B[0][:, 0], B[0][:, 1])[B[3]] > r * 1.06).all(1); zapisz('garnek', dict(korpus=wytnij(B, ~ucha), ucha=wytnij(B, ucha), pokrywka=P))
    k, a, n = g.mapy(); ao = a[..., 2:3] / 255.; tekstura('garnek', bgr(np.array([.022, .045, .19]) * (.55 + .45 * ao)), a, n); tekstura('garnek_pokr', bgr(k * .8), a, n)
    g = Gltf('plastic_thermos'); zapisz('termos', dict(korpus=g.siatki().popitem()[1])); k, a, n = g.mapy(); l = k @ np.array([.2126, .7152, .0722]); oliwka = np.clip((k[..., 1] / k[..., 2].clip(1e-3) - 1.8) * 1.5, 0, 1)[..., None]
    tekstura('termos', bgr(np.clip(np.array([.15, .050, .030]) * (l / np.median(l[oliwka[..., 0] > .8]))[..., None] * oliwka + l[..., None] * np.array([1.25, 1.22, 1.12]) * (1 - oliwka), 0, .8)), a, n)
    for nazwa, m in (('lopata', 'rusted_spade_01'), ('opona', 'old_tyre')): g = Gltf(m); zapisz(nazwa, dict(korpus=g.siatki().popitem()[1])); k, a, n = g.mapy(); tekstura(nazwa, bgr(k), a, n)


def kubek():
    """Biała emalia z czarnym brzegiem; odpryski zostają, wnętrze lekko przybrudzone. Zero modelu: środek dna."""
    g = Glb('soviet_enamel_mug.glb'); V, N, U, F = g.siatki().popitem()[1]; r = np.ptp(V[:, 1]) / 2; zapisz('kubek', dict(korpus=((V - (V[:, 0].min() + r, 0, V[:, 2].min())) / np.ptp(V[:, 2]), N, U, F)))
    kol, mr, nor = (mniej(g.obraz(i)[..., :3], 1024) for i in range(3)); c = s2l(kol.astype(np.float32) / 255)[..., ::-1]; l = c[..., 0] / np.percentile(c[..., 0], 80); czern = np.clip((.22 - l) / .15, 0, 1)[..., None]
    czern[:, :230] = 0; brud = np.clip(l, 0, 1)[..., None] ** .25; wy = np.array([.66, .65, .61]) * (brud * (1 - czern)) + np.array([.016, .016, .020]) * czern; mr = mr.copy(); mr[..., 1] = 45 + 60 * czern[..., 0]; mr[..., 0] = 0; tekstura('kubek', bgr(wy), mr, nor)


def krzeslo():
    """Drewniane krzesło bez białej poduszki: jej siatka spłaszczona do siedziska, tekstura podmieniona na drewno siedziska."""
    g = Glb('old_wooden_chair.glb'); V, N, U, F = g.siatki().popitem()[1]; V, N = V.copy(), N.copy(); T = [mniej(g.obraz(i)[..., :3], 2048) for i in range(3)]
    p = (U[:, 0] > .535) & (U[:, 0] < .775) & (U[:, 1] > .55) & (U[:, 1] < .985) & (V[:, 2] > .47) & (V[:, 2] < .56) & (V[:, 1] < .2); q = (U[:, 0] > .77) & (U[:, 1] > .055) & (U[:, 1] < .52) & (V[:, 2] > .4); zs = np.median(V[q & (N[:, 2] > .7), 2]); print('poduszka', p.sum(), 'siedzisko z', zs, V[p, 2].min(), V[p, 2].max())
    V[p, 2] = np.minimum(V[p, 2], zs + .001); N[p] = (0, 0, 1)
    x0, x1, y0, y1 = (int(2048 * k) for k in (.548, .769, .52, .995)); x2, x3, y2, y3 = (int(2048 * k) for k in (.785, .985, .10, .47))
    for t in T: t[y0:y1, x0:x1] = cv2.resize(t[y2:y3, x2:x3], (x1 - x0, y1 - y0), interpolation=cv2.INTER_CUBIC)
    zapisz('krzeslo', dict(korpus=(V, N, U, F))); tekstura('krzeslo', *T)


def lampa():
    """Lampa naftowa: zero w środku podstawy; miedź przyciemniona do zardzewiałego brązu z nagrania, klosz osobno."""
    g = Glb('oil_lamp_lowpoly.glb'); s = list(g.siatki().values()); zapisz('lampa', dict(korpus=s[0], klosz=s[1]))
    k = g.obraz(0); im = np.dstack([bgr(s2l(k[..., :3].astype(np.float32) / 255)[..., ::-1] * (.34, .27, .24)), k[..., 3]]); tekstura('lampa', mniej(im, 1024), mniej(g.obraz(1), 1024), mniej(g.obraz(2), 1024), True); tekstura('klosz', mniej(g.obraz(3), 1024), mniej(g.obraz(4), 1024), mniej(g.obraz(5), 1024), True)


def _mapy(g, i, bok):
    """Kolor (liniowe RGB), mr i normalna z trzech kolejnych obrazów."""
    kol, mr, nor = (mniej(o[..., :3] if o.ndim == 3 else cv2.cvtColor(o, cv2.COLOR_GRAY2BGR), bok) for o in (g.obraz(i + k) for k in range(3))); return s2l(kol.astype(np.float32) / 255)[..., ::-1], mr.copy(), nor


def stol_okragly():
    """Stół okrągły: średnica 1, wysokość 1, zero na podłodze pośrodku; politura jaśniejsza i mniej czerwona, jak blat na kadrach pokoju."""
    g = Glb('round_wooden_table_free_dl.glb'); V, N, U, F = g.siatki().popitem()[1]; lo, hi = V.min(0), V.max(0); k = np.array([np.ptp(V[:, 0]), np.ptp(V[:, 1]), np.ptp(V[:, 2])]); zapisz('stol_okragly', dict(korpus=((V - [*(lo + hi)[:2] / 2, lo[2]]) / k, N * k / np.linalg.norm(N * k, axis=1, keepdims=True), U, F)))
    c, mr, nor = _mapy(g, 0, 1024); l = (c @ np.array([.2126, .7152, .0722], np.float32))[..., None]; tekstura('stol_okragly', bgr(np.clip((c * .6 + l * np.array([1.35, .95, .62]) * .4) * 1.35, 0, .8)), mr, nor)


def misa():
    """Miska: zielona emalia rozjaśniona do kremowobiałej, rdza i odpryski zostają. Średnica 1, zero pod dnem."""
    g = Glb('bowl.glb'); V, N, U, F = g.siatki().popitem()[1]; zapisz('misa', dict(korpus=((V - (0, 0, V[:, 2].min())) / np.ptp(V[:, 0]), N, U, F)))
    c, mr, nor = _mapy(g, 0, 1024); l = c @ np.array([.2126, .7152, .0722], np.float32); czysta = np.clip((c[..., 1] / c[..., 0].clip(1e-3) - .95) * 2.5, 0, 1)[..., None] * np.clip((l / np.median(l) - .35) * 2, 0, 1)[..., None]
    wy = c * .8 * (1 - czysta) + np.array([.64, .62, .54]) * np.clip(l / np.percentile(l, 75), .4, 1.05)[..., None] ** .5 * czysta; mr[..., 1] = np.where(czysta[..., 0] > .5, mr[..., 1] * .45, mr[..., 1]); mr[..., 0] = 0; tekstura('misa', bgr(np.clip(wy, 0, .8)), mr, nor)


def kanka():
    g = Glb('old_metal_rusty_post-war_milk_can.glb'); zapisz('kanka', dict(korpus=polacz(*g.siatki().values()))); c, mr, nor = _mapy(g, 0, 1024); tekstura('kanka', bgr(np.clip(c * 1.25, 0, .8)), mr, nor)


def wiadra():
    """Dwa zardzewiałe wiadra: pierwsze bez zmian, drugie z czterech materiałów złożonych w jeden atlas 2×2 i postawione prosto."""
    g = Glb('bucket.glb'); zapisz('wiadro_rdza', dict(korpus=polacz(*g.siatki().values()))); c, mr, nor = _mapy(g, 0, 1024); tekstura('wiadro_rdza', bgr(c), mr, nor)
    g = Glb('old_rusted_bucket_v3.glb'); s = list(g.siatki(False).values()); wy = [np.zeros((1024, 1024, 3), np.uint8) for _ in range(3)]; czesci = []
    for i, (V, N, U, F) in enumerate(s):
        w, k = divmod(i, 2); c, mr, nor = _mapy(g, 3 * i, 512)
        for a, b in zip(wy, (bgr(c), mr, nor)): a[w * 512:w * 512 + 512, k * 512:k * 512 + 512] = b
        czesci.append((V, N, np.stack([(U[:, 0] + k) / 2, (U[:, 1] + 1 - w) / 2], 1), F))
    V, N, U, F = polacz(*czesci); zapisz('wiadro_cynk', dict(korpus=((V - (0, 0, V[:, 2].min())) * (.30 / 3.5), N, U, F))); tekstura('wiadro_cynk', *wy)


def telewizor():
    """Z telewizora tylko gałka i łuki skal: reszta frontu jest z nagrania (wnetrze.py). Gałka: zero w środku podstawy, oś −Y. Listwa 32 × 338 mm."""
    g = Glb('retro_tv.glb'); V, N, U, F = g.siatki().popitem()[1]; c = V[F].mean(1); k = (np.abs(c[:, 0] - .2126) < .0085) & (np.abs(c[:, 2] - .19655) < .0085) & (c[:, 1] < -.1079); V, N, U, F = wytnij((V, N, U, F), k); V = V - (.2126, -.1078, .19655)
    zapisz('tv', dict(galka=(V, N, .5 + V[:, [0, 2]] / .0158, F))); im = s2l(g.obraz(0)[..., :3].astype(np.float32) / 255)[..., ::-1]
    kap = cv2.resize(im[1030 - 80:1030 + 80, 898 - 80:898 + 80], (256, 256), interpolation=cv2.INTER_CUBIC).clip(0, 1).mean(-1, keepdims=True) * (1.02, 1., .95); r = np.hypot(*np.mgrid[-1:1:256j, -1:1:256j]); czolo = np.clip((.80 - r) * 12, 0, 1)[..., None]; plaska = np.full((256, 256, 3), (255, 128, 128), np.uint8)
    mr = np.zeros((256, 256, 3), np.uint8); mr[..., 1] = 90; mr[..., 0] = (czolo[..., 0] * 200).astype(np.uint8); tekstura('tv_galka', bgr(kap * (.10 + .90 * czolo)), mr, plaska)
    W, H, mm = 192, 2028, 6; l = cv2.resize(im[3360:3800, 2000:2800], (W, H), interpolation=cv2.INTER_CUBIC).clip(0, 1) * .45
    for zz, x in ((.245, 1855), (.195, 1778), (.145, 1932)):      # łuk skali: w atlasie obrócony o 90°
        d = np.maximum(im[1453 - 46:1453 + 46, x - 42:x + 42] - .06, 0).transpose(1, 0, 2); d *= (np.hypot(*np.mgrid[-42:42, -46:46]) < 40)[..., None]; d = cv2.resize(d, None, fx=mm / 3.08, fy=mm / 3.08, interpolation=cv2.INTER_CUBIC).clip(0, 1); y, h, w = int((.092 + .338 - zz) * 1000 * mm), *d.shape[:2]; l[y - h // 2:y - h // 2 + h, W // 2 - w // 2:W // 2 - w // 2 + w] += d
    ry = np.zeros((H * 4, W * 4), np.uint8); cv2.circle(ry, (W * 2, 110 * 4), 40 * 4, 255, 7 * 4, cv2.LINE_AA); cv2.circle(ry, (W * 2, 110 * 4), 16 * 4, 255, -1, cv2.LINE_AA)
    t = np.linspace(0, 1, 500); P = np.stack([96 + 26 * np.sin(t * 58) * (.55 + .45 * np.sin(t * 13 + 1)), 250 + 560 * t + 16 * np.sin(t * 58 + 1.2)], 1); cv2.polylines(ry, [(P * 4).astype(np.int32)], False, 200, 4 * 4, cv2.LINE_AA)      # napis z listwy, na nagraniu nieczytelny
    l += cv2.resize(ry, (W, H), interpolation=cv2.INTER_AREA)[..., None] / 255. * .34; mr = np.zeros((H, W, 3), np.uint8); mr[..., 1] = 95; tekstura('tv_listwa', bgr(np.clip(l, 0, .8)), mr, np.full((H, W, 3), (255, 128, 128), np.uint8))


if __name__ == '__main__': telewizor(); lampa(); lodowka(); czajnik(); zarowka(); kubek(); krzeslo(); poly_haven(); stol_okragly(); misa(); kanka(); wiadra()
