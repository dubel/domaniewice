#!/bin/bash
# ark.sh wyj.jpg klatka... : siatka współrzędnych na klatkach SfM, 2 kolumny
out=$1; shift; d=$(mktemp -d); i=10; for x in "$@"; do .venv/bin/python narzedzia/siatka.py build/sfm/obrazy/$x.jpg $d/$i.jpg 0 0 1920 1080 50; i=$((i+1)); done
.venv/bin/python - $out $d <<'P'
import cv2,numpy as np,glob,sys
a=[cv2.imread(f) for f in sorted(glob.glob(sys.argv[2]+'/*.jpg'))]
if len(a)%2: a.append(np.zeros_like(a[0]))
cv2.imwrite(sys.argv[1],np.vstack([np.hstack(a[i:i+2]) for i in range(0,len(a),2)]))
P
rm -r $d
