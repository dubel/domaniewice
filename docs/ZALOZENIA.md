# Założenia, rozbieżności i pytania do rodziny

Pewność: **W** wysoka, **Ś** średnia, **N** niska. Osie umowne (front = zachód), początek: narożnik płd.-zach. na dolnej krawędzi podwaliny.

## Skala i bryła (etap 1)

| Co | Wartość | Podstawa | Pewność |
|---|---|---|---|
| Długość frontu L | 8,0 m (przyjęte) | pamięć taty; zgodne z oknami: po dopasowaniu kamer okna wychodzą 0,95–1,04 × 1,43 m, typowe dla starych okien (~1,0 × 1,4) | Ś (±0,5 m) |
| Okna frontu (opaska zewn., od narożnika płd.) | W3 kuchnia y 1,75–2,79; W2 3,96–4,97; W1 6,06–7,01; dół 0,68–0,74, góra 2,08–2,15 nad podwaliną | 5 kadrów z zewnątrz, solver `narzedzia/kamery/solve.py` | W (położenie względne), Ś (bezwzględne, skala) |
| Okap frontu (dolna krawędź) | 2,34 m; wysięg 0,36 m | jw. | Ś |
| Kalenica | 3,51 m nad podwaliną, 1,87 m od lica frontu | punkty RN na 3 kadrach + linia kalenicy na 2 kadrach szczytu | Ś |
| Głębokość części mieszkalnej D | 3,75 m | z położenia kalenicy przy założeniu dachu symetrycznego nad częścią mieszkalną (dopasowanie bez symetrii dało 4,6 m przy kalenicy 1,9 m — rozjazd pokazuje słabe uwarunkowanie) | N–Ś |
| Przybudówka (sień, komórka, obora) | ok. 2,0 m za ścianą tylną, okap ok. 1,65 m, osobny niższy dach | kadry szczytu (stopień między połacią a dachem przybudówki), tył | N |
| Kąt dachu | ok. 28° | z powyższych | Ś |

Kamery i błąd: patrz docs/RAPORT.md (tabela). Punkty odczytane ręcznie, ±3–5 px.

## Rozbieżności nagranie ↔ instrukcja / zewnątrz ↔ środek
- **Pokój od środka krótszy niż wynika z frontu.** Na kadrze 153802 t=53,5 s (od drzwi kuchni w stronę okien) odstęp od okna W1 do narożnika z telewizorem to ok. 0,35–0,45 m, a z zewnątrz od opaski W1 do narożnika płn.-zach. jest ok. 1,0 m. Dwurapportowy test (dwustosunek 4 krawędzi pionowych) daje ścianę płn. pokoju ok. 0,5 m bliżej niż lico ściany szczytowej. Hipotezy: gruba ściana szczytowa / obłożenie od środka, wnęka lub szafa w ścianie. Przyjęto: wewnętrzna ściana płn. na y ≈ 7,35. Pewność N.
- Szczyt płd. ma ok. 3,75 m, a turkusowe drzwi są w ścianie płd. przybudówki (niższy dach obok szczytu), nie w samym szczycie — zgodne z [H] z instrukcji.

## Pytania do rodziny
1. Czy dom miał ok. 8 m długości od strony okien? (bryła jest skalowana jednym parametrem)
2. Czy w żółtym pokoju przy ścianie od pola (szczyt płn.) była jakaś wnęka, szafa w ścianie albo grubsza ściana?
3. Czy z sieni do kuchni wchodziło się przez ścianę tylną kuchni (od podwórza)?
4. Czy pod podłogą był podpiwniczony / ile schodków przy drzwiach?
