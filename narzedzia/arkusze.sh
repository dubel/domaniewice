#!/bin/sh
# Dwa arkusze par kadr | render (zewnątrz, wnętrze) do przeglądu. arkusze.sh katalog_wyj [katalog_par]
cd "$(dirname "$0")/.."; W=${2:-build/porownania/web}
narzedzia/ark_par.sh naroznik,szczyt,szczyt_gora,podjazd,drzewa,drzewa2,drzwi,tyl,tyl_daleko "$1/z.jpg" "$W" 1000 &
narzedzia/ark_par.sh pokoj_drzwi,pokoj_tv,pokoj_szafa,pokoj_dywan,kuchnia_piec,kuchnia_kafle,sien "$1/t.jpg" "$W" 1000; wait
