# Szybki render dowolnego .blend: --plik x.blend --widok przod,bok,twarz,tors,dlon_l --wy prefiks [--gdzie katalog]
import os
import sys

import bpy

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from wspolne import args, wyj, scena, kamera, swiatlo, zdjecie  # noqa: E402

A = args()
bpy.ops.wm.open_mainfile(filepath=wyj(A["plik"]))
scena(tlo=(0.12, 0.13, 0.15), silnik=A.get("silnik", "CYCLES"), probki=int(A.get("probki", 16)))
swiatlo("AREA", (1.6, -2.2, 2.4), (0, 0, 1.1), 90, (1, .95, .88), 0.6)
swiatlo("AREA", (-2.2, 1.2, 2.2), (0, 0, 1.2), 60, (.7, .8, 1), 0.6)
W = {"przod": ((0, -5.2, 1.0), (0, 0, .88), 85, 500, 900), "bok": ((-5.2, -0.6, 1.0), (0, 0, .88), 85, 500, 900),
     "tyl": ((1.2, 5.0, 1.2), (0, 0, .88), 85, 500, 900), "skos": ((2.6, -4.2, 1.5), (0, 0, .88), 85, 500, 900),
     "twarz": ((0.22, -0.95, 1.66), (0, -.08, 1.62), 85, 700, 800), "profil": ((-0.95, -0.25, 1.66), (0, -.06, 1.62), 85, 700, 800),
     "potylica": ((0.6, 0.95, 1.8), (0, 0, 1.62), 85, 600, 600),
     "tors": ((0.3, -1.7, 1.35), (0, 0, 1.2), 70, 700, 800), "buty": ((0.6, -1.4, .7), (0, 0, .15), 70, 700, 500),
     "dlon_l": ((0.75, -.95, 1.3), (.53, -.22, 1.06), 85, 700, 700), "dlon_p": ((-0.95, -.95, 1.3), (-.53, -.22, 1.06), 85, 700, 700)}
for w in A.get("widok", "przod,bok").split(","):
    loc, cel, mm, x, y = W[w]
    kamera(loc, cel, mm)
    zdjecie(os.path.join(A.get("gdzie", wyj()), A.get("wy", "rzut") + "_" + w + ".png"), x, y)
