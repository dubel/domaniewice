# Migracja do Unity, Godota albo Unreala: czy i jak

Stan na 28.12.2026. Liczby z tego projektu są zmierzone na Radeonie 860M w 1600×900. Szacunki są tak oznaczone.

## Wniosek

**Dla samej wydajności nie przenosić.** Klatkę ograniczają piksele, a nie JavaScript ani three.js, i ten sam obraz trzeba policzyć w każdym silniku. Najdroższe rzeczy da się potanić na miejscu, bez utraty strony otwieranej linkiem.

**Jeśli ma powstać wersja do zainstalowania, to Unity 6 URP.** Najpierw próba na jednym wariancie światła, z progiem, dopiero potem cała migracja. Wersja w przeglądarce zostaje.

## Na co idzie klatka

| Składnik (GPU, ms) | Podjazd | Korony drzew | Kuchnia |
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

## Co da się zyskać bez zmiany silnika

| Zmiana | Wynik próby | Uwagi |
| --- | --- | --- |
| Bufor sceny R11G11B10F zamiast RGBA16F | −0,4 do −0,9 ms | trzeba obejrzeć niebo i mgłę, czy nie ma pasów |
| Wstępny przebieg głębi tylko we wnętrzach | kuchnia −1,0 ms | na dworze szkodzi: +1,1 do +1,2 ms |
| Obie razem w kuchni | 10,0 → 8,0 ms | |
| Skalowanie w górę w istniejącym TAA (render ok. 0,6, wynik w pełnej rozdzielczości) | nie zrobione; szacunek dla 2880×1920: 31–34 → ok. 13–15 ms | największy zysk; ryzyko dla cienkich gałązek i drutów |
| Tekstury KTX2 | nie zrobione | mniej pamięci i zacięć przy wczytywaniu, raczej nie krótsza klatka; plik do pobrania urośnie |

Pierwsze trzy sprawdziłem na finalnej paczce, ale tylko pod kątem czasu. Do kodu strony nie weszły.

## Porównanie silników

| | three.js (teraz) | Unity 6 URP | Godot 4.8 | Unreal 5 |
| --- | --- | --- | --- | --- |
| Radeon 860M | 9–11 ms | do zmierzenia; w innych projektach URP działa | niesprawdzony | za ciężki |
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

### Etap 0. Próba i decyzja

Osobny katalog `unity/`, scena z kodu, jeden wariant światła (pochmurny dzień), bez interakcji.

1. Import siatek z trzema kanałami: tekstura, light mapa, światło wierzchołków.
2. Jeden shader: albedo, normalne, light mapa z kierunkiem, światło wierzchołków, alfa roślin.
3. Ta sama ekspozycja i krzywa barw, żeby obraz dał się porównać.
4. Pomiar tych samych ośmiu widoków w 1600×900 i 2880×1920, z tym samym wygładzaniem krawędzi, krótkimi seriami z przerwami.

**Próg:** iść dalej, gdy Unity jest szybsze o co najmniej 25% od three.js **po** poprawkach z tabeli wyżej, a kuchnia i front wyglądają tak samo obok siebie. W przeciwnym razie zostać przy three.js.

### Etap 1. Obraz zgodny z obecnym

Siedem wariantów i ich mieszanie, sondy dla ruchomych rzeczy, odbicia izb, detal i zużycie powierzchni, szkło, firanki, niebo. Gotowe, gdy te same kadry z obu wersji nie różnią się w oczach.

### Etap 2. Zachowanie

Chodzenie, kucanie, pad, drzwi, okna, lodówka, włączniki, dźwięk, menu. Gotowe, gdy przechodzą odpowiedniki wszystkich obecnych testów.

### Etap 3. Efekty

Ogień, burza, deszcz, mgła, pyłki, lustro, kamera z 2013, obraz filmowy.

### Etap 4. Wydajność i wydanie

Occlusion culling między izbami, LOD drzew, skala dobierana do 60 kl./s. Build na Linuksa i Windows, pomiar na RTX 4060.

### Etap 5. Przeglądarka, opcjonalnie

Dopiero gdy desktop jest gotowy, i tylko jeśli wypada lepiej od obecnej strony.

## Ryzyka

- **Dwie wersje do utrzymania.** Każda zmiana wyglądu po migracji to praca w dwóch miejscach albo koniec wersji webowej.
- **Rozmiar w przeglądarce.** Tekstury w BC7 ważą po rozpakowaniu ok. 0,7 GB. Nawet po kompresji pobieranie byłoby pewnie większe niż obecne pliki WebP.
- **Cienkie gałązki, pnącza i druty.** W `estadio-unity` skalowanie STP rwało podpikselowe linie, a nasz dom jest nimi obrośnięty.
- **GPU Resident Drawer** na tym sterowniku był w `mir` wolniejszy (16,9 → 24,2 ms). Nie włączać bez pomiaru.
- **Położenie działki** jest zapisane w scenie tak samo jak teraz, więc zmiana silnika nic tu nie rozwiązuje.

## Zalecana kolejność

1. Poprawki w three.js: R11G11B10F, głębia we wnętrzach, skalowanie w górę w TAA.
2. Pomiar w 2880×1920.
3. Etap 0 w Unity tylko wtedy, gdy to nie wystarczy albo gdy chcesz wersję do zainstalowania.
