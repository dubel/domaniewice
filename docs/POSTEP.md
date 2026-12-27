# POSTĘP

Plik do wznowienia pracy po utracie kontekstu. Potok: docs/POTOK.md, założenia: docs/ZALOZENIA.md.

## Stan (27.12.2026)
- [x] Etap 1: kamery z SfM (14 z zewnątrz, 10 z wnętrza), bryła domu. Zgodność mierzy `narzedzia/blad_kamer.py`.
- [x] Etap 2: potok Blender → bake → spacer na prawdziwym domu, trasa podjazd → sień → kuchnia → pokój.
- [x] Etap 3: wzorcowe fragmenty; kadry `w_front_5m`, `w_front_50cm`, `w_kilim_50cm` w `build/porownania/wlasne/`. Z 50 cm słoje na froncie są rozmyte (rozdzielczość nagrania).
- [x] Etap 4: elewacje, dach, pnącza, wnętrza, otoczenie; tony zgodne z kadrami.
- [ ] Etap 5: bake finalny 4096 / 512 próbek, paczka, pomiar GPU, trasa na finale, raport, test od zera.

## Zasady
- Ciężkie polecenia tylko przez `narzedzia/lim.sh` (24 GB, 900 s; `CZAS=` dla długich). Nigdy dwa naraz.
- Iteracja: `RES=2048 SPP=48 VSPP=48 narzedzia/iteruj.sh` (~75 s: scena, bake próbny, kadry w przeglądarce, pary) → `build/porownania/web/para_*.jpg`; własne kadry w `build/porownania/wlasne/`.
- Kształt bez światła: `narzedzia/szybko.sh workbench "<kamery>"` (~10 s).
- Pełna jakość: `npm run bake` (w tle, ok. 13 min), potem `npm run paczka`. Spacer domyślnie czyta `build/bake/paczka`.

## Wnioski
- Izby są ciemne w ścieżkowaniu bez pomocy: okna widać pod małym kątem. Portale w bakerze (`--portal`) dają przy 48 próbkach obraz lepszy niż 96 próbek bez nich.
- Firany muszą przepuszczać światło (`--translucent`), inaczej pokój jest czarny.
- Kadry mają automatyczną ekspozycję i przepalone okna; pomiar w `web/post.js` jest bliżej średniej logarytmicznej.
- SfM: klatki z zoomem psują model; pion wnętrz trzeba brać z ościeży, nie z dopasowanych płaszczyzn.
- Zagęszczając pędy sprawdzić kadry z wnętrza: kręte pędy przebijały ścianę kuchni; `pnacza.py` dociska je teraz do lica.
- Otwór w rdzeniu ściany musi być większy niż ościeżnica, inaczej obie płaszczyzny się pokrywają i widać kratkę.
- three mnoży odblask przez krycie: szyba wymaga premultiplikacji.
