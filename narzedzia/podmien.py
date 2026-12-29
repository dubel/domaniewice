"""Podmienia w gotowym bake'u siatki jednej strefy na policzone osobno (bake.sh ze STREFA=…): te same nazwy znikają, nowe dochodzą na końcu.
Działa dla stref ze światłem na wierzchołkach; lightmapy, sondy i mapy odbić zostają, więc bryła i położenie nie powinny się wyraźnie zmienić.
python3 narzedzia/podmien.py <strefa> <katalog bake'u>..."""
import json
import os
import sys

strefa, *katalogi = sys.argv[1:]
for kat in katalogi:
    sciezka = lambda n: os.path.join(kat, n)
    A, N = (json.load(open(sciezka(n + '.gltf'))) for n in ('scene', strefa)); binA, binN = (open(sciezka(n + '.bin'), 'rb').read() for n in ('scene', strefa))
    nowe = N['meshes'][0]['primitives']; bin_, akc, wid = bytearray(), [], []

    def przenies(j, b, i):      # akcesor razem z danymi; każdy ma własny bufferView (tak zapisuje baker)
        a = dict(j['accessors'][i]); v = dict(j['bufferViews'][a['bufferView']]); od = v.get('byteOffset', 0); dane = b[od:od + v['byteLength']]
        bin_.extend(b'\0' * (-len(bin_) % 4)); v['byteOffset'] = len(bin_); bin_.extend(dane); a['bufferView'] = len(wid); wid.append(v); akc.append(a); return len(akc) - 1

    def obraz(i):
        uri = N['images'][N['textures'][i]['source']]['uri']; k = next((k for k, t in enumerate(A['textures']) if A['images'][t['source']].get('uri') == uri), None)
        if k is None: A['images'].append({'uri': uri}); A['textures'].append({'source': len(A['images']) - 1, 'sampler': 0}); k = len(A['textures']) - 1
        return k

    def material(i):
        m = json.loads(json.dumps(N['materials'][i])); p = m['pbrMetallicRoughness']
        for t in (p.get('baseColorTexture'), p.get('metallicRoughnessTexture'), m.get('normalTexture')):
            if t: t['index'] = obraz(t['index'])
        k = next((k for k, x in enumerate(A['materials']) if x['name'] == m['name']), None)
        if k is None: A['materials'].append(m); return len(A['materials']) - 1
        A['materials'][k] = m; return k

    stare = [p for p in A['meshes'][0]['primitives'] if not p['extras']['nazwa'].startswith(strefa + '_')]; wy = []
    for j, b, lista in ((A, binA, stare), (N, binN, nowe)):
        for p in lista: wy.append(dict(p, attributes={k: przenies(j, b, i) for k, i in p['attributes'].items()}, indices=przenies(j, b, p['indices']), material=p['material'] if j is A else material(p['material'])))
    print(f"{kat}: {len(A['meshes'][0]['primitives'])} → {len(wy)} siatek")
    A['meshes'][0]['primitives'] = wy; A['accessors'], A['bufferViews'] = akc, wid; A['buffers'][0]['byteLength'] = len(bin_)
    open(sciezka('scene.bin.nowy'), 'wb').write(bin_); json.dump(A, open(sciezka('scene.gltf.nowy'), 'w'), separators=(',', ':'))
    for n in ('scene.bin', 'scene.gltf'): os.replace(sciezka(n + '.nowy'), sciezka(n))
