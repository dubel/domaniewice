#!/usr/bin/env bash
# Wersja Unity (katalog unity/) bez otwierania edytora; edytor otwarty na tym projekcie blokuje tryb wsadowy.
#   narzedzia/unity.sh dane               dane z bake'u: node narzedzia/unity_dane.mjs → build/unity
#   narzedzia/unity.sh import             ustawienia projektu, tekstury, siatki, światło i scena (po dane)
#   narzedzia/unity.sh build|build-win    player Linux (Vulkan) → unity/Build, Windows (D3D12) → unity/Build-win
#   narzedzia/unity.sh metoda NAZWA       dowolna statyczna metoda edytora
#   narzedzia/unity.sh zrzuty KAMERY.json KATALOG [opcje]    PNG z każdej kamery (opcje: Spacer/Wejscie.cs)
#   narzedzia/unity.sh pomiar KAMERY.json WYNIK.json [opcje] czas GPU z każdej kamery
#   narzedzia/unity.sh proby [części]     próby zachowania playera: akcje dzwiek efekty glosy menu fabula swiat noc konce znaleziska psy dni grunt wycieki wejscie (domyślnie wszystkie, po pięć naraz, bez głosu) → build/proby; osobno: BOT=krzyz CZAS=200 ... proby wywazenie (Fabula/ProbyFabuly.cs)
#   narzedzia/unity.sh run [opcje]        spacer
#   WIN=1 narzedzia/unity.sh zrzuty|pomiar|proby|run ...     to samo na buildzie dla Windows (po build-win), przez Protona
set -euo pipefail
cd "$(dirname "$0")/.."
UNITY=${UNITY:-$(ls -d ~/Unity/Hub/Editor/6000.*/Editor/Unity | sort -V | tail -1)}
PROJ=$PWD/unity LOG=$PWD/unity/Logs/wsad.log PLAYER=("$PWD/unity/Build/domaniewice.x86_64")
if [ -n "${WIN:-}" ]; then # build na Windows przez Protona ze Steama, prefiks w build/proton
  export STEAM_COMPAT_DATA_PATH=$PWD/build/proton STEAM_COMPAT_CLIENT_INSTALL_PATH=$HOME/.steam/steam SteamAppId=1 VKD3D_SHADER_CACHE_PATH=$PWD/build/proton
  mkdir -p build/proton
  PROTON="$HOME/.steam/steam/steamapps/common/Proton - Experimental"
  trap 'WINEPREFIX=$PWD/build/proton/pfx "$PROTON/files/bin/wineserver" -k 2>/dev/null || true' EXIT # limit czasu zabija skrypt Protona, a player z niego grałby dalej
  # run, nie waitforexitandrun: tamto czeka na inne programy w prefiksie i cztery playery puszczone razem potrafiły czekać na siebie do końca limitu
  PLAYER=("$PROTON/proton" run "$PWD/unity/Build-win/Domaniewice.exe")
fi
mkdir -p unity/Logs
wsad() {
  CZAS=${CZAS:-1800} narzedzia/lim.sh "$UNITY" -batchmode -quit -projectPath "$PROJ" -logFile "$LOG" "$@" >/dev/null 2>&1 || true
  grep -E "error CS|\[dom\]|Shader error|Exception|error:" "$LOG" | grep -v "^UnityEngine" | sort -u | head -40 || true
  grep -q "Exiting batchmode successfully" "$LOG" || { echo "unity: błąd, dziennik $LOG"; tail -25 "$LOG"; exit 1; }
}
gra() { CZAS=${CZAS:-180} narzedzia/lim.sh "${PLAYER[@]}" -screen-fullscreen 0 -screen-width 640 -screen-height 360 -logFile "$PROJ/Logs/player.log" "$@" >/dev/null 2>&1 || echo "player: kod $?"; grep -E "Exception|Shader error" -A4 "$PROJ/Logs/player.log" | head -20 || true; }
co=${1:-}; shift || true
case "$co" in
  dane) CZAS=600 narzedzia/lim.sh node narzedzia/unity_dane.mjs ;;
  import) wsad -executeMethod Domaniewice.Projekt.Przygotuj ;;
  build) wsad -executeMethod Domaniewice.Projekt.Linux ;;
  build-win) wsad -buildTarget Win64 -executeMethod Domaniewice.Projekt.Windows; cp narzedzia/pomiar.bat narzedzia/kamery_gpu.json unity/Build-win/ ;; # pomiar.bat: czas GPU na komputerze z Windows
  metoda) wsad -executeMethod "$1" ;;
  zrzuty) k=$(realpath "$1") d=$(realpath -m "$2"); shift 2; gra -kamery "$k" -zrzuty "$d" "$@" ;;
  pomiar) k=$(realpath "$1") w=$(realpath -m "$2"); shift 2; gra -kamery "$k" -pomiar "$w" "$@"; cat "$w" ;;
  proby)
    d=$PWD/build/proby; mkdir -p "$d"; [ $# -gt 0 ] || set -- akcje dzwiek efekty glosy menu fabula swiat noc konce znaleziska psy dni grunt wycieki wejscie
    declare -A pid; ok=0
    for c in "$@"; do
      while [ "$(jobs -rp | wc -l)" -ge 5 ]; do sleep 0.5; done # więcej playerów naraz zabiera sobie klatki, a próby liczą czas
      if [ $c = wejscie ]; then # pad steruje menu tylko w oknie z fokusem, a dostaje go ostatnie otwarte
        if [ -n "${WIN:-}" ]; then for p in "${pid[@]}"; do while kill -0 "$p" 2>/dev/null; do sleep 0.5; done; done; else sleep 3; fi # wait zgubiłoby kody wyjścia
      fi
      : > "$d/$c.txt" # po playerze, który nie wystartował, nie może zostać wynik z poprzedniego razu
      CZAS=${CZAS:-150} narzedzia/lim.sh "${PLAYER[@]}" -screen-fullscreen 0 -screen-width 960 -screen-height 540 -logFile "$PROJ/Logs/proby-$c.log" -proby "$d" -czesc "$c" ${BOT:+-bot "$BOT"} -cicho >/dev/null 2>&1 &
      pid[$c]=$!
    done
    for c in "$@"; do
      if wait "${pid[$c]}"; then cat "$d/$c.txt"; else ok=1; echo "$c: NIEUDANE (dziennik $PROJ/Logs/proby-$c.log)"; cat "$d/$c.txt" 2>/dev/null; fi
    done
    exit $ok ;;
  run) CZAS=${CZAS:-36000} narzedzia/lim.sh "${PLAYER[@]}" -logFile "$PROJ/Logs/player.log" "$@" >/dev/null ;;
  *) sed -n '2,12p' "$0"; exit 1 ;;
esac
