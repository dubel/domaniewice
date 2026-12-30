# Tekstura kęp suchych włosów (4 pola po 256 px, korzeń na dole) → build/zombie/wypal/karty.png
import os

import numpy as np
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build", "zombie", "wypal", "karty.png")
g = np.random.default_rng(7)
SS = 3
W, H = 256 * SS, 1024 * SS
pola = []
for k in range(4):
    im = Image.new("RGBA", (W, H), (58, 50, 42, 0))
    d = ImageDraw.Draw(im)
    peki = g.uniform(.15, .85, 6 + 2 * k)
    for i in range([70, 52, 40, 28][k]):
        x0 = g.uniform(.12, .88)
        pk = peki[np.argmin(np.abs(peki - x0))]
        dl = g.uniform(.45, .98) * (1 - .35 * abs(x0 - .5))
        giec = g.normal(0, .10)
        n = 24
        t = np.linspace(0, 1, n)
        x = x0 + (pk - x0) * .8 * t ** 1.3 + giec * t ** 2 + .012 * np.sin(t * g.uniform(5, 11) + g.uniform(0, 6))
        y = 1 - g.uniform(0, .16) - t * dl * .84
        j = g.uniform(.6, 1.35)
        for a in range(n - 1):
            c = (np.array([104, 91, 76]) * j * (.62 + .5 * t[a])).clip(0, 255).astype(int)
            d.line([(x[a] * W, y[a] * H), (x[a + 1] * W, y[a + 1] * H)], fill=(*c, 255), width=max(2, int(SS * 5.2 * (1 - .75 * t[a]) * min(1, .35 + a / 5))))
    pola.append(im.resize((256, 1024), Image.LANCZOS))
im = Image.new("RGBA", (1024, 1024))
for k, p in enumerate(pola):
    im.paste(p, (256 * k, 0))
im.save(OUT)
