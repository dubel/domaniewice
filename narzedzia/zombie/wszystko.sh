#!/usr/bin/env bash
# Całość od zera: zombie.fbx, rece.fbx, tekstury i podglądy w build/zombie. Ok. 15 min; atlas 4096 to najdłuższy krok.
set -euo pipefail
cd "$(dirname "$0")/../.."
Z=narzedzia/zombie
py() { CZAS=900 PAMIEC=16G narzedzia/lim.sh .venv/bin/python "$Z/$@"; }
for w in zombie zywy; do $Z/blender.sh postac.py --wariant $w; done
$Z/blender.sh zrodla.py
$Z/blender.sh szkielet.py
py klipy.py
py zegarek.py
py karty.py
$Z/blender.sh zloz.py --wariant zombie --atlas "${ATLAS:-4096}" --ao 32
py tekstury.py zombie
$Z/blender.sh zloz.py --wariant zywy --atlas 2048 --ao 48
py tekstury.py zywy
$Z/blender.sh eksport.py --render modele,arkusz
py arkusz.py
$Z/blender.sh rece.py --render
