# Potok: Blender → gi-baker → spacer w three.js

Stan na scenie zastępczej (szare bryły). Prawdziwy dom podmienia się w kroku 1: każdy glTF w tych samych
osiach, z materiałami jak niżej, przechodzi kroki 2–5 bez zmian.

## Osie i jednostki

| | +X | +Y | +Z | początek |
| --- | --- | --- | --- | --- |
| Blender | wschód | północ | góra | narożnik płd.-zach. domu na gruncie |
| glTF / gi-baker / three.js | wschód | góra | południe (−Z = północ) | ten sam |

Przeliczenie Blender → three: `(x, y, z) → (x, z, −y)`. Metry. Parametry `cam=`, `--env-pos`, punkty trasy
i domyślny plik kamer są w osiach three.

## Kroki

```bash
npm install                                                                   # raz: three, three-mesh-bvh, puppeteer-core
blender -b --factory-startup --python blender/zastepcza.py -- build/scena/dom.gltf    # 1. scena (<1 s)
sh narzedzia/bake.sh build/scena/dom.gltf build/bake/dom 64                    # 2. bake szybki (~5 s)
sh narzedzia/bake.sh build/scena/dom.gltf build/bake/dom 4096                  #    bake dokładny (~160 s)
npm run view                                                                  # 3. http://127.0.0.1:5191/web/
node narzedzia/shot.mjs build/zrzuty/kuchnia.png "cam=4.6,1.77,-1.2,0,1.5,-2.45"   # 4. zrzut
node narzedzia/shot.mjs --gpu "cam=4.6,1.77,-1.2,0,1.5,-2.45"                 #    czas GPU klatki (1600×900)
node narzedzia/shot.mjs --kamery narzedzia/kamery-przyklad.json build/zrzuty/kamery  # zrzut na kamerę
node narzedzia/trasa.mjs                                                      # 5. test przechodniości trasy
```

`npm run scena` i `npm run bake` to skróty pierwszych dwóch kroków. `npm run view` serwuje cały katalog
projektu (tylko 127.0.0.1), żeby `web/` widział `build/bake/`; zrzuty i testy nie potrzebują serwera
(puppeteer odpowiada na żądania z dysku).

### 1. Scena: `blender/zastepcza.py`

Grunt 60×60 m (środek (4, 4)), dom x 0..5,5 × y 0..8, przybudówka (sień) x 5,5..8,5, ściany 0,15, dach
dwuspadowy z kalenicą na x = 2,75 (4,6 m) i pulpit przybudówki z okapem ~1,9 m. Podłogi z wierzchem 0,12,
sufit domu 2,45, ściany działowe y = 4 (kuchnia y < 4, pokój y > 4) i x = 5,5. Otwory: drzwi zewnętrzne
w ścianie płd. sieni x 6,2..7,0, drzwi sień → kuchnia (x = 5,5, y 1..1,85), kuchnia → pokój (y = 4,
x 4..4,85), wszystkie od progu 0,12 do 1,95; trzy okna w ścianie x = 0 (y 1,9..3,0 / 4,0..5,0 / 6,1..7,0,
parapet 0,8, góra 2,35) z szybą. Ściany składane z prostopadłościanów/graniastosłupów bez booleanów.

Zasady dla prawdziwego modelu (wynikają z bakera i podglądu):

- **Materiały nieprzezroczyste jednostronne** (`use_backface_culling = True` → glTF bez `doubleSided`).
  Baker bierze wtedy półsferę z nawinięcia trójkąta, a podgląd daje im lightmapę. Materiał dwustronny
  podgląd oświetla z sond (tak jak zasłony/liście), nie z lightmapy, i nie jest kolizją.
- **Bryły zamknięte, bez płaszczyzn pod ziemią i spodów.** Atlas lightmapy ma jedną gęstość tekseli na
  całą scenę (xatlas): spód gruntu 60×60 m zabierał połowę atlasu. Grunt jest jednostronną płaszczyzną
  z wyciętym obrysem domu i podjazdu (`ground()` w skrypcie).
- **Szyby:** materiał z „szyba” albo „glass” w nazwie, alfa < 1 (`surface_render_method = 'BLENDED'`,
  eksport jako `BLEND`). gi-baker zamienia BLEND na maskę alfa 0,5, więc przy alfie 0,12 szyba przepuszcza
  światło; podgląd rysuje ją z powrotem jako półprzezroczystą.
- Nazwy obiektów są dowolne; liczy się nazwa materiału (jeden obiekt na materiał to też jeden draw call).
- UV1 niepotrzebne: baker robi własny atlas (xatlas).

### 2. Bake: `narzedzia/bake.sh <scena.gltf> <wyjście> [spp] [opcje gi-baker...]`

Woła `~/Projects/gi-baker/build/gi-baker` (bez przebudowy; gdy kiedyś powstanie
`baker/build/gi-baker` w tym projekcie, skrypt bierze kopię, a `GI_BAKER=...` wymusza dowolną binarkę).
Log w `<wyjście>/bake.log`.

| Opcja | Wartość | Zmienna |
| --- | --- | --- |
| rozdzielczość atlasu | 2048 (wychodzi 1874×1877, 27 tekseli/m, 94% wykorzystania) | `RES` |
| odbicia | 5 | |
| słońce | `--sun 0` (pochmurno; całe światło z nieba) | |
| niebo zenit / horyzont | `0.9,0.95,1.0` / `0.75,0.75,0.72` | `SKY`, `HORIZON` |
| sondy | co 1 m na całe granice sceny (61×6×61), 128 spp | `PROBES` |
| mapa otoczenia | `6.6,1.65,6` (podjazd, 6 m przed drzwiami), 64 spp | `ENV_POS` |

Skala nieba: średnia luminancja kadru z podjazdu ~0,42, kuchni ~0,012, sieni ~0,03, pokoju ~0,02
(pomiar auto-ekspozycji), więc dwór wychodzi przy ekspozycji ~0,45, a wnętrza nie dochodzą do limitu 64.

Czasy (Ryzen AI 7 350, 16 wątków, 452 trójkąty):

| spp | całość | ślad promieni | uwagi |
| --- | --- | --- | --- |
| 64 | 5 s | 2,2 s | szybki podgląd; wnętrza w plamach po odszumianiu |
| 1024 | 41 s | 37 s | czytelne, lekkie plamy przy suficie sieni |
| 4096 | 162 s | 159 s | obecny `build/bake/dom` |

Wnętrze widzi niebo tylko przez trzy okna i drzwi, dlatego nawet 1024 spp bez odszumiania to wyraźny szum
(±30%). Dla prawdziwego domu z większą liczbą trójkątów czas rośnie mniej niż liniowo (Embree).

### 3. Podgląd: `web/`

Pliki z gi-baker/asylum: `post.js` (bufor HDR, auto-ekspozycja, bloom, AgX), `probes.js` (wersja asylum:
lightmapa kierunkowa, sondy, box projection, grupy lamp na przyszłość), `walk.js`, `gputimer.js`.
`main.js` napisany od nowa na bazie asylum: bez słońca i mapy cieni, kul testowych, latarki, kurzu,
mokrej posadzki, smug, przelotów, dźwięku i OrbitControls. `audio.js` z asylum pominięty (pogłos betonowego
korytarza i buczenie świetlówek nie pasują do drewnianego domu).

Zmiany względem gi-baker/asylum:

- **RGBM dekodowany raz na GPU do tekstury half-float.** Dwuliniowe filtrowanie zakodowanego RGBM (osobno
  rgb i mnożnik) dawało jasne poszarpane linie na ścianach wzdłuż progu mnożnika (E = 16/255, typowe dla
  wnętrz). Po zmianie obraz z RGBM = obraz z `.hdr` (różnica ≤ 1/255).
- **Częściowa adaptacja ekspozycji** (`post.js`: `adapt`, `reference`): ekspozycja = key / (L^0,6 · L_ref^0,4),
  L_ref = połowa luminancji horyzontu. Po wejściu z dworu do sieni ekspozycja rośnie ~4,8× (2,3 EV) w ~2 s
  zamiast ~14×, więc wnętrze zostaje ciemne, a okna przepalone, jak na zdjęciu. `adapt=1` = dawne
  zachowanie (pełna adaptacja jak w aparacie).
- Walker: oczy 1,65 m, próg do 0,25 m, promień 0,3 m.
- `window.__view` (kamera, walker, pipeline, `setCamera(pos, target, fovDeg)`, `resetExposure()`) zawsze
  dostępne: używają go zrzuty kamer i test trasy.

| Parametr URL | Znaczenie |
| --- | --- |
| `bake=../build/bake/dom` | katalog wyniku względem `web/` (domyślnie ten) |
| `cam=x,y,z,tx,ty,tz` | kamera w osiach three; bez tego start na podjeździe (6,6, 1,67, 6) patrząc na płn. |
| `fov=65` | pionowy kąt widzenia |
| `hud=0` | bez napisów |
| `ev=0`, `adapt=0.6` | korekta ekspozycji w EV, siła adaptacji |
| `mode=full\|irradiance\|mask` | tryb (klawisze 1–3) |
| `scale=0.75\|0.5` | skala renderowania (klawisz Q) |
| `dir=0`, `hdr` | lightmapa bez kierunku; z pliku .hdr |

Sterowanie: klik → pointer lock i chodzenie (WASD/strzałki, Shift bieg, Esc koniec), `[` `]` ekspozycja.

### 4. Zrzuty: `narzedzia/shot.mjs`

Headless Chrome `/opt/google/chrome/chrome` (`CHROME=`), `--use-angle=vulkan`, żądania do
`http://dom.local/` z dysku projektu, strona `web/index.html`.

- `node narzedzia/shot.mjs wyj.png "query"`: 1600×900 (`W`, `H`), zrzut po 10 klatkach.
- `--gpu "query"`: 1600×900, 4 s rozgrzewki, potem mediana `EXT_disjoint_timer_query_webgl2` z 4 s.
- `--kamery plik.json katalog ["query"]`: lista `{nazwa, pos, target, fov_pionowy_deg, w, h}` albo
  `{"osie": "three"|"blender", "kamery": [...]}`; jedna przeglądarka, na kamerę zmiana rozmiaru okna,
  `setCamera`, reset ekspozycji (pomiar od razu z nowego kadru), 8 klatek, PNG `<nazwa>.png`. Dla kadrów
  z filmu: w 1920, h 1080, `fov_pionowy_deg = 2·atan(540/f)` (f ogniskowa w px). Przykład:
  `narzedzia/kamery-przyklad.json`. Sprawdzone: ta sama kamera w osiach three i blender daje identyczny PNG.

### 5. Test trasy: `narzedzia/trasa.mjs ["query"] [trasa.json]`

Walker z podglądu (te same kolizje BVH, krok 1/60 s, 1,5 m/s) idzie: podjazd → drzwi płd. → sień →
drzwi x = 5,5 → kuchnia → drzwi y = 4 → pokój. Po każdym kroku raycast od starej do nowej pozycji na
wysokości 0,3 / 1,0 / 1,55 m nad stopami wykrywa przenikanie. Próby negatywne: marsz w ścianę y = 4 poza
drzwiami, w okno, w ścianę płn. pokoju, w ścianę x = 5,5 z sieni, w ścianę zach. i płd. z zewnątrz; każda
musi zostać zatrzymana. Wynik ostatniego przebiegu: wszystkie odcinki OK, stopy 0,02 (podjazd) → 0,12
(podłoga), próg 0,10 m pokonany, wszystkie ściany zatrzymały. Kod wyjścia 1 przy błędzie.

## Czas GPU klatki

Radeon 860M (RADV, ANGLE/Vulkan), headless Chrome, 1600×900, timer query działa:

| Kadr | GPU / klatkę | Draw calle |
| --- | --- | --- |
| podjazd (start) | 4,6 ms | 27 |
| kuchnia | 5,7 ms | 26 |

Większość to stały koszt post-processingu (MSAA FP16, luminancja, bloom). W oknie przeglądarki na
ekranie 2880×1920 z `devicePixelRatio` 2 pikseli jest kilka razy więcej; wtedy `scale=0.75` / Q.

## Zrzuty kontrolne

`build/zrzuty/podjazd.png`, `sien.png`, `kuchnia.png`, `pokoj.png` (bake 4096 spp),
`build/zrzuty/kamery/*.png` (tryb kamer).

## Znane problemy

- **Wymiary w założeniach się wykluczają:** ściany 2,4 i sufit 2,45 nie mieszczą się pod połacią opartą na
  2,4. W scenie wierzch połaci przechodzi przez z = 2,6 nad licem ściany, spód połaci przy licu wypada na
  ~2,45 (z zewnątrz ściana ~2,4), ściany sięgają 2,5 i chowają się w połaci. Pulpit przybudówki:
  od 2,6 przy x = 5,5 do spodu ~1,9 przy x = 8,5 (nachylenie ~11°), nie jest dosłownym przedłużeniem
  połaci domu (to dałoby 0 m przy x = 8,5).
- Drzwi i okna to otwory (bez skrzydeł); próg drzwi 0,12 = wierzch podłogi.
- Sondy pokrywają całe granice sceny (60×60 m), więc box projection mapy odbić to praktycznie mapa
  w nieskończoności; przy matowych materiałach (roughness 0,8–0,9) bez znaczenia.
- Na styku połaci domu i pulpitu, przy szczycie, widać drobny klin (nakładające się czoła połaci).
- Przy 64 spp wnętrza są w plamach po odszumianiu (OIDN na mocno zaszumionym wejściu); do oceny światła
  wnętrz co najmniej 1024 spp.
- Sufit sieni (spód pulpitu przy ścianie płn.) ma lekki szum nawet przy 4096 spp: tam dociera tylko światło
  wielokrotnie odbite od drzwi.
- Walker sprawdza kolizje jednym promieniem na oś z promieniem ciała 0,3 m: w drzwiach 0,85 m przejdzie,
  ale ukośnie przy ościeżnicy kamera może podejść bliżej niż 0,3 m do narożnika.
- `npm run view` serwuje cały katalog projektu (także prywatne podkatalogi), tylko na 127.0.0.1.
