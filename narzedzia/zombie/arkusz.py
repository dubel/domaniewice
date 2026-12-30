# Składa klatki z eksport.py w arkusze build/zombie/podglad_animacje_*.png
import json
import os

from PIL import Image, ImageDraw

Z = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build", "zombie")
info = json.load(open(os.path.join(Z, "animacje.json")))
n = [k for k in info if os.path.exists(os.path.join(Z, "klatki", f"{k}_0.png"))]
for a in range(0, len(n), 5):
    g = n[a:a + 5]
    im = Image.new("RGB", (340 * 8, 340 * len(g)))
    d = ImageDraw.Draw(im)
    for r, k in enumerate(g):
        for c in range(8):
            im.paste(Image.open(os.path.join(Z, "klatki", f"{k}_{c}.png")).convert("RGB"), (340 * c, 340 * r))
        d.text((6, 340 * r + 6), f"{k}  {info[k]['sekund']} s", fill=(255, 255, 0))
    im.save(os.path.join(Z, f"podglad_animacje_{a // 5 + 1}.png"))
