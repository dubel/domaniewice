"""Porównanie zrzutów dwóch wersji (three.js i Unity) z tych samych kamer: różnice liczbowe i arkusz obok siebie.
Użycie: .venv/bin/python narzedzia/porownaj.py KATALOG_A KATALOG_B arkusz.jpg [nazwa ...]
Kolumny: A, B, różnica ×4. Liczby (0-255): średnia barwa A i B, błąd średni, błąd po rozmyciu 8 px (bez ziarna i podpikselowych przesunięć)."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

a, b, wy, *nazwy = sys.argv[1:]
pliki = {k: {p.stem: p for p in sorted(Path(k).iterdir()) if p.suffix in ('.jpg', '.png')} for k in (a, b)}
rzedy = []
for n in nazwy or [n for n in pliki[a] if n in pliki[b]]:
    x, y = (Image.open(pliki[k][n]).convert('RGB') for k in (a, b))
    if x.size != y.size: sys.exit(f'{n}: różne rozmiary {x.size} {y.size}')
    X, Y = (np.asarray(i, np.float32) for i in (x, y))
    R = [np.asarray(i.filter(ImageFilter.GaussianBlur(8)), np.float32) for i in (x, y)]
    sr = lambda v: ' '.join(f'{c:5.1f}' for c in v.mean((0, 1)))
    print(f'{n:14} A {sr(X)}  B {sr(Y)}  błąd {np.abs(X - Y).mean():5.2f}  rozmyty {np.abs(R[0] - R[1]).mean():5.2f}  p99 {np.percentile(np.abs(R[0] - R[1]).max(2), 99):5.1f}')
    w = 900; h = round(w * x.height / x.width)
    r = Image.fromarray(np.clip(np.abs(X - Y) * 4, 0, 255).astype(np.uint8))
    rz = Image.new('RGB', (w * 3, h))
    for i, o in enumerate((x, y, r)): rz.paste(o.resize((w, h), Image.LANCZOS), (i * w, 0))
    rzedy.append(rz)
s = Image.new('RGB', (rzedy[0].width, sum(r.height for r in rzedy)))
o = 0
for r in rzedy: s.paste(r, (0, o)); o += r.height
s.save(wy, quality=88)
