# Raport: spacer po domu w Domaniewicach

Stan na 27.12.2026, bake finalny z prostymi belkami, chlebakiem i lampą gotowy.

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
| Panel techniczny | H | View |

## 2. Pary kadr / render

Pliki `build/porownania/web/para_<nazwa>.jpg`, po lewej nagranie, po prawej render.

| Para | Ocena |
| --- | --- |
| `front` | najlepsza: okna, firanki, deski i pędy na swoich miejscach, błąd 2 px |
| `tyl` | bryła, mech i drzwi zgodne; deski przy oborze ułożone inaczej, gruz inny |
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

| Widok | ms |
| --- | --- |
| Podjazd (start), pochmurno, obraz surowy | 9,0 |
| Podjazd (start), pochmurno, obraz filmowy (domyślny) | 9,0 |
| Podjazd, deszcz / burza | 9,8 / 9,7 |
| Podjazd, złota godzina | 9,5 |
| Tył domu, złota godzina | 8,9 |
| Kuchnia | 8,6 |
| Kuchnia z ogniem w piecu, dzień / noc * | 8,3 / 8,3 |
| Otwarte palenisko z bliska * | 7,6 |
| Kuchnia, słoneczny wieczór z kurzem w smugach | 8,3 |
| Pokój | 9,5 |
| Lustro w pokoju z 1 m / z 2,6 m (bez odbicia z 1 m *: 7,7) | 9,3 / 9,1 |
| Sień | 9,1 |

\* Zmierzone przed dodaniem lokalnych odbić, które kosztują we wnętrzach 0,3–0,7 ms.

Przy obciążonym laptopie zdarzały się chwilowe skoki do 14–18 ms, także w widoku startowym. Po odczekaniu wracały wartości z tabeli.

Poprzednia wersja miała 11,5–12,6 ms. Różnicę daje TAA z MSAA 2× zamiast samego MSAA 4×.

To mieści się w 60 kl./s (16,7 ms) z zapasem. W 2880×1920 będzie za wolno: klawisz `Q` obniża skalę renderowania. RTX 4060 nie sprawdzałem.

## 5. Stan

**Gotowe i sprawdzone testami:** kucanie (także pod niskim stropem), pad na podstawionym urządzeniu, skrzypienie okien i drzwi, ruch okna na wietrze, cała trasa podjazd → sień → kuchnia → pokój, kolizje, trzy pary drzwi i trzy okna, lodówka (ruch, przejście obok, dźwięk), firanki przy otwartym i zamkniętym oknie, złota godzina, włączniki, rozpalanie i gaszenie ognia (drzwiczki i menu), dźwięk paleniska i włącznika, kroki na betonie, trawie, klepisku i deskach, start i wyciszanie dźwięku, kołysanie kamery (13 mm w pionie, 8 mm w bok).

Położenie słońca jest policzone dla Domaniewic i 4.05.2013. Front patrzy na południe, więc o złotej godzinie jest w cieniu, a świecą szczyt od strony pola i tył domu. Kolorowe plamy na ścianach i sufitach usunięte w bakerze (`docs/POTOK.md`). Jasność zgodna z kadrami: mediana na zewnątrz 92 wobec 90, we wnętrzach 54 wobec 61. TAA zmniejsza migotanie gałęzi z 2,8 do 0,9, a pnączy z 7,5 do 1,4.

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
- Budynki w tle i linia lasu są uproszczone.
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

## 7. Co najbardziej podniesie realizm

1. **Zdjęcia z bliska** (sień, kuchnia, drewno frontu): z 50 cm tekstury z nagrania 1080p są rozmyte.
2. **Drobne nieregularności w izbach**: brud w narożnikach, sfalowana tapeta, zużyte krawędzie mebli, gęstsze pnącza przy szczycie. Kuchnia i pokój są teraz czystsze i równiejsze niż sień.
