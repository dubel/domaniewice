"""Ortofoto wycinków wnętrza na płaszczyznach (oryginalne klatki w_*, bez rozjaśniania). Wynik build/orto/wn_<nazwa>.png (liniowo rozjaśnione wspólną skalą). Tylko obszary bez ludzi."""
import cv2; sys_ = __import__('sys'); sys_.path.insert(0, 'narzedzia/sfm')
from pokoj import *
PX = 400
def orto(n, g, klatki, o, u, v, w, h):
    """o = róg górny lewy, u/v = kierunki w prawo i w dół [m]."""
    m = model(g); a, b = np.meshgrid((np.arange(int(w * PX)) + .5) / PX, (np.arange(int(h * PX)) + .5) / PX); P = np.array(o) + a[..., None] * np.array(u) + b[..., None] * np.array(v); W = 0; Sm = 0
    for f in klatki:
        R, t, (fo, cx, cy, k) = m.cam(f + '.jpg'); q = P @ R.T + t; x, y = q[..., 0] / q[..., 2], q[..., 1] / q[..., 2]; r = 1 + k * (x * x + y * y); U, V = (fo * x * r + cx).astype(np.float32), (fo * y * r + cy).astype(np.float32)
        im = (cv2.imread('build/sfm/obrazy/' + f.replace('e_d', 'w_d') + '.jpg').astype(np.float32) / 255) ** 2.2; c = cv2.remap(im, U, V, cv2.INTER_CUBIC); ok = ((U > 4) & (V > 4) & (U < 1915) & (V < 1075) & (q[..., 2] > 0)).astype(np.float32)[..., None]; W = W + ok; Sm = Sm + c * ok
    c = Sm / np.maximum(W, 1); c *= .6 / np.percentile(c[W[..., 0] > 0].mean(-1), 98); cv2.imwrite(f'build/orto/wn_{n}.png', np.clip(c, 0, 1) ** (1 / 2.2) * 255); print(n, c.shape)
if __name__ == '__main__':
    d, r = (1, 0, 0), (0, -1, 0); dol = (0, 0, -1)
    orto('dywan', 'd', ['e_d0/t0068.80'], (.7, 6.6, .07), d, r, 1.5, 2.2)
    orto('dywan2', 'd', ['e_d0/t0067.00'], (.7, 6.6, .07), d, r, 1.5, 2.2)
    orto('mata', 'p', ['e_d2/t0165.96'], (4.42, 5.0, 1.5), (0, -1, 0), dol, 1.7, .65)
    orto('tapczan', 'p', ['e_d1/t0098.76'], (.2, 5.0, .5), d, r, 1.3, 1.6)
