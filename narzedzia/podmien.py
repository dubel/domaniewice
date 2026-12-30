"""Podmienia w gotowym bake'u siatki wybranych stref na policzone osobno (bake.sh ze STREFA=…): te same nazwy znikają, nowe dochodzą na końcu.
Z pozostałych siatek znikają trójkąty, których nie ma już w build/dom/dom.gltf (stary front mebla). Nowe trójkąty w siatkach z lightmapą wymagają pełnego bake'u.
Działa dla stref ze światłem na wierzchołkach; lightmapy, sondy i mapy odbić zostają, więc bryła i położenie nie powinny się wyraźnie zmienić.
SCENA=inna.gltf zamiast build/dom/dom.gltf.
python3 narzedzia/podmien.py <strefy[:strefy...]> <katalog bake'u>...   (strefy po przecinku, jak w STREFA; dwukropek rozdziela osobne przebiegi)"""
import json
import os
import sys

import numpy as np

przebiegi, *katalogi = sys.argv[1:]; przebiegi = przebiegi.split(':')
DOM = os.path.splitext(os.environ.get('SCENA') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build', 'dom', 'dom.gltf'))[0]; D = json.load(open(DOM + '.gltf')); binD = open(DOM + '.bin', 'rb').read()
SCENA = {n['name']: D['meshes'][n['mesh']]['primitives'][0] for n in D['nodes'] if 'mesh' in n}


def tablica(j, b, i, typ, kol):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; return np.frombuffer(b, typ, a['count'] * kol, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, kol)


def przytnij(j, b, p):
    """Indeksy siatki bez trójkątów, których nie ma już w scenie (położenia z dokładnością do 0,5 mm); None, gdy nic się nie zmieniło."""
    nazwa = p['extras']['nazwa']; q = SCENA[nazwa]; ile = D['accessors'][q['indices']]['count']; a = j['accessors'][p['indices']]
    if a['count'] == ile: return None
    kratka = lambda P: np.round(P.astype(float) * 2000).astype(np.int64) @ np.array([1, 1 << 21, 1 << 42]); przes = np.array([[x, y, z] for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1)]) @ np.array([1, 1 << 21, 1 << 42])
    sa = np.unique(kratka(tablica(D, binD, q['attributes']['POSITION'], '<f4', 3))); ok = np.isin(kratka(tablica(j, b, p['attributes']['POSITION'], '<f4', 3))[:, None] + przes, sa).any(1)
    I = tablica(j, b, p['indices'], {5123: '<u2', 5125: '<u4'}[a['componentType']], 1).reshape(-1, 3); I = I[ok[I].all(1)]
    if I.size != ile: sys.exit(f'{nazwa}: po przycięciu {I.size // 3} trójkątów, w scenie {ile // 3}; potrzebny pełny bake')
    return I


for kat in katalogi:
    sciezka = lambda n: os.path.join(kat, n)
    (A, binA), *N = ((json.load(open(sciezka(n + '.gltf'))), open(sciezka(n + '.bin'), 'rb').read()) for n in ('scene', *przebiegi)); bin_, akc, wid = bytearray(), [], []

    def przenies(j, b, i):      # akcesor razem z danymi; każdy ma własny bufferView (tak zapisuje baker)
        a = dict(j['accessors'][i]); v = dict(j['bufferViews'][a['bufferView']]); od = v.get('byteOffset', 0); dane = b[od:od + v['byteLength']]
        bin_.extend(b'\0' * (-len(bin_) % 4)); v['byteOffset'] = len(bin_); bin_.extend(dane); a['bufferView'] = len(wid); wid.append(v); akc.append(a); return len(akc) - 1

    def obraz(N, i):
        uri = N['images'][N['textures'][i]['source']]['uri']; k = next((k for k, t in enumerate(A['textures']) if A['images'][t['source']].get('uri') == uri), None)
        if k is None: A['images'].append({'uri': uri}); A['textures'].append({'source': len(A['images']) - 1, 'sampler': 0}); k = len(A['textures']) - 1
        return k

    def material(N, i):
        m = json.loads(json.dumps(N['materials'][i])); p = m['pbrMetallicRoughness']
        for t in (p.get('baseColorTexture'), p.get('metallicRoughnessTexture'), m.get('normalTexture')):
            if t: t['index'] = obraz(N, t['index'])
        k = next((k for k, x in enumerate(A['materials']) if x['name'] == m['name']), None)
        if k is None: A['materials'].append(m); return len(A['materials']) - 1
        A['materials'][k] = m; return k

    nazwy = {p['extras']['nazwa'] for j, _ in N for p in j['meshes'][0]['primitives']}; stare = [p for p in A['meshes'][0]['primitives'] if p['extras']['nazwa'] in SCENA and p['extras']['nazwa'] not in nazwy]; wy = []; przyciete = 0
    for j, b, lista in ((A, binA, stare), *((j, b, j['meshes'][0]['primitives']) for j, b in N)):
        for p in lista:
            wy.append(dict(p, attributes={k: przenies(j, b, i) for k, i in p['attributes'].items()}, indices=przenies(j, b, p['indices']), material=p['material'] if j is A else material(j, p['material'])))
            I = przytnij(j, b, p) if j is A else None
            if I is not None: a, v = akc[-1], wid[-1]; dane = I.tobytes(); bin_[v['byteOffset']:] = dane; a['count'], v['byteLength'] = I.size, len(dane); przyciete += 1
    brak = sorted(set(SCENA) - {p['extras']['nazwa'] for p in wy})
    if brak: sys.exit(f"{kat}: bez światła {len(brak)} siatek ({', '.join(brak[:4])}…); dopisz ich strefy")
    print(f"{kat}: {len(A['meshes'][0]['primitives'])} → {len(wy)} siatek, przyciętych {przyciete}")
    A['meshes'][0]['primitives'] = wy; A['accessors'], A['bufferViews'] = akc, wid; A['buffers'][0]['byteLength'] = len(bin_)
    open(sciezka('scene.bin.nowy'), 'wb').write(bin_); json.dump(A, open(sciezka('scene.gltf.nowy'), 'w'), separators=(',', ':'))
    for n in ('scene.bin', 'scene.gltf'): os.replace(sciezka(n + '.nowy'), sciezka(n))
