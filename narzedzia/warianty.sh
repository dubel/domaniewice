#!/bin/sh
# Warianty światła dla tej samej sceny i rozdzielczości (wspólne UV1 i kolejność wierzchołków), sumowane potem liniowo w web/swiatlo.js.
# Użycie: narzedzia/warianty.sh [katalog bazowy, domyślnie build/bake/dom] [spp] [warianty...]
#   chmury: pochmurne niebo (baza, --spp ×4); rano, dzien, wieczor, zlota: czyste niebo i słońce razem z bezpośrednim; kuchnia, pokoj: sama żarówka
set -e; cd "$(dirname "$0")/.."; B=${1:-build/bake/dom}; SPP=${2:-128}; [ $# -gt 2 ] && shift 2 || set -- chmury rano dzien wieczor zlota kuchnia pokoj
export CZAS=${CZAS:-2400}; Z=0,0,0; G=${SCENA:-build/dom/dom.gltf}
slonce() { SUN=$2 SKY=$5 HORIZON=$6 GROUND=$7 narzedzia/bake.sh $G "$B/$1" "$SPP" --direct --sun-az "$3" --sun-el "$4" --sun-color "$8"; }
lampa() { SKY=$Z HORIZON=$Z GROUND=$Z narzedzia/bake.sh $G "$B/$1" "$SPP" --lamp "$2" 0.30,0.18,0.08; }
for w; do echo "== $w"; case $w in
  chmury)  narzedzia/bake.sh $G "$B" $((SPP * 4)) ;;                                                    # słońce 4.05.2013 o 7:00, 13:00, 18:00 i 19:15: narzedzia/slonce.py
  rano)    slonce rano 3.6 -3.4 15.7 0.20,0.32,0.60 0.62,0.58,0.52 0.10,0.09,0.07 1.0,0.68,0.40 ;;
  dzien)   slonce dzien 8.0 -108 53.4 0.24,0.44,0.95 0.72,0.84,1.0 0.16,0.15,0.11 1.0,0.92,0.80 ;;
  wieczor) slonce wieczor 3.2 168.5 18.1 0.17,0.27,0.55 0.72,0.56,0.42 0.10,0.08,0.06 1.0,0.58,0.27 ;;
  zlota)   slonce zlota 3.4 154.1 6.8 0.17,0.25,0.46 0.80,0.56,0.36 0.10,0.07,0.05 1.0,0.46,0.15 ;;
  kuchnia) lampa kuchnia 2.3,1.93,-1.45 ;;
  pokoj)   lampa pokoj 2.75,1.92,-3.95 ;;
esac; done 2>&1 | grep -E "^==|rror|trace [0-9.]+ s|probes|environment|czas"
