// Paczka do przeglądarki: z wyniku bake'u robi jeden scene.glb (atrybuty skwantowane + meshopt, tekstury WebP)
// i bezstratne WebP z lightmap. Użycie: node narzedzia/spakuj.mjs [build/bake/dom] [build/bake/paczka]
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { Logger, NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression, EXTTextureWebP } from '@gltf-transform/extensions';
import { quantize, reorder } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';

const [src = 'build/bake/dom', out = 'build/bake/paczka'] = process.argv.slice(2);
fs.mkdirSync(out, { recursive: true });
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'spakuj-'));
const webp = (we, opcje) => {
  const wy = path.join(tmp, 'o.webp');
  execFileSync('cwebp', ['-quiet', '-mt', ...opcje, we, '-o', wy]);
  return fs.readFileSync(wy);
};

await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
// czytanie po zasobach, bo tekstury leżą poza katalogiem bake'u (../../tekstury)
const json = JSON.parse(fs.readFileSync(path.join(src, 'scene.gltf'), 'utf8'));
const resources = {};
for (const u of [...json.buffers, ...(json.images ?? [])]) if (u.uri) resources[u.uri] = new Uint8Array(fs.readFileSync(path.join(src, decodeURIComponent(u.uri))));
const doc = (await io.readJSON({ json, resources })).setLogger(new Logger(Logger.Verbosity.ERROR));

// Zera na końcu mantysy znikają w kompresji: irradiancja do 8 bitów mantysy (błąd < 0,4%), pozycje do wspólnego
// rastra 1/16384 m. Zwykła kwantyzacja daje każdej siatce własny raster, a wtedy kafle przenikają się ze ścianą.
const uzyte = (nazwa) => new Set(doc.getRoot().listMeshes().flatMap((m) => m.listPrimitives().map((p) => p.getAttribute(nazwa))).filter(Boolean));
for (const a of uzyte('_IRR')) {
  const v = new Float32Array(a.getArray()), bity = new Uint32Array(v.buffer);
  for (let i = 0; i < v.length; i++) bity[i] = (bity[i] + 0x4000) & 0xffff8000;
  a.setArray(v);
}
for (const a of uzyte('POSITION')) a.setArray(Float32Array.from(a.getArray(), (x) => Math.round(x * 16384) / 16384));
await doc.transform(
  reorder({ encoder: MeshoptEncoder, target: 'size' }),
  quantize({ pattern: /^(NORMAL|TEXCOORD_\d)$/, quantizeNormal: 8, quantizeTexcoord: 16 }),
);
doc.createExtension(EXTTextureWebP).setRequired(true);
for (const t of doc.getRoot().listTextures()) {
  const we = path.join(tmp, t.getMimeType() === 'image/png' ? 'i.png' : 'i.jpg'), normalna = /normal/.test(t.getURI());
  fs.writeFileSync(we, t.getImage());
  t.setImage(webp(we, ['-q', normalna ? '80' : '88', '-alpha_q', '100', '-m', '4'])).setMimeType('image/webp').setURI('');
}
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
await io.write(path.join(out, 'scene.glb'), doc);

const meta = JSON.parse(fs.readFileSync(path.join(src, 'bake.json'), 'utf8'));
for (const n of ['lightmap-rgbm', 'lightmap-dir', 'lightmap-mask']) {
  if (fs.existsSync(path.join(src, `${n}.png`))) fs.writeFileSync(path.join(out, `${n}.webp`), webp(path.join(src, `${n}.png`), ['-lossless', '-exact', '-z', '6']));
}
for (const n of [meta.probes?.file, meta.environment?.file]) if (n) fs.copyFileSync(path.join(src, n), path.join(out, n));
meta.lightmapRGBM.file = 'lightmap-rgbm.webp';
meta.paczka = true;
fs.writeFileSync(path.join(out, 'bake.json'), JSON.stringify(meta, null, 1));
fs.rmSync(tmp, { recursive: true });
let suma = 0;
for (const n of fs.readdirSync(out)) { const s = fs.statSync(path.join(out, n)).size; suma += s; console.log(`${(s / 1e6).toFixed(1).padStart(7)} MB  ${n}`); }
console.log(`${(suma / 1e6).toFixed(1).padStart(7)} MB  razem`);
