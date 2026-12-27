"""Pobiera modele CC0 z Poly Haven (glTF z teksturami 1K) do build/modele/<id>/. Przerabia je narzedzia/modele.py; licencja w docs/CREDITS.md."""
import json, os, sys, urllib.request
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build', 'modele')
MODELE = {'pot_enamel_01': 'garnek na płycie', 'rusted_spade_01': 'łopata w sieni', 'old_tyre': 'opona za domem', 'plastic_thermos': 'termos w kuchni'}
get = lambda url: urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'model-fetch/1.0'}), timeout=60).read()
for mid in sys.argv[1:] or MODELE:
    g = json.loads(get(f'https://api.polyhaven.com/files/{mid}'))['gltf']['1k']['gltf']; d = os.path.realpath(os.path.join(OUT, mid))
    for nazwa, url in [(mid + '.gltf', g['url']), *((k, v['url']) for k, v in g['include'].items())]:
        p = os.path.realpath(os.path.join(d, nazwa)); assert p.startswith(d + os.sep), nazwa
        if os.path.exists(p): continue
        os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(get(url))
    print('ok', mid)
