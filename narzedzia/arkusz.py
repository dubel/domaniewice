"""Arkusz 2 kolumn z podpisami. Użycie: arkusz.py wyj.jpg kadr1 kadr2 ..."""
import sys, cv2, numpy as np, os
fs = sys.argv[2:]; W = 960; H = 540
tiles = []
for f in fs:
    im = cv2.resize(cv2.imread(f), (W, H), interpolation=cv2.INTER_AREA)
    cv2.putText(im, os.path.basename(f), (8, 28), 0, 0.9, (0, 255, 255), 2); tiles.append(im)
while len(tiles) % 2: tiles.append(np.zeros_like(tiles[0]))
rows = [np.hstack(tiles[i:i + 2]) for i in range(0, len(tiles), 2)]
cv2.imwrite(sys.argv[1], np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85])
