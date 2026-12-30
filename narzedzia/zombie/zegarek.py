# Tekstura zegarka (pasek, koperta, tarcza ze wskazówkami na 16:10) → build/zombie/wypal/zegarek.png
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build", "zombie", "wypal", "zegarek.png")
W = 2048
im = Image.new("RGB", (W, W), (150, 148, 142))
d = ImageDraw.Draw(im)
# pasek: ciemnobrązowa skóra z przeszyciem
d.rectangle([0, 0, int(.22 * W), W], fill=(62, 42, 28))
for x in (.085, .165):
    for i in range(0, W, 26):
        d.line([(x * W, i), (x * W, i + 15)], fill=(120, 96, 66), width=5)
# tarcza (UV: środek 0,72; 0,5, promień 0,24); góra tarczy (12) = +v
cx, cy, R = .72 * W, .5 * W, .24 * W
d.ellipse([cx - R * 1.05, cy - R * 1.05, cx + R * 1.05, cy + R * 1.05], fill=(226, 219, 198))


def p(kat, r):
    a = math.radians(kat)
    return (cx + math.sin(a) * r * R, cy - math.cos(a) * r * R)


d.ellipse([cx - R * .97, cy - R * .97, cx + R * .97, cy + R * .97], outline=(70, 66, 58), width=6)
for i in range(60):
    g = i % 5 == 0
    d.line([p(i * 6, .93), p(i * 6, .76 if g else .87)], fill=(30, 28, 26), width=18 if g else 5)
g, m = 16, 10
for kat, r, w in ((g % 12 * 30 + m / 2, .5, 30), (m * 6, .78, 20)):
    d.line([p(kat + 180, .1), p(kat, r)], fill=(22, 22, 24), width=w)
d.line([p(150 + 180, .16), p(150, .84)], fill=(140, 40, 30), width=6)
d.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=(22, 22, 24))
# rysa na szkle
rys = [p(300, .95), p(318, .55), p(345, .32), p(20, .5), p(48, .97)]
d.line(rys, fill=(245, 243, 236), width=5)
d.line([p(345, .32), p(240, .35), p(215, .9)], fill=(240, 238, 230), width=3)
im = im.filter(ImageFilter.GaussianBlur(1))
a = np.asarray(im).astype(float)
a += np.random.default_rng(1).normal(0, 5, a.shape[:2])[..., None]
Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(OUT)
