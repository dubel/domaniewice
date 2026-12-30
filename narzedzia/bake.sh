#!/bin/sh
# Bake GI sceny domu kopią gi-bakera (build/baker/gi-baker; budowa: cmake -S baker -B build/baker -G Ninja && cmake --build build/baker).
# Użycie: narzedzia/bake.sh [scena.gltf] [katalog] [spp] [dodatkowe opcje]    (RES=4096 rozdzielczość atlasu, CZAS limit s)
# Pochmurny dzień: samo niebo, bez słońca. Osie = glTF/three.js: +X wschód, +Y góra, −Z północ.
set -e
cd "$(dirname "$0")/.."; SRC=${1:-build/dom/dom.gltf}; OUT=${2:-build/bake/dom}; SPP=${3:-64}; [ $# -gt 3 ] && shift 3 || shift $#
WIERZCH=ok_asfalt,ok_polna,ok_kora,ok_wierzba,ok_okna,ok_tynk_sz,ok_tynk_zo,ok_tynk_bi,ok_silikat,ok_pustak,ok_cegla,ok_deski,ok_eternit,ok_dachowka,ok_dachowka_br,ok_papa,ok_beton,ok_bialy,ok_czerwony,ok_niebieski,ok_ciemny,ok_metal,ok_zielony,ok_zolty,ok_drut,krem_w,krem_w_kr,orzech_w,jodelka_w,meblowe_w,szklo_fakt_w,szyba_w,ciemne_w,tv_politura,tv_ramka,tv_panel,tv_listwa,tv_maska,tv_ekran,tv_czarny,tv_srebro,pajeczyny,cyna,zboze,laka,tuja,pnacza,zdzbla,kielki,galezie,liscie,siatka,firanka,firanka_W1,firanka_W2,zaslona,folia,pole,las,tkanina_dwu,kwiaty,kwiat_bialy,kwiat_czerw,lisc_szt,chrom,zeliwo,emalia,emalia_nieb,emalia_czerw,emalia_jasnonieb,czajnik,czajnik_pokr,kubek,garnek,garnek_pokr,termos,lopata,opona,trzonek,sukno_ciemne,sukno_nieb,sukno_turk,sukno_roz,zaslona_nieb,recznik,papier,skaj,szklo_waz,posciel,posciel_szara,mata_nieb,panterka,koszula,koszula_jasna,dzins,zelazo,plaszcz_ciemny,kurtka_ziel,plaszcz_braz,platki,platki_wapno,lisc_suchy,plast_ziel,wegiel,cerata_gran,aluminium,kratka,wzor_nieb,pudelko_ziel,pudelko_nieb,plast_czerw,teczka,posciel_roz,misa,kanka,wiadro_rdza,wiadro_cynk,lampa,drzwiczki,fajerka,st_cegla,st_cegla_j,st_beton,st_papa,st_asfalt,st_trelinka,st_tluczen,st_podklad,st_trawa,st_tablice,st_liscie,st_kepy,st_wagon,st_semafor,st_drewno,st_okno,st_parapet,st_szklo,st_zaslona,st_plyta,st_tynk,st_tynk_c,st_metal,st_czarny,st_szyna,st_glowka,st_zolty,st_turkus,st_drut
GEST=stodola=0.3,kamien_brama=0.4,brama=0.3,ziemia=0.15,grunt=0.45,kora=0.35,slup_beton=0.3,cegla=0.35,cegla_komin=0.4,zaprawa=0.3,rdzen=0.35,tynk=0.12,tynk_bialy=0.12,silikat=0.12,pustak=0.12,dach_ciemny=0.1,braz=0.15,okno_ciemne=0.1,blacha=0.3,guma=0.4,rdza=0.4,papa=0.5,papa_tyl=0.5,mech=0.4,deski=0.5,ciemne=0.2,sciolka=0.6,plastik=0.5,wapno=0.5,krem_kr=0.4,drzwi_biale_kr=0.4,lodowka_wn_a=0.1,lodowka_wn_b=0.1,lodowka_polka=0.1,sadza=0.2,blacha_ciemna=0.5,stol_okragly=0.6,chlebak=2.5
# Otwory doświetlające izby (o, u, v prostokąta i pudło izby lo, hi; osie three): próbki GI idą też wprost przez nie.
KU="0.13,0.1,-2.96 4.46,2.45,-0.15"; PO="0.13,0.1,-7.30 4.46,2.45,-3.0"; SI="4.62,-0.25,-2.72 7.30,2.3,-0.09"
OTWORY="--portal 0.12,0.84,-2.21 0,0,0.93 0,1.30,0 $KU --portal 4.5,0.14,-2.0 0,0,0.84 0,1.8,0 $KU --portal 0.12,0.81,-4.32 0,0,0.88 0,1.29,0 $PO --portal 0.12,0.77,-6.43 0,0,0.86 0,1.29,0 $PO --portal 1.44,0.14,-2.98 0.84,0,0 0,1.84,0 $PO --portal 4.93,-0.21,0 0.79,0,0 0,1.71,0 $SI"
# Mapy odbić izb: punkt na środku, poniżej żarówki; pudła izb do rzutowania są w web/izby.js
IZBY="--room kuchnia 2.3,1.35,-1.5 --room pokoj 2.3,1.35,-5.0 --room sien 5.8,1.3,-1.4"
[ -n "$ODBICIA" ] && set -- "$@" --only-rooms     # ODBICIA=1: tylko mapy odbić izb w gotowym bake'u
[ -n "$SONDY" ] && set -- "$@" --only-probes      # SONDY=1: tylko nowe sondy w gotowym bake'u
WNEKI=wneka_kredens,wneka_szafa; SKRZYDLA=ruch_kredens,ruch_szafa   # wnętrza szafek liczone przy zdjętych drzwiczkach, bo za zamkniętymi jest czarno
PELNY=; [ -n "$ODBICIA$SONDY$STREFA" ] || PELNY=1
[ -n "$STREFA" ] && set -- "$@" --only "$STREFA"  # STREFA=telewizor: światło samych siatek tej strefy (lista po przecinku), do narzedzia/podmien.sh
case "$STREFA" in wneka_*) set -- "$@" --hide $SKRZYDLA ;; esac
mkdir -p "$OUT"; cp "$(dirname "$SRC")/ruch.json" "$OUT/"; START=$(date +%s)
CZAS=${CZAS:-1500} narzedzia/lim.sh build/baker/gi-baker "$SRC" "$OUT" --res "${RES:-4096}" --spp "$SPP" --bounces 8 --sun ${SUN:-0} --ground "${GROUND:-0.12,0.11,0.10}" --sky "${SKY:-0.95,0.98,1.02}" --horizon "${HORIZON:-0.70,0.71,0.70}" \
  $OTWORY $IZBY --translucent firanka,firanka_W1,firanka_W2,zaslona,folia --vertex-materials $WIERZCH --vertex-spp "${VSPP:-64}" --density "$GEST" --probes 0.6 --probe-spp 16384 --probe-box -1,-0.6,-8 8,2.6,1 --env-spp 64 --env-pos "${ENV_POS:--3,1.6,-1}" "$@" 2>&1 | tee "$OUT/bake${STREFA:+-$STREFA}.log" | grep -vE "trace +[0-9]+%"
echo "czas: $(( $(date +%s) - START )) s" | tee -a "$OUT/bake${STREFA:+-$STREFA}.log"
if [ -n "$PELNY" ]; then STREFA=$WNEKI VSPP=512 "$0" "$SRC" "$OUT" 1 "$@"; .venv/bin/python narzedzia/podmien.py $WNEKI "$OUT"; fi
