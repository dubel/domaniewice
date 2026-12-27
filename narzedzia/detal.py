"""Kafle mikrodetalu dla web/materialy.js: build/tekstury/detal_{drewno,ziemia}.png (R jasność wzgl. średniej, G/B nachylenia), powtarzalne."""
import os, sys
sys.argv = [sys.argv[0], '_nic']; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tekstury import ROOT, cv2, load, np  # noqa: E402


def kafel(a, sig, sila):
    """Górnoprzepustowo, znormalizowane; zawijanie brzegów przez przenikanie z kopią przesuniętą o pół kafla."""
    H, W = a.shape; ram = lambda n: np.clip(np.minimum(np.arange(n), n - 1 - np.arange(n)) / (n * .12), 0, 1).astype(np.float32)
    a = a / cv2.GaussianBlur(a, (0, 0), sig, borderType=cv2.BORDER_REFLECT) - 1; a = a / a.std(); m = ram(H)[:, None] * ram(W)[None]; b = np.roll(a, (H // 2, W // 2), (0, 1)); a = (a * m + b * (1 - m)) / np.sqrt(m ** 2 + (1 - m) ** 2)
    p = np.pad(a, 4, mode='wrap'); gx, gy = cv2.Sobel(p, cv2.CV_32F, 1, 0)[4:-4, 4:-4] / 8, cv2.Sobel(p, cv2.CV_32F, 0, 1)[4:-4, 4:-4] / 8
    k = lambda v: np.clip(v * .5 + .5, 0, 1); return (np.dstack([k(-gy * sila), k(gx * sila), k(np.tanh(a * .24))])[..., ::1] * 255).round().astype(np.uint8)   # BGR = (v, u, jasność); v w górę = −wiersz


if __name__ == '__main__':
    d = load('weathered_brown_planks', 'kolor', 2048).astype(np.float32).mean(2)[270:540, :]; d = cv2.resize(d, (2048, 512), interpolation=cv2.INTER_CUBIC) + 6
    z = load('forest_ground_06', 'kolor', 2048).astype(np.float32).mean(2) + 10; z = cv2.resize(z, (1024, 1024), interpolation=cv2.INTER_AREA)
    for n, a, s in (('drewno', d, 26), ('ziemia', z, 30)): im = kafel(a, s, .55); cv2.imwrite(f'{ROOT}/build/tekstury/detal_{n}.png', im); print(n, im.shape)
