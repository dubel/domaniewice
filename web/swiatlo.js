// Światło spaceru: pora dnia, pogoda i żarówki. Każdy wariant to osobny bake tej samej sceny (narzedzia/warianty.sh),
// a światło jest addytywne, więc stan sceny = suma wariantów × wzmocnienie. Sumę liczymy tylko przy zmianie stanu:
// lightmapy na GPU do jednej tekstury, wierzchołki, sondy i mapę otoczenia na CPU. Klatka kosztuje tyle co przy jednym bake'u.
import * as THREE from 'three';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { IZBY, MapyIzb, ZAROWKA, izby } from './izby.js';
import { loadProbeData, probeGrid, updateProbeGrid } from './probes.js';

export const PORY = ['rano', 'dzień', 'wieczór', 'złota godzina', 'noc'];
export const POGODY = ['pochmurno', 'słońce', 'deszcz', 'burza', 'mgła'];
export const pada = (pogoda) => pogoda === 'deszcz' || pogoda === 'burza';
export const LAMPY = ['kuchnia', 'pokoj'];
const SLONCE = { rano: 'rano', 'dzień': 'dzien', 'wieczór': 'wieczor', 'złota godzina': 'zlota' };
// Zabarwienie pochmurnego nieba o danej porze i osłabienie przez pogodę
const BARWA = { rano: [0.62, 0.60, 0.62], 'dzień': [1, 1, 1], 'wieczór': [0.36, 0.33, 0.35], 'złota godzina': [0.34, 0.27, 0.25], noc: [0.0050, 0.0065, 0.0090] };
const OSLABIENIE = { pochmurno: 1, 'słońce': 1.5, deszcz: 0.62, burza: 0.30, 'mgła': 0.85 }; // słońce tylko nocą: bezchmurna noc z księżycem
const LAMPA = [1.0, 1.02, 1.12]; // bake ma 0.30,0.18,0.08 (~2300 K); po części jak balans bieli aparatu
const MAKS = 3;

const wierzch = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
const probki = [...Array(MAKS).keys()];
const naglowek = ({ range, power = 1 }) => /* glsl */ `varying vec2 vUv;
  ${probki.map((i) => `uniform sampler2D e${i}, d${i}; uniform vec3 g${i};`).join('\n')}
  vec3 swiatlo(sampler2D t, vec3 g) { vec4 c = texture2D(t, vUv); return pow(c.rgb * c.a, vec3(${power.toFixed(1)})) * ${range.toFixed(1)} * g; }`;

const obraz = (() => {
  const loader = new THREE.ImageBitmapLoader().setOptions({ premultiplyAlpha: 'none', colorSpaceConversion: 'none', imageOrientation: 'none' });
  return async (url, filtr) => {
    const t = new THREE.Texture(await loader.loadAsync(url));
    Object.assign(t, { flipY: false, colorSpace: THREE.NoColorSpace, minFilter: filtr, magFilter: filtr, generateMipmaps: false, needsUpdate: true });
    return t;
  };
})();

// RGB9E5 (irradiancja wierzchołków w paczce)
function rozpakuj(dane) {
  const wy = new Float32Array(dane.length * 3);
  for (let i = 0; i < dane.length; i++) {
    const v = dane[i], s = 2 ** ((v >>> 27) - 24);
    wy[i * 3] = (v & 511) * s; wy[i * 3 + 1] = ((v >>> 9) & 511) * s; wy[i * 3 + 2] = ((v >>> 18) & 511) * s;
  }
  return wy;
}

// Surowy wynik bake'u: irradiancja siedzi w atrybucie _IRR własnej kopii sceny
async function irrSurowa(kat) {
  const [json, bin] = await Promise.all([fetch(`${kat}/scene.gltf`).then((r) => r.json()), fetch(`${kat}/scene.bin`).then((r) => r.arrayBuffer())]);
  const czesci = json.meshes.flatMap((m) => m.primitives).filter((p) => p.attributes._IRR !== undefined).map((p) => {
    const a = json.accessors[p.attributes._IRR], b = json.bufferViews[a.bufferView];
    return new Float32Array(bin, (b.byteOffset ?? 0) + (a.byteOffset ?? 0), a.count * 3);
  });
  const wy = new Float32Array(czesci.reduce((s, c) => s + c.length, 0));
  let o = 0;
  for (const c of czesci) { wy.set(c, o); o += c.length; }
  return wy;
}

export class Swiatlo {
  constructor(renderer, scene, katalog, meta) {
    Object.assign(this, { renderer, scene, katalog, meta, pora: 'dzień', pogoda: 'pochmurno', lampy: new Set(), warianty: new Map(), wierzcholki: [] });
    const { width: w, height: h } = meta;
    // 11-11-10 zamiast half-float: połowa pamięci i pasma, kwantyzacja niewidoczna po ekspozycji
    this.cel = new THREE.WebGLRenderTarget(w, h, { type: THREE.UnsignedInt101111Type, format: THREE.RGBFormat, internalFormat: 'R11F_G11F_B10F',
      depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
    this.celKierunek = new THREE.WebGLRenderTarget(w, h, { depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
    Object.assign(this.cel.texture, { channel: 1, colorSpace: THREE.LinearSRGBColorSpace });
    Object.assign(this.celKierunek.texture, { channel: 1, colorSpace: THREE.NoColorSpace });
    this.lightmap = this.cel.texture;
    this.kierunek = this.celKierunek.texture;
    const uniforms = Object.fromEntries(probki.flatMap((i) => [[`e${i}`, { value: null }], [`d${i}`, { value: null }], [`g${i}`, { value: new THREE.Vector3() }]]));
    this.suma = new FullScreenQuad(new THREE.ShaderMaterial({ uniforms, vertexShader: wierzch, depthTest: false, fragmentShader: /* glsl */ `${naglowek(meta.lightmapRGBM)}
      // Szum o wielkości kroku formatu 11-11-10 (6 i 5 bitów mantysy): bez niego gładkie ściany dostają barwne pasy
      void main() {
        vec3 s = ${probki.map((i) => `swiatlo(e${i}, g${i})`).join(' + ')};
        vec3 r = fract(sin(vec3(dot(gl_FragCoord.xy, vec2(12.9898, 78.233)), dot(gl_FragCoord.xy, vec2(39.346, 11.135)), dot(gl_FragCoord.xy, vec2(73.156, 52.235)))) * 43758.5453) - 0.5;
        gl_FragColor = vec4(s * (1.0 + r * vec3(1.0, 1.0, 2.0) / 90.0), 1.0);
      }` }));
    // Kierunek i człon półlambertowski ważone jasnością: dokładnie to, co dałby jeden bake z wszystkimi światłami
    this.sumaKierunku = new FullScreenQuad(new THREE.ShaderMaterial({ uniforms, vertexShader: wierzch, depthTest: false, blending: THREE.NoBlending, fragmentShader: /* glsl */ `${naglowek(meta.lightmapRGBM)}
      void main() {
        vec4 s = vec4(0.0); float w = 1e-9, k;
        ${probki.map((i) => `k = dot(swiatlo(e${i}, g${i}), vec3(0.2126, 0.7152, 0.0722)); s += k * texture2D(d${i}, vUv); w += k;`).join('\n')}
        gl_FragColor = s / w;
      }` }));
    this.pmrem = new THREE.PMREMGenerator(renderer);
    this.mapyIzb = new MapyIzb(renderer);
  }

  // sceny: [{ gltf, irr: plik irradiancji wariantów }]; siatki z _irr dostają własny bufor, do którego trafia suma wariantów
  async start(sceny) {
    // Próbny bake może nie mieć map izb: wtedy połysk wszędzie bierze mapę z podwórza
    this.pozycjeIzb = await fetch(`${this.katalog}/rooms.json`).then((r) => (r.ok ? r.json() : null));
    if (this.pozycjeIzb) this.mapyIzb.wlacz(this.pozycjeIzb);
    this.plikiIrr = sceny.map((s) => s.irr);
    const siatki = sceny.flatMap(({ gltf }) => {
      const l = [], klucz = (o) => { const a = gltf.parser.associations.get(o); return a.meshes * 1e4 + (a.primitives ?? 0); };
      gltf.scene.traverse((o) => { if (o.geometry?.attributes._irr) l.push(o); });
      return l.sort((a, b) => klucz(a) - klucz(b));
    });
    const ile = siatki.reduce((s, o) => s + o.geometry.attributes._irr.count, 0), baza = new Float32Array(ile * 3);
    let poz = 0;
    for (const o of siatki) {
      const a = o.geometry.attributes._irr, wy = new THREE.BufferAttribute(new Float32Array(a.count * 3), 3).setUsage(THREE.DynamicDrawUsage);
      for (let i = 0; i < a.count; i++) { baza[poz + i * 3] = a.getX(i); baza[poz + i * 3 + 1] = a.getY(i); baza[poz + i * 3 + 2] = a.getZ(i); }
      o.geometry.setAttribute('_irr', wy);
      this.wierzcholki.push([wy, poz, o.geometry.userData.nazwa ?? '']);
      poz += a.count * 3;
    }
    this.warianty.set('chmury', await this.wczytaj('chmury', baza));
    this.sondy = probeGrid(this.meta.probes);
  }

  async wczytaj(nazwa, irr = null) {
    const kat = nazwa === 'chmury' ? this.katalog : `${this.katalog}/${nazwa}`, p = this.meta.paczka, roz = p ? 'webp' : 'png', niebo = !LAMPY.includes(nazwa);
    const hdr = (plik) => new HDRLoader().setDataType(THREE.FloatType).loadAsync(`${kat}/${plik}`);
    const [meta, e, d, sondy, env, irrW, ...envIzb] = await Promise.all([
      fetch(`${kat}/bake.json`).then((r) => r.json()),
      obraz(`${kat}/lightmap-rgbm.${roz}`, THREE.NearestFilter), obraz(`${kat}/lightmap-dir.${roz}`, THREE.LinearFilter),
      loadProbeData(kat, this.meta.probes), niebo ? hdr(this.meta.environment.file) : null,
      irr ?? (p ? Promise.all(this.plikiIrr.map((n) => fetch(`${kat}/${n}`).then((r) => r.blob()))).then((l) => new Blob(l).arrayBuffer()).then((b) => rozpakuj(new Uint32Array(b))) : irrSurowa(kat)),
      ...(this.pozycjeIzb ? IZBY.map((n) => hdr(`env-${n}.hdr`)) : []),
    ]);
    return { meta, e, d, sondy, env, envIzb, irr: irrW };
  }

  // Suma map otoczenia [[mapa, wzmocnienie rgb], ...] rozmyta na stopnie szorstkości
  rozmyta(mapy) {
    const [[{ image: { data: { length }, width, height }, flipY }]] = mapy, env = new Float32Array(length).fill(1);
    for (let i = 0; i < length; i += 4) for (let k = 0; k < 3; k++) { env[i + k] = 0; for (const [m, g] of mapy) env[i + k] += m.image.data[i + k] * g[k]; }
    const tex = new THREE.DataTexture(env, width, height, THREE.RGBAFormat, THREE.FloatType, THREE.EquirectangularReflectionMapping,
      THREE.ClampToEdgeWrapping, THREE.ClampToEdgeWrapping, THREE.LinearFilter, THREE.LinearFilter);
    Object.assign(tex, { flipY, needsUpdate: true });
    const wy = this.pmrem.fromEquirectangular(tex);
    tex.dispose();
    return wy;
  }

  // [wariant, wzmocnienie rgb] dla bieżącego stanu
  skladniki() {
    const s = SLONCE[this.pora], sloneczny = this.pogoda === 'słońce' && s;
    const l = sloneczny ? [[s, [1, 1, 1]]] : [['chmury', BARWA[this.pora].map((v) => v * OSLABIENIE[this.pogoda])]];
    for (const n of this.lampy) l.push([n, LAMPA]);
    return l;
  }

  async ustaw(zmiany = {}) {
    Object.assign(this, zmiany);
    const bieg = this.bieg = (this.bieg ?? 0) + 1, skladniki = this.skladniki();
    await Promise.all(skladniki.map(async ([n]) => {
      if (!this.warianty.has(n)) this.warianty.set(n, this.wczytaj(n).catch((e) => { this.warianty.delete(n); throw e; }));
      this.warianty.set(n, await this.warianty.get(n));
    }));
    if (bieg !== this.bieg) return; // w międzyczasie wybrano inny stan
    const w = skladniki.map(([n, g]) => ({ ...this.warianty.get(n), g }));

    const u = this.suma.material.uniforms, stary = this.renderer.getRenderTarget();
    probki.forEach((i) => {
      u[`e${i}`].value = (w[i] ?? w[0]).e;
      u[`d${i}`].value = (w[i] ?? w[0]).d;
      u[`g${i}`].value.set(...(w[i]?.g ?? [0, 0, 0]));
    });
    this.renderer.setRenderTarget(this.cel);
    this.suma.render(this.renderer);
    this.renderer.setRenderTarget(this.celKierunek);
    this.sumaKierunku.render(this.renderer);
    this.renderer.setRenderTarget(stary);

    for (const [a, poz] of this.wierzcholki) {
      const wy = a.array;
      wy.fill(0);
      for (const { irr, g } of w) for (let i = 0; i < wy.length; i += 3) { wy[i] += irr[poz + i] * g[0]; wy[i + 1] += irr[poz + i + 1] * g[1]; wy[i + 2] += irr[poz + i + 2] * g[2]; }
      a.needsUpdate = true;
    }
    if (this.odslonZ) { // grunt spod ukrytych brył: ich wypalony cień podciągnięty do światła otwartego pola (górny kwartyl)
      const grunt = this.wierzcholki.filter(([, , nazwa]) => this.odslonZ.test(nazwa)).map(([a]) => a.array);
      for (let k = 0; k < 3; k++) {
        const v = grunt.flatMap((a) => Array.from({ length: a.length / 3 }, (_, i) => a[i * 3 + k])).sort((a, b) => a - b), pole = v[Math.floor(v.length * 0.75)];
        for (const a of grunt) for (let i = k; i < a.length; i += 3) a[i] = Math.max(a[i], pole);
      }
    }
    updateProbeGrid(this.sondy, w.map(({ sondy, g }) => [sondy, g]));

    const [niebo] = w;
    this.otoczenie?.dispose();
    this.otoczenie = this.rozmyta([[niebo.env, niebo.g]]);
    this.scene.environment = this.otoczenie.texture;
    if (this.pozycjeIzb) IZBY.forEach((_, i) => {
      const mapa = this.rozmyta(w.map(({ envIzb, g }) => [envIzb[i], g]));
      this.mapyIzb.wstaw(i, mapa);
      mapa.dispose();
    });
    LAMPY.forEach((n, i) => izby.zarowkaMoc.value[i].fromArray(this.lampy.has(n) ? ZAROWKA.map((v, k) => v * LAMPA[k]) : [0, 0, 0]));

    const mnoz = (v) => new THREE.Color(v[0] * niebo.g[0], v[1] * niebo.g[1], v[2] * niebo.g[2]), m = niebo.meta;
    this.niebo = { zenit: mnoz(m.skyZenith), horyzont: mnoz(m.skyHorizon), slonce: this.pogoda === 'słońce' && this.pora !== 'noc' ? m : null };
    // Na GPU zostaje bieżące niebo i żarówki; reszta wróci z pamięci przeglądarki
    for (const [n, v] of this.warianty) if (!LAMPY.includes(n) && !skladniki.some(([k]) => k === n)) { v.e?.dispose(); v.d?.dispose(); }
    this.poZmianie?.();
  }
}
