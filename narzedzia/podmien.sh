#!/bin/sh
# Zmiana jednego przedmiotu bez pełnego bake'u: scena, światło samej strefy we wszystkich wariantach, podmiana siatek w build/bake/dom. Potem npm run paczka.
# Użycie: narzedzia/podmien.sh telewizor [warianty...]    (strefa z Zbior.strefa, materiały z listy WIERZCH w bake.sh)
set -e; cd "$(dirname "$0")/.."; S=$1; B=build/bake/dom; shift; [ $# -gt 0 ] || set -- chmury rano dzien wieczor zlota kuchnia pokoj
narzedzia/lim.sh blender -b --factory-startup --python blender/dom.py -- build/dom/dom.gltf 2>&1 | grep -E "Error|line |not valid|GOTOWE"
STREFA=$S VSPP=${VSPP:-512} narzedzia/warianty.sh $B 1 "$@" | grep -vE "czas"
K=; for w; do case $w in chmury) K="$K $B" ;; *) K="$K $B/$w" ;; esac; done
python3 narzedzia/podmien.py "$S" $K
