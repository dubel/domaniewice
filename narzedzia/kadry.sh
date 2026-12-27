#!/bin/bash
# Wyciąga klatki (bez przeplotu) z fragmentów filmów do build/kadry/<film>_<sek>.jpg, co 0,5 s.
# Użycie: narzedzia/kadry.sh  (lista fragmentów niżej)
set -e
cd "$(dirname "$0")/.."
out=build/kadry; mkdir -p $out
seg() { # film start dlugosc
  local f=$1 s=$2 d=$3
  ffmpeg -loglevel error -y -ss $s -t $d -i materialy/$f.m2ts -vf "bwdif=mode=send_frame,fps=2" -q:v 2 -start_number 0 "$out/tmp_%04d.jpg"
  local i=0
  for p in $out/tmp_*.jpg; do
    t=$(python3 -c "print(f'{$s+$i*0.5:06.1f}')")
    mv "$p" "$out/${f: -6}_$t.jpg"; i=$((i+1))
  done
}
seg 20130504145104 8 22
seg 20130504145104 68 24
seg 20130504154310 0 24
seg 20130504141949 120 40
seg 20130504153802 18 76
seg 20130504153802 92 170
