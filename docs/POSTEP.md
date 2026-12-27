# POSTĘP (praca nocna 27.12.2026)

Plik do wznowienia pracy po utracie kontekstu. Najpierw przeczytaj INSTRUKCJA.md, potem ten plik.

## Stan
- [x] Materiały obejrzane (referencje/, geo/, fragmenty filmów). Klatki: `narzedzia/kadry.sh` → build/kadry/<film6>_<sek>.jpg (co 0,5 s, bwdif).
- [ ] Etap 1: kamery i bryła — w toku. Ręczne punkty 2D: `narzedzia/kamery/punkty2d.json`, model: `narzedzia/kamery/model.py`,
      solver: `.venv/bin/python narzedzia/kamery/solve.py [--only=a,b] [--warm]` → build/kamery/*.jpg (nałożenia) + wynik.json.
- [x] Etap 2: potok bake + spacer działa na atrapie (blender/zastepcza.py). Opis, polecenia i parametry: docs/POTOK.md.
- [ ] Prawdziwy dom: blender/dom.py (wymiary.py, elewacje.py, pnacza.py), tekstury: narzedzia/pobierz_tekstury.py + tekstury.py.

## Zasada: limit pamięci
Każdy Blender, bake i ciężki skrypt przez `narzedzia/lim.sh <polecenie>` (24 GB, 900 s; `CZAS=3600` dla długich).
27.12 ok. 2:47 pętla bez końca w `pnacza.cards()` zjadła 85 GB i oomd ubił całą sesję. Pętle poprawione.

## Narzędzia
- `narzedzia/siatka.py kadr wyj [x0 y0 w h] [krok]` — wycinek z siatką współrzędnych do ręcznego odczytu punktów.
- `narzedzia/arkusz.py wyj kadr...` — arkusz podglądowy; `narzedzia/ostrosc.py` — wariancja laplasjanu.
- exiftool (build/narzedzia_obce): kamera Sony, metadane bez ogniskowej (tylko przysłona, migawka, ostrość) — ślepa uliczka.

## Wnioski
- SfM pominięty od razu: kamera stoi blisko, pnącza i ruch → przeszedłem na ręczne dopasowanie (PnP + parametryczny model).
- Sam front (płaszczyzna) słabo wyznacza ogniskową; potrzebne punkty poza płaszczyzną (szczyt, kalenica, narożniki) i prior f≈1700 px.
- Okna frontu NIE są równo rozstawione: przy szczycie płd. długi pas pełnej ściany (ok. 1,8–2,6 m) — tam piec w kuchni.
