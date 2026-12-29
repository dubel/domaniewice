# Raport: spacer po domu w Domaniewicach

Stan na 29.12.2026: w kuchni zapala się lampa naftowa, a kredens, szafa i lodówka mają wnętrza do obejrzenia. To wersja lokalna; repo i strona kończą się na telewizorze.

## 0. Co nowego

1. **Lampa naftowa** na chlebaku: E zapala ją zapałką, płaski płomień lekko faluje, a co kilka sekund szarpnie nim przeciąg. Oświetla kuchnię, a zbiornik, chlebak i lodówka rzucają cień. Jest też w menu („Światło”).
2. **Kredens naprzeciw pieca:** otwiera się osiem drzwiczek (trzy dolne, dwie szafeczki na blacie, trzy górne z szybami). W środku są półki i zwykłe naczynia; układ jest zmyślony, bo na nagraniu szafki są zamknięte. Szuflady się nie otwierają.
3. **Szafa w pokoju** jest teraz trzydrzwiowa, jak na nagraniu: środkowe drzwi na starcie otwarte, prawe zamknięte, oba ruchome. Lewych się nie otworzy, bo blokuje je tapczan. W środku wiszą ubrania.
4. **Lampka w lodówce** zapala się po uchyleniu drzwi i nocą kładzie światło na podłogę.
5. **Dźwięki:** szafki, szafa i zatrzaski z nagrań, które już były; zapałka, dmuchnięcie, klosz i brzęk naczyń są syntetyczne.
6. **Bez pełnego bake'u:** `narzedzia/podmien.sh` przeliczył tylko meble w siedmiu wariantach, ok. 11 min liczenia zamiast 80.

Wcześniej tego samego dnia: **telewizor Lazuryt 102** (E włącza program I, program II i wyłącza): transmisja z lądowania Apollo 11 i Kot Feliks z 1928 r., oba w domenie publicznej.

Z poprzedniego dnia:

**Stacja Domaniewice** działa tylko pod adresem `http://127.0.0.1:5191/web/?mode=full`. Bez tego parametru jest sam dom, a plików stacji przeglądarka nie pobiera.

1. **Budynek** z cegły według zdjęć z Wikimedia Commons i Street View, bez graffiti; do tego perony, tory z trakcją, semafor, wagony i zieleń.
2. **Skok między domem a stacją:** klawisz J albo „Miejsce” w menu.
3. **Trailer** zaczyna się trzema ujęciami stacji i trwa 129 s. Film sprzed stacji: `build/trailer/poprzedni/domaniewice-trailer-bez-stacji.mp4`.
4. **Horyzont i pole** w obu trybach: zniknęły kreski na niebie nad lasem i proste krawędzie światła na oziminie.

Pominięta jest nastawnia „Domaniewice Dm”: jest na mapie, ale nie znalazłem zdjęcia, z którego widać jej wygląd.

**Położenie stacji jest zmyślone:** odległość, kierunek od domu i przebieg torów względem domu nie zgadzają się z rzeczywistością, żeby z modelu i kodu nie dało się wyliczyć, gdzie stał dom. Sam budynek, perony i układ torów są zgodne ze źródłami.

Z poprzedniej nocy:

1. **Stodoła** stoi na jaśniejszym prostokącie piasku przy tylnym ogrodzeniu i bramie, dłuższym bokiem i drzwiami do domu. Podłoże z modelu usunięte, przy ścianach nasypany piasek, trawa i kamienie.
2. **Dwór:** ozimina w rzędach zamiast neonowej zieleni, łąka i koleiny, nowe lipy, klony, jabłoń, śliwy i wiśnie z korą i gałązkami, tylny płot z bramą i murowanymi słupkami, las na horyzoncie z sylwetek.
3. **Izby:** podarta tapeta nad kredensem, sfalowania i zacieki, pajęczyny, kurz na poziomych płaszczyznach, wytarte przejścia, okleina na meblach, ryngraf, koło rowerowe przy pufie.
4. **Pyłki i muszki** na dworze za dnia, widoczne głównie pod słońce.
5. **Kamera z 2013** (klawisz K): przepalone okna, pływający balans bieli, spóźniony autofokus, szum i kompresja dobrane do nagrań.
6. **Trailer** z głębią ostrości: `build/trailer/domaniewice-trailer.mp4`.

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
| Drzwi, okna, szafki, szafa, lodówka, włączniki, telewizor, lampa naftowa, ogień w piecu | E | A |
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

Radeon 860M, finalna paczka, mediana czasu całej klatki w ms, krótkie serie na niewygrzanym laptopie. „Przed” to stan sprzed przebudowy obróbki obrazu z 28.12.2026.

| Widok | 1600×900 przed | 1600×900 | Deszcz | Kamera z 2013 | 2880×1920 przed | 2880×1920 | 2880×1920, deszcz |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Podjazd (start) | 9,4 | 6,8 | 7,5 | 7,3 | 30,3 | 12,3 | 13,3 |
| Lipy | 9,0 | 6,5 | 7,2 | 7,1 | 27,8 | 11,7 | 12,7 |
| Pole | 5,9 | 4,5 | 5,1 | 5,2 | 19,5 | 8,9 | 9,8 |
| Stodoła | 6,6 | 4,8 | 5,5 | 5,8 | 19,6 | 9,3 | 10,3 |
| Tylna brama | 6,8 | 5,1 | 5,5 | 6,1 | 22,9 | 9,7 | 10,6 |
| Korony drzew z dołu (najcięższy) | 10,9 | 9,1 | 9,3 | 9,1 | 29,3 | 15,2 | 15,7 |
| Powrót od stodoły do domu | 8,9 | 6,6 | 7,3 | 7,5 | 33,8 | 12,3 | 13,1 |
| Kuchnia | 10,1 | 6,4 | 7,0 | 7,5 | 30,7 | 11,4 | 12,1 |

W 2880×1920 scena rysuje się teraz w 62% rozdzielczości (ok. 2,1 mln pikseli), a TAA składa z kolejnych klatek obraz w pełnej. W 1600×900 i 1920×1080 skala to nadal 100%. Klawisz `Q` albo `scale=1` przełącza ręcznie; na mocniejszej karcie warto ustawić 100%.

Z `mode=full` powrót od stodoły ma 7,1 ms, a w 2880×1920 12,7 ms, bo widać stamtąd stację. Trzy widoki przy samej stacji mają 5,0–6,4 ms w 1600×900 i 9,7–11,6 ms w 2880×1920. Po przesunięciu stacji i nowym bake'u czasy domu z tabeli się nie pogorszyły (4,3–8,3 ms i 8,8–14,7 ms).

Telewizor nie kosztuje nic mierzalnego: cztery widoki przy nim mają 4,4–5,5 ms i włączony, i wyłączony (29.12, na przemian, z przerwami po 25 s). Widoki domu z tabeli bez zmian (4,4–8,5 ms).

Lampa naftowa, lampka w lodówce i nowe meble też się w tym mieszczą: widoki z tabeli mają 4,4–8,6 ms, kredens i szafa 4,8–6,4 ms zamknięte i 5,2–6,3 ms otwarte, kuchnia nocą 5,5–6,6 ms bez lampy i 5,5–6,7 ms z lampą i otwartą lodówką (29.12, 1600×900). W 2880×1920 tych widoków nie mierzyłem.

**Długie obciążenie:** pomiar puszcza GPU bez limitu klatek. Przed przebudową po kilkunastu sekundach pracy na 100% w profilu „performance” te same widoki rosły o ok. 60%, a po przerwie wracały. To najpewniej limit mocy laptopa. Po zmianach nadal tak jest: 29.12 w długiej serii bez przerw te same widoki rosły o 50–65%. Przy takim zwolnieniu 2880×1920 przekroczyłoby 16,7 ms w większości widoków, więc na długi spacer bezpieczniej wybrać `Q` 50%.

Powtarza to `node narzedzia/shot.mjs --gpu-kamery narzedzia/kamery_gpu.json "bake=../build/bake/paczka"`, dla pełnego ekranu z `W=2880 H=1920` z przodu; dla stacji `narzedzia/kamery_stacja.json` z `mode=full`. Mierzyć po kilka widoków z przerwami. Pokoju, sieni, ognia i złotej godziny nie mierzyłem ponownie. RTX 4060 nie sprawdzałem.

## 5. Stan

**Gotowe i sprawdzone testami:** kucanie (także pod niskim stropem), pad na podstawionym urządzeniu, skrzypienie okien i drzwi, ruch okna na wietrze, cała trasa podjazd → sień → kuchnia → pokój, trasa po stacji w `mode=full`, kolizje, trzy pary drzwi i trzy okna, lodówka (ruch, przejście obok, dźwięk), firanki przy otwartym i zamkniętym oknie, złota godzina, włączniki, rozpalanie i gaszenie ognia (drzwiczki i menu), osiem drzwiczek kredensu, dwoje drzwi szafy, zapalanie, migotanie i gaszenie lampy naftowej, lampka w lodówce, dźwięk paleniska i włącznika, kroki na betonie, trawie, klepisku i deskach, start i wyciszanie dźwięku, kołysanie kamery (13 mm w pionie, 8 mm w bok).

Położenie słońca jest policzone dla Domaniewic i 4.05.2013. Front patrzy na południe, więc o złotej godzinie jest w cieniu, a świecą szczyt od strony pola i tył domu. Kolorowe plamy na ścianach i sufitach usunięte w bakerze (`docs/POTOK.md`). Jasność zgodna z kadrami: mediana na zewnątrz 97 wobec 90, we wnętrzach 52 wobec 61. TAA zmniejsza migotanie gałęzi z 2,8 do 0,9, a pnączy z 7,5 do 1,4.

**Ogień w piecu:** rozpala go E na małych drzwiczkach paleniska albo przycisk w menu. Drzwiczki się otwierają, w środku widać żar i płomienie, a w szczelinach między kręgami obu fajerek prześwituje czerwień. Blask pada na podłogę i całą kuchnię, najlepiej widać go nocą bez żarówki. Na nagraniach w piecu się nie pali, więc ogień jest dorobiony.

**Interakcje** nie wymagają już celowania w samo skrzydło. Liczy się też otwór, który ono zamyka, więc po otwarciu drzwi, okna, lodówki albo pieca od razu, bez ruchu, jest „zamknij”. Zawsze jest najwyżej jeden cel: to, na co patrzy się wprost, wygrywa, dopiero potem liczy się najmniejsze odchylenie od środka ekranu. Przez ścianę nic nie działa.

**Burza** (pogoda w menu, klawisz P): ulewa, silniejszy wiatr, ciemniejsze chmury i co kilkanaście sekund piorun na horyzoncie albo sam błysk za chmurami. Grzmot przychodzi z opóźnieniem 3 s na kilometr, a z daleka zostaje z niego pomruk.

**Połysk** w kuchni, pokoju i sieni pochodzi z map zdjętych w tych izbach. Kineskop, szkło, emalia czajnika, szyby kredensu i politura szafy odbijają teraz okna swojej izby, a wieczorem żarówkę. Wcześniej wszystko odbijało podwórze.

**Lustro w pokoju** pokazuje prawdziwe odbicie izby, bez postaci. Kosztuje tylko wtedy, gdy jest w kadrze.

**Prowizoryczne:**
- Odbicia izb są przybliżone: mapa jest z jednego punktu, więc rzeczy stojące blisko połyskliwej powierzchni odbijają się przesunięte. Ognia z pieca w odbiciach nie ma.
- Błysk pioruna rozjaśnia cały obraz równomiernie, bez cieni; w izbie z zapaloną żarówką jest słaby.
- Blask ognia nie rzuca cieni i kończy się na ścianach kuchni, także przy otwartych drzwiach. Lampa naftowa rzuca cień tylko od tego, na czym stoi; meble cieni od niej nie mają.
- Otwarte drzwiczki kredensu i szafy nie rzucają cienia na wnętrze: jego światło jest policzone przy zdjętych drzwiczkach.
- Nagrania pieca węglowego na jasnej licencji nie znalazłem: dźwięk to ciąg kotła na drewno zmieszany z trzaskami kominka.
- Zamknięcie drzwi nie przyciemnia izby: ściany mają światło wypalone przy drzwiach otwartych i oknach zamkniętych.
- Deszcz to smugi i ciemniejszy grunt, bez kałuż i kropel na szybach.
- Budynki w tle są uproszczone, las na horyzoncie to płaskie sylwetki.
- Paczka urosła z 349 do 388 MB (wszystkie pory i tryby razem; przeglądarka pobiera tylko używane). `scene.glb` ma 90 MB, `stacja.glb` 18 MB. Pliki powyżej 90 MB dzielą się same, bo GitHub nie przyjmuje większych niż 100 MB.
- Okna i drzwi parteru w niskiej części stacji są zasłonięte płytami, a do budynku nie da się wejść.
- Relief na ryngrafie jest słabo czytelny.
- Lodówka ma kształt i napisy modelu „Morozko-10”, nie tej z nagrania. Miejsce lampki w środku jest dorobione.
- Szybko poruszające się firanki i skrzydła TAA wygładza słabiej niż resztę obrazu.

**Niesprawdzone:** prawdziwy pad, brzmienie i głośność nagrań oraz syntetycznej zapałki, dmuchnięcia i brzęku (testy mierzą tylko poziom i dobór), RTX 4060, inne przeglądarki niż Chrome.

## 6. Założenia i pytania do rodziny

Najważniejsze założenia: skala z rozstawu drzew w LiDAR (pamięć mówi 8 m, pomiar 7,45 m), drzwi z kuchni do pokoju według modelu pokoju, północny szczyt bez okna. Pełna lista: `docs/ZALOZENIA.md`.

1. Czy front miał bliżej 7,5 czy 8 m?
2. Czy drzwi z kuchni do pokoju były bliżej okien, czy bliżej środka domu?
3. Czy w północnym szczycie było okienko na strych?
4. Jak otwierały się okna i turkusowe drzwi?
5. Czy żarówki wisiały bez kloszy?
6. Jak wyglądała stodoła: wysokość, dach, czy miała jedne szerokie wrota? Obecna to gotowy model, z nagrania pewne jest tylko miejsce.
7. Co rosło za stodołą i nad gruzowiskiem? Przyjęte są wiśnie i śliwy. Dwie przy gruzowisku zasłaniają oborę od tyłu i w 2013 już ich tam nie było; decyzja z 28.12.2026: zostają.

## 7. Co najbardziej podniesie realizm

1. **Zdjęcia z bliska** (sień, kuchnia, drewno frontu): z 50 cm tekstury z nagrania 1080p są rozmyte.
2. **Zdjęcie stodoły i drzew za nią**, nawet w tle: teraz to domysł.
3. **Kałuże i krople na szybach** w deszczu.
