#!/bin/bash
# Składa stronę do publikacji w build/strona i wysyła ją na gałąź gh-pages (https://dubel.dev/domaniewice/).
# Użycie: narzedzia/strona.sh          tylko złożenie
#         narzedzia/strona.sh wyslij   złożenie i publikacja; gałąź zawsze ma jeden commit, żeby repo nie rosło o 340 MB za każdym razem
set -euo pipefail
cd "$(dirname "$0")/.."
W=build/strona
rm -rf "$W"
mkdir -p "$W"/{build/bake,build/tekstury,node_modules/three/examples,node_modules/three-mesh-bvh}
cp -r web "$W/"
cp -r build/bake/paczka "$W/build/bake/"
cp -r build/dzwieki "$W/build/"
mkdir -p "$W/build/wideo" && cp build/wideo/*.webm "$W/build/wideo/"
cp build/tekstury/detal_*.png "$W/build/tekstury/"
cp -r node_modules/three/{build,LICENSE} "$W/node_modules/three/"
cp -r node_modules/three/examples/jsm "$W/node_modules/three/examples/"
cp -r node_modules/three-mesh-bvh/{src,LICENSE} "$W/node_modules/three-mesh-bvh/"
# Strona otwiera się pod adresem katalogu, a ścieżki dalej liczą się od web/
sed 's#<head>#<head>\n    <base href="web/" />#' web/index.html > "$W/index.html"
touch "$W/.nojekyll" # bez tego Pages pomija node_modules
du -sh "$W"
[ "${1:-}" = wyslij ] || exit 0
ZDALNE=$(git remote get-url origin) KTO=$(git config user.name) MAIL=$(git config user.email)
cd "$W"
git init -q -b gh-pages
git add -A
git -c user.name="$KTO" -c user.email="$MAIL" commit -qm "Strona spaceru"
git push -f "$ZDALNE" gh-pages
rm -rf .git
