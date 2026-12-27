#!/bin/sh
# Uruchamia polecenie z limitem pamięci i czasu (ochrona przed ubiciem całej sesji przez systemd-oomd).
# Użycie: [CZAS=900] [PAMIEC=24G] narzedzia/lim.sh <polecenie...>
exec systemd-run --user --scope --quiet -p MemoryMax="${PAMIEC:-24G}" -p MemorySwapMax=0 timeout "${CZAS:-900}" "$@"
