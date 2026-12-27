#!/bin/sh
# Szybka pętla porównań: scena → bake próbny (~30 s) → kadry z kamer SfM w przeglądarce → build/porownania/web. Opcja: --bez-sceny
cd "$(dirname "$0")/.."; set -e
[ "$1" = --bez-sceny ] || narzedzia/lim.sh blender -b --factory-startup --python blender/dom.py -- build/dom/dom.gltf 2>&1 | grep -E "Error|line |GOTOWE"
RES=${RES:-2048} VSPP=${VSPP:-24} narzedzia/bake.sh build/dom/dom.gltf build/bake/test "${SPP:-32}" 2>&1 | grep -E "unwrap [0-9]|trace [0-9.]+ s|utiliz|lit in|czas"
timeout 60 node narzedzia/shot.mjs --kamery build/kamery.json build/porownania/web "hud=0&film=0&bake=../build/bake/test" 2>&1 | tail -1; .venv/bin/python narzedzia/pary.py build/porownania/web
timeout 60 node narzedzia/shot.mjs --kamery narzedzia/kamery_wlasne.json build/porownania/wlasne "hud=0&film=0&bake=../build/bake/test" 2>&1 | tail -1; magick montage build/porownania/wlasne/w_*.jpg -tile 2x -geometry 800x450+2+2 build/porownania/wlasne/arkusz.jpg
