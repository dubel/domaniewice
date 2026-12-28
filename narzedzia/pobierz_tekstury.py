"""Pobiera tekstury CC0 z Poly Haven (2K JPG: kolor, normalne GL, szorstkość) do build/tekstury_src/<id>/.
Lista i przeznaczenie: TEKSTURY niżej; licencja CC0 (docs/CREDITS.md)."""
import json, os, sys, urllib.request
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
OUT = os.path.join(ROOT, 'build', 'tekstury_src')
TEKSTURY = {
    'gravel_stones': 'tłuczeń stacji', 'asphalt_02': 'perony stacji', 'hexagonal_concrete_paving': 'plac za stacją (trelinka)',
    'weathered_plank_siding': 'deski zewnętrzne (poziome)', 'weathered_planks': 'deski szczytu, wariant',
    'weathered_brown_planks': 'deski zewnętrzne, wariant', 'wood_peeling_paint_weathered': 'łuszcząca się biała farba (opaski, ramy)',
    'weathered_peeling_timber': 'podwalina, belki', 'bitumen': 'papa', 'moss_wood': 'deski przybudówki z mchem',
    'green_rough_planks': 'deski przybudówki', 'blue_painted_planks': 'turkusowe deski sieni, drzwi', 'brick_4': 'komin',
    'stone_wall': 'kamienie pod podwaliną', 'grass_path_2': 'trawa', 'sparse_grass': 'trawa rzadka',
    'forest_ground_06': 'ziemia pod drzewami', 'dirt_floor': 'ziemia pod ścianą', 'worn_concrete_floor': 'podjazd',
    'wood_floor_worn': 'podłoga pokoju', 'raw_wooden_floor_01': 'podłoga kuchni i sieni', 'white_plaster_rough_01': 'sufit',
    'tree_bark_03': 'kora', 'decrepit_wallpaper': 'zużycie tapet (maska)', 'dirty_carpet': 'chodnik (struktura)',
    'roof_planks': 'deski okapu', 'mossy_brick': 'komin z mchem (wariant)',
}
UA = {'User-Agent': 'texture-fetch/1.0'}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA)).read()


MAPS = {'Diffuse': 'kolor', 'nor_gl': 'normal', 'Rough': 'szorstkosc'}
for tid in (sys.argv[1:] or TEKSTURY):
    d = os.path.join(OUT, tid); os.makedirs(d, exist_ok=True)
    files = json.loads(get(f'https://api.polyhaven.com/files/{tid}'))
    for m, nm in MAPS.items():
        p = os.path.join(d, nm + '.jpg')
        if os.path.exists(p): continue
        try:
            url = files[m]['2k']['jpg']['url']
        except KeyError:
            print('brak', tid, m); continue
        open(p, 'wb').write(get(url))
    print('ok', tid)
