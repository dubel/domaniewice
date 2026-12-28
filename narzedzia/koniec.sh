#!/bin/sh
# Kontrola finału po `npm run bake`: paczka, pary kadr/render, własne kadry, trasa, dźwięk, zgodność i tony.
cd "$(dirname "$0")/.."; set -e
B="bake=../build/bake/paczka"
narzedzia/lim.sh node narzedzia/spakuj.mjs build/bake/dom build/bake/paczka
timeout 90 node narzedzia/shot.mjs --kamery build/kamery.json build/porownania/web "hud=0&film=0&$B" 2>&1 | grep -iE "error|warn" || true
.venv/bin/python narzedzia/pary.py build/porownania/web
timeout 90 node narzedzia/shot.mjs --kamery narzedzia/kamery_wlasne.json build/porownania/wlasne "hud=0&film=0&$B" 2>&1 | grep -iE "error|warn" || true
timeout 110 node narzedzia/trasa.mjs "$B"
timeout 110 node narzedzia/trasa.mjs "mode=full&$B" narzedzia/trasa_stacja.json
timeout 100 node narzedzia/dzwiek_test.mjs "$B"
CZESC=1 timeout 110 node narzedzia/akcje_test.mjs "$B" & A=$!
CZESC=2 timeout 110 node narzedzia/akcje_test.mjs "$B" & wait $!; wait $A
