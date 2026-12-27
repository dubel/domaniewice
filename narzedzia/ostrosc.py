"""Wariancja laplasjanu dla klatek z build/kadry (wyższa = ostrzejsza)."""
import sys, glob, cv2, os
for p in sorted(glob.glob(sys.argv[1] if len(sys.argv) > 1 else 'build/kadry/*.jpg')):
    g = cv2.imread(p, cv2.IMREAD_GRAYSCALE)
    g = cv2.resize(g, (960, 540), interpolation=cv2.INTER_AREA)
    print(f'{cv2.Laplacian(g, cv2.CV_64F).var():8.1f} {os.path.basename(p)}')
