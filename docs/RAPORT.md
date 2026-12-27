# Raport: spacer po domu w Domaniewicach

Stan na 27.12.2026, bake finalny gotowy.

## 1. Uruchomienie

```bash
npm start
```

Otwiera http://127.0.0.1:5191/web/ (serwer tylko lokalny). Pierwszy raz po sklonowaniu: `npm ci`. Sprawdzone na czystym klonie repo z `npm ci` i skopiowanym `build/`: strona wczytuje się w ok. 1,3 s bez błędów. Repo nie zawiera `build/` (są tam obrazy z prywatnych nagrań), a odtworzenia wszystkiego od samych filmów nie powtarzałem.

| Działanie | Klawiatura | Pad Xbox |
| --- | --- | --- |
| Wejście / wyjście | klik / Esc | Menu |
| Chodzenie, rozglądanie | WASD, mysz | lewa, prawa gałka |
| Bieg | Shift | LT albo wciśnięta lewa gałka |
| Kucanie (przełącznik) | C | B |
| Drzwi, okna, lodówka, włączniki | E | A |
| Żarówka w izbie | L | X |
| Pora dnia, pogoda | T, P | Y, RB |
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
| `kuchnia_piec` | te same rzeczy, przesunięte o ok. 34 px, piec za jasny |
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
| Podjazd (start), pochmurno, obraz surowy | 12,2 |
| Podjazd (start), pochmurno, obraz filmowy (domyślny) | 12,2 |
| Podjazd, deszcz | 12,6 |
| Kuchnia | 12,0 |
| Sień | 11,5 |
| Kuchnia, słoneczny wieczór z kurzem w smugach | 12,5 |

Efekty obrazu kosztują od 0 do 0,4 ms zależnie od serii, czyli tyle co rozrzut pomiaru; klawisz `F` je wyłącza.

To mieści się w 60 kl./s, ale z małym zapasem. W 2880×1920 będzie za wolno: klawisz `Q` obniża skalę renderowania. RTX 4060 nie sprawdzałem.

## 5. Stan

**Gotowe i sprawdzone testami:** kucanie (także pod niskim stropem), pad na podstawionym urządzeniu, skrzypienie okien i drzwi, ruch okna na wietrze, cała trasa podjazd → sień → kuchnia → pokój, kolizje, trzy pary drzwi i trzy okna, lodówka (ruch, przejście obok, dźwięk), firanki przy otwartym i zamkniętym oknie, złota godzina, włączniki, kroki na betonie, trawie, klepisku i deskach, start i wyciszanie dźwięku, kołysanie kamery (13 mm w pionie, 8 mm w bok).

**Prowizoryczne:**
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
5. Gdzie w kuchni był włącznik i czy żarówki wisiały bez kloszy?

## 7. Co najbardziej podniesie realizm

1. **Zdjęcia z bliska** (sień, kuchnia, drewno frontu): z 50 cm tekstury z nagrania 1080p są rozmyte.
2. **Drobne nieregularności w izbach**: brud w narożnikach, sfalowana tapeta, zużyte krawędzie mebli, gęstsze pnącza przy szczycie. Kuchnia i pokój są teraz czystsze i równiejsze niż sień.
