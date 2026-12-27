"""Klatki do SfM: z każdego fragmentu najostrzejsza klatka w oknie 1/FPS s → build/sfm/obrazy/<fragment>/t####.##.jpg"""
import os, subprocess, sys, shutil
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SEG = {  # fragment: (film, od, do, klatek/s)
    'z_a0': ('20130504145104', 1.5, 7.5, 4), 'z_a1': ('20130504145104', 7.5, 14, 4), 'z_a2': ('20130504145104', 16.5, 28, 4),
    'z_a3': ('20130504145104', 68, 91, 4), 'z_a4': ('20130504145104', 171.5, 176.6, 4),
    'z_b0': ('20130504154310', 0, 24, 4), 'z_b1': ('20130504154310', 194, 210, 3),
    't_c0': ('20130504141949', 0, 22, 4), 't_c1': ('20130504141949', 61, 69, 4), 't_c2': ('20130504141949', 118, 155.8, 3),
    'w_d0': ('20130504153802', 18, 70, 5), 'w_d1': ('20130504153802', 92, 140, 5), 'w_d2': ('20130504153802', 140, 190, 5), 'w_d3': ('20130504153802', 190, 262, 5),
}
def run(k):
    f, a, b, fps = SEG[k]
    out = os.path.join(ROOT, 'build/sfm/obrazy', k); shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
    p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-ss', str(a), '-t', str(b - a), '-i', f'{ROOT}/materialy/{f}.m2ts',
        '-vf', 'bwdif=mode=send_frame', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-threads', '2', '-'], stdout=subprocess.PIPE)
    best = {}; n = 0
    while True:
        d = p.stdout.read(1920 * 1080 * 3)
        if len(d) < 1920 * 1080 * 3: break
        im = np.frombuffer(d, np.uint8).reshape(1080, 1920, 3); t = a + n / 25; n += 1
        g = cv2.resize(im[..., 1], (640, 360), interpolation=cv2.INTER_AREA); s = cv2.Laplacian(g, cv2.CV_32F).var()
        w = int((t - a) * fps)
        if w not in best or s > best[w][0]: best[w] = (s, t, im.copy())
        for ww in [x for x in best if x < w]:
            s_, t_, i_ = best.pop(ww); cv2.imwrite(f'{out}/t{t_:07.2f}.jpg', i_, [cv2.IMWRITE_JPEG_QUALITY, 94])
    for s_, t_, i_ in best.values(): cv2.imwrite(f'{out}/t{t_:07.2f}.jpg', i_, [cv2.IMWRITE_JPEG_QUALITY, 94])
    return k, len(os.listdir(out))
with ThreadPoolExecutor(6) as ex:
    for r in ex.map(run, sys.argv[1:] or SEG): print(*r)
