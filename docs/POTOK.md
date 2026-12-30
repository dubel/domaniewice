# Potok: nagrania → Blender → gi-baker → spacer w three.js

## Osie i jednostki

| | +X | +Y | +Z | początek |
| --- | --- | --- | --- | --- |
| Blender | wschód | północ | góra | narożnik płd.-zach., dół podwaliny |
| glTF / gi-baker / three.js | wschód | góra | południe (−Z = północ) | ten sam |

Strony świata w tej tabeli są umowne: `azymut geograficzny = azymut umowny − 98,8°` (obrót z LiDAR). Umowny zachód, czyli front, to naprawdę południe. Położenie słońca dla bakera (`--sun-az`, 0 = umowne południe, 90 = umowny wschód) liczy `narzedzia/slonce.py`.

Przeliczenie Blender → three: `(x, y, z) → (x, z, −y)`. Metry. Parametr `cam=`, `ENV_POS`, portale i trasa są w osiach three; `build/kamery.json` i `narzedzia/kamery_wlasne.json` w osiach Blendera.

## Uruchomienie i przebudowa

```bash
npm install            # raz
npm start              # serwer na 127.0.0.1:5191 i przeglądarka
make run               # to samo, ale sam doinstaluje biblioteki, a w świeżym klonie pobierze paczkę z gałęzi gh-pages
npm run wszystko       # dźwięki → pobrane modele → scena (12 s) → bake finalny, 7 wariantów światła (ze stacją od 1 h 20 min do 2 h 15 min, przedtem ok. 50 min) → paczka (ok. 2 min)
narzedzia/iteruj.sh    # pętla porównań: scena, bake próbny, kadry obok renderów (ok. 75 s)
```

Budowa bakera (raz): `cmake -S baker -B build/baker -G Ninja && cmake --build build/baker`. Ciężkie polecenia idą przez `narzedzia/lim.sh` (24 GB pamięci bez swapu, limit czasu `CZAS=`).

## Etapy

1. **Kamery** (`narzedzia/sfm/`): klatki → pycolmap → układ domu (`uklad.py`, tam też skala) → `build/kamery.json`. Osobne modele frontu, tyłu, pokoju i kuchni.
2. **Ortofoto** (`narzedzia/sfm/orto.py`, `orto_tekstury.py`): elewacje, dach tylny i grunt prostowane z wielu klatek; są kolorem drewna i ziemi. Ściana przy wejściu ma osobną, ostrzejszą teksturę: `wejscie.py` (uruchamiać po `orto_tekstury.py`) składa ją z kilku ostrych klatek z bliska, 800 px/m, a granice bali bierze z `bale_wejscia.json`.
3. **Tekstury** (`tekstury.py`, `tekstury_wnetrze.py`, `tekstury_malowane.py` (farba, emalia, klepisko), `grunt.py`, `detal.py`, a dla Unity na końcu `wysokosci.py`): materiały CC0 przebarwione do kadrów i wzory odczytane z klatek (tapety, kilim, chodnik, firanki). Specyfikacja: źródło, docelowe albedo sRGB, desaturacja (mała = przesycone), kontrast.
   Gotowe modele (Sketchfab: lodówka, czajnik, żarówka, kubek, krzesło, okrągły stół, misa, kanka, dwa wiadra, lampa naftowa – pliki `.glb` pobiera się ręcznie do `build/modele/`, adresy w CREDITS.md; Poly Haven: garnek, termos, łopata, opona, pobiera je `pobierz_modele.py`) przerabia `modele.py`: robi siatki `.npz` i tekstury, które wstawia `lib.py: model`.
4. **Scena** (`blender/dom.py`): `bryla.py` (wymiary, funkcje dachu i gruntu), `zewnatrz.py`, `wnetrze.py`, `otoczenie.py`, `drzewa.py`, `pnacza.py`, `materialy.py`. `lib.py` zbiera geometrię w numpy: jedna siatka na parę strefa i materiał. Osobna strefa oznacza osobne odrzucanie poza kadrem (każde drzewo, każda strona pnączy).
5. **Bake** (`narzedzia/warianty.sh`, pojedynczy: `bake.sh`): kopia gi-bakera w `baker/`, 8 odbić, siedem wariantów tej samej sceny: pochmurne niebo (baza), słońce rano, w dzień, wieczorem i o złotej godzinie, żarówka w kuchni i w pokoju. Lightmapa kierunkowa dla ścian i mebli, irradiancja na wierzchołek dla roślin i tkanin (`WIERZCH`), sondy, mapa otoczenia podwórza i po jednej mapie odbić na izbę (`env-<izba>.hdr`, pozycje w `rooms.json`). Same mapy odbić w gotowym bake'u: `ODBICIA=1 narzedzia/warianty.sh build/bake/dom 128` (ok. 9 min na wszystkie warianty).
6. **Paczka** (`narzedzia/spakuj.mjs`): `scene.glb` i `stacja.glb` (meshopt, WebP); większy plik jest dzielony na części po 90 MB (`scene.glb`, `scene.glb.1`…, liczby w `bake.json: pliki`), bo GitHub nie przyjmuje plików powyżej 100 MB. Do tego bezstratne WebP lightmap. Baker wygładza światło wierzchołków w każdej siatce osobno, dlatego `zszyj` uśrednia je na oziminie przy pasie stacji: bez tego na stykach siatek widać proste krawędzie. Pozycje na wspólnym rastrze 1/16384 m; kwantyzacja na siatkę powodowała przenikanie kafli.
7. **Spacer** (`web/`): `main.js`, `swiatlo.js` (suma wariantów), `probes.js` (światło z bake'u), `niebo.js` (kopuła, deszcz), `akcje.js` (skrzydła, włączniki), `materialy.js` (mikrodetal na ortofoto), `post.js` (TAA, ekspozycja, mgła), `walk.js` (chodzenie, kucanie, kołysanie), `pad.js` (pad Xbox), `kurz.js` (drobiny w smugach słońca), `firanki.js` (falowanie), `ogien.js` (palenisko), `burza.js` (pioruny i błysk), `lustro.js` (odbicie w pokoju), `izby.js` (mapy odbić izb), `dzwiek.js`.

## Światło addytywne

Światło jest liniowe, więc każdy stan to suma wariantów pomnożonych przez barwę i natężenie. Unwrap jest deterministyczny: warianty mają wspólne UV1 i kolejność wierzchołków, dlatego muszą powstać z tej samej sceny, rozdzielczości i wersji bakera. `swiatlo.js` sumuje je przy zmianie stanu do jednej lightmapy, kierunku, irradiancji wierzchołków i sond; koszt klatki się nie zmienia. Nowa pora dnia to nowy wariant w `warianty.sh` i wpis w `PORY`; zmiana barwy nie wymaga bake'u.

Drzwi i okna są osobnymi strefami `ruch_<nazwa>` (`lib.py: ruchome`, opis w `ruch.json`). Przestawione skrzydło bierze światło z sond, ale ściany nadal mają światło z pozy wypalonej: zamknięcie drzwi nie przyciemnia sieni.

Wnętrza kredensu i szafy (`wneka_<nazwa>`, `wnetrze.py: komora`) mają światło na wierzchołkach policzone przy zdjętych drzwiczkach (`gi-baker --hide`), bo za zamkniętymi jest czarno. `akcje.js` mnoży je przez otwarcie skrzydeł, a gdy wszystkie są zamknięte, wnętrza w ogóle nie rysuje. Szafa ma jedno wnętrze dla dwojga drzwi (`wneka: szafa` w `ruch.json`), a `start: 1` oznacza drzwi otwarte od początku. Kolizję daje front w pozie zamkniętej, więc otwarte drzwiczki nie wadzą. Klocki `Z.box(..., krok=.07)` dzielą ściany na siatkę, żeby światło miało na czym siedzieć.

Błysk pioruna nie jest wariantem światła: `burza.js` mnoży gotowy obraz po ekspozycji (`pipeline.blysk`), osobno rozjaśnia chmury w `niebo.js`, a zygzak to wstęga geometrii rysowana za wszystkim innym.

Połysk (`izby.js`): mapa otoczenia z podwórza pasuje tylko na dworze, więc kuchnia, pokój i sień mają własne, zdjęte ze środka izby. Shader wybiera mapę dla każdego piksela po położeniu i rzutuje promień na ściany tej izby. Trzy mapy z pięcioma stopniami rozmycia leżą w jednym atlasie 1536×512, żeby nie przekroczyć 16 tekstur na materiał. Atlas jest sumą wariantów, jak lightmapa. Żarówka jest dla bakera punktem, więc jej odblask liczy się wprost, z zaciemnieniem odczytanym z lightmapy.

Lustro (`lustro.js`) to druga kamera odbita za taflę, z ostrosłupem dociętym do jej brzegów. Rysuje tylko siatki z wnętrza domu, do bufora 448×1216 zmniejszanego razem z rozmiarem lustra na ekranie, i tylko gdy tafla jest w kadrze.

Telewizor (`telewizor.js`) dodaje obraz jako emisję do materiału szyby, więc odbicia pokoju zostają na ekranie: linie, szum, pasmo rozmyte w poziomie, zerwana synchronizacja przy zmianie programu, nagrzewanie i gasnąca plamka. Blask na izbie to jeden człon analityczny w `probes.js`, sterowany średnią jasnością obrazu. Film wczytuje się dopiero po włączeniu; wyłączony telewizor kosztuje jedno porównanie w shaderze.

Lampa naftowa i żarówka lodówki (`lampki.js`) świecą tak samo, członami analitycznymi w `probes.js`. Cień pod lampą to stożek zbiornika oraz przecięcie promienia z wierzchem chlebaka i lodówki; światło z lodówki wychodzi do izby tylko przez prostokąt jej otworu. Nie potrzebują więc bake'u ani map cieni.

## Podmiana jednego modelu bez pełnego bake'u

`narzedzia/podmien.sh telewizor` (ok. 2,5 min zamiast 80; kilka stref po przecinku, np. `szafa,ruch_szafa,wneka_szafa`) buduje scenę, liczy światło tylko dla stref o tej nazwie (`gi-baker --only`) w siedmiu wariantach i wstawia jej siatki do gotowych bake'ów (`podmien.py`). Potem `npm run paczka`.

Warunki: model jest osobną strefą (`Z.strefa` w `wnetrze.py`), a wszystkie jego materiały mają światło na wierzchołkach (lista `WIERZCH` w `bake.sh`), bo atlas lightmapy zostaje stary. Cienie i odbite światło na sąsiadach też są sprzed zmiany, więc nowa bryła powinna zajmować mniej więcej miejsce starej. Przy pełnym bake'u wszystko się wyrówna. Z siatek z lightmapą można trójkąty tylko usuwać (`podmien.py: przytnij` wycina te, których nie ma już w scenie); dodanie nowych przerywa podmianę z błędem.

Wnęki szafek liczą się w osobnym przebiegu, bez drzwiczek. Pełny bake robi to sam na końcu każdego wariantu (`bake.sh`).

## Zmiany w bakerze względem gi-baker

- **Wybrane strefy** (`--only PREFIKSY`): światło tylko dla wierzchołków siatek o tych nazwach, liczone w całej scenie. **Bez niektórych siatek** (`--hide PREFIKSY`): np. bez drzwiczek, żeby oświetlić wnętrze szafki.
- **Dwa przejścia (final gather)**: pierwsze, z jedną czwartą próbek, daje odszumioną lightmapę; w drugim ścieżka kończy się na pierwszej powierzchni z atlasu i czyta z niej światło. Kierunki próbek są rozłożone równomiernie (ciąg R4).
- **Odszumianie płatów po wyrównaniu jasności** (`chartMeans`): płat z izby leży w atlasie obok płata z podwórza, setki razy jaśniejszego, i OIDN przelewał kolor przez granicę, osobno w każdym kanale. Dawało to tęczowe plamy na deskach sufitu, listwach i kaflach. Każdy płat jest teraz dzielony przez swoją średnią, a po filtrze mnożony z powrotem.
- **RGBM z pierwiastkiem** (`power: 2`): liniowy zostawiał ciemnym izbom kilka–kilkadziesiąt poziomów na kanał.
- **Lampy** (`--lamp`), kolor gruntu (`--ground`), nazwa obiektu w `extras` prymitywu, odszumianie mapy kierunku.
- **Mapy odbić izb** (`--room NAZWA X,Y,Z`, `--room-spp`, `--only-rooms`): 1024 próbki na piksel i odszumianie, bo izby oświetla tylko światło z małych okien.
- **Same sondy** (`--only-probes`): nowe `probes.bin` w gotowym bake'u, w skryptach `SONDY=1`.
- **Portale** (`--portal`): próbkowanie wprost przez okna i drzwi. Przy 48 próbkach izby wychodzą lepiej niż przy 96 bez portali.
- **Przeświecalność** (`--translucent`): firanki i zasłony przepuszczają światło; bez tego pokój jest czarny.
- **Gęstość na materiał** (`--density`): ziemia i cegły dostają mniej tekseli.
- **Wygładzanie irradiancji wierzchołków**: dyfuzja po krawędziach z wagą normalnych, bo odszumianie obejmuje tylko lightmapę.

## Decyzje w podglądzie

- Tonacja `NeutralToneMapping`, ekspozycja mierzona w 75% średnią logarytmiczną, rozjaśnione cienie (`droGamma` 0,2): dobrane do percentyli jasności kadrów (`narzedzia/tony.py`). Największa ekspozycja to 64 w pochmurny dzień; przy ciemniejszym niebie rośnie, inaczej izby o złotej godzinie toną w czerni.
- Szyby: „metal” o F0 ok. 0,15 (cztery powierzchnie szkła okna skrzynkowego), odblask dodawany w całości, krycie tylko dla tła.
- Siatka ogrodzenia i firanki półprzezroczyste; z maską alfa znikały w mipmapach.
- Ścianki boczne desek i ram czytają ortofoto z przesunięciem o głębokość, inaczej powstają smugi.
- Pędy, gałązki i źdźbła bez map normalnych.

## Wygładzanie w czasie (TAA)

`web/post.js`: projekcja drga o ułamek piksela (ciąg Haltona), a historia wraca na miejsce według głębi i jest przycinana do rozrzutu sąsiednich pikseli. Nie ma wektorów ruchu: firanki, skrzydła i liście obsługuje samo przycinanie, a krople i kurz zapisują w alfie znacznik „weź bieżącą klatkę”. Dlatego bufor sceny musi mieć alfę i nie może być R11G11B10F. Historia zaczyna się od nowa po cięciu kamery i zmianie światła.

**Skalowanie w górę.** Scena, mgła i poświata liczą się w rozdzielczości renderu, a historia TAA ma pełną rozdzielczość ekranu. Każda próbka trafia do piksela, w którym naprawdę leży, z wagą zależną od odległości; suma wag jest w alfie historii. Skala dobiera się tak, żeby renderować najwyżej ok. 2,1 mln pikseli (`PIKSELE` w `web/main.js`). Mipmapy są przesunięte o log2 skali (`mipBias` w `web/probes.js`), inaczej tekstury byłyby rozmyte. MSAA jest wyłączone; `taa=0` wraca do MSAA 4×.

**Głębia we wnętrzach.** W domu przed sceną idzie przebieg samej głębi (`WARSTWA_GLEBI`), żeby nie cieniować zasłoniętych ścian. Na dworze szkodzi, więc go nie ma. Głębia jest odsunięta (`polygonOffset`), bo inny shader daje wynik różny o ostatni bit i siatka znikała w paski (tak zepsuło się lustro).

Pełnoekranowe przejścia kosztują przepustowość pamięci, nie obliczenia: w 2880×1920 sama historia to 44 MB. Poświata bierze więc klatkę sprzed TAA, a ekspozycja i wyjście są jednym przejściem. Migotanie mierzy `narzedzia/migotanie.mjs`.

## Firanki i lodówka

`firanki.js` przesuwa wierzchołki w shaderze; karnisz stoi, dół wychyla się o ok. 1 cm przy zamkniętym oknie i do ok. 30 cm przy otwartym w podmuchu. Światło na wierzchołkach nie zależy od normalnej, więc zostaje z bake'u. Wnętrze lodówki jest w bake'u czarne (drzwiczki zamknięte), dlatego po otwarciu bierze światło z sondy przed nią i ciemnieje w głąb (`probes.js: ruch.wneka`), a resztę dokłada lampka.

## Piec kuchenny i ogień

Meble i piec kuchni buduje `blender/kuchnia_meble.py`. Trzon kominowy z zamurowanym otworem ma teksturę wyprostowaną z kadru (`trzon.py`). Drzwiczki paleniska to zwykłe skrzydło `ruch_palenisko` typu `piec` z dodatkowym polem `ogien` w `ruch.json`: pudłem komory w osiach three.

`ogien.js` rozpala po otwarciu drzwiczek (ok. 3 s) i gasi po zamknięciu. Żar i płomienie to dwie siatki instancjonowane bez tekstur, rysowane tylko wtedy, gdy się pali. Trzecia siatka to krążki tuż nad fajerkami: rysują żar w szczelinach między kręgami i poświatę na metalu; promienie szczelin (`szczeliny`) i środki (`fajerki`) też są w `ruch.json`. Blask na kuchni nie jest wariantem bake'u, bo migocze: `probes.js` dodaje do światła z lightmapy jeden człon punktowy, ograniczony do pudła kuchni i półprzestrzeni przed licem pieca. Nie rzuca cieni.

## Obraz „jak z kamery”

Wszystko w ostatnim przejściu `web/post.js`, siła `film=0..1` (klawisz F): ziarno zależne od jasności, winieta cos⁴, rozszczepienie barw tylko przy brzegach, cieplejsza i mocniejsza poświata okien. Do tego kurz w smugach słońca (`kurz.js`), szybsza adaptacja do jasnego niż do ciemnego i oddech kamery w miejscu (`walk.js`). Porównania z kadrami robi się z `film=0`, bo winieta zmienia tony.

## Kamera z 2013

`web/kamera2013.js`, klawisz K albo `kamera=2013`. Zastępuje ostatnie przejście `web/post.js` dwoma: „obiektyw i matryca” (ostrzenie, balans bieli, twarda krzywa bez ramienia, szum w cieniach) oraz „kodek” (barwa 4:2:0, wyostrzanie z obwódkami, bloki 8×8 mocniejsze w ruchu). Autofokus mierzy promieniem odległość środka kadru, zauważa zmianę po ok. pół sekundy, przejeżdża i wraca. Balans bieli powoli pływa, w izbie mocniej niż na dworze; żarówkę koryguje tylko częściowo. Krzywa jest dobrana do percentyli jasności kadrów: `narzedzia/tony.py` na zrzutach z `kamera=2013`. Kamera się nie kołysze i to jest celowe.

## Dwór

Drzewa buduje `blender/drzewa.py`: gatunki mają osobne parametry rozgałęzień, a ostatni poziom to karty z atlasu gałązek. Zboże to rzędy co 12,5 cm z półmetrowych kart, dalej przechodzą w teksturę pola; barwę obu zszywa shader. Stodoła (`otoczenie.py: stodola`) stoi na jaśniejszym piasku widocznym na nagraniu, drzwiami do domu. Tekstury dworu powstają w `narzedzia/tekstury_dwor.py`. Pyłki i muszki (`kurz.js: Pylki`, `pylki=0` wyłącza) latają tylko za dnia i bez deszczu, burzy i mgły.

Stacja kolejowa (`blender/stacja.py`) ma własny układ: s wzdłuż torów, t w głąb od lica budynku, z od peronu; położenie w `bryla.py` (`ST_O`, `ST_S`, `ST_PAS`). Tekstury: `narzedzia/stacja_tekstury.py`, wagon i semafor: `narzedzia/stacja_modele.py`. Światło ma na wierzchołkach, bo atlas 4096 jest potrzebny domowi; dlatego ściany są pocięte na ok. pół metra, a wierzchołki pod ziemią i we wnętrzu brył trzeba trzymać z dala od widocznych pól (`rzedy` w `Fasada.sciana`), inaczej czernią dół ściany. Pas gruntu stacji wycina pole: komórki pola kończą się dokładnie na jego krawędzi. Podgląd kształtu z dowolnego miejsca: `narzedzia/kadr.py`, kadry ze światłem: `narzedzia/kamery_stacja.json`, chodzenie: `node narzedzia/trasa.mjs "mode=full&bake=…" narzedzia/trasa_stacja.json`. Spacer domyślnie pokazuje sam dom. Stację, tory i drzewa przy nich rysuje dopiero `?mode=full`; wtedy przenosi do niej klawisz J, menu albo `?mode=full&miejsce=stacja`, da się też dojść polem. Paczka trzyma stację osobno (`stacja.glb` i `irr-stacja.bin` w wariantach) i tylko ten tryb ją pobiera; materiały wspólne z domem mają tam samą nazwę, a tekstury bierze się z domu. Grunt pasa i las za torami są w `scene.glb`, bo zamykają pole; cień wypalony przez stację na trawie `swiatlo.js` (`odslonZ`) podciąga do światła otwartego pola.

Powtarzalność łamie `web/materialy.js: odmiana`: zmiana odcienia i jasności w skali metrów, kurz na poziomych płaszczyznach, wytarte ścieżki na podłodze. Kosztuje kilka działań w shaderze, bez nowych tekstur.

## Prawdziwa okolica (tylko lokalnie)

Prawdziwe położenie stacji względem domu zdradzałoby, gdzie dom stał, dlatego w repo jest sam kod, a układ leży w `build/okolica/`, poza gitem. Bez niego wszystko działa jak dotąd.

- `uklad.json` (zmienna `OKOLICA` przy `blender/dom.py`), osie Blendera, metry: `stacja {S, O, pas}`, `siatka_pola {zachod, wschod, poludnie, polnoc}` (odcinki `[od, do, ile]`), `srodek` (ku niemu patrzy ściana lasu), `drogi [{rodzaj: asfalt|polna|sciezka, szer, p}]`, `przejazd {s, droga}`, `budynki [{rodzaj, x, y, kat, l, w, ziarno}]`, `ploty`, `slupy`, `drzewa [{gatunek, x, y, skala, ziarno}]`, `kapliczka [x, y, kąt]`, `wierzba [x, y]`, `las [{p, h, w}]`.
- `swiat.json` dla Unity (`Spacer/Swiat.cs`): `S, O` torów, `trasa` auta co 2 m do postoju, `granice` świata, `nazwy` i `miejsca` (gdzie stanąć i na co patrzeć), `mapa` (okno mapy w prawdziwych osiach), `polnoc` (obrót osi gry względem północy), `ramka` (dopisuje ją generator mapy).
- `mapa.json`: dane dla `narzedzia/mapa_samochodowa.py`, które rysuje `mapa.png` w stylu atlasu samochodowego z lat 90.
- Tekstury: `narzedzia/okolica_tekstury.py`, scena: `blender/okolica.py`. Bake: `SCENA=` i `BAKE=` dla `bake.sh`, `warianty.sh`, `podmien.sh`; wynik w `build/okolica/bake`. Gdy tam jest, `unity_dane.mjs`, `Import.cs` i `make unity` biorą go zamiast `build/bake/dom`. Strona zawsze powstaje z `build/bake/dom`.

Buildu Unity z okolicą nie publikować: zawiera `swiat.json` i mapę. Budynki mają z mapy tylko obrys, elewacje i dachy są zmyślone.

## Parametry i klawisze

Parametry URL są opisane na początku `web/main.js`. Klawisze: WASD lub strzałki, Shift bieg, C kucanie, F obraz filmowy lub surowy, K kamera z 2013, E drzwi, okna, włączniki i ogień w piecu, L światło w izbie, T pora dnia, P pogoda, M dźwięk, H panel techniczny, Q skala renderowania, `[` `]` ekspozycja, 1–3 tryby podglądu światła, Esc koniec.

## Narzędzia kontrolne

| Polecenie | Co daje |
| --- | --- |
| `node narzedzia/migotanie.mjs "bake=../build/bake/paczka"` | migotanie i smuga bez TAA i z TAA |
| `narzedzia/iteruj.sh [--bez-sceny]` | `build/porownania/web/para_*.jpg` i `build/porownania/wlasne/` |
| `narzedzia/szybko.sh workbench "<kamery>"` | sam kształt bez światła, ok. 10 s |
| `.venv/bin/python narzedzia/blad_kamer.py` | przesunięcie kadr ↔ render w px |
| `.venv/bin/python narzedzia/tony.py` | percentyle jasności i nasycenie |
| `.venv/bin/python narzedzia/co_to.py <kamera> u,v` | materiał i punkt pod pikselem |
| `node narzedzia/tv_test.mjs "bake=…"` | telewizor: klawisz E, programy, orientacja obrazu, dźwięk, wyłączenie; ok. 25 s |
| `CZESC=3 node narzedzia/akcje_test.mjs "bake=…"` | kredens, szafa, lampa naftowa, lampka lodówki; części 1, 2 i 3 można puścić równolegle |
| `narzedzia/wideo.sh` | pobiera i przerabia oba programy telewizora do `build/wideo` |
| `node narzedzia/shot.mjs --gpu "cam=…"` | czas GPU klatki w 1600×900; `ukryj=<regex>` pokazuje koszt materiału |
| `node narzedzia/shot.mjs --gpu-kamery narzedzia/kamery_gpu.json "bake=…"` | czas GPU ośmiu widoków w jednym wczytaniu, ok. 30 s |
| `npm run trasa` | przejście podjazd → sień → kuchnia → pokój i próby wejścia w ściany |
| `node narzedzia/dzwiek_test.mjs` | start dźwięku, głośność, podłoża kroków, skrzypienie okien, pies, kot i pociąg, amplituda kołysania |
| `node narzedzia/akcje_test.mjs` | drzwi, okna, włączniki i palenisko klawiaturą, kolizja zamkniętych drzwi |
| `node narzedzia/stany.mjs <katalog> "<query>" narzedzia/stany.json` | zrzuty wielu pór, pogód i lamp w jednej sesji |
| `sh narzedzia/koniec.sh` | paczka i wszystkie kontrole finału |

## Trailer

```bash
CZAS=4500 narzedzia/lim.sh node narzedzia/trailer.mjs build/trailer   # 20 ujęć, z montażem ok. 37 min; po przecinku nazwy, żeby policzyć tylko wybrane
.venv/bin/python narzedzia/trailer.py                                 # dźwięk, napisy i montaż → build/trailer/domaniewice-trailer.mp4
PODGLAD=6 node narzedzia/trailer.mjs <katalog>                        # po 6 mniejszych klatek z ujęcia
```

Ujęcia opisuje `narzedzia/trailer.json` (kamera, pora, pogoda, akcje). Skrypt podmienia zegar strony (`performance.now` i `requestAnimationFrame`), więc animacje idą krokiem 1/120 s niezależnie od szybkości komputera, a 16 kroków uśrednionych w klatkę (`probki`) daje rozmycie ruchu i głębię ostrości: każdy krok patrzy z innego punktu źrenicy (`przyslona`, promień w metrach) na tę samą płaszczyznę ostrości (`ostrosc`, domyślnie cel kamery). Cięcia są ułożone pod frazy muzyki.

Trailery trybu fabularnego nagrywa sama gra, klatka po klatce, bez względu na szybkość karty. Ujęcia opisują `narzedzia/trailer_kino.json` i `narzedzia/trailer_gry.json`
(tor kamery albo ruch gracza, godzina, stan świata, zdarzenia; te same słowa rozumie część prób `kadry`):

```bash
P=$PWD/build/trailer_gry; mkdir -p $P/kino $P/gra
CZAS=900 narzedzia/lim.sh unity/Build/domaniewice.x86_64 -screen-fullscreen 0 -proby $P/kino -czesc film -opis $PWD/narzedzia/trailer_kino.json -rozmiar 2560x1072 -kl 24
CZAS=900 narzedzia/lim.sh unity/Build/domaniewice.x86_64 -screen-fullscreen 0 -screen-width 1920 -screen-height 1080 -proby $P/gra -czesc film -opis $PWD/narzedzia/trailer_gry.json -rozmiar 1920x1080 -kl 60
narzedzia/lim.sh python3 narzedzia/trailer_gry.py          # oba montaże; kino|gra wybiera jeden, --podglad robi mały i szybki
```

`-ujecia a,b` nagrywa wybrane, `-probka 4` zapisuje po cztery klatki z ujęcia zamiast filmu. Ekran gry skaluje się z oknem, więc przy nagraniu z ekranem okno musi mieć rozmiar filmu.

## Publikacja

`narzedzia/strona.sh` składa w `build/strona` samą stronę (kod web, paczka, dźwięki, biblioteki), a `narzedzia/strona.sh wyslij` publikuje ją na gałęzi `gh-pages`, z której GitHub Pages podaje https://dubel.dev/domaniewice/. Pierwsze wczytanie to ok. 180 MB, reszta wariantów światła dociąga się przy zmianie pory lub lampy.
