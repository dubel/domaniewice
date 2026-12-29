# Migracja do Unity, Godota albo Unreala: czy i jak

Stan na 29.12.2026. Liczby z tego projektu są zmierzone na Radeonie 860M w 1600×900. Szacunki są tak oznaczone.

## Wynik etapu 0 (29.12.2026): próg przekroczony, migracja idzie dalej

Wersja Unity (`unity/`) pokazuje całą scenę tak samo jak strona i liczy klatkę o 35–59% krócej. Próg wynosił 25%.

| Widok, GPU w ms | three.js 1600×900 | Unity 1600×900 | three.js 2880×1920 | Unity 2880×1920 | Zysk w 2880×1920 |
| --- | --- | --- | --- | --- | --- |
| podjazd | 6,6 | 4,3 | 11,9 | 7,0 | 42% |
| lipy | 6,4 | 4,1 | 11,5 | 6,7 | 42% |
| pole | 4,3 | 2,5 | 8,5 | 4,7 | 45% |
| stodoła | 4,7 | 2,7 | 8,9 | 4,9 | 44% |
| brama | 4,8 | 2,0 | 9,4 | 3,9 | 59% |
| korony | 8,1 | 4,7 | 14,0 | 7,7 | 45% |
| powrót | 6,4 | 3,7 | 11,8 | 6,4 | 46% |
| kuchnia | 6,3 | 3,6 | 11,1 | 6,5 | 41% |

Pomiar: `narzedzia/pomiar_gpu.sh 2880x1920`. Obie wersje renderują tę samą liczbę pikseli i pracują bez limitu klatek, przy zegarze GPU ok. 2,4–2,5 GHz. Z limitem 60 kl./s Unity schodziło do 1,8 GHz i milisekundy nie były porównywalne. Końcowa tabela to jedna seria na rozdzielczość; w seriach powtarzanych wcześniej rozrzut wynosił do 4%.

**Zgodność obrazu.** Średni błąd po rozmyciu (skala 0–255) w ośmiu kadrach w pochmurny dzień wynosi 0,4–1,3. W innych porach i pogodach (sześć stanów po trzy kadry) wynosi 0,3–1,4 poza dwoma wyjątkami. Pierwszy to mgła we wnętrzach (5,0–7,8 przy mgle i deszczu, 2,3–3,3 o złotej godzinie): na stronie zasłania sąsiednią izbę widzianą przez drzwi, a w Unity pod dachem jej nie ma. Drugi to deszcz na dworze (2,0), bo krople są dopiero w etapie 3. Porównanie: `narzedzia/unity.sh zrzuty` i `narzedzia/porownaj.py`.

### Własny potok zamiast URP

Plan zakładał URP. Powstał mały własny potok (`unity/Assets/Domaniewice/Potok/Potok.cs`), bo URP nie miałby tu co robić: całe światło jest wypalone, nie ma cieni ani świateł czasu rzeczywistego, shader powierzchni jest jeden, a ekspozycja, TAA i krzywa barw i tak muszą być nasze, żeby obraz zgadzał się ze stroną.

### Co dało przyspieszenie

| Zmiana | Wynik (GPU) | Uwagi |
| --- | --- | --- |
| Sam natywny player z tym samym obrazem | −20 do −52% w 1600×900 | punkt wyjścia do pozostałych |
| Bez osobnego przejścia głębi dla całej sceny | kuchnia 5,0 → 4,4 ms | na stronie pomaga, tutaj szkodziło w każdym widoku; Unity sortuje bryły od przodu |
| Zasłanianie (Umbra) i podział dużych siatek na kawałki po 4 tys. trójkątów | kuchnia 4,5 → 3,9 ms | obraz bez zmian; liczenie zasłaniania 14–23 s przy imporcie |
| Głębia przed kolorem tylko dla kart z alfą | korony 5,6 → 4,2 ms | każdy piksel liścia cieniowany raz; pomiar razem z drobniejszym podziałem |
| Tańsze TAA i szum chmur z tekstury | 2880×1920: −0,5 do −0,8 ms | sąsiedztwo liczone raz na piksel klatki, historia 11-11-10 |

Dalsze możliwości: LOD drzew i pnączy oraz stałe koszty obróbki, które w 2880×1920 są dużą częścią klatki.

## Wynik etapu 2 (29.12.2026): dom działa jak na stronie

Otwierają się drzwi, okna, lodówka (z żaróweczką), kredens, szafa i drzwiczki pieca. Działają włączniki, firanki na wietrze, dźwięk, menu i te same klawisze oraz przyciski pada co na stronie.

| Próby na gotowym playerze (`narzedzia/unity.sh proby`, ok. minuty) | Ile | Odpowiednik na stronie |
| --- | --- | --- |
| `akcje`: trasa, ściany, celownik, drzwi, okna, meble, włączniki, złota godzina, kucanie | 76 | `trasa.mjs`, `akcje_test.mjs` |
| `dzwiek`: poziomy, kroki na czterech podłożach, odgłosy okolicy, dźwięki skrzydeł, przesterowanie, cisza | 18 | `dzwiek_test.mjs` |
| `wejscie`: wirtualna klawiatura, mysz i pad, menu, podpowiedzi | 22 | `akcje_test.mjs` |

Wszystkie przechodzą. Testy efektów są w etapie 3.

- **Obraz.** Osiem kadrów kontrolnych nie zmieniło się względem etapu 0 (błąd po rozmyciu 0,00–0,05). Z przestawionymi skrzydłami błąd względem strony wynosi 0,5–1,6. Wyjątkiem jest pokój z lustrem (3,7), bo lustro jest w etapie 3.
- **GPU.** Osiem widoków w 1600×900: 2,0–4,7 ms, tyle co w etapie 0. Otwarta lodówka z żaróweczką i trzy szafki dodają do 0,6 ms w kuchni (3,1 → 3,7 ms).
- **Zmiana pory albo pogody** trwa 160–180 ms i nie zatrzymuje obrazu: najdłuższa klatka miała 15 ms, przy trzech playerach naraz.

### Jak to jest zrobione

- `Skrzydla.cs`: każde skrzydło to osobny obiekt z własnymi kopiami materiałów. Shader liczy detal i kierunek wypalonego światła w pozie z bake'u, a po przestawieniu bierze światło z sond. Skrzydło i wnęka za nim mają tę samą nazwę, więc klucz materiału musi je rozróżniać.
- Kolizje są na warstwach: skrzydła drzwi i okien zatrzymują, drzwiczki mebli nie, a za to mebel zatrzymuje bryłą w pozie zamkniętej. Gracz ma osobną warstwę, której promienie nie widzą. Kamera jest 12 cm nad kapsułą, więc bez tego patrzenie w dół trafiałoby we własną głowę.
- `Dzwiek.cs`: źródła 2D z dolnoprzepustem, strona i tłumienie ścian liczone w kodzie. Źródła grają na 0,4 głośności, a filtr na wyjściu to wyrównuje i pilnuje szczytów, bo `AudioSource` nie gra głośniej niż 1.

## Wynik etapu 3 (29.12.2026): efekty

Działa telewizor z dwoma programami, lampa naftowa, ogień w piecu, burza, deszcz, mgła, pyłki, kurz w słońcu, lustro, obraz filmowy (F) i kamera z 2013 (K). Sterowanie i menu są jak na stronie.

- **Próby.** Doszły części `efekty` (18) i `glosy` (7), a `wejscie` ma ich teraz 28. Razem 147 i wszystkie przechodzą, w ok. minutę. Odpowiadają testom strony, które czekały na ten etap, łącznie z `tv_test.mjs`.
- **Obraz.** Trzynaście kadrów z efektami (`narzedzia/efekty.json`) różni się od strony o 0,4–2,5 (błąd po rozmyciu). Największą różnicę dają krople deszczu, które są w innych miejscach, i migotanie ognia. Kadru z piorunem nie da się tak porównać, bo błysk na każdym zrzucie jest w innej chwili; z wyglądu się zgadza. Osiem kadrów kontrolnych zostało bez zmian (0,5–1,3).
- **GPU w 1600×900.** Osiem widoków: 2,0–4,7 ms, tyle co w etapie 2. Kadry z efektami: 2,4–4,7 ms. Najdroższy jest deszcz (4,7 ms). Lustro kosztuje 0,6 ms i tylko wtedy, gdy jest w kadrze (także za ścianą kuchni, bo ścian nie sprawdza).
- **Poprawiony błąd z etapu 1.** TAA nie przepuszczało wartości poniżej 0,0001, a nocą tyle ma cała izba, więc cienie robiły się czarne i szare. Dzienne kadry kontrolne tego nie pokazywały.

### Jak to jest zrobione

- `Efekty.cs` składa wszystko i liczy krok. Ogień, lampa, telewizor i burza to osobne klasy bez własnego `Update`, więc próby i zrzuty same sterują czasem.
- Światło ognia, lampy i telewizora liczy `Swiatlo.hlsl` tymi samymi wzorami co `web/probes.js`. Nie potrzebują bake'u.
- Płomienie, krople, kurz i piorun to siatki budowane przy starcie. Ruch liczy shader, a znacznik w alfie każe TAA ich nie wygładzać.
- Film w telewizorze jest w VP8, bo tylko ten kodek Unity obiecuje na Linuksie. Dźwięk to osobny klip przepuszczony przez filtry małego głośnika i pilnowany, żeby nie rozjechał się z obrazem o więcej niż 0,12 s.
- Lustro rysuje druga kamera, tylko siatki z wnętrza domu i w rozdzielczości zależnej od tego, ile miejsca zajmuje na ekranie.

### Czego jeszcze nie sprawdzono

- Prawdziwa klawiatura, mysz i pad oraz brzmienie na głośnikach czekają na sprawdzenie przez człowieka. Próby używają urządzeń wirtualnych i mierzą poziomy dźwięku bez odtwarzania.
- Player waży 1,7 GB, bo zawiera siedem wariantów światła bez dodatkowej kompresji.

## Wynik etapu 4 (29.12.2026): równe 60 kl./s i Windows

### Skala dobierana do tempa

`Plynnosc.cs` trzyma 60 kl./s (na ekranie 120 Hz co drugie odświeżenie) i dobiera do tego skalę rysowanej sceny w krokach po 1/16, od 0,5 do 1. Resztę pikseli składa TAA, a jego historia przeżywa zmianę skali, więc jej nie widać.

| Radeon 860M, 2880×1920, pełny ekran, na dworze | Tempo | Skala | Czas karty |
| --- | --- | --- | --- |
| Dobierana (start 0,62), po ok. 10 s | 60,0 kl./s, najdłuższa klatka 16,7 ms | 0,875 | 10,6 ms |
| `-fps 120` | 120 kl./s, najdłuższa klatka 9–11 ms | 0,625 | 7,8 ms |
| Obok mocno pracuje Chrome | gubi klatki | schodzi do 0,5 | 6 ms |
| Chrome kończy | 60,0 kl./s | po 30 s wraca do 0,875 | 10 ms |

Długi czas karty sam nie zmniejsza skali, bo przy małym obciążeniu karta zwalnia zegar i milisekundy rosną. Robią to dopiero spóźnione klatki, i to wtedy, gdy opóźnia je karta, a nie procesor. Po zejściu skala nie próbuje wrócić przez 30 s, żeby nie skakała.

Opcje: `-fps 120`, `-skala 0.7` (stała), `-plynnosc` (pomiar tempa w dzienniku playera).

### LOD: sprawdzony i odrzucony

Obie próby mierzone w 2880×1920 przy skali domyślnej. Najcięższy widok (korony) trwa 7,7 ms.

| Próba | Zysk | Dlaczego nie |
| --- | --- | --- |
| Mesh LOD z Unity dla gałęzi, pnączy, źdźbeł i drobnych przedmiotów, próg 1–2 | 0–0,15 ms, w granicach rozrzutu | zmienia obraz (średnio 0,2–2,2 na piksel) za nic |
| To samo, próg 4 | 0,05–0,4 ms | widać brak cienkich gałązek |
| Karty liści przycięte do ośmiokąta (60–65% pola; listki zajmują 5–8%) | brak | odrzucane piksele są tanie, a doszły wierzchołki |

Trójkąty nie ograniczają tej sceny. Listowie kosztuje do 3 ms, ale zmniejszyłoby to tylko rzadsze listowie, czyli inny obraz. Przy dwukrotnym zapasie do 60 kl./s nie warto.

### Windows

`narzedzia/unity.sh build-win` tworzy `unity/Build-win`. Build został uruchomiony na tym laptopie przez Protona (D3D12): przechodzi 153 z 153 prób, tak samo jak wersja na Linuksa, a osiem kadrów różni się od niej o 0,01–0,7. Klatka w 2560×1440 trwa tyle samo co w Vulkanie na Linuksie (korony 10,3 i 10,2 ms). Każdą próbę i zrzut można puścić na tym buildzie, dodając `WIN=1`.

**RTX 4060: pomiar pominięty** (decyzja z 29.12.2026). Gdyby był potrzebny, trzeba skopiować na tamten komputer `unity/Build-win` i uruchomić `pomiar.bat` (ok. 3 minuty, wyniki w `pomiar\*.json`). Liczyć się tam ma `klatka`: D3D12 podaje `gpu` = 0, gdy obraz nie trafia na ekran. Skrypt był sprawdzony pod Protonem.

### Poprawione narzędzie

Jasność zrzutu zależała od poprzedniej kamery i szybkości karty, bo 60 klatek nie wystarczało na adaptację ekspozycji. Teraz trzy zrzuty tego samego miejsca mają średnią 108,42–108,43 (przedtem 108,05–108,42). Po tej zmianie podjazd wypada 2,6 od strony zamiast 1,3: kadr strony też nie był ustalony (110,9, a po ustaleniu 109,8). Prawdziwa różnica jasności to ok. 1%. Pozostałe siedem kadrów: 0,5–0,9.

### Czego nie sprawdzono

- Prawdziwy Windows i RTX 4060.
- Prawdziwa klawiatura, mysz i pad oraz brzmienie na głośnikach.

## Wniosek sprzed próby (28.12.2026)

**Dla samej wydajności nie przenosić.** Klatkę ograniczają piksele, a nie JavaScript ani three.js, i ten sam obraz trzeba policzyć w każdym silniku. Najdroższe rzeczy dało się potanić na miejscu (2880×1920: z 20–34 do 9–15 ms), bez utraty strony otwieranej linkiem.

**Jeśli ma powstać wersja do zainstalowania, to Unity 6 URP.** Najpierw próba na jednym wariancie światła, z progiem, dopiero potem cała migracja. Wersja w przeglądarce zostaje.

## Na co idzie klatka

| Składnik (GPU, ms, przed poprawkami) | Podjazd | Korony drzew | Kuchnia |
| --- | --- | --- | --- |
| Cała klatka | 9,2 | 10,6 | 9,9 |
| Obróbka obrazu, bez geometrii | 2,8 | 2,7 | 2,7 |
| MSAA 2× | 2,5 | 2,3 | 2,2 |
| Rośliny | 2,4 | 6,2 | 1,8 |
| Cieniowanie materiałów | 2,1 | 3,1 | 2,8 |
| Ta sama klatka w 800×450 (ćwierć pikseli) | 3,5 | 3,7 | 3,6 |

Wiersze nachodzą na siebie, więc nie sumują się do całości. Każdy to różnica po wyłączeniu jednej rzeczy.

- W ćwierci pikseli klatka trwa ok. 3,6 ms zamiast 9–10, więc koszt idzie za rozdzielczością.
- Z tego wychodzi szacunek dla pełnego ekranu 2880×1920: 31–34 ms, a przy skali 0,75 ok. 18–20 ms. **To jest prawdziwy problem wydajności,** nie 1600×900.
- Tekstury zajmują w pamięci GPU 2,7 GB, bo WebP rozpakowuje się do RGBA8. W BC7 byłoby to ok. 0,7 GB.

## Co dały poprawki w three.js

Wdrożone 28.12.2026, już po powyższym rozbiciu. Pełna tabela jest w `RAPORT.md`, sekcja 4.

| Zmiana | Wynik | Uwagi |
| --- | --- | --- |
| Skalowanie w górę w TAA | 2880×1920: 19,5–33,8 → 8,9–15,2 ms | render w 62%, wynik w pełnej rozdzielczości; razem ze zmianami niżej |
| MSAA wyłączone przy TAA | −1,7 do −3,6 ms | na dworze migocze mniej niż przedtem, w kuchni o ok. 17% więcej |
| Wstępny przebieg głębi we wnętrzach | wdrożone | w próbie kuchnia −1,0 ms |
| Bufor sceny R11G11B10F | odrzucone | bez MSAA daje już tylko −0,1 do −0,4 ms, a zabiera alfę, w której krople i kurz oznaczają ruch dla TAA |
| Tekstury KTX2 | nie zrobione | mniej pamięci i zacięć przy wczytywaniu, raczej nie krótsza klatka; plik do pobrania urośnie |

W 1600×900 klatka spadła z 5,9–10,9 do 4,5–9,1 ms.

## Porównanie silników

| | three.js (teraz) | Unity 6 URP | Godot 4.8 | Unreal 5 |
| --- | --- | --- | --- | --- |
| Radeon 860M | 4,3–8,1 ms | 2,0–4,7 ms na własnym potoku | niesprawdzony | za ciężki |
| Przeglądarka | tak | tak: WebGL 2, a od 6.6 też WebGPU | tak, ale tylko uproszczony renderer | nie zakładać |
| Nasze światło (7 wariantów mieszanych na żywo) | gotowe | własny shader | własny shader | walka z silnikiem |
| TAA i skalowanie w górę | TAA własne | wbudowane (STP) | tylko na desktopie (FSR 2) | wbudowane |
| Doświadczenie i narzędzia u nas | pełne | duże: `mir`, `yacht-unity`, gotowa pętla bez edytora | brak | brak |

**Unity.** Edytor 6000.6.3f1 jest już zainstalowany. [WebGPU przestało być eksperymentalne w 6.6](https://discussions.unity.com/t/webgpu-out-of-experimental-in-unity-6-6/1734694), ale trzeba je włączyć ręcznie, z WebGL 2 jako zapasem. HDRP odpada: Book of the Dead miał na tym laptopie 15 FPS w 1080p.

**Godot.** Lżejszy i otwarty, na desktopie technicznie by wystarczył. Odpada przez przeglądarkę: [eksport webowy ma tylko WebGL 2 i renderer Compatibility, bez WebGPU](https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_web.html), a ten [nie ma TAA, FSR 2 ani mgły wolumetrycznej](https://docs.godotengine.org/en/stable/tutorials/rendering/renderers.html). Byłby krokiem wstecz wobec obecnej strony.

**Unreal.** Tak, za ciężki na 860M. Jego przewaga to Lumen i Nanite, a nasze światło jest już policzone path tracingiem i wypalone. Wymagań i stanu eksportu do przeglądarki nie potwierdziłem w dokumentacji Epic.

## Co przechodzi, a co trzeba napisać od nowa

| Część | Los |
| --- | --- |
| Generatory scen w Blenderze, tekstury, modele, dźwięki | bez zmian |
| Baker i siedem wariantów światła | bez zmian, dochodzi eksport do formatu Unity |
| Light mapy, światło wierzchołków, sondy, mapy odbić izb | dane bez zmian, odczyt we własnym shaderze HLSL |
| Kod strony, ok. 2,9 tys. linii JS i GLSL | od nowa w C# i HLSL |
| Testy tras, akcji i dźwięku, trailer (sterowane przeglądarką) | od nowa na playerze Unity |

Wbudowanych light map Unity nie używać: podmienia się je [przez tablicę gotowych tekstur](https://docs.unity3d.com/ScriptReference/LightmapSettings-lightmaps.html), a my mieszamy warianty na żywo do jednej. Własny shader czyta wtedy zmieszaną teksturę tak jak teraz.

## Plan migracji do Unity

### Etap 0. Próba i decyzja (zrobione)

Osobny katalog `unity/`, scena z kodu, jeden wariant światła (pochmurny dzień), bez interakcji.

1. Import siatek z trzema kanałami: tekstura, light mapa, światło wierzchołków.
2. Jeden shader: albedo, normalne, light mapa z kierunkiem, światło wierzchołków, alfa roślin.
3. Ta sama ekspozycja i krzywa barw, żeby obraz dał się porównać.
4. Pomiar tych samych ośmiu widoków w 1600×900 i 2880×1920, z tym samym wygładzaniem krawędzi, krótkimi seriami z przerwami.

**Próg:** iść dalej, gdy Unity jest szybsze o co najmniej 25% od three.js **po** poprawkach z tabeli wyżej, a kuchnia i front wyglądają tak samo obok siebie. W przeciwnym razie zostać przy three.js.

### Etap 1. Obraz zgodny z obecnym (zrobione razem z etapem 0; zostały sondy dla ruchomych rzeczy)

Siedem wariantów i ich mieszanie, sondy dla ruchomych rzeczy, odbicia izb, detal i zużycie powierzchni, szkło, firanki, niebo. Gotowe, gdy te same kadry z obu wersji nie różnią się w oczach.

### Etap 2. Zachowanie (zrobione)

Chodzenie, kucanie, pad, drzwi, okna, lodówka, włączniki, dźwięk, menu. Gotowe, gdy przechodzą odpowiedniki wszystkich obecnych testów.

### Etap 3. Efekty (zrobione)

Telewizor, lampa naftowa, ogień, burza, deszcz, mgła, pyłki, lustro, kamera z 2013, obraz filmowy.

### Etap 4. Wydajność i wydanie (zrobione, bez pomiaru na RTX 4060)

Occlusion culling, skala dobierana do 60 kl./s, build na Linuksa i Windows. LOD drzew sprawdzony i odrzucony.

### Etap 5. Przeglądarka (odpuszczony 29.12.2026)

W przeglądarce zostaje wersja three.js.

## Ryzyka

- **Dwie wersje do utrzymania.** Każda zmiana wyglądu po migracji to praca w dwóch miejscach albo koniec wersji webowej.
- **Rozmiar w przeglądarce.** Tekstury w BC7 ważą po rozpakowaniu ok. 0,7 GB. Nawet po kompresji pobieranie byłoby pewnie większe niż obecne pliki WebP.
- **Cienkie gałązki, pnącza i druty.** W `estadio-unity` skalowanie STP rwało podpikselowe linie, a nasz dom jest nimi obrośnięty.
- **GPU Resident Drawer** na tym sterowniku był w `mir` wolniejszy (16,9 → 24,2 ms). Nie włączać bez pomiaru.
- **Położenie stacji** musi zostać zmyślone także w nowej wersji (`ZALOZENIA.md`), bo prawdziwe zdradza działkę.

## Zalecana kolejność

1. Poprawki w three.js: zrobione.
2. Pomiar w 2880×1920: zrobiony, wszystkie widoki poniżej 16,7 ms na niewygrzanym laptopie.
3. Etap 0 w Unity: zrobiony, próg przekroczony.
4. Etap 2 w Unity: zrobiony, 116 prób przechodzi.
5. Etap 3 w Unity: zrobiony, 147 prób przechodzi.
6. Etap 4 w Unity: zrobiony, 153 próby przechodzą na Linuksie i na buildzie dla Windows. Pomiar na RTX 4060 pominięty, migracja skończona.
