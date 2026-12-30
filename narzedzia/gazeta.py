"""Pierwsza strona zmyślonej gazety na stole i kalendarz na ścianie sąsiada: narzedzia/lim.sh python3 narzedzia/gazeta.py -> build/fabula/gazeta.png, kalendarz.png. Tytuły i teksty własne."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
K = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'build/fabula')
P = '/usr/share/fonts'
F = lambda n, s: ImageFont.truetype(next(os.path.join(d, f) for d, _, l in os.walk(P) for f in l if f == n), s)
r = np.random.default_rng(16)
W, H = 1450, 1025
im = Image.new('L', (W, H), 232); d = ImageDraw.Draw(im)
d.text((60, 34), 'ECHO POWIATU', font=F('LiberationSerif-Bold.ttf', 118), fill=30)
d.line([(60, 172), (W - 60, 172)], fill=40, width=4); d.text((64, 180), 'sobota, 4 maja 2013        nr 18        cena 2,20 zł', font=F('LiberationSerif-Regular.ttf', 28), fill=50); d.line([(60, 218), (W - 60, 218)], fill=40, width=2)
d.multiline_text((60, 236), 'Kto wykręca żarówki\nna stacji?', font=F('LiberationSerif-Bold.ttf', 74), fill=28, spacing=4)
TXT = ('Dróżnik zarzeka się, że co wieczór zapala lampy, a rano są zimne. Pociąg z Łodzi stanął wczoraj na kwadrans, choć semafor był otwarty. Maszynista mówi, że ktoś szedł torem. Psy we wsi nie szczekają od wtorku. '
       'Na polu pod lasem ziemia osiadła na długości kilku kroków. Gospodarz zasypał dół, a do rana był z powrotem. Prąd w okolicy ma być wyłączany między północą a świtem, zakład energetyczny nie podaje przyczyny. '
       'Zegar na wieży znów stanął dziesięć po czwartej. Zegarmistrz rozkłada ręce. Skup złomu, bloczki, żwir z dowozem. Sprzedam prosięta. Oddam szczeniaki w dobre ręce. ').split()
f = F('LiberationSerif-Regular.ttf', 25); k = 0
for x, y0 in ((60, 420), (415, 420), (770, 640), (1110, 640)):
    y = y0
    while y < H - 40:
        l = ''
        while d.textlength(l + TXT[k % len(TXT)], font=f) < 318: l += TXT[k % len(TXT)] + ' '; k += 1
        d.text((x, y), l, font=f, fill=52); y += 31
g = np.linspace(0, 1, 350)[:, None] * 90 + 70 + r.normal(0, 26, (350, 620)); g[190:] = 60 + r.normal(0, 18, (160, 620))      # zdjęcie: niebo, pole i ciemny słup
g[60:260, 300:308] = 25; g[60:66, 262:346] = 25
im.paste(Image.fromarray(np.clip(np.where((np.indices(g.shape).sum(0) % 4 < 2), g * 1.15, g * .85), 0, 255).astype('uint8')), (770, 240)); d.text((770, 596), 'Stacja, wczoraj o zmierzchu.', font=F('LiberationSerif-Italic.ttf', 26), fill=60)
a = np.asarray(im.filter(ImageFilter.GaussianBlur(.6))).astype(float)[..., None] / 255 * np.array((238, 228, 202)); X = np.asarray(Image.fromarray((r.random((9, 13)) * 255).astype('uint8')).resize((W, H), Image.BICUBIC)) / 255.
a *= (.90 + .12 * X)[..., None]; a[H // 2 - 2:H // 2 + 2] *= .9
Image.fromarray(np.clip(a, 0, 255).astype('uint8')).save(os.path.join(K, 'gazeta.png'))
im = Image.new('RGB', (420, 560), (236, 230, 214)); d = ImageDraw.Draw(im); d.rectangle([0, 0, 420, 70], fill=(120, 26, 22)); d.text((210, 36), 'MAJ 2013', font=F('LiberationSans-Bold.ttf', 44), fill=(240, 235, 225), anchor='mm')
d.text((210, 290), '4', font=F('LiberationSans-Bold.ttf', 330), fill=(28, 26, 26), anchor='mm'); d.text((210, 495), 'SOBOTA', font=F('LiberationSans-Bold.ttf', 46), fill=(28, 26, 26), anchor='mm')
im.save(os.path.join(K, 'kalendarz.png'))
print('GOTOWE')
