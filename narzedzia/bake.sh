#!/bin/sh
# Bake GI sceny domu kopią gi-bakera (build/baker/gi-baker; budowa: cmake -S baker -B build/baker -G Ninja && cmake --build build/baker).
# Użycie: narzedzia/bake.sh [scena.gltf] [katalog] [spp] [dodatkowe opcje]    (RES=4096 rozdzielczość atlasu, CZAS limit s)
# Pochmurny dzień: samo niebo, bez słońca. Osie = glTF/three.js: +X wschód, +Y góra, −Z północ.
set -e
cd "$(dirname "$0")/.."; SRC=${1:-build/dom/dom.gltf}; OUT=${2:-build/bake/dom}; SPP=${3:-64}; [ $# -gt 3 ] && shift 3 || shift $#
WIERZCH=pnacza,zdzbla,kielki,galezie,liscie,siatka,firanka_W1,firanka_W2,zaslona,folia,pole,las,tkanina_dwu,kwiaty,kwiat_bialy,kwiat_czerw,lisc_szt,chrom,zeliwo,emalia,emalia_nieb,emalia_czerw,emalia_jasnonieb,sukno_ciemne,sukno_nieb,sukno_turk,sukno_roz,zaslona_nieb,recznik,folia_ziel,papier,skaj,szklo_waz,posciel,posciel_szara,mata_nieb,panterka
GEST=grunt=0.45,kora=0.35,slup_beton=0.3,cegla=0.35,zaprawa=0.3,rdzen=0.35,tynk=0.12,tynk_bialy=0.12,pustak=0.12,dach_ciemny=0.1,braz=0.15,okno_ciemne=0.1,blacha=0.3,guma=0.4,rdza=0.4,papa=0.5,papa_tyl=0.5,mech=0.4,deski=0.5,ciemne=0.2,sciolka=0.6,plastik=0.5,wapno=0.5
mkdir -p "$OUT"; START=$(date +%s)
CZAS=${CZAS:-1500} narzedzia/lim.sh build/baker/gi-baker "$SRC" "$OUT" --res "${RES:-4096}" --spp "$SPP" --bounces 6 --sun 0 --sky "${SKY:-0.95,0.98,1.02}" --horizon "${HORIZON:-0.70,0.71,0.70}" \
  --vertex-materials $WIERZCH --vertex-spp "${VSPP:-64}" --density "$GEST" --probes 0.6 --probe-spp 64 --probe-box -1,-0.6,-8 8,2.6,1 --env-spp 64 --env-pos "${ENV_POS:--3,1.6,-1}" "$@" 2>&1 | tee "$OUT/bake.log" | grep -vE "trace +[0-9]+%"
echo "czas: $(( $(date +%s) - START )) s" | tee -a "$OUT/bake.log"
