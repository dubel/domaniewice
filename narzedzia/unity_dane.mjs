// Dane dla wersji Unity (build/unity): spis siatek i materiałów sceny (scena.json, przesunięcia w scene.bin), skrzydeł i próbek dźwięku (ruch.json, dzwieki.json) i światło (swiatlo/): z surowego bake'u światło wierzchołków każdego wariantu w kolejności scene.gltf (irr.bin, RGB9E5),
// a z przeglądarki rozmyte mapy odbić (odbicia.bin: 4 mapy sześcienne kuchnia, pokój, sień, dwór × poziomy × 6 ścian, RGB9E5) i tablica DFG,
// żeby połysk był co do wzoru taki sam jak na stronie. Dalej bierze je Domaniewice.Import w Unity.
// Użycie: node narzedzia/unity_dane.mjs   (po pełnym bake'u i npm run -s paczka)
import fs from 'node:fs';
import path from 'node:path';
import { getDFGLUT } from '../node_modules/three/src/renderers/shaders/DFGLUTData.js';
import { openViewer } from './shot.mjs';
import { WARIANTY, rgb9e5, zszywacz } from './swiatlo_wierzcholkow.mjs';

// Prywatny bake z pełną okolicą (docs/POTOK.md) ma pierwszeństwo przed tym, z którego powstaje strona
const src = fs.existsSync('build/okolica/bake/scene.gltf') ? 'build/okolica/bake' : 'build/bake/dom', out = 'build/unity/swiatlo';
const zapisz = (plik, t) => { fs.mkdirSync(path.dirname(plik), { recursive: true }); fs.writeFileSync(plik, Buffer.from(t.buffer, t.byteOffset, t.byteLength)); };
zapisz(`${out}/dfg.bin`, getDFGLUT().image.data);

// Spis dla JsonUtility w Unity: płaskie pola, -1 = brak. Indeksy są uint32, reszta float32.
{
  const j = JSON.parse(fs.readFileSync(`${src}/scene.gltf`, 'utf8')), od = (i) => (i === undefined ? -1 : (j.bufferViews[j.accessors[i].bufferView].byteOffset ?? 0) + (j.accessors[i].byteOffset ?? 0));
  const plik = (t) => (t ? path.resolve(src, decodeURIComponent(j.images[j.textures[t.index].source].uri)) : ''), baza = path.resolve('build/tekstury');
  let irr = 0;
  const siatki = j.meshes.flatMap((m) => m.primitives).map((p) => {
    const { POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1, _IRR } = p.attributes, wierzcholkow = j.accessors[POSITION].count;
    const wy = { nazwa: p.extras?.nazwa ?? '', material: p.material, wierzcholkow, indeksow: j.accessors[p.indices].count, poz: od(POSITION), nor: od(NORMAL), uv: od(TEXCOORD_0), uv1: od(TEXCOORD_1), irr: _IRR === undefined ? -1 : irr, indeksy: od(p.indices) };
    if (_IRR !== undefined) irr += wierzcholkow;
    return wy;
  });
  const materialy = j.materials.map((m) => {
    const b = m.pbrMetallicRoughness ?? {}, wzgl = (t) => (t ? path.relative(baza, plik(t)) : '');
    return { nazwa: m.name, kolor: b.baseColorFactor ?? [1, 1, 1, 1], metal: b.metallicFactor ?? 1, szorstkosc: b.roughnessFactor ?? 1, mapa: wzgl(b.baseColorTexture), mr: wzgl(b.metallicRoughnessTexture),
      normalna: wzgl(m.normalTexture), sila: m.normalTexture?.scale ?? 1, maska: m.alphaMode === 'MASK', prog: m.alphaCutoff ?? 0.5, dwustronny: !!m.doubleSided };
  });
  fs.mkdirSync(out, { recursive: true });
  fs.writeFileSync('build/unity/scena.json', JSON.stringify({ irr, siatki, materialy }));
}

// Skrzydła i próbki dźwięku: JsonUtility nie czyta tablicy na wierzchu, słownika ani tablicy w tablicy
fs.writeFileSync('build/unity/ruch.json', JSON.stringify({ lista: JSON.parse(fs.readFileSync(`${src}/ruch.json`, 'utf8')).map((r) => (r.fajerki ? { ...r, fajerki: r.fajerki.flat() } : r)) }));
const indeks = JSON.parse(fs.readFileSync('build/dzwieki/indeks.json', 'utf8'));
fs.writeFileSync('build/unity/dzwieki.json', JSON.stringify({ probki: Object.entries(indeks).flatMap(([plik, spis]) => Object.entries(spis).flatMap(([nazwa, l]) => l.map(([od, ile]) => ({ nazwa, plik, od, ile })))) }));

function czesci(kat, atrybuty) {
  const j = JSON.parse(fs.readFileSync(path.join(kat, 'scene.gltf'), 'utf8')), bin = fs.readFileSync(path.join(kat, 'scene.bin'));
  return j.meshes.flatMap((m) => m.primitives).filter((p) => p.attributes._IRR !== undefined).map((p) => Object.fromEntries([['nazwa', p.extras?.nazwa ?? ''],
    ...Object.entries(atrybuty).map(([n, a]) => {
      const acc = j.accessors[p.attributes[a]], od = bin.byteOffset + (j.bufferViews[acc.bufferView].byteOffset ?? 0) + (acc.byteOffset ?? 0);
      return [n, new Float32Array(bin.buffer.slice(od, od + acc.count * 12))];
    })]));
}
const baza = czesci(src, { poz: 'POSITION', irr: '_IRR' }), zszyj = zszywacz(baza);
const { browser, page } = await openViewer('bake=../build/bake/paczka&hud=0&start=0', { width: 320, height: 180 });
for (const w of ['chmury', ...WARIANTY]) {
  const kat = w === 'chmury' ? src : path.join(src, w), irr = zszyj((w === 'chmury' ? baza : czesci(kat, { irr: '_IRR' })).map((c) => c.irr));
  zapisz(`${out}/${w}/irr.bin`, Buffer.concat(irr.map((v) => Buffer.from(rgb9e5(v).buffer))));
  for (const n of ['bake.json', 'probes.bin']) fs.copyFileSync(path.join(kat, n), `${out}/${w}/${n}`);
  const mapy = await page.evaluate(async (w) => {
    const { THREE, renderer, swiatlo } = window.__view, d = await swiatlo.wczytaj(w), wy = [];
    const m = new THREE.ShaderMaterial({ uniforms: { mapa: { value: null }, lod: { value: 0 }, n: { value: 1 }, sciana: { value: 0 } }, depthTest: false, blending: THREE.NoBlending,
      vertexShader: 'void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }',
      fragmentShader: `uniform samplerCube mapa; uniform float lod, n; uniform int sciana;
        void main() { vec2 s = gl_FragCoord.xy / n * 2.0 - 1.0; // układ ścian jak w pamięci mapy sześciennej (Vulkan, D3D, GL)
          vec3 k = sciana == 0 ? vec3(1.0, -s.y, -s.x) : sciana == 1 ? vec3(-1.0, -s.y, s.x) : sciana == 2 ? vec3(s.x, 1.0, s.y)
            : sciana == 3 ? vec3(s.x, -1.0, -s.y) : sciana == 4 ? vec3(s.x, -s.y, 1.0) : vec3(-s.x, -s.y, -1.0);
          gl_FragColor = vec4(textureLod(mapa, normalize(k), lod).rgb, 1.0); }` });
    const sc = new THREE.Scene().add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), m)), kam = new THREE.Camera();
    for (const mapa of [...d.envIzb, d.env]) {
      if (!mapa) { wy.push(null); continue; }
      const r = swiatlo.rozmyta([[mapa, [1, 1, 1]]]), poziomy = r.texture.mipmaps.length, bok = r.width, dane = [];
      m.uniforms.mapa.value = r.texture;
      for (let l = 0; l < poziomy; l++) {
        const n = bok >> l, cel = new THREE.WebGLRenderTarget(n, n, { type: THREE.FloatType, depthBuffer: false });
        for (let f = 0; f < 6; f++) {
          m.uniforms.lod.value = l; m.uniforms.n.value = n; m.uniforms.sciana.value = f;
          renderer.setRenderTarget(cel); renderer.render(sc, kam);
          const px = new Float32Array(n * n * 4); renderer.readRenderTargetPixels(cel, 0, 0, n, n, px);
          const b = new Uint8Array(px.buffer); let s = ''; for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode(...b.subarray(i, i + 0x8000));
          dane.push(btoa(s));
        }
        cel.dispose();
      }
      renderer.setRenderTarget(null); r.dispose();
      wy.push({ bok, poziomy, dane });
    }
    return wy;
  }, w);
  const wzor = mapy[0], ile = Array.from({ length: wzor.poziomy }, (_, l) => 6 * (wzor.bok >> l) ** 2).reduce((a, b) => a + b, 0), wy = new Uint32Array(ile * 4);
  mapy.forEach((mapa, i) => {
    let o = i * ile;
    for (const d of mapa?.dane ?? []) {
      const b = Buffer.from(d, 'base64'), f = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)), rgb = new Float32Array(f.length / 4 * 3);
      for (let k = 0; k < f.length / 4; k++) for (let c = 0; c < 3; c++) rgb[k * 3 + c] = f[k * 4 + c];
      const p = rgb9e5(rgb); wy.set(p, o); o += p.length;
    }
  });
  zapisz(`${out}/${w}/odbicia.bin`, wy);
  console.log(w, 'odbicia', wzor.bok, 'poziomów', wzor.poziomy, 'dwór', !!mapy[3]);
}
fs.copyFileSync(`${src}/rooms.json`, `${out}/rooms.json`);
await browser.close();
