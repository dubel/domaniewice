# POSTĘP

Plik do wznowienia pracy po utracie kontekstu. Potok: docs/POTOK.md, założenia: docs/ZALOZENIA.md.

## Stan
- [x] Etap 1: kamery z SfM (14 z zewnątrz, 10 z wnętrza), bryła domu.
- [x] Etap 2: potok Blender → bake → spacer na prawdziwym domu; trasa podjazd → sień → kuchnia → pokój przechodnia (`narzedzia/trasa.mjs`).
- [ ] Etap 3: dwa wzorcowe fragmenty z 5 m i 50 cm.
- [ ] Etap 4: wygląd od największej różnicy (niżej).
- [ ] Etap 5: wydajność, rozmiar pobierania, dźwięki otoczenia, raport, test od zera.

## Zasady
- Ciężkie polecenia tylko przez `narzedzia/lim.sh` (24 GB, 900 s; `CZAS=` dla długich). Nigdy dwa naraz.
- Iteracja: `narzedzia/iteruj.sh` (~75 s: scena, bake próbny, kadry w przeglądarce, pary) → `build/porownania/web/arkusz.jpg`.
- Kształt bez światła: `narzedzia/szybko.sh workbench "<kamery>"` (~10 s).
- Pełna jakość tylko na koniec: `RES=4096 VSPP=128 narzedzia/bake.sh build/dom/dom.gltf build/bake/dom 512`, w tle.

## Wnioski
- Izby są ciemne w ścieżkowaniu bez pomocy: okna widać pod małym kątem. Portale w bakerze (`--portal`) dają przy 48 próbkach obraz lepszy niż 96 próbek bez nich.
- Firany muszą przepuszczać światło (`--translucent`), inaczej pokój jest czarny.
- Kadry mają automatyczną ekspozycję i przepalone okna; pomiar w `web/post.js` jest bliżej średniej logarytmicznej.
- SfM: klatki z zoomem psują model; pion wnętrz trzeba brać z ościeży, nie z dopasowanych płaszczyzn.
