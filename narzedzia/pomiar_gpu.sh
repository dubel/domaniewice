#!/usr/bin/env bash
# Czas GPU obu wersji w tych samych widokach, na przemian: three.js, Unity, three.js, Unity (dryf termiczny widać w powtórce).
# Obie bez limitu klatek: zegar GPU zależy od obciążenia, więc przy limicie milisekundy nie są porównywalne (skrypt podaje zegar).
# Nic innego nie może wtedy pracować.
# Użycie: narzedzia/pomiar_gpu.sh [1600x900] [opcje playera...]
set -euo pipefail
cd "$(dirname "$0")/.."
R=${1:-1600x900}; shift || true
W=build/pomiar; mkdir -p $W
SCLK=$(ls /sys/class/drm/card*/device/pp_dpm_sclk | head -1); EDGE=$(ls /sys/class/drm/card*/device/hwmon/hwmon*/temp1_input | head -1)
chlodz() { for _ in $(seq 40); do [ "$(cat "$EDGE")" -lt "${CHLOD:-55000}" ] && break; sleep 2; done; }
zegar() { while sleep 0.5; do grep '\*' "$SCLK" | grep -oE '[0-9]+Mhz'; done; }
seria() { # nazwa polecenie...
  chlodz; local n=$1 t0; t0=$(($(cat "$EDGE") / 1000)); shift
  zegar > $W/zegar & local z=$!; "$@" > "$W/$n.txt" 2>&1; kill $z
  echo "$n: edge $t0→$(($(cat "$EDGE") / 1000)) °C, zegar mediana $(sort -n $W/zegar | awk '{a[NR]=$1} END {print a[int((NR+1)/2)]}')"
}
for i in ${SERIE:-1 2}; do
  [ -n "${BEZ_THREE:-}" ] || seria three$i env W=${R%x*} H=${R#*x} narzedzia/lim.sh node narzedzia/shot.mjs --gpu-kamery narzedzia/kamery_gpu.json "bake=../build/bake/paczka&start=0"
  seria unity$i narzedzia/unity.sh pomiar narzedzia/kamery_gpu.json $W/unity$i.json -rozmiar "$R" "$@"
done
python3 - $W ${SERIE:-1 2} <<'P'
import json, re, sys
w, *s = sys.argv[1:]
import os
t = [dict(re.findall(r'^(\w+)\s+([\d.]+) ms', open(f'{w}/three{i}.txt').read(), re.M)) for i in s if not os.environ.get('BEZ_THREE') and os.path.exists(f'{w}/three{i}.txt')]
u = [json.load(open(f'{w}/unity{i}.json')) for i in s]
sr = lambda l: sum(l) / len(l)
print(f"{'widok':10} {'three.js':>14} {'Unity':>16} {'zysk':>6} {'CPU Unity':>9}")
for n in u[0]:
    a = [float(x[n]) for x in t]; b = [x[n]['gpu'] for x in u]
    print(f"{n:10} {' / '.join(f'{x:.1f}' for x in a):>14} {' / '.join(f'{x:.2f}' for x in b):>16} {1 - sr(b) / sr(a) if a else 0:6.0%} {sr([x[n]['cpu'] for x in u]):9.2f}")
P
