#!/bin/sh
# Blender wsadowo z własnym katalogiem (MPFB 2 w build/zombie/blender), z limitem pamięci i czasu.
# Użycie: narzedzia/zombie/blender.sh skrypt.py [argumenty]
cd "$(dirname "$0")/../.." || exit 1
export BLENDER_USER_RESOURCES="$PWD/build/zombie/blender"
s=$1; shift
CZAS=${CZAS:-900} PAMIEC=${PAMIEC:-16G} exec narzedzia/lim.sh blender --background --factory-startup --python-exit-code 1 --python "narzedzia/zombie/$s" -- "$@"
