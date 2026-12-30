# POSTĘP

Plik do wznowienia pracy po utracie kontekstu. Potok: docs/POTOK.md, założenia: docs/ZALOZENIA.md.

## Stan (29.12.2026)
- [x] Etap 1: kamery z SfM (14 z zewnątrz, 10 z wnętrza), bryła domu. Zgodność mierzy `narzedzia/blad_kamer.py`.
- [x] Etap 2: potok Blender → bake → spacer na prawdziwym domu, trasa podjazd → sień → kuchnia → pokój.
- [x] Etap 3: wzorcowe fragmenty; kadry `w_front_5m`, `w_front_50cm`, `w_kilim_50cm` w `build/porownania/wlasne/`. Z 50 cm słoje na froncie są rozmyte (rozdzielczość nagrania).
- [x] Etap 4: elewacje, dach, pnącza, wnętrza, otoczenie; tony zgodne z kadrami.
- [x] Etap 5: bake finalny (sześć wariantów, 4096), paczka 217 MB, GPU 12–12,5 ms, trasa i akcje na finale, raport, test z czystego klona.
- [x] Uwagi zleceniodawcy: równe tekstury, bez pierzyn i torby, kroki, dźwięki otoczenia, kołysanie, żarówki, drzwi i okna, pora dnia i pogoda.
- [x] Druga tura uwag: sień od nowa, wersalka w L, bez obręczy koła, cerata, kucanie, pad, skrzypienie zawiasów, efekty obrazu.
- [x] Trzecia tura uwag: TAA, falujące firanki, złota godzina, model żarówki, lodówki (bez magnesów, otwierana, z dźwiękiem) i czerwonego czajnika.
- [x] Czwarta tura uwag: kuchnia według kadrów (trzon z zamurowanym otworem, piec, szafki wiszące, kredens z linoleum), okrągły stół, ogień z żarem między fajerkami, nagrany dźwięk paleniska i włącznika.
- [x] Piąta tura uwag: telewizor z gałkami, szczelny kredens, proste belki stropu, chlebak z lampą naftową na lodówce, szerszy zasięg interakcji, burza, odbicie w lustrze.
- [x] Lokalne odbicia: osobna mapa otoczenia dla kuchni, pokoju i sieni, odblask żarówki.
- [x] Publikacja: https://github.com/dubel/domaniewice i https://dubel.dev/domaniewice/ (`narzedzia/strona.sh wyslij`).
- [x] `make run` i trailer: `narzedzia/trailer.mjs` (ujęcia), `narzedzia/trailer.py` (montaż), wynik w `build/trailer/`, poza repo.
- [x] Dwór według nagrań: stodoła na piasku, ozimina, drzewa z kartami gałązek, tylny płot z bramą, łąka i koleiny, pyłki i muszki.
- [x] Izby: podarta tapeta, pajęczyny, kurz, wytarte przejścia, okleina zamiast desek, ryngraf.
- [x] „Kamera z 2013” (klawisz K), głębia ostrości w trailerze.
- [x] Stacja kolejowa: budynek, perony, tory, trakcja, wagony; klawisz J, trzy ujęcia w trailerze. Jej położenie względem domu jest zmyślone, żeby nie zdradzać, gdzie stał.
- [x] Telewizor jako Lazuryt 102: nowa obudowa, front i napis, włączanie z dwoma programami na czarno-białym kineskopie, podmiana modelu bez pełnego bake'u.
- [x] Lampa naftowa z migotliwym płomieniem, otwierany kredens i trzydrzwiowa szafa z wnętrzami, lampka w lodówce, dźwięki; bez pełnego bake'u.
- [x] Unity, etap 0 i 1: własny potok, obraz zgodny ze stroną, klatka krótsza o 35–59%, spacer z kolizjami (`make unity`, `narzedzia/unity.sh`). Wyniki w docs/MIGRACJA.md.
- [x] Unity, etap 2: drzwi, okna, meble, lodówka, włączniki, dźwięk, menu; 116 prób na playerze (`narzedzia/unity.sh proby`).
- [x] Unity, etap 3: telewizor, lampa naftowa, ogień, burza, deszcz, pyłki, lustro, kamera z 2013; razem 147 prób, efekty mieszczą się w 4,7 ms (1600×900).
- [x] Unity, etap 4: skala dobierana do równych 60 kl./s (2880×1920 na laptopie: 0,875), build na Windows sprawdzony przez Protona, 153 próby na obu; LOD odrzucony po pomiarach, pomiar na RTX 4060 pominięty. Migracja skończona.
- [x] Unity: wiatr w drzewach, pnączach i trawie, z wektorami ruchu dla TAA; 155 prób na Linuksie i na buildzie dla Windows. Dalsze pomysły w docs/REALIZM.md.
- [x] Unity: wiatr ze sprężyn zamiast fali, relief kory, desek, cegieł i ziemi, latarka z cieniami i odbitym światłem (G); 162 próby. Opis w docs/REALIZM.md.
- [x] Unity: spokojniejszy wiatr w koronach, sztywne zaschłe pnącza.
- [ ] Mgła na stronie zasłania sąsiednią izbę widzianą przez drzwi; w Unity poprawione (`Obraz.shader`, przejście Mgla), w `web/post.js` jeszcze nie.
- [ ] Dalej: punkt 7 w docs/RAPORT.md (zdjęcia z bliska), kałuże i krople na szybach.

## Zasady
- Ciężkie polecenia tylko przez `narzedzia/lim.sh` (24 GB, 900 s; `CZAS=` dla długich). Nigdy dwa naraz.
- Iteracja: `RES=2048 SPP=48 VSPP=48 narzedzia/iteruj.sh` (~75 s: scena, bake próbny, kadry w przeglądarce, pary) → `build/porownania/web/para_*.jpg`; własne kadry w `build/porownania/wlasne/`.
- Kształt bez światła: `narzedzia/szybko.sh workbench "<kamery>"` (~10 s).
- Pełna jakość: `npm run bake` (w tle, ok. 53 min; same sondy: `SONDY=1 narzedzia/warianty.sh`, 5 s na wariant), potem `npm run paczka`. Spacer domyślnie czyta `build/bake/paczka`.

## Wnioski
- Ruch roślin oceniać po prędkości, nie po wychyleniu: drżenie kilka razy na sekundę o centymetr widać mocniej niż wolne wychylenie o kilka centymetrów.
- Dobór skali musi patrzeć też na średni czas klatki, nie tylko na spóźnione: kompozytor oddawał równe 18,5 ms i skala stała, choć było 54 kl./s.
- Po godzinie testów laptop zbija zegar karty i ta sama scena liczy się półtora raza dłużej. Płynność mierzyć po ostygnięciu, a wersje porównywać na przemian.
- Czas GPU dwóch wersji porównywać bez limitu klatek i razem z zegarem GPU: przy 60 kl./s zegar spada z 2,5 do 1,8 GHz i milisekundy rosną.
- Zapis do formatu 11-11-10 obcina w dół. W historii TAA strata się zbiera (obraz ciemnieje i traci błękit), więc zaokrąglać losowo w shaderze.
- Unity: tekstura adaptacji po utworzeniu ma śmieci, a TAA skaluje nią jasność już w pierwszej klatce; trzeba ją wyczyścić sensowną wartością.
- Unity: drzwi wejściowe mają 1,71 m, więc kapsuła gracza kończy się 12 cm poniżej oczu. Promienie z kamery muszą ją pomijać (warstwa `GRACZ`).
- Unity: kadry kontrolne muszą obejmować noc. Stała podłoga 1e-4 w TAA zabijała cienie w izbie, a w dzień nie było jej widać. Wspólne stany dla strony i Unity: `narzedzia/efekty.json`, `narzedzia/stany.json`.
- Unity: głośność telewizora mierzyć na programie II. W programie I między 31. a 41. sekundą jest cisza i wygląda to na zepsuty dźwięk.
- Unity: w tej scenie LOD nic nie daje, bo koszt idzie za pikselami. Przycinanie kart z alfą też nie. Mierzyć przed budowaniem.
- Unity: długi czas karty przy limicie klatek nie znaczy, że brakuje mocy: sterownik zwalnia zegar. O zmniejszaniu skali decydować po spóźnionych klatkach.
- `timeout` na Protonie zabija tylko skrypt, a player działa dalej i psuje następne pomiary. `unity.sh` kończy prefiks przez `wineserver -k`.
- Unity: pad steruje menu tylko w oknie z fokusem, dlatego część `wejscie` prób startuje jako ostatnia.
- `spakuj.mjs` mówi „inna scena”, gdy w katalogu bake'u zostały warianty światła z poprzedniej geometrii. Policzyć je od nowa albo usunąć podkatalogi wariantów.
- Pojedyncze kępki zboża na kartach wyglądają sztucznie. Naturalnie wychodzą dopiero rzędy z szerokich kart, a przejście w teksturę musi mieć tę samą barwę co karty.
- Gotowe modele drzew ze Sketchfab są za ciężkie albo za proste na pierwszy plan. Przydają się ich kora, gałązki i sylwetki.
- Jedna mapa odbić z podwórza dawała w izbach zgaszony, szary połysk bez kształtu: emalia, szkło i kineskop potrzebują jasnych okien na ciemnym tle. Mapa musi pochodzić z tej samej izby.
- `dom.py` przycina wszystko, co wystaje ponad połać. Gdy połać jest za nisko, nie widać dziury, tylko wygięte belki i strop: najpierw sprawdzić zapas `dach_z` nad stropem.
- Rysowanie do celu z `samples` i osobną kamerą przed główną klatką nie psuje TAA, ale materiał lustra musi mieć alfę poniżej 1, bo odbicie rusza się inaczej niż tafla.
- Szczyt dźwięku sprawdzać za limiterem (`dzwiek.limiter`): przed nim pojedyncze krople deszczu przekraczają 1, a do głośników to nie dochodzi.
- Kolory ognia trzeba podawać w skali światła w izbie (`jasnosc` w `ogien.js`): ekspozycja wnętrza sięga 64, więc wartości rzędu 1 wychodzą białe, a czerwień żaru znika.
- Materiał dwustronny spoza `WIERZCH` dostaje światło z sond, nie z lightmapy. Na poziomym blacie wychodzi za jasno (linoleum); dawać opcję `''`, jeśli wystarczy jedna strona.
- Materiał z lightmapą jest w spacerze przeszkodą, materiał z `WIERZCH` nie.
- Z TAA MSAA jest zbędne: bez niego na dworze migocze nawet mniej, a klatka jest o 1,7–3,6 ms krótsza. Pełnoekranowe odczyty historii kosztują przepustowość, nie obliczenia. Krople i kurz muszą się oznaczać w alfie, inaczej przycinanie historii je gasi.
- Mgła zakrywa kopułę nieba w całości, więc o złotej godzinie musi być bardzo rzadka (0,0012), inaczej niebo jest jednolicie rude.
- Komora za ruchomym skrzydłem (lodówka) jest w bake'u czarna; po otwarciu światło trzeba brać z sondy przed nią albo policzyć osobno bez drzwiczek (`--hide`).
- Jasne kropki w szczelinach desek to nie dziury w geometrii: przy MSAA UV lightmapy wychodzi poza płat. `centroid` na `vLightMapUv` (`web/probes.js`) usuwa je bez nowego bake'u.
- Zasłonięte teksele baker wypełnia tylko z własnego płata (`fillBuried`); zwykła dylatacja brała kolor sąsiada z atlasu i rysowała jasne łaty.
- Jednostronna blacha blisko ściany (łopata) daje na ścianie czarne i jasne łaty, bo ściana widzi jej tył. Cienkie przedmioty przy ścianach muszą mieć obie strony.
- Raycast z kamery zaraz po jej skoku bierze macierz z poprzedniej klatki: najpierw `camera.updateMatrixWorld()`. Tryb kamery z 2013 łapał przez to ostrość na poprzednim kadrze.
- `PointerLockControls` wysyła `lock` i `unlock` przed zmianą `isLocked`: stan czytać dopiero po zdarzeniu (`walk.js: onchange`).
- Czas GPU mierzyć tylko na paczce: ten sam widok z surowego bake'u ma ok. 4 ms więcej.
- Łuszcząca się farba z samego szumu wygląda jak kamuflaż; maska ze zdjęcia (`wood_peeling_paint_weathered`) od razu jest wiarygodna.
- Paczka dzieli bufory indeksów między siatkami, a BVH domyślnie przestawia je w miejscu: ginęły kolizje. Dlatego `indirect: true` w `walk.js`. Test trasy robić na paczce, nie tylko na surowym bake'u.
- Sondy we wnętrzach potrzebują tysięcy próbek (64 dawały sam szum); kosztują sekundy.
- Szare plamy we wnętrzach to mała liczba próbek. Kolorowe (tęczowe) nie: robiło je odszumianie całego atlasu naraz, więc więcej próbek ich nie usuwało. Naprawa: wyrównanie jasności płatów przed OIDN (docs/POTOK.md).
- Izby są ciemne w ścieżkowaniu bez pomocy: okna widać pod małym kątem. Portale w bakerze (`--portal`) dają przy 48 próbkach obraz lepszy niż 96 próbek bez nich.
- Firany muszą przepuszczać światło (`--translucent`), inaczej pokój jest czarny.
- Kadry mają automatyczną ekspozycję i przepalone okna; pomiar w `web/post.js` jest bliżej średniej logarytmicznej.
- SfM: klatki z zoomem psują model; pion wnętrz trzeba brać z ościeży, nie z dopasowanych płaszczyzn.
- Zagęszczając pędy sprawdzić kadry z wnętrza: kręte pędy przebijały ścianę kuchni; `pnacza.py` dociska je teraz do lica.
- Otwór w rdzeniu ściany musi być większy niż ościeżnica, inaczej obie płaszczyzny się pokrywają i widać kratkę.
- three mnoży odblask przez krycie: szyba wymaga premultiplikacji.
- Dom oglądać też od strony pola: pod szczytem przy siatce i w oborze były dziury, których nie pokazywał żaden kadr z nagrania.
- Tekstura kafelkowa musi być okresowa także w szumie i w mapie normalnych: `normal_from_height` bez zawijania rysuje linię na każdym styku kafli.
- Falujące ściany nie stykają się w narożach i zostaje czarna szpara. `wnetrze.py: sciana` wygasza nierówność 24 cm przed narożem.
- Ortofoto nadaje się tylko na płaszczyzny równoległe do elewacji. Na deskach rzuconych skośnie i na końcach bali daje smugi albo kolor tła (trawa), co wygląda jak przezroczystość; tam używać materiału `deski`.
- Białą plamę w tyle domu wyjaśnia promień przez `dom.gltf`: brak trafienia oznacza dziurę w geometrii (tu wycięty grunt pod komórką).
