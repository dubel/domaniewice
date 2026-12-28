# Raport: spacer po domu w Domaniewicach

Stan na 28.12.2026: dwór i izby poprawione według nagrań, nowy bake siedmiu wariantów, kamera z 2013. Wszystko tylko lokalnie: strona i repo publiczne mają poprzednią wersję.

## 0. Co nowego po nocy

1. **Stodoła** stoi na jaśniejszym prostokącie piasku przy tylnym ogrodzeniu i bramie, dłuższym bokiem i drzwiami do domu. Podłoże z modelu usunięte, przy ścianach nasypany piasek, trawa i kamienie.
2. **Dwór:** ozimina w rzędach zamiast neonowej zieleni, łąka i koleiny, nowe lipy, klony, jabłoń, śliwy i wiśnie z korą i gałązkami, tylny płot z bramą i murowanymi słupkami, las na horyzoncie z sylwetek.
3. **Izby:** podarta tapeta nad kredensem, sfalowania i zacieki, pajęczyny, kurz na poziomych płaszczyznach, wytarte przejścia, okleina na meblach, ryngraf, koło rowerowe przy pufie.
4. **Pyłki i muszki** na dworze za dnia, widoczne głównie pod słońce.
5. **Kamera z 2013** (klawisz K): przepalone okna, pływający balans bieli, spóźniony autofokus, szum i kompresja dobrane do nagrań.
6. **Trailer** z głębią ostrości: `build/trailer/domaniewice-trailer.mp4`, poprzedni w `build/trailer/poprzedni/`.

Zgodnie z listą „czego nie robić” nie ma trybu zdjęcia. Kałuże i krople na szybach zostają na później.

## 1. Uruchomienie

```bash
make run
```

Otwiera http://127.0.0.1:5191/web/ (serwer tylko lokalny, inny port: `make run PORT=5200`, koniec: Ctrl+C). W świeżym klonie sam instaluje biblioteki i pobiera paczkę z gałęzi `gh-pages`. Sprawdzone na czystym klonie repo z `npm ci` i skopiowanym `build/`: strona wczytuje się w ok. 1,3 s bez błędów. Gałąź `master` nie zawiera `build/`, a odtworzenia wszystkiego od samych filmów nie powtarzałem.

| Działanie | Klawiatura | Pad Xbox |
| --- | --- | --- |
| Wejście / wyjście | klik / Esc | Menu |
| Chodzenie, rozglądanie | WASD, mysz | lewa, prawa gałka |
| Bieg | Shift | LT albo wciśnięta lewa gałka |
| Kucanie (przełącznik) | C | B |
| Drzwi, okna, lodówka, włączniki, ogień w piecu | E | A |
| Żarówka w izbie | L | X |
| Pora dnia, pogoda (też burza) | T, P | Y, RB |
| Dźwięk | M | LB |
| Obraz filmowy / surowy | F | krzyżak w górę |
| Kamera z 2013 / obraz filmowy | K | brak |
| Panel techniczny | H | View |

## 2. Pary kadr / render

Pliki `build/porownania/web/para_<nazwa>.jpg`, po lewej nagranie, po prawej render.

| Para | Ocena |
| --- | --- |
| `front` | najlepsza: okna, firanki, deski i pędy na swoich miejscach, błąd 2 px |
| `tyl_ukos` | bryła, mech i drzwi zgodne; deski przy oborze ułożone inaczej, gruz inny |
| `tyl_daleko`, `tyl` | nieporównywalne od tej wersji: nagrywający stał tam, gdzie teraz jest ściana stodoły, a widok na oborę częściowo zasłaniają wiśnie. Na nagraniu z 2013 nie ma ani stodoły, ani tych wiśni; są według wspomnień |
| `szczyt` | drabina, okna i pnącza zgodne; podwalina jaśniejsza niż na nagraniu |
| `drzwi` | układ zgodny; pnącza na nagraniu są gęstsze i ciemniejsze |
| `drzewa` | pnie i słupki zgodne; kora i ściółka uproszczone |
| `pokoj_obraz` | tapeta, obraz i belka zgodne; deski sufitu za wyraźne |
| `kuchnia_piec` | te same rzeczy i kolory; kamera tego kadru jest źle dopasowana (przesunięcie kilkudziesięciu pikseli), więc trzon kominowy zasłania część kafli, które na nagraniu widać |
| `sien` | przebudowana: łuszcząca się farba, belka, półka, ubrania i drzwi do komórki zgodne; ubrania gładsze niż na nagraniu, półka dłuższa |

Pory dnia i pogoda: `build/porownania/stany.jpg`. Z kadrami porównano tylko pochmurny dzień.

## 3. Wymiary i błędy kamer

| Wymiar | Wartość |
| --- | --- |
| Front | 7,45 ± 0,3 m |
| Głębokość części mieszkalnej / z przybudówką | 4,60 ± 0,3 m / 7,40 ± 0,4 m |
| Kalenica, szczyt płd. / płn. | 4,07 / 3,88 m |
| Wierzch komina | 4,55 m |

Mediana przesunięcia kadr ↔ render przy szerokości 1920 px: na zewnątrz 2–12 px, `podjazd` 20 px, `od_wschodu` 23 px; w pokoju 6–37 px, w kuchni 34 px. Dla `sien`, `pokoj_tv`, `pokoj_lozko`, `kuchnia_kafle` i `kuchnia_szafka` było za mało cech do pomiaru. Skala wnętrza kuchni jest pewna do ok. 10%.

## 4. Czas GPU

Radeon 860M, 1600×900, profil zasilania „balanced”, mediana:

| Widok | Pochmurno | Deszcz | Kamera z 2013 |
| --- | --- | --- | --- |
| Podjazd (start) | 9,7 | 10,5 | 10,1 |
| Lipy | 9,3 | 10,2 | 9,7 |
| Pole | 6,0 | 6,7 | 6,6 |
| Stodoła | 6,8 | 7,5 | 7,2 |
| Tylna brama | 7,0 | 7,5 | 7,7 |
| Korony drzew z dołu (najcięższy) | 11,5 | 12,2 | 11,8 |
| Powrót od stodoły do domu | 9,2 | 9,9 | 9,5 |
| Kuchnia | 10,4 | 11,0 | 11,2 |

Powtarza to jedno polecenie: `node narzedzia/shot.mjs --gpu-kamery narzedzia/kamery_gpu.json "bake=../build/bake/paczka"`. Przed tą turą podjazd miał 9,0 ms, a kuchnia 8,6 ms: podrożały drzewa i zużycie powierzchni w shaderze. Pokoju, sieni, lustra, ognia i złotej godziny nie mierzyłem ponownie; poprzednio były w granicach 7,6–9,5 ms.

To mieści się w 60 kl./s (16,7 ms) z zapasem. W 2880×1920 będzie za wolno: klawisz `Q` obniża skalę renderowania. RTX 4060 nie sprawdzałem.

## 5. Stan

**Gotowe i sprawdzone testami:** kucanie (także pod niskim stropem), pad na podstawionym urządzeniu, skrzypienie okien i drzwi, ruch okna na wietrze, cała trasa podjazd → sień → kuchnia → pokój, kolizje, trzy pary drzwi i trzy okna, lodówka (ruch, przejście obok, dźwięk), firanki przy otwartym i zamkniętym oknie, złota godzina, włączniki, rozpalanie i gaszenie ognia (drzwiczki i menu), dźwięk paleniska i włącznika, kroki na betonie, trawie, klepisku i deskach, start i wyciszanie dźwięku, kołysanie kamery (13 mm w pionie, 8 mm w bok).

Położenie słońca jest policzone dla Domaniewic i 4.05.2013. Front patrzy na południe, więc o złotej godzinie jest w cieniu, a świecą szczyt od strony pola i tył domu. Kolorowe plamy na ścianach i sufitach usunięte w bakerze (`docs/POTOK.md`). Jasność zgodna z kadrami: mediana na zewnątrz 97 wobec 90, we wnętrzach 52 wobec 61. TAA zmniejsza migotanie gałęzi z 2,8 do 0,9, a pnączy z 7,5 do 1,4.

**Ogień w piecu:** rozpala go E na małych drzwiczkach paleniska albo przycisk w menu. Drzwiczki się otwierają, w środku widać żar i płomienie, a w szczelinach między kręgami obu fajerek prześwituje czerwień. Blask pada na podłogę i całą kuchnię, najlepiej widać go nocą bez żarówki. Na nagraniach w piecu się nie pali, więc ogień jest dorobiony.

**Interakcje** nie wymagają już celowania w samo skrzydło. Liczy się też otwór, który ono zamyka, więc po otwarciu drzwi, okna, lodówki albo pieca od razu, bez ruchu, jest „zamknij”. Zawsze jest najwyżej jeden cel: to, na co patrzy się wprost, wygrywa, dopiero potem liczy się najmniejsze odchylenie od środka ekranu. Przez ścianę nic nie działa.

**Burza** (pogoda w menu, klawisz P): ulewa, silniejszy wiatr, ciemniejsze chmury i co kilkanaście sekund piorun na horyzoncie albo sam błysk za chmurami. Grzmot przychodzi z opóźnieniem 3 s na kilometr, a z daleka zostaje z niego pomruk.

**Połysk** w kuchni, pokoju i sieni pochodzi z map zdjętych w tych izbach. Kineskop, szkło, emalia czajnika, szyby kredensu i politura szafy odbijają teraz okna swojej izby, a wieczorem żarówkę. Wcześniej wszystko odbijało podwórze.

**Lustro w pokoju** pokazuje prawdziwe odbicie izby, bez postaci. Kosztuje tylko wtedy, gdy jest w kadrze.

**Prowizoryczne:**
- Odbicia izb są przybliżone: mapa jest z jednego punktu, więc rzeczy stojące blisko połyskliwej powierzchni odbijają się przesunięte. Ognia z pieca w odbiciach nie ma.
- Błysk pioruna rozjaśnia cały obraz równomiernie, bez cieni; w izbie z zapaloną żarówką jest słaby.
- Blask ognia nie rzuca cieni i kończy się na ścianach kuchni, także przy otwartych drzwiach.
- Nagrania pieca węglowego na jasnej licencji nie znalazłem: dźwięk to ciąg kotła na drewno zmieszany z trzaskami kominka.
- Zamknięcie drzwi nie przyciemnia izby: ściany mają światło wypalone przy drzwiach otwartych i oknach zamkniętych.
- Deszcz to smugi i ciemniejszy grunt, bez kałuż i kropel na szybach.
- Budynki w tle są uproszczone, las na horyzoncie to płaskie sylwetki.
- Paczka urosła z 239 do 349 MB. `scene.glb` ma 89 MB, a GitHub nie przyjmuje plików powyżej 100 MB, więc przed publikacją dalszych modeli trzeba będzie ją zmniejszyć lub podzielić.
- Relief na ryngrafie jest słabo czytelny.
- Lodówka ma kształt i napisy modelu „Morozko-10”, nie tej z nagrania. Nie ma lampki w środku.
- Szybko poruszające się firanki i skrzydła TAA wygładza słabiej niż resztę obrazu.

**Niesprawdzone:** prawdziwy pad, brzmienie i głośność nagrań (testy mierzą tylko poziom i dobór), RTX 4060, inne przeglądarki niż Chrome.

## 6. Założenia i pytania do rodziny

Najważniejsze założenia: skala z rozstawu drzew w LiDAR (pamięć mówi 8 m, pomiar 7,45 m), drzwi z kuchni do pokoju według modelu pokoju, północny szczyt bez okna. Pełna lista: `docs/ZALOZENIA.md`.

1. Czy front miał bliżej 7,5 czy 8 m?
2. Czy drzwi z kuchni do pokoju były bliżej okien, czy bliżej środka domu?
3. Czy w północnym szczycie było okienko na strych?
4. Jak otwierały się okna i turkusowe drzwi?
5. Czy żarówki wisiały bez kloszy?
6. Jak wyglądała stodoła: wysokość, dach, czy miała jedne szerokie wrota? Obecna to gotowy model, z nagrania pewne jest tylko miejsce.
7. Co rosło za stodołą i nad gruzowiskiem? Przyjęte są wiśnie i śliwy. Dwie stoją przy gruzowisku i zasłaniają oborę od tyłu, choć w 2013 już ich tam nie było: zostają czy usunąć?

## 7. Co najbardziej podniesie realizm

1. **Zdjęcia z bliska** (sień, kuchnia, drewno frontu): z 50 cm tekstury z nagrania 1080p są rozmyte.
2. **Zdjęcie stodoły i drzew za nią**, nawet w tle: teraz to domysł.
3. **Kałuże i krople na szybach** w deszczu.
