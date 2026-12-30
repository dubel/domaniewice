# Lokalny podgląd spaceru: make run (PORT=5191 domyślnie), koniec Ctrl+C
# Wersja natywna: make run-unity (albo make unity). Wymaga Unity 6.6 i pełnego bake'u; importuje i buduje tylko wtedy, gdy zmienił się bake albo kod
PORT ?= 5191
ADRES = http://127.0.0.1:$(PORT)/web/

.PHONY: run
run: node_modules build/bake/paczka/scene.glb
	@echo "$(ADRES)"
	@(sleep 1; xdg-open "$(ADRES)" >/dev/null 2>&1) & exec python3 -m http.server $(PORT) --bind 127.0.0.1

# Prywatny bake z pełną okolicą (docs/POTOK.md) ma pierwszeństwo
BAKE_UNITY = $(firstword $(wildcard build/okolica/bake/scene.gltf) build/bake/dom/scene.gltf)
DANE_UNITY = unity/Assets/Domaniewice/Dane/Dom.unity
KOD_UNITY := $(shell find unity/Assets/Domaniewice unity/Packages unity/ProjectSettings -name Dane -prune -o -type f -print)

.PHONY: run-unity unity
run-unity unity: unity/Build/domaniewice.x86_64
	narzedzia/unity.sh run

# touch, bo Unity zostawia playerowi i scenie stare daty
unity/Build/domaniewice.x86_64: $(DANE_UNITY) $(KOD_UNITY)
	narzedzia/unity.sh build
	@touch $@

$(DANE_UNITY): $(BAKE_UNITY) unity/Assets/Domaniewice/Edytor/Import.cs
	narzedzia/unity.sh dane
	narzedzia/unity.sh import
	@touch $@

# Surowego bake'u nie ma na gałęzi strony, więc świeży klon musi go policzyć
build/bake/dom/scene.gltf:
	@echo "Brak $@: wersja Unity wymaga pełnego bake'u (docs/POTOK.md)"; exit 1

node_modules: package-lock.json
	npm ci
	@touch $@

# Świeży klon nie ma build/: gotowa paczka, dźwięki i detale są na gałęzi strony
build/bake/paczka/scene.glb:
	git fetch --depth 1 origin gh-pages
	git archive FETCH_HEAD build | tar x
