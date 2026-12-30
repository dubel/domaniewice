# Założenia, rozbieżności i pytania do rodziny

Pewność: **W** wysoka, **Ś** średnia, **N** niska. Osie umowne: front z trzema oknami = zachód, szczyt z drabiną = południe. Początek układu: narożnik płd.-zach. na dolnej krawędzi podwaliny; x na wschód, y na północ, z w górę.

## Skala i bryła

Kształt pochodzi z rekonstrukcji SfM klatek nagrań (model frontu 108 klatek, tyłu 74, osobne modele pokoju i kuchni). SfM nie zna skali, dlatego skala jest jedną liczbą dobraną z zewnątrz.

| Co | Wartość | Podstawa | Pewność |
|---|---|---|---|
| Długość frontu | 7,45 m (±0,3) | rozstaw pni drzew w chmurze LiDAR daje 7,3 ±0,2; długość Renault Thalia z kadru 7,8 ±0,5; pamięć taty ok. 8 | Ś |
| Głębokość części mieszkalnej | 4,60 m (±0,3) | SfM frontu, szczytu i tyłu | Ś |
| Głębokość całości z przybudówką | 7,40 m (±0,4) | SfM | Ś |
| Kalenica | 4,07 m przy szczycie płd., 3,88 m przy płn. (nad podwaliną), 2,40 m od frontu | SfM; dach jest zwichrowany | Ś |
| Komin | 0,46 × 0,41 m, wierzch 4,55 m | SfM, kadry szczytu | Ś |
| Okna frontu (opaski) | y 1,23–2,28; 3,35–4,41; 5,48–6,52 | ortofoto elewacji z klatek | W (względnie) |
| Podłoga izb 0,14 m, sieni −0,22 m, sufit 2,38 m | — | SfM wnętrz | Ś |
| Ściana kuchnia/pokój | y = 2,98 m | SfM wnętrz i położenie komina | Ś |

## Rozbieżności
- **Długość domu**: pamięć mówi 8 m, pomiary bliżej 7,45 m. Przyjęto pomiar. Zmiana skali to jedna stała w `narzedzia/sfm/uklad.py` i przebudowa.
- **Drzwi z kuchni do pokoju**: model pokoju daje otwór x 1,64–2,50, model kuchni 1,2–2,0. Przyjęto 1,44–2,28, czyli środek między nimi: między drzwiami a kuchnią mieści się wtedy trzon kominowy, który na kadrach kuchni stoi tuż przy ościeżnicy, a po stronie pokoju piec kaflowy.
- **Model kuchni** ma skalę z niepewnością ok. 10%: kamera stała prawie w miejscu.
- **Sufit sieni**: przyjęty jeden spadek na wschód od 1,99 do 1,40 m. W kadrze widać tylko fragment.
- **Trzon kominowy w kuchni** wystaje ze ściany o ok. 0,30 m i ma 0,46 m szerokości, tyle co komin nad dachem. Na jego licu, przy podłodze, jest wykuty i zamurowany otwór (prawdopodobnie wyczystka). W pokoju przylega do niego piec z brązowych kafli.

## Czego nagranie nie pokazuje (dorobione)
- Północny szczyt domu: deski jak na froncie, bez okien.
- Płd.-zach. narożnik kuchni i lewa część kredensu: widać fragmentarycznie, meble są, szczegóły zgadnięte.
- Szuflady, tył telewizora, spód mebli: nie zrobione albo uproszczone.
- Wnętrze kredensu: półki i naczynia zmyślone, bo na nagraniu szafki są zamknięte (N). Papier, karafka i szklanka na blacie przesunięte o 10–30 cm, żeby drzwiczki miały miejsce.
- Szafa: troje drzwi, fornir w jodełkę, otwarte środkowe skrzydło, półka i kolory ubrań z kadrów 155–157 s (Ś); reszta ubrań i wnętrze za prawymi drzwiami dorobione (N).
- Podłoga sieni przy ścianie wschodniej, róg za łopatą i wschodnia część ścianki do komórki.
- Wersalka w pokoju: zamek i spód oparcia; wysokość oparcia (ok. 0,85 m) oceniona z kadrów t0227–t0229.
- Budynek z wrotami przy podjeździe, beczka i szopka: położenie z promieni kamery, wymiary przybliżone (N).
- Drzewa: pnie i główne konary tam, gdzie w kadrach, drobne gałęzie losowe (Ś).
- Pędy pnączy: gęstość, grubość i kolor z kadrów, przebieg pojedynczych pędów losowy (Ś).
- Dźwięki pochodzą z biblioteki CC0, nie z nagrań rodziny (N). Kroki: beton na podjeździe, trawa, klepisko w sieni, deski w izbach.
- Żarówki na przewodzie w obu izbach i ich barwa (ok. 2600 K): przewód i włącznik pokoju widać na kadrze. Włącznik w kuchni jest po lewej od wejścia z sieni: informacja od zleceniodawcy (W).
- Pory dnia i pogoda: nagranie jest z pochmurnego dnia i tylko ten stan porównano z kadrami. Położenie słońca jest geograficzne: 4.05.2013 o 7:00, 13:00, 18:00 i 19:15 (`narzedzia/slonce.py`). Strony świata w nazwach plików i kamer są umowne; naprawdę front z trzema oknami patrzy na południe (171°), szczyt z drabiną na wschód, a tył na północ. O złotej godzinie słońce stoi na zachodzie-północnym zachodzie, nad polem: oświetla szczyt przy siatce i bokiem tył domu, a front i szczyt z drabiną są w cieniu.
- Kierunek otwierania okien (na zewnątrz) i drzwi zamkniętych: domysł (Ś).
- Ogień w piecu kuchennym: na nagraniu piec jest zimny. Wnętrze paleniska i węgiel są dorobione (N).
- Okrągły stół w pokoju: na kadrach zakrywa go pierzyna, więc kształt nóg pochodzi z modelu (N).
- Tylna połać nad pokojem: podniesiona o 10–21 cm w środku, żeby leżała na końcach prostych belek stropu. Tak musiało być, bo na nagraniu belki są proste; krzywizna między okapem a kalenicą jest domysłem (Ś).
- Chlebak na lodówce (nie radio): kształt, białe blachy i drewniane listwy z kadrów t0026.40–t0026.84, wymiary oceniane względem lodówki (Ś). Kolor drewna trochę jaśniejszy niż na kadrach, zgodnie z pamięcią zleceniodawcy.
- Lampa naftowa na chlebaku: model z sieci dobrany do sylwetki z kadru, bez okrągłego reflektora za kloszem (Ś). Na nagraniu się nie pali.
- Telewizor to Lazuryt 102 z Warszawskich Zakładów Telewizyjnych (WZT), rozpoznany przez rodzinę. Bryła, front, napis i znak WZT według zdjęć z aukcji (W), wymiary z proporcji zdjęć i przekątnej kineskopu 17 cali (Ś). Znany egzemplarz jest z 1969 r.; dokładnych lat produkcji nie udało się potwierdzić.
- Programy: dwa, bo w Polsce drugi program TVP ruszył 2.10.1970, a więcej w latach 70. nie było. Dziennika Telewizyjnego, polskich bajek ani Polskiej Kroniki Filmowej nie ma na wolnej licencji; zamiast nich transmisja z lądowania na Księżycu, którą pokazywała też TVP, i Kot Feliks z 1928 r.
- Celowo pominięte: osoby, samochód, zdjęcia rodzinne, dokumenty, WC.
- Usunięte na prośbę zleceniodawcy, choć są na nagraniu: pierzyny (poza tą na okrągłym stole), zielona torba i rolka papieru; to rzeczy ze sprzątania przed rozbiórką.
- Podłoga sieni jako klepisko: informacja od zleceniodawcy (W).

## Stacja kolejowa

- Położenie stacji i kierunek torów względem domu są zmyślone (`ST_O`, `ST_S` w `blender/bryla.py`). Prawdziwych nie wpisywać do repo: zdradziłyby położenie działki.
- Wymiary budynku i układ torów zmierzone ze współczesnych zdjęć na wolnej licencji, OpenStreetMap i ortofotomapy (błąd dopasowania: mediana 2,9 px).
- Stan jest mieszany: dzisiejsza cegła, zamurowane okna skrzydła i perony, bez graffiti, plakatów, krat i anten. W 2013 stacja mogła mieć inne perony.
- Bok i tył od placu są na zdjęciach częściowo zasłonięte; układ okien tylnej ściany to po części domysł.
- W lokalnej wersji Unity stacja stoi na swoim prawdziwym miejscu, z drogą, zabudową, kapliczką i wierzbą; dane leżą poza repo (docs/POTOK.md, „Prawdziwa okolica”). Obrysy domów i drogi są z OpenStreetMap, wygląd budynków, kapliczka i wierzba są zmyślone.
- Dwa wagony na bocznicy, skrzynka pocztowa i ławki to rekwizyty. Nastawni nie ma, bo nie znam jej wyglądu.

## Pytania do rodziny
1. Czy dom miał od strony okien bliżej 7,5 czy 8 m?
2. Czy drzwi z kuchni do pokoju były bliżej okien, czy bliżej środka domu (przy piecu)?
3. Co stało w kuchni przy ścianie południowej, na prawo od wejścia: kredens i leżanka to dobry układ?
4. Czy w północnym szczycie (od strony pola) było okienko na strych?
5. Czy turkusowe drzwi otwierały się do środka sieni, czy na zewnątrz?
6. Jakiego koloru była farba na podłodze pokoju: czerwonobrązowa czy ciemniejsza?
7. Czy żarówki wisiały gołe, bez kloszy?
