# Licencje i źródła

| Składnik | Wersja | Licencja | Gdzie / do czego |
| --- | --- | --- | --- |
| [three.js](https://github.com/mrdoob/three.js) | 0.187.0 | MIT | `node_modules/`, podgląd `web/` |
| [three-mesh-bvh](https://github.com/gkjohnson/three-mesh-bvh) | 0.9.18 | MIT | `node_modules/`, kolizje przy chodzeniu |
| [puppeteer-core](https://github.com/puppeteer/puppeteer) | 23.11.1 | Apache-2.0 | `node_modules/` (dev), zrzuty i testy headless |
| gi-baker (`~/Projects/gi-baker`) | 2026-12 | kod autora (do ustalenia przez autora) | bake GI; `web/post.js`, `web/walk.js`, `web/gputimer.js` skopiowane z jego podglądu |
| asylum (`~/Projects/asylum`) | 2026-12 | kod autora (do ustalenia przez autora) | `web/probes.js` (wersja z grupami lamp), szkielet `web/main.js` |
| [Embree](https://github.com/RenderKit/embree) 4 | systemowa | Apache-2.0 | używany przez gi-baker |
| [Open Image Denoise](https://github.com/RenderKit/oidn) 2 | systemowa | Apache-2.0 | odszumianie lightmapy w gi-bakerze |
| [xatlas](https://github.com/jpcy/xatlas), [cgltf](https://github.com/jkuhlmann/cgltf), [stb](https://github.com/nothings/stb) | wbudowane w gi-baker | MIT (stb: MIT lub public domain) | atlas UV1, wczytywanie glTF, zapis obrazów |
| [Blender](https://www.blender.org/) | 5.3 | GPL-2.0-or-later (narzędzie, nie dystrybuowany) | budowa sceny, eksport glTF |
| Google Chrome | systemowy | licencja Google (narzędzie) | headless render zrzutów |
| [Poly Haven](https://polyhaven.com) (tekstury drewna, kory, muru, trawy, betonu; lista w `narzedzia/pobierz_tekstury.py`) | 2026-12 | CC0 | materiały bazowe, przebarwione w `narzedzia/tekstury.py` |
| [COLMAP / pycolmap](https://github.com/colmap/colmap) | 4.2.1 | BSD-3-Clause | kamery i chmura punktów z klatek |
| [OpenCV](https://opencv.org) (opencv-python) | systemowe koło pip | Apache-2.0 | obróbka klatek i tekstur |
| [NumPy](https://numpy.org), [SciPy](https://scipy.org) | pip | BSD-3-Clause | obliczenia |
| [glTF-Transform](https://github.com/donmccurdy/glTF-Transform) (core, extensions, functions) | 4 | MIT | `node_modules/` (dev), pakowanie sceny |
| [meshoptimizer](https://github.com/zeux/meshoptimizer) | npm | MIT | `node_modules/` (dev), kompresja geometrii; dekoder z dystrybucji three.js |
| libwebp (`cwebp`) | systemowa | BSD-3-Clause | tekstury i lightmapy w WebP |

## Modele

Pobrane ze Sketchfab na licencji [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (wymaga podania autora). Przerabia je `narzedzia/modele.py` z `build/modele/*.glb`.

| Model | Autor | Co zmieniono |
| --- | --- | --- |
| [light bulb](https://sketchfab.com/3d-models/light-bulb-02618a49c8e44df98fa55f2ff2661501) | [White_sniper](https://sketchfab.com/White_sniper) | mniej trójkątów, żarnik i bańka jako osobne materiały |
| [Old Fridge](https://sketchfab.com/3d-models/old-fridge-6b2862c241754f5d81690e8664e41091) | [sergeilihandristov](https://sketchfab.com/sergeilihandristov) | usunięte magnesy, drzwiczki oddzielone od korpusu, skala |
| [Old Kettle with Lid](https://sketchfab.com/3d-models/old-kettle-with-lid-5c109d4cc69946b4add01824b9e8aed8) | [Odin Branigan](https://sketchfab.com/Odin.Branigan) | przemalowany na czerwoną emalię, mniej trójkątów |
| [Soviet Enamel Mug](https://sketchfab.com/3d-models/soviet-enamel-mug-15418a900807467495ea46f574effd20) | [Rusty-exe](https://sketchfab.com/dustyrusty) | przemalowany na białą emalię, skala |
| [Old Wooden Chair](https://sketchfab.com/3d-models/old-wooden-chair-24817a58147c4399a480d1f77c46f90f) | [MaX3Dd](https://sketchfab.com/MaX3Dd) | usunięta poduszka, skala |
| [Round wooden table (FREE DL)](https://sketchfab.com/3d-models/round-wooden-table-free-dl-d010c154ccf64124a415fe601c37c324) | [Dokazvo](https://sketchfab.com/dokazvo) | jaśniejsza politura, skala |
| [Bowl](https://sketchfab.com/3d-models/bowl-dd50cb0550ab4d64b83820009407fdec) | [Melon Polygons](https://sketchfab.com/Melonpolygons) | zielona emalia rozjaśniona do kremowej, skala |
| [Old Metal Rusty Post-war Milk Can](https://sketchfab.com/3d-models/old-metal-rusty-post-war-milk-can-36b3b3d492bd420ba55d7575a1cd89db) | [milyubovaofficial](https://sketchfab.com/milyubovaofficial) | rozjaśniona, skala |
| [Old Rusted Bucket v3](https://sketchfab.com/3d-models/old-rusted-bucket-v3-ca0755cc9e2d4dfd920e51b6ca9e1243) | [GameDev Nick](https://sketchfab.com/GameDevNick) | materiały złożone w jeden atlas, skala |
| [Oil Lamp lowpoly](https://sketchfab.com/3d-models/oil-lamp-lowpoly-87aa46eb6d3242f699cb1b9fb3cfa4eb) | [Vyacheslav_SD](https://sketchfab.com/Vyacheslav_SD) | korpus przyciemniony do brązu z nagrania, skala |
| [Bucket](https://sketchfab.com/3d-models/bucket-213625e02be24d16944aa4aa458bff5a) | [AJAY DHUNGANA](https://sketchfab.com/ajay896) | skala |
| [Old Wooden Barn (Asbestos Roof)](https://sketchfab.com/3d-models/old-wooden-barn-asbestos-roof-2139b2cb95414ca99b7c946301671305) | ProsteObiekty | usunięte podłoże modelu, mniejsze tekstury, skala; stoi na końcu działki |
| [High Detail Elm Tree Collection](https://sketchfab.com/3d-models/high-detail-elm-tree-collection-0fee36ee370244688c91ab430f87b039) | Jagobo | tylko tekstura kory i sylwetki drzew na horyzoncie |
| [Linden tree](https://sketchfab.com/3d-models/linden-tree-c0c3aa73cc9945d2a36c01a0d8d6d4bb) | intice184 (Georgeous) | tylko gałązki i liście, złożone w atlas |
| [Maple Trees Pack](https://sketchfab.com/3d-models/maple-trees-pack-lowpoly-game-ready-lods-b5d2833c258f4054a01ee2b4ef85adf0) | lolipop_1707 | tylko sylwetki na horyzoncie |
| [Five Birch Trees Pack](https://sketchfab.com/3d-models/five-birch-trees-pack-lowpoly-lods-08fe5117138e4fdaa7ca440ef1201e07) | lolipop_1707 | tylko sylwetki na horyzoncie |
| [Old box wagon](https://sketchfab.com/3d-models/old-box-wagon-c1bd09be5fea4b8888887de808ed155b) | [janjann556](https://sketchfab.com/janjann556) | mniej trójkątów i mniejsza tekstura, skala; dwa wagony na bocznicy |
| [Railway Light Signals](https://sketchfab.com/3d-models/railway-light-signals-19ec11684eae47eb96474634750b4398) | [KolorowyAnanas](https://sketchfab.com/KolorowyAnanas) | jeden z dwóch semaforów, mniej trójkątów, kolory materiałów w jednej teksturze |

Auto w wersji Unity jest na innej licencji niż reszta modeli i samego pliku nie ma w repo (`narzedzia/thalia.py` przerabia lokalną kopię):

| Model | Autor | Licencja | Zmiany |
| --- | --- | --- | --- |
| [2006 Renault Symbol / Clio Sedan / Thalia](https://sketchfab.com/3d-models/2006-renault-symbol-clio-sedan-thalia-019225ce59964771902ada64fdf0d89b) | [Ddiaz Design](https://sketchfab.com/ddiaz-design) | [CC-BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) | otwierana maska, dorobiona komora silnika, tablice, własne materiały, skala |

Z [Poly Haven](https://polyhaven.com) na licencji CC0; pobiera je `narzedzia/pobierz_modele.py`.

| Model | Co zmieniono |
| --- | --- |
| [Enamel pot](https://polyhaven.com/a/pot_enamel_01) | przemalowany na granatową emalię bez wzoru, skala |
| [Plastic thermos](https://polyhaven.com/a/plastic_thermos) | korpus przemalowany na brązowo |
| [Pine sapling](https://polyhaven.com/a/pine_sapling_medium) | tylko sylwetka na horyzoncie |
| [Rusted spade](https://polyhaven.com/a/rusted_spade_01), [Old tyre](https://polyhaven.com/a/old_tyre) | bez zmian |

## Wzory stacji kolejowej

Budynek jest zbudowany od zera w `blender/stacja.py`, a tekstury cegły powstają w `narzedzia/stacja_tekstury.py`. Żadne zdjęcie nie trafiło do modelu; służyły do pomiarów i porównań.

| Źródło | Licencja | Do czego |
| --- | --- | --- |
| Zdjęcia stacji Domaniewice, Grzegorz W. Tężycki, [Wikimedia Commons](https://commons.wikimedia.org/wiki/Category:Domaniewice_train_station_in_Kr%C4%99pa) | CC BY-SA 4.0, jedno CC BY 4.0 | wymiary elewacji, kolory, detal |
| [OpenStreetMap](https://www.openstreetmap.org/copyright), © autorzy OpenStreetMap | ODbL | przebieg torów, perony, rozjazdy; w lokalnej wersji Unity także drogi, obrysy budynków i mapa okolicy |
| [Geoportal](https://www.geoportal.gov.pl) (GUGiK): numeryczny model terenu, ortofotomapa | dane otwarte | wysokość terenu, plac i drzewa |

## Muzyka trailera

Edvard Grieg, Suita „Z czasów Holberga” op. 40, II. Sarabanda, wykonanie United States Marine Chamber Orchestra (United States Marine Band): [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Grieg%27s_Suite_for_Strings,_Op._40,_%22From_Holberg%E2%80%99s_Time%22_-_II._Sarabande_-_Chamber_Orchestra_-_United_States_Marine_Band.mp3), domena publiczna. Pobiera ją `narzedzia/trailer.py`; w samym spacerze jej nie ma.

## Dźwięki

Wszystkie nagrania: Joseph Sardin (grzmoty 3179, 3180 i 3182 razem z Axeline T.), [BigSoundBank](https://bigsoundbank.com), [CC0 1.0](https://bigsoundbank.com/licenses.html). Pobiera i tnie je `narzedzia/dzwieki.py` do `build/dzwieki/`. Numer jest końcówką adresu strony (`-s<numer>.html`).

| Do czego | Numery |
| --- | --- |
| Ptaki (tło) | 0999 |
| Deszcz | 1019 |
| Kroki: deski i klepisko | 0165 |
| Kroki: beton, trawa, żwir | 0514, 0854, 0085 |
| Skrzypienie podłogi | 3051, 3054 |
| Pies, koty | 2954; 0494, 1472, 1898 |
| Pociąg w oddali | 3341 |
| Drzwi | 3205, 3206, 3207, 3208, 3209, 3210 |
| Zawiasy okien, szafek i szafy | 1159, 1160, 0305 |
| Lodówka | 1158 |
| Palenisko: ciąg, trzaski | 1127, 0031 |
| Włącznik światła, zatrzaski szafek | 0052 |
| Grzmoty | 2718, 3179, 3180, 3182 |

Wiatr jest syntezowany w `web/dzwiek.js`, a zapałka, dmuchnięcie w lampę, stuk klosza i brzęk naczyń w `narzedzia/dzwieki.py`.

Wzory tapet, kilimu, obrazów, chodnika oraz ortofoto elewacji pochodzą z prywatnych nagrań rodziny. Są publikowane wyłącznie jako część spaceru na https://dubel.dev/domaniewice/ i nie są objęte żadną licencją do dalszego użytku. W kodzie (gałąź `master`) ich nie ma.

## Programy telewizora

Pobiera je z Wikimedia Commons i przerabia `narzedzia/wideo.sh` (kadr 4:3, czerń i biel, 480×360, 25 kl./s, dźwięk mono). Oba są w domenie publicznej.

| Program | Film | Autor |
| --- | --- | --- |
| I | [Apollo 11 Moonwalk Montage](https://commons.wikimedia.org/wiki/File:Apollo_11_Moonwalk_Montage.webm), zapis transmisji z lipca 1969 | NASA Johnson |
| II | [Felix the Cat in Astronomeous](https://commons.wikimedia.org/wiki/File:Felix_the_Cat_in_Astronomeous_(1928).webm), 1928 | Pat Sullivan |

Model telewizora (`blender/telewizor.py`) i jego tekstury są własne, narysowane na wzór zdjęć egzemplarzy z aukcji. Tych zdjęć nie ma ani w repo, ani w teksturach.

## Tryb fabularny (Unity)

| Zasób | Źródło | Licencja |
| --- | --- | --- |
| Głos bohatera | [Piper](https://github.com/rhasspy/piper), głos `pl_PL-mc_speech-medium` z [piper-voices](https://huggingface.co/rhasspy/piper-voices), nauczony na The MC Speech Dataset; synteza na miejscu | dane głosu CC0 |
| Postać i ręce | [MakeHuman / MPFB 2](https://static.makehumancommunity.org/mpfb.html), zasoby systemowe (Data Collection AB, Joel Palmius, Jonas Hauquier), przerobione w `narzedzia/zombie/` | CC0 |
| Ruch postaci | klipy Adobe Mixamo; plików nie ma w repo | warunki Mixamo: użycie w grze tak, rozpowszechnianie samych plików nie |
| Pies | [Fox](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/Fox) z Khronos glTF Sample Assets: model PixelMannen, szkielet i ruch tomkranis, konwersja do glTF @AsoboStudio i @scurest. Zmiany: proporcje, głowa, sierść i tekstura (`narzedzia/pies.py`) | model CC0 1.0, szkielet, ruch i konwersja CC BY 4.0 |
| Pismo na kartkach | Caveat | SIL OFL 1.1 |
| Napisy | Noto Sans | SIL OFL 1.1 |

Dźwięki i muzyka trybu fabularnego są syntezowane w `narzedzia/fabula_dzwieki.py`. Przedmioty, kartki i rozdarcie są własne; auto opisano wyżej.
