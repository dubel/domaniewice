"""Wagon kryty i semafor świetlny (Sketchfab, CC BY, docs/CREDITS.md) w lekkiej postaci dla blender/stacja.py.

build/modele/{old_box_wagon,railway_light_signals}.glb -> build/modele/{st_wagon,st_semafor}.npz, build/tekstury/st_wagon_*, st_semafor_kolor
Wagon: środek na główce szyny, długość w osi X. Semafor: jeden z dwóch, stopa w zerze, kolory materiałów w teksturze z próbkami.
narzedzia/lim.sh blender -b --factory-startup --python narzedzia/stacja_modele.py"""
import os

import bpy
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); TEX = ROOT + '/build/tekstury/'


def wczytaj(plik):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f'{ROOT}/build/modele/{plik}.glb'); s = [o for o in bpy.data.objects if o.type == 'MESH']
    for o in s: M = o.matrix_world.copy(); o.parent = None; o.data = o.data.copy(); o.data.transform(M); o.matrix_world.identity()
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in s]; bpy.context.view_layer.objects.active = s[0]
    if len(s) > 1: bpy.ops.object.join()
    return bpy.context.view_layer.objects.active


def tablice(ob):
    me = ob.data; me.calc_loop_triangles(); n = len(me.loop_triangles); L = np.empty(n * 3, int); me.loop_triangles.foreach_get('loops', L); W = np.empty(n * 3, int); me.loop_triangles.foreach_get('vertices', W); V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3)[W]
    N = np.empty(len(me.loops) * 3); me.corner_normals.foreach_get('vector', N); N = N.reshape(-1, 3)[L]; U = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', U); U = U.reshape(-1, 2)[L] if me.uv_layers else np.zeros((n * 3, 2)); m = np.empty(n, int); me.loop_triangles.foreach_get('material_index', m)
    return V, N, U, m


def zapisz(nazwa, V, N, U):
    K = np.round(np.concatenate([V, N * .2, U], 1) * 4096).astype(int); _, i, j = np.unique(K, axis=0, return_index=True, return_inverse=True); F = j.reshape(-1, 3); np.savez(f'{ROOT}/build/modele/{nazwa}.npz', korpus_V=V[i], korpus_N=N[i], korpus_U=U[i], korpus_F=F); print('MODEL', nazwa, len(F), V.min(0).round(2), V.max(0).round(2))


def odchudz(ob, ile):
    m = ob.modifiers.new('d', 'DECIMATE'); ob.data.calc_loop_triangles(); m.ratio = min(1, ile / len(ob.data.loop_triangles)); bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier='d')


def obraz(im, nazwa, bok): im.scale(bok, bok); im.filepath_raw = TEX + nazwa; im.file_format = 'JPEG'; bpy.context.scene.render.image_settings.quality = 92; im.save(quality=92)


ob = wczytaj('old_box_wagon'); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=2e-6); bpy.ops.object.mode_set(mode='OBJECT'); odchudz(ob, 14000)
V, N, U, _ = tablice(ob); s = 10.6 / np.ptp(V[:, 0]); lo, hi = V.min(0), V.max(0); zapisz('st_wagon', (V - ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2])) * s, N, U)
for im in bpy.data.images: print('OBRAZ', im.name, tuple(im.size), im.colorspace_settings.name)
b = ob.data.materials[0].node_tree.nodes['Principled BSDF']


def zrodlo(gn):      # obraz podłączony (także przez węzły pośrednie) do gniazda
    q = [gn]
    while q:
        g = q.pop()
        for l in g.links:
            if l.from_node.type == 'TEX_IMAGE': return l.from_node.image
            q += list(l.from_node.inputs)


for g, n in (('Base Color', 'kolor'), ('Roughness', 'mr'), ('Normal', 'normal')):
    im = zrodlo(b.inputs[g])
    if im: obraz(im, f'st_wagon_{n}.jpg', 1024)

ob = wczytaj('railway_light_signals'); odchudz(ob, 16000); V, N, U, m = tablice(ob); kol = []
for x in ob.data.materials: c = x.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value; kol.append(tuple(c)[:3]); print('MAT', x.name, [round(v, 3) for v in c])
k = V[:, 0].reshape(-1, 3).mean(1) > (V[:, 0].min() + V[:, 0].max()) / 2; kk = np.repeat(k, 3); n = len(kol); U = np.stack([(np.repeat(m, 3) + .5) / n, np.full(len(V), .5)], 1); V, N, U = V[kk], N[kk], U[kk]; stopa = V[V[:, 2] < .3].mean(0); zapisz('st_semafor', V - (*stopa[:2], 0), N, U)
px = np.ones((16, 16 * n, 4), np.float32)
for i, c in enumerate(kol): px[:, i * 16:i * 16 + 16, :3] = np.where(np.array(c) <= .0031308, np.array(c) * 12.92, 1.055 * np.array(c) ** (1 / 2.4) - .055)
im = bpy.data.images.new('p', 16 * n, 16); im.pixels.foreach_set(px.ravel()); im.filepath_raw = TEX + 'st_semafor_kolor.png'; im.file_format = 'PNG'; im.save()
