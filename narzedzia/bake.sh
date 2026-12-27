#!/bin/sh
# Bake GI (lightmapa + sondy + mapa otoczenia) gi-bakerem dla sceny z Blendera.
# Użycie: narzedzia/bake.sh <scena.gltf> <katalog_wyjścia> [spp] [dodatkowe opcje gi-baker...]
#   np. narzedzia/bake.sh build/scena/dom.gltf build/bake/dom 64
# Oświetlenie: pochmurny majowy dzień, bez słońca (--sun 0), samo niebo-gradient.
# Osie bakera = osie glTF/three.js: +X wschód, +Y góra, -Z północ.
# Zmienne: GI_BAKER (ścieżka do binarki), RES (domyślnie 2048), PROBES (odstęp sond, m, domyślnie 1).
set -e
[ $# -ge 2 ] || { echo "użycie: $0 <scena.gltf> <wyjście> [spp] [opcje gi-baker...]" >&2; exit 1; }
SRC=$1
OUT=$2
SPP=${3:-64}
shift 2
[ $# -gt 0 ] && shift
HERE=$(cd "$(dirname "$0")/.." && pwd)
BAKER=${GI_BAKER:-$HERE/build/baker/gi-baker}   # kopia z baker/ (cmake -S baker -B build/baker -G Ninja && cmake --build build/baker)
RES=${RES:-2048}
PROBES=${PROBES:-1}
# Niebo: zenit jaśniejszy od horyzontu (rozkład zbliżony do nieba zachmurzonego CIE), lekko chłodny;
# horyzont szary, ciepławy (odbicie od zieleni i gruntu). Jasność bezwzględna jest umowna:
# podgląd ma auto-ekspozycję (zakres 0,25..64), dla tej skali dwór wychodzi przy ekspozycji ~1.
SKY=${SKY:-0.9,0.95,1.0}
HORIZON=${HORIZON:-0.75,0.75,0.72}
# Mapa odbić na podjeździe, 6 m przed drzwiami, na wysokości oczu.
ENV_POS=${ENV_POS:-6.6,1.65,6}
mkdir -p "$OUT"
START=$(date +%s)
"$BAKER" "$SRC" "$OUT" --res "$RES" --spp "$SPP" --bounces 5 \
  --sun 0 --sky "$SKY" --horizon "$HORIZON" \
  --probes "$PROBES" --probe-spp 128 --env-spp 64 --env-pos "$ENV_POS" "$@" 2>&1 | tee "$OUT/bake.log"
echo "czas bake'u: $(( $(date +%s) - START )) s" | tee -a "$OUT/bake.log"
