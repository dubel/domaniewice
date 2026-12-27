# Lokalny podgląd spaceru: make run (PORT=5191 domyślnie), koniec Ctrl+C
PORT ?= 5191
ADRES = http://127.0.0.1:$(PORT)/web/

.PHONY: run
run: node_modules build/bake/paczka/scene.glb
	@echo "$(ADRES)"
	@(sleep 1; xdg-open "$(ADRES)" >/dev/null 2>&1) & exec python3 -m http.server $(PORT) --bind 127.0.0.1

node_modules: package-lock.json
	npm ci
	@touch $@

# Świeży klon nie ma build/: gotowa paczka, dźwięki i detale są na gałęzi strony
build/bake/paczka/scene.glb:
	git fetch --depth 1 origin gh-pages
	git archive FETCH_HEAD build | tar x
