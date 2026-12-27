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

## Dźwięki

Wszystkie nagrania: Joseph Sardin, [BigSoundBank](https://bigsoundbank.com), [CC0 1.0](https://bigsoundbank.com/licenses.html). Pobiera i tnie je `narzedzia/dzwieki.py` do `build/dzwieki/`. Numer jest końcówką adresu strony (`-s<numer>.html`).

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
| Zawiasy okien | 1159, 1160, 0305 |

Wiatr jest syntezowany w `web/dzwiek.js`.

Wzory tapet, kilimu, obrazów, chodnika oraz ortofoto elewacji pochodzą z prywatnych nagrań rodziny. Nie są przeznaczone do publikacji; leżą wyłącznie w `build/` poza repozytorium.
