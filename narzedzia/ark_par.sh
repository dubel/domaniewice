#!/bin/sh
# Arkusz par kadr|render: ark_par.sh kamery wyj.jpg [katalog] [szerokość]
cd "$(dirname "$0")/.."; D=${3:-build/porownania/web}; # arg 3 = katalog
 .venv/bin/python narzedzia/pary.py "$D" "$1" && magick "$D/arkusz.jpg" -resize "${4:-1000}x" "$2"
