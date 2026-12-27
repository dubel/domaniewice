#!/bin/bash
# Szybki cykl: dom.py → render kamer w Blenderze → pary. szybko.sh [workbench|eevee] [kamery] [--bez moduły]
cd "$(dirname "$0")/.."; e=${1:-workbench}; k=${2:-}; shift 2
narzedzia/lim.sh blender -b --factory-startup --python blender/dom.py -- build/dom/dom.gltf --blend build/dom/dom.blend "$@" 2>&1 | grep -E "Error|error|GOTOWE|line |^  [a-z]+:|Warn" | tail -20
rm -rf build/porownania/$e; narzedzia/lim.sh blender -b build/dom/dom.blend --python narzedzia/render_kamer.py -- build/porownania/$e $e "$k" 2>&1 | grep -E "Error|line " ; .venv/bin/python narzedzia/pary.py build/porownania/$e
