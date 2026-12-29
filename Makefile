# Lokalny podgląd spaceru: make run (PORT=5191 domyślnie), koniec Ctrl+C
# Wersja natywna: make unity (dane, import i build tylko za pierwszym razem; wymaga pełnego bake'u, a po jego zmianie: rm -rf unity/Build)
PORT ?= 5191
ADRES = http://127.0.0.1:$(PORT)/web/

.PHONY: run
run: node_modules build/bake/paczka/scene.glb
	@echo "$(ADRES)"
	@(sleep 1; xdg-open "$(ADRES)" >/dev/null 2>&1) & exec python3 -m http.server $(PORT) --bind 127.0.0.1

.PHONY: unity
unity: unity/Build/domaniewice.x86_64
	narzedzia/unity.sh run

unity/Build/domaniewice.x86_64:
	narzedzia/unity.sh dane
	narzedzia/unity.sh import
	narzedzia/unity.sh build

node_modules: package-lock.json
	npm ci
	@touch $@

# Świeży klon nie ma build/: gotowa paczka, dźwięki i detale są na gałęzi strony
build/bake/paczka/scene.glb:
	git fetch --depth 1 origin gh-pages
	git archive FETCH_HEAD build | tar x
