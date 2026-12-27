"""Wycinek kadru z siatką współrzędnych (w pikselach oryginału), do ręcznego odczytu punktów.
Użycie: siatka.py kadr.jpg wyj.jpg [x0 y0 w h] [krok] [punkty x,y;x,y]"""
import sys, cv2
a = sys.argv
img = cv2.imread(a[1])
x0, y0, w, h = (int(v) for v in a[3:7]) if len(a) > 6 else (0, 0, img.shape[1], img.shape[0])
step = int(a[7]) if len(a) > 7 else 100
crop = img[y0:y0 + h, x0:x0 + w].copy()
s = max(1, round(1400 / w)) if w < 1400 else 1400 / w
crop = cv2.resize(crop, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC if s > 1 else cv2.INTER_AREA)
for gx in range((x0 // step + 1) * step, x0 + w, step):
    X = int((gx - x0) * s); cv2.line(crop, (X, 0), (X, crop.shape[0]), (0, 255, 255), 1)
    cv2.putText(crop, str(gx), (X + 2, 14), 0, 0.45, (0, 255, 255), 1)
for gy in range((y0 // step + 1) * step, y0 + h, step):
    Y = int((gy - y0) * s); cv2.line(crop, (0, Y), (crop.shape[1], Y), (0, 255, 255), 1)
    cv2.putText(crop, str(gy), (2, Y - 2), 0, 0.45, (0, 255, 255), 1)
if len(a) > 8:
    for i, pt in enumerate(a[8].split(';')):
        x, y = (float(v) for v in pt.split(','))
        X, Y = int((x - x0) * s), int((y - y0) * s)
        cv2.circle(crop, (X, Y), 6, (0, 0, 255), 2); cv2.putText(crop, str(i), (X + 6, Y - 6), 0, 0.6, (0, 0, 255), 2)
cv2.imwrite(a[2], crop)
