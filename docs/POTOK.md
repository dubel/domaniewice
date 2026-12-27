# Potok: nagrania → Blender → gi-baker → spacer w three.js

## Osie i jednostki

| | +X | +Y | +Z | początek |
| --- | --- | --- | --- | --- |
| Blender | wschód | północ | góra | narożnik płd.-zach., dół podwaliny |
| glTF / gi-baker / three.js | wschód | góra | południe (−Z = północ) | ten sam |

Przeliczenie Blender → three: `(x, y, z) → (x, z, −y)`. Metry. Parametr `cam=`, `ENV_POS`, portale i trasa są w osiach three; `build/kamery.json` i `narzedzia/kamery_wlasne.json` w osiach Blendera.

## Uruchomienie i przebudowa

```bash
npm install            # raz
npm start              # serwer na 127.0.0.1:5191 i przeglądarka
npm run wszystko       # dźwięki → scena (12 s) → bake finalny, 6 wariantów światła (ok. 37 min) → paczka (ok. 75 s)
narzedzia/iteruj.sh    # pętla porównań: scena, bake próbny, kadry obok renderów (ok. 75 s)
```

Budowa bakera (raz): `cmake -S baker -B build/baker -G Ninja && cmake --build build/baker`. Ciężkie polecenia idą przez `narzedzia/lim.sh` (24 GB pamięci bez swapu, limit czasu `CZAS=`).

## Etapy

1. **Kamery** (`narzedzia/sfm/`): klatki → pycolmap → układ domu (`uklad.py`, tam też skala) → `build/kamery.json`. Osobne modele frontu, tyłu, pokoju i kuchni.
2. **Ortofoto** (`narzedzia/sfm/orto.py`, `orto_tekstury.py`): elewacje, dach tylny i grunt prostowane z wielu klatek; są kolorem drewna i ziemi.
3. **Tekstury** (`tekstury.py`, `tekstury_wnetrze.py`, `tekstury_malowane.py` (farba, emalia, klepisko), `grunt.py`, `detal.py`): materiały CC0 przebarwione do kadrów i wzory odczytane z klatek (tapety, kilim, chodnik, firanki). Specyfikacja: źródło, docelowe albedo sRGB, desaturacja (mała = przesycone), kontrast.
4. **Scena** (`blender/dom.py`): `bryla.py` (wymiary, funkcje dachu i gruntu), `zewnatrz.py`, `wnetrze.py`, `otoczenie.py`, `drzewa.py`, `pnacza.py`, `materialy.py`. `lib.py` zbiera geometrię w numpy: jedna siatka na parę strefa i materiał. Osobna strefa oznacza osobne odrzucanie poza kadrem (każde drzewo, każda strona pnączy).
5. **Bake** (`narzedzia/warianty.sh`, pojedynczy: `bake.sh`): kopia gi-bakera w `baker/`, 8 odbić, sześć wariantów tej samej sceny: pochmurne niebo (baza), słońce rano, w dzień i wieczorem, żarówka w kuchni i w pokoju. Lightmapa kierunkowa dla ścian i mebli, irradiancja na wierzchołek dla roślin i tkanin (`WIERZCH`), sondy i mapa otoczenia dla połysku.
6. **Paczka** (`narzedzia/spakuj.mjs`): jeden `scene.glb` (meshopt, WebP) i bezstratne WebP lightmap. Pozycje na wspólnym rastrze 1/16384 m; kwantyzacja na siatkę powodowała przenikanie kafli.
7. **Spacer** (`web/`): `main.js`, `swiatlo.js` (suma wariantów), `probes.js` (światło z bake'u), `niebo.js` (kopuła, deszcz), `akcje.js` (skrzydła, włączniki), `materialy.js` (mikrodetal na ortofoto), `post.js` (ekspozycja, mgła), `walk.js` (chodzenie, kucanie, kołysanie), `pad.js` (pad Xbox), `kurz.js` (drobiny w smugach słońca), `dzwiek.js`.

## Światło addytywne

Światło jest liniowe, więc każdy stan to suma wariantów pomnożonych przez barwę i natężenie. Unwrap jest deterministyczny: warianty mają wspólne UV1 i kolejność wierzchołków, dlatego muszą powstać z tej samej sceny, rozdzielczości i wersji bakera. `swiatlo.js` sumuje je przy zmianie stanu do jednej lightmapy, kierunku, irradiancji wierzchołków i sond; koszt klatki się nie zmienia. Nowa pora dnia to nowy wariant w `warianty.sh` i wpis w `PORY`; zmiana barwy nie wymaga bake'u.

Drzwi i okna są osobnymi strefami `ruch_<nazwa>` (`lib.py: ruchome`, opis w `ruch.json`). Przestawione skrzydło bierze światło z sond, ale ściany nadal mają światło z pozy wypalonej: zamknięcie drzwi nie przyciemnia sieni.

## Zmiany w bakerze względem gi-baker

- **Lampy** (`--lamp`), kolor gruntu (`--ground`), nazwa obiektu w `extras` prymitywu, odszumianie mapy kierunku.
- **Same sondy** (`--only-probes`): nowe `probes.bin` w gotowym bake'u, w skryptach `SONDY=1`.
- **Portale** (`--portal`): próbkowanie wprost przez okna i drzwi. Przy 48 próbkach izby wychodzą lepiej niż przy 96 bez portali.
- **Przeświecalność** (`--translucent`): firanki i zasłony przepuszczają światło; bez tego pokój jest czarny.
- **Gęstość na materiał** (`--density`): ziemia i cegły dostają mniej tekseli.
- **Wygładzanie irradiancji wierzchołków**: dyfuzja po krawędziach z wagą normalnych, bo odszumianie obejmuje tylko lightmapę.

## Decyzje w podglądzie

- Tonacja `NeutralToneMapping`, ekspozycja mierzona w 75% średnią logarytmiczną, rozjaśnione cienie (`droGamma` 0,2): dobrane do percentyli jasności kadrów (`narzedzia/tony.py`).
- Szyby: „metal” o F0 ok. 0,15 (cztery powierzchnie szkła okna skrzynkowego), odblask dodawany w całości, krycie tylko dla tła.
- Siatka ogrodzenia i firanki półprzezroczyste; z maską alfa znikały w mipmapach.
- Ścianki boczne desek i ram czytają ortofoto z przesunięciem o głębokość, inaczej powstają smugi.
- Pędy, gałązki i źdźbła bez map normalnych.

## Obraz „jak z kamery”

Wszystko w ostatnim przejściu `web/post.js`, siła `film=0..1` (klawisz F): ziarno zależne od jasności, winieta cos⁴, rozszczepienie barw tylko przy brzegach, cieplejsza i mocniejsza poświata okien. Do tego kurz w smugach słońca (`kurz.js`), szybsza adaptacja do jasnego niż do ciemnego i oddech kamery w miejscu (`walk.js`). Porównania z kadrami robi się z `film=0`, bo winieta zmienia tony.

## Parametry i klawisze

Parametry URL są opisane na początku `web/main.js`. Klawisze: WASD lub strzałki, Shift bieg, C kucanie, F obraz filmowy lub surowy, E drzwi, okna i włączniki, L światło w izbie, T pora dnia, P pogoda, M dźwięk, H panel techniczny, Q skala renderowania, `[` `]` ekspozycja, 1–3 tryby podglądu światła, Esc koniec.

## Narzędzia kontrolne

| Polecenie | Co daje |
| --- | --- |
| `narzedzia/iteruj.sh [--bez-sceny]` | `build/porownania/web/para_*.jpg` i `build/porownania/wlasne/` |
| `narzedzia/szybko.sh workbench "<kamery>"` | sam kształt bez światła, ok. 10 s |
| `.venv/bin/python narzedzia/blad_kamer.py` | przesunięcie kadr ↔ render w px |
| `.venv/bin/python narzedzia/tony.py` | percentyle jasności i nasycenie |
| `.venv/bin/python narzedzia/co_to.py <kamera> u,v` | materiał i punkt pod pikselem |
| `node narzedzia/shot.mjs --gpu "cam=…"` | czas GPU klatki w 1600×900; `ukryj=<regex>` pokazuje koszt materiału |
| `npm run trasa` | przejście podjazd → sień → kuchnia → pokój i próby wejścia w ściany |
| `node narzedzia/dzwiek_test.mjs` | start dźwięku, głośność, podłoża kroków, skrzypienie okien, pies, kot i pociąg, amplituda kołysania |
| `node narzedzia/akcje_test.mjs` | drzwi, okna i włączniki klawiaturą, kolizja zamkniętych drzwi |
| `node narzedzia/stany.mjs <katalog> "<query>" narzedzia/stany.json` | zrzuty wielu pór, pogód i lamp w jednej sesji |
| `sh narzedzia/koniec.sh` | paczka i wszystkie kontrole finału |
