// Paczka do przeglądarki: z wyniku bake'u robi scene.glb i stacja.glb (atrybuty skwantowane + meshopt, tekstury WebP)
// i bezstratne WebP z lightmap, do tego warianty światła z podkatalogów (narzedzia/warianty.sh): lightmapy, sondy, niebo
// i irradiancja wierzchołków w kolejności scen (irr.bin, irr-stacja.bin, RGB9E5). Użycie: node narzedzia/spakuj.mjs [build/bake/dom] [build/bake/paczka]
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { Logger, NodeIO, PropertyType } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression, EXTTextureWebP } from '@gltf-transform/extensions';
import { cloneDocument, prune, quantize, reorder } from '@gltf-transform/functions';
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
const WARIANTY = ['rano', 'dzien', 'wieczor', 'zlota', 'kuchnia', 'pokoj'].filter((w) => fs.existsSync(path.join(src, w, 'bake.json')));
const wierzcholkowe = doc.getRoot().listMeshes().flatMap((m) => m.listPrimitives()).filter((p) => p.getAttribute('_IRR'));
const bufor = doc.getRoot().listBuffers()[0];
function rgb9e5(v) {
  const wy = new Uint32Array(v.length / 3);
  for (let i = 0; i < wy.length; i++) {
    const [r, g, b] = [v[i * 3], v[i * 3 + 1], v[i * 3 + 2]].map((x) => Math.min(Math.max(x, 0), 65408)), m = Math.max(r, g, b);
    if (m < 1e-5) continue;
    let e = Math.max(-16, Math.floor(Math.log2(m))) + 16;
    if (Math.round(m / 2 ** (e - 24)) > 511) e++;
    const s = 2 ** (e - 24);
    wy[i] = (Math.round(r / s) | (Math.round(g / s) << 9) | (Math.round(b / s) << 18) | (e << 27)) >>> 0;
  }
  return wy;
}
// Baker wygładza światło wierzchołków w każdej siatce osobno, więc na stykach siatek oziminy zostają proste krawędzie.
// Na pasie gruntu przy stacji i do 15 m od niego światło jest średnią ważoną odległością ze wszystkich siatek: zależy tylko
// od położenia, więc po obu stronach styku jest takie samo. Wierzchołki zakopane (czarne) nie biorą udziału.
const ozimina = wierzcholkowe.map((p, i) => [p, i]).filter(([p]) => /^(otoczenie|stacja_grunt\d+)_pole$/.test(p.getExtras().nazwa ?? '')).flatMap(([p, i]) => {
  const poz = p.getAttribute('POSITION').getArray(), irr = p.getAttribute('_IRR').getArray(), pas = p.getExtras().nazwa.startsWith('stacja');
  return Array.from({ length: poz.length / 3 }, (_, k) => ({ i, k: k * 3, x: poz[k * 3], z: poz[k * 3 + 2], pas, jasny: irr[k * 3 + 1] > 1e-3 })).filter((w) => w.jasny);
});
for (const w of ozimina) {
  const d = w.pas ? 0 : Math.min(...ozimina.filter((q) => q.pas).map((q) => Math.hypot(q.x - w.x, q.z - w.z)));
  const t = Math.min(Math.max((d - 3) / 12, 0), 1);
  w.udzial = 1 - t * t * (3 - 2 * t);
  if (w.udzial) w.sasiedzi = ozimina.map((q) => [q, Math.exp(-((q.x - w.x) ** 2 + (q.z - w.z) ** 2) / 72)]).filter(([, g]) => g > 1e-3);
}
function zszyj(irr) { // irr: tablice świateł w kolejności `wierzcholkowe`
  const nowe = ozimina.filter((w) => w.udzial).map((w) => {
    const suma = [0, 0, 0]; let waga = 0;
    for (const [q, g] of w.sasiedzi) { waga += g; for (let c = 0; c < 3; c++) suma[c] += irr[q.i][q.k + c] * g; }
    return [w, suma.map((v) => v / waga)];
  });
  for (const [w, v] of nowe) for (let c = 0; c < 3; c++) irr[w.i][w.k + c] += (v[c] - irr[w.i][w.k + c]) * w.udzial;
  return irr;
}
{
  const irr = zszyj(wierzcholkowe.map((p) => new Float32Array(p.getAttribute('_IRR').getArray())));
  wierzcholkowe.forEach((p, i) => p.getAttribute('_IRR').setArray(irr[i]));
}
// Irradiancja wariantów jedzie przez reorder jako dodatkowe atrybuty, żeby dostać tę samą kolejność wierzchołków
for (const w of WARIANTY) {
  const j = JSON.parse(fs.readFileSync(path.join(src, w, 'scene.gltf'), 'utf8')), bin = fs.readFileSync(path.join(src, w, 'scene.bin'));
  const zrodla = j.meshes.flatMap((m) => m.primitives).filter((p) => p.attributes._IRR !== undefined);
  if (zrodla.length !== wierzcholkowe.length) throw new Error(`${w}: inna scena niż w ${src}`);
  const irr = zszyj(zrodla.map((p, i) => {
    const a = j.accessors[p.attributes._IRR], b = j.bufferViews[a.bufferView], od = bin.byteOffset + (b.byteOffset ?? 0) + (a.byteOffset ?? 0);
    if (a.count !== wierzcholkowe[i].getAttribute('_IRR').getCount()) throw new Error(`${w}: inna liczba wierzchołków niż w ${src}`);
    return new Float32Array(bin.buffer.slice(od, od + a.count * 12));
  }));
  irr.forEach((v, i) => wierzcholkowe[i].setAttribute(`_W_${w.toUpperCase()}`, doc.createAccessor().setType('SCALAR').setArray(rgb9e5(v)).setBuffer(bufor)));
}
// Stacja jedzie osobno (stacja.glb), bo pobiera ją dopiero ?mode=full. Grunt pasa i las za torami zostają przy domu: zamykają pole.
const STACJA = /^stacja_(?!grunt|las)/;
const tylko = (d, bierz) => {
  for (const m of d.getRoot().listMeshes()) for (const p of m.listPrimitives()) if (!bierz(p.getExtras().nazwa ?? '')) p.dispose();
  return d.transform(prune({ keepAttributes: true, keepIndices: true, keepSolidTextures: true, keepExtras: true }));
};
const docStacja = cloneDocument(doc).setLogger(doc.getLogger());
await tylko(doc, (n) => !STACJA.test(n));
await tylko(docStacja, (n) => STACJA.test(n));
// Materiały wspólne z domem (kora, gałęzie, liście) mają w pliku stacji samą nazwę; web/main.js podstawia te z domu
const wspolne = new Set(doc.getRoot().listMaterials().map((m) => m.getName()));
for (const m of docStacja.getRoot().listMaterials()) if (wspolne.has(m.getName())) m.setBaseColorTexture(null).setNormalTexture(null).setMetallicRoughnessTexture(null).setOcclusionTexture(null).setEmissiveTexture(null);
await docStacja.transform(prune({ propertyTypes: [PropertyType.TEXTURE], keepSolidTextures: true }));

const pliki = {};
for (const n of fs.readdirSync(out).filter((n) => /^(scene|stacja)\.glb(\.\d+)?$/.test(n))) fs.rmSync(path.join(out, n));
for (const [nazwa, d, plikIrr] of [['scene', doc, 'irr.bin'], ['stacja', docStacja, 'irr-stacja.bin']]) {
  const prymitywy = d.getRoot().listMeshes().flatMap((m) => m.listPrimitives()), zIrr = prymitywy.filter((p) => p.getAttribute('_IRR'));
  if (!prymitywy.length) continue;
  const uzyte = (n) => new Set(prymitywy.map((p) => p.getAttribute(n)).filter(Boolean));
  for (const a of uzyte('_IRR')) {
    const v = new Float32Array(a.getArray()), bity = new Uint32Array(v.buffer);
    for (let i = 0; i < v.length; i++) bity[i] = (bity[i] + 0x4000) & 0xffff8000;
    a.setArray(v);
  }
  for (const a of uzyte('POSITION')) a.setArray(Float32Array.from(a.getArray(), (x) => Math.round(x * 16384) / 16384));
  await d.transform(reorder({ encoder: MeshoptEncoder, target: 'size' }));
  for (const w of WARIANTY) {
    const n = `_W_${w.toUpperCase()}`;
    fs.mkdirSync(path.join(out, w), { recursive: true });
    fs.writeFileSync(path.join(out, w, plikIrr), Buffer.concat(zIrr.map((p) => Buffer.from(new Uint32Array(p.getAttribute(n).getArray()).buffer))));
    for (const p of zIrr) { const a = p.getAttribute(n); p.setAttribute(n, null); a.dispose(); }
  }
  await d.transform(quantize({ pattern: /^(NORMAL|TEXCOORD_\d)$/, quantizeNormal: 8, quantizeTexcoord: 16 }));
  d.createExtension(EXTTextureWebP).setRequired(true);
  for (const t of d.getRoot().listTextures()) {
    const we = path.join(tmp, t.getMimeType() === 'image/png' ? 'i.png' : 'i.jpg'), normalna = /normal/.test(t.getURI());
    fs.writeFileSync(we, t.getImage());
    t.setImage(webp(we, ['-q', normalna ? '80' : '88', '-alpha_q', '100', '-m', '4'])).setMimeType('image/webp').setURI('');
  }
  d.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
  // GitHub nie przyjmuje plików powyżej 100 MB: większy plik w częściach scene.glb, scene.glb.1…, składa je web/main.js
  const glb = await io.writeBinary(d), CZESC = 90e6;
  pliki[nazwa] = Math.ceil(glb.length / CZESC);
  for (let i = 0; i < pliki[nazwa]; i++) fs.writeFileSync(path.join(out, i ? `${nazwa}.glb.${i}` : `${nazwa}.glb`), glb.subarray(i * CZESC, (i + 1) * CZESC));
}

// Kierunek światła zmienia się wolniej niż samo światło: w wariantach wystarcza pół rozdzielczości
for (const w of ['', ...WARIANTY]) {
  const we = path.join(src, w), wy = path.join(out, w), meta = JSON.parse(fs.readFileSync(path.join(we, 'bake.json'), 'utf8'));
  const pol = w ? ['-resize', String(meta.width / 2), String(meta.height / 2)] : [];
  fs.writeFileSync(path.join(wy, 'lightmap-rgbm.webp'), webp(path.join(we, 'lightmap-rgbm.png'), ['-lossless', '-exact', '-z', '6']));
  fs.writeFileSync(path.join(wy, 'lightmap-dir.webp'), webp(path.join(we, 'lightmap-dir.png'), ['-lossless', '-exact', '-z', '6', ...pol]));
  for (const n of [meta.probes.file, meta.environment.file]) fs.copyFileSync(path.join(we, n), path.join(wy, n));
  for (const n of fs.readdirSync(we).filter((n) => /^(env-.*\.hdr|rooms\.json)$/.test(n))) fs.copyFileSync(path.join(we, n), path.join(wy, n));
  if (!w) {
    fs.writeFileSync(path.join(wy, 'lightmap-mask.webp'), webp(path.join(we, 'lightmap-mask.png'), ['-lossless', '-z', '6']));
    fs.copyFileSync(path.join(we, 'ruch.json'), path.join(wy, 'ruch.json'));
  }
  meta.lightmapRGBM.file = 'lightmap-rgbm.webp';
  Object.assign(meta, { paczka: true }, w ? {} : { warianty: WARIANTY, pliki });
  fs.writeFileSync(path.join(wy, 'bake.json'), JSON.stringify(meta, null, 1));
}
fs.rmSync(tmp, { recursive: true });
let suma = 0;
for (const n of fs.readdirSync(out, { recursive: true }).filter((n) => fs.statSync(path.join(out, n)).isFile())) { const s = fs.statSync(path.join(out, n)).size; suma += s; console.log(`${(s / 1e6).toFixed(1).padStart(7)} MB  ${n}`); }
console.log(`${(suma / 1e6).toFixed(1).padStart(7)} MB  razem`);
