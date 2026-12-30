#!/bin/sh
# Zmiana przedmiotów bez pełnego bake'u: scena, światło samych ich stref we wszystkich wariantach, podmiana siatek w build/bake/dom (BAKE=, SCENA= wskazują inny bake i scenę, jak w prywatnej okolicy). Potem npm run paczka.
# Użycie: narzedzia/podmien.sh telewizor [warianty...]   albo   narzedzia/podmien.sh szafa,ruch_szafa,wneka_szafa [warianty...]
# Strefy (początki nazw z Zbior.strefa) z materiałami z listy WIERZCH w bake.sh. Wnęki (wneka_*) liczą się osobno, przy otwartych drzwiczkach.
set -e; cd "$(dirname "$0")/.."; S=$1; B=${BAKE:-build/bake/dom}; shift; [ $# -gt 0 ] || set -- chmury rano dzien wieczor zlota kuchnia pokoj
[ -n "$BEZ_SCENY" ] || narzedzia/lim.sh blender -b --factory-startup --python blender/dom.py -- ${SCENA:-build/dom/dom.gltf} 2>&1 | grep -E "Error|line |not valid|GOTOWE"
K=; for w; do case $w in chmury) K="$K $B" ;; *) K="$K $B/$w" ;; esac; done
wybierz() { echo "$S" | tr , '\n' | grep "$@" | paste -sd, -; }
PRZEBIEGI=
for C in "$(wybierz -v ^wneka_)" "$(wybierz ^wneka_)"; do
  [ -n "$C" ] || continue
  STREFA=$C VSPP=${VSPP:-512} narzedzia/warianty.sh $B 1 "$@" | grep -vE "czas"; PRZEBIEGI=${PRZEBIEGI:+$PRZEBIEGI:}$C
done
.venv/bin/python narzedzia/podmien.py "$PRZEBIEGI" $K
