// Spacer po domu z wypalonym GI (wynik gi-bakera): lightmapa kierunkowa (niebo + odbicia), sondy dla
// materiałów dwustronnych (szyby), mapa otoczenia z okluzją speculara, bufor HDR z auto-ekspozycją, AgX.
// Bez słońca na żywo (pochmurny dzień: całe światło jest w bake'u), bez efektów z gi-baker/asylum
// (kule testowe, latarka, kurz, mokra posadzka, smugi).
//
// Parametry URL:
//   bake=<katalog względem web/>   wynik bake'u (domyślnie ../build/bake/paczka)
//   cam=x,y,z,tx,ty,tz              kamera w osiach three (+X wschód, +Y góra, -Z północ); bez tego start na podjeździe
//   fov=<stopnie>                   pionowy kąt widzenia (domyślnie 65)
//   hud=0|1                         bez napisów | z panelem technicznym (klawisz H)
//   ev=<przysłony>                  korekta auto-ekspozycji
//   adapt=0..1                      jak mocno ekspozycja nadąża za jasnością kadru (1 = w pełni;
//                                   domyślnie 1.08: percentyle jasności jak w kadrach, narzedzia/tony.py)
//   mode=full|irradiance|mask       tryb startowy (klawisze 1-3)
//   scale=0.75|0.5                  skala renderowania (klawisz Q)
//   dro=0..0.5                      rozjaśnienie cieni jak w kamerze (domyślnie 0.2)
//   detal=0                         bez mikrodetalu na ortofoto (web/materialy.js)
//   ukryj=<regex>                   bez materiałów o tej nazwie (profilowanie)
//   dir=0                           lightmapa bez kierunku; hdr: lightmapa z .hdr zamiast RGBM
// Sterowanie: klik = chodzenie (pointer lock), WASD / strzałki, Shift bieg, Esc koniec; M dźwięk, H panel, [ ] ekspozycja.
// window.__view: kamera, walker, pipeline, setCamera(pos, target, fovDeg), resetExposure() (zrzuty, testy).
// window.__ready = true po wczytaniu i kilku klatkach.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { HdrPipeline } from './post.js';
import { Walker } from './walk.js';
import { GpuTimer } from './gputimer.js';
import { Dzwiek } from './dzwiek.js';
import { wczytajDetale } from './materialy.js';
import { directionalAmount, droGamma, loadProbeGrid, probeIntensity, useBakedIndirect } from './probes.js';

const params = new URLSearchParams(location.search);
const bakeDir = (params.get('bake') ?? '../build/bake/paczka').replace(/\/$/, '');
const MODES = ['full', 'irradiance', 'mask'];
const MODE_LABEL = {
  full: 'lightmapa (GI z nieba)',
  irradiance: 'irradiancja z lightmapy (bez kolorów materiałów)',
  mask: 'maska tekseli: biały policzony, czerwony odrzucony, czarny poza atlasem',
};
let mode = MODES.includes(params.get('mode')) ? params.get('mode') : 'full';
// Start: podjazd przed szczytem, tam skąd kręcono drabinę i turkusowe drzwi (kamera drzwi w build/kamery.json).
const START = { pos: [-1.9, 1.55, 4.5], target: [3.0, 1.35, 0.0] };

const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
const SCALES = [1, 0.75, 0.5];
let renderScale = SCALES.includes(Number(params.get('scale'))) ? Number(params.get('scale')) : 1;
const pixelRatio = () => Math.min(devicePixelRatio, 2) * renderScale;
renderer.setPixelRatio(pixelRatio());
renderer.setSize(innerWidth, innerHeight);
// Neutral: liniowo w cieniach i półtonach, przepalone niebo i okna, czyli jak kamera z nagrań (AgX był zbyt płaski).
renderer.toneMapping = params.has('agx') ? THREE.AgXToneMapping : THREE.NeutralToneMapping;
renderer.info.autoReset = false; // licznik draw calli z całej klatki (reset w pętli)
const pipeline = new HdrPipeline(renderer, { ev: Number(params.get('ev') ?? -0.15) });
pipeline.density = 0; // bez smug (i tak nie ma słońca)
pipeline.adapt = Number(params.get('adapt') ?? 1.08);
const resizePipeline = () => {
  const s = renderer.getDrawingBufferSize(new THREE.Vector2());
  pipeline.setSize(s.x, s.y);
};
resizePipeline();
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(Number(params.get('fov') ?? 65), innerWidth / innerHeight, 0.05, 300);

// Katalog z narzedzia/spakuj.mjs ma scene.glb i lightmapy w WebP, surowy wynik bake'u scene.gltf i PNG.
const meta = await fetch(`${bakeDir}/bake.json`).then((r) => r.json());
const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(`${bakeDir}/scene.${meta.paczka ? 'glb' : 'gltf'}`);
const mapa = (n) => `${bakeDir}/${n}.${meta.paczka ? 'webp' : 'png'}`;
// RGBM PNG (mniejszy) albo .hdr przy ?hdr. Bez premultiplikacji: alfa RGBM to mnożnik.
// RGBM jest dekodowany raz na GPU do tekstury half-float: filtrowanie dwuliniowe zakodowanego RGBM
// (osobno rgb i mnożnik) daje jasne linie wzdłuż progów mnożnika (np. E = 16/255 we wnętrzach).
const rgbm = meta.lightmapRGBM && !params.has('hdr') ? meta.lightmapRGBM : null;
let lightmap;
if (rgbm) {
  const loader = new THREE.ImageBitmapLoader().setOptions({ premultiplyAlpha: 'none', colorSpaceConversion: 'none', imageOrientation: 'none' });
  const encoded = new THREE.Texture(await loader.loadAsync(`${bakeDir}/${rgbm.file}`));
  Object.assign(encoded, { flipY: false, colorSpace: THREE.NoColorSpace, minFilter: THREE.NearestFilter,
    magFilter: THREE.NearestFilter, generateMipmaps: false });
  encoded.needsUpdate = true;
  const target = new THREE.WebGLRenderTarget(encoded.image.width, encoded.image.height,
    { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
  const decode = new FullScreenQuad(new THREE.ShaderMaterial({
    uniforms: { map: { value: encoded } },
    vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
    fragmentShader: `uniform sampler2D map; varying vec2 vUv;
      void main() { vec4 c = texture2D(map, vUv); gl_FragColor = vec4(c.rgb * c.a * ${rgbm.range.toFixed(1)}, 1.0); }`,
  }));
  renderer.setRenderTarget(target);
  decode.render(renderer);
  renderer.setRenderTarget(null);
  decode.dispose();
  encoded.dispose();
  lightmap = target.texture;
} else {
  lightmap = await new HDRLoader().loadAsync(`${bakeDir}/lightmap.hdr`);
  // Baker zapisuje wiersz 0 tekseli przy uv1.y = 0 (konwencja glTF): bez odwracania.
  Object.assign(lightmap, { flipY: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false });
  lightmap.needsUpdate = true;
}
Object.assign(lightmap, { channel: 1, colorSpace: THREE.LinearSRGBColorSpace });

// Tło = niebo z bake'u (te same jednostki radiancji co scena).
scene.background = new THREE.Color(...meta.skyZenith).lerp(new THREE.Color(...meta.skyHorizon), 0.4);
// Punkt odniesienia częściowej adaptacji: średnia jasność kadru na dworze (~połowa luminancji horyzontu).
const horizon = new THREE.Color(...meta.skyHorizon);
pipeline.reference = 0.5 * (0.2126 * horizon.r + 0.7152 * horizon.g + 0.0722 * horizon.b);
const root = gltf.scene;
scene.add(root);

const maskTex = await new THREE.TextureLoader().loadAsync(mapa('lightmap-mask')).catch(() => null);
if (maskTex) {
  Object.assign(maskTex, { flipY: false, channel: 1, magFilter: THREE.NearestFilter, minFilter: THREE.NearestFilter });
  maskTex.colorSpace = THREE.SRGBColorSpace;
}
const lightMapDir = await new THREE.TextureLoader().loadAsync(mapa('lightmap-dir')).catch(() => null);
if (lightMapDir) {
  Object.assign(lightMapDir, { flipY: false, channel: 1, generateMipmaps: false, minFilter: THREE.LinearFilter });
  lightMapDir.colorSpace = THREE.NoColorSpace;
}
directionalAmount.value = params.get('dir') === '0' ? 0 : 1;
if (params.has('dro')) droGamma.value = Number(params.get('dro'));
const maskMaterial = new THREE.MeshBasicMaterial({ map: maskTex, side: THREE.DoubleSide });

// Sondy i mapa otoczenia (bake z --probes): połysk dla wszystkich, rozproszone dla szyb.
let probes = null;
if (meta.probes) {
  const [grid, envHdr] = await Promise.all([
    loadProbeGrid(bakeDir, meta.probes),
    new HDRLoader().loadAsync(`${bakeDir}/${meta.environment.file}`),
  ]);
  probes = grid;
  envHdr.mapping = THREE.EquirectangularReflectionMapping;
  scene.environment = new THREE.PMREMGenerator(renderer).fromEquirectangular(envHdr).texture;
}
const envBox = meta.probes && meta.environment ? {
  min: new THREE.Vector3(...meta.probes.origin),
  max: new THREE.Vector3(...meta.probes.dims).subScalar(1).multiplyScalar(meta.probes.spacing).add(new THREE.Vector3(...meta.probes.origin)),
  center: new THREE.Vector3(...meta.environment.position),
} : null;

// Szyby: baker zamienia BLEND na maskę alfa 0,5 (przepuszcza światło), w podglądzie wracają jako
// półprzezroczyste. Rozpoznawane po nazwie materiału zawierającej "szyba" albo "glass".
// Siatka ogrodzenia i koronkowe firanki: z maską alfa oczka znikają albo się zlewają, więc zostają półprzezroczyste.
const isMesh = (m) => /^(siatka|firanka)/.test(m.name);
const isGlass = (m) => /szyba|glass/i.test(m.name);
const detal = await wczytajDetale(renderer);
function odblaskBezKrycia(m) {
  const poprzedni = m.onBeforeCompile, klucz = m.customProgramCacheKey();
  m.onBeforeCompile = (s, r) => {
    poprzedni.call(m, s, r);
    s.fragmentShader = s.fragmentShader.replace('#include <premultiplied_alpha_fragment>', '');
  };
  m.customProgramCacheKey = () => `${klucz}|szyba`;
}
const materials = new Map(); // materiał -> { lit, white }
root.traverse((o) => {
  if (!o.isMesh || !(o.geometry.attributes.uv1 || o.geometry.attributes._irr)) return;
  const vertexIrr = !!o.geometry.attributes._irr;
  const lit = o.material;
  if (isGlass(lit) && !lit.userData.glass) {
    Object.assign(lit, { alphaTest: 0, transparent: true, depthWrite: false, side: THREE.DoubleSide });
    // Szyba tylko odbija i lekko przyciemnia. Okna skrzynkowe: cztery powierzchnie szkła odbijają na wprost ~15%,
    // stąd „metal” o takim F0. Odblask dodaje się w całości (premultiplikacja), krycie dotyczy tylko tła.
    Object.assign(lit, { opacity: 0.15, metalness: 1, roughness: 0.05, premultipliedAlpha: true });
    lit.color.setRGB(0.14, 0.15, 0.155);
    lit.userData.glass = true;
  }
  // Pędy, gałązki i źdźbła mają po kilka pikseli: mapy normalnych nie widać, a kosztuje ~1 ms GPU.
  if (/^(pnacza|galezie|liscie|zdzbla|kielki)$/.test(lit.name)) Object.assign(lit, { normalMap: null, roughnessMap: null, metalnessMap: null, roughness: 0.9, metalness: 0 });
  if (isMesh(lit)) Object.assign(lit, { alphaTest: 0, transparent: true, depthWrite: false, side: THREE.DoubleSide });
  const viaProbes = !vertexIrr && probes &&
    (meta.probeMaterials ? meta.probeMaterials.includes(lit.name) : lit.side === THREE.DoubleSide);
  lit.lightMap = viaProbes || vertexIrr ? null : lightmap;
  lit.lightMapIntensity = 1;
  if (!materials.has(lit)) {
    const white = lit.clone();
    Object.assign(white, { map: null, metalness: 0, roughness: 1, normalMap: null });
    white.color.set(0xffffff);
    const baked = vertexIrr ? { vertexIrr: true, box: envBox } : viaProbes ? { probes, box: envBox } : { lightMapDir, box: envBox, rgbmRange: 0 };
    useBakedIndirect(lit, baked);
    if (params.get('detal') !== '0') detal(lit);
    if (isGlass(lit)) odblaskBezKrycia(lit);
    useBakedIndirect(white, baked);
    materials.set(lit, { lit, white });
  }
});

// Kolizje: wszystko z lightmapą (szyby nie, ale okna i tak blokuje ściana pod parapetem) i duże sprzęty
// z GI na wierzchołkach (lodówka, wałek tapczanu, pufa). Firanki, ubrania i rośliny nie zatrzymują.
const SOLID = /^(emalia|skaj|panterka)$/;
const colliders = [];
root.traverse((o) => {
  if (o.isMesh && ((o.geometry.attributes.uv1 && o.material.lightMap) || SOLID.test(o.material.name))) colliders.push(o);
});
if (params.has('ukryj')) { // profilowanie: ile kosztuje dany materiał
  const re = new RegExp(params.get('ukryj'));
  root.traverse((o) => { if (o.isMesh && re.test(o.material.name)) o.visible = false; });
}
const walker = new Walker(camera, renderer.domElement, colliders, { eye: 1.65, step: 0.25, radius: 0.3 });
renderer.domElement.addEventListener('click', () => {
  if (!walker.active) walker.controls.lock();
});
// Pod dachem: dom i przybudówka (osie three: północ = −Z)
const dzwiek = new Dzwiek((p) => p.z < 0 && p.z > -7.45 && p.x > 0 && p.x < (p.z > -2.75 ? 7.3 : 4.6));
walker.controls.addEventListener('lock', () => { dzwiek.start(); applyMode(); });
walker.controls.addEventListener('unlock', applyMode);

const hud = document.getElementById('hud');
let panel = params.get('hud') === '1'; // panel techniczny (klawisz H)
const perf = document.createElement('div');
perf.style.cssText = 'position:fixed;right:12px;top:10px;color:#eee;font:13px system-ui;background:rgba(0,0,0,.55);padding:6px 9px;border-radius:6px';
document.body.appendChild(perf);
function applyMode() {
  probeIntensity.value = 1;
  root.traverse((o) => {
    if (!o.isMesh) return;
    o.userData.lit ??= o.material;
    const m = materials.get(o.userData.lit);
    if (!m) return;
    o.material = mode === 'irradiance' ? m.white : mode === 'mask' ? maskMaterial : m.lit;
  });
  const opis = walker.active ? 'WASD chodzenie · Shift bieg · M dźwięk · H panel · Esc koniec' : 'kliknij, aby wejść (WASD, mysz, Shift bieg, M dźwięk, H panel)';
  hud.textContent = !panel ? opis : `${MODE_LABEL[mode]}\n` +
    `bake: ${meta.width}×${meta.height}, ${meta.spp} spp, ${meta.bounces} odbić, ${meta.seconds} s\n` +
    `ekspozycja ${pipeline.ev >= 0 ? '+' : ''}${pipeline.ev.toFixed(2)} EV · 1 pełny · 2 irradiancja · 3 maska · [ ] EV · Q skala\n${opis}`;
  perf.style.display = panel ? '' : 'none';
  hud.style.display = params.get('hud') === '0' || (walker.active && !panel) ? 'none' : '';
}

addEventListener('keydown', (e) => {
  const i = '123'.indexOf(e.key);
  if (i >= 0) mode = MODES[i];
  if (e.key === '[') pipeline.ev -= 0.5;
  if (e.key === ']') pipeline.ev += 0.5;
  if (e.key === 'q') {
    renderScale = SCALES[(SCALES.indexOf(renderScale) + 1) % SCALES.length];
    renderer.setPixelRatio(pixelRatio());
    renderer.setSize(innerWidth, innerHeight);
    resizePipeline();
  }
  if (e.key === 'm') dzwiek.ustaw(!dzwiek.wlaczony);
  if (e.key === 'h') panel = !panel;
  if (i >= 0 || '[]h'.includes(e.key)) applyMode();
});

function setCamera(pos, target, fovDeg, up = [0, 1, 0]) {
  camera.position.set(...pos);
  camera.up.set(...up);
  if (fovDeg) camera.fov = fovDeg;
  camera.updateProjectionMatrix();
  camera.lookAt(...target);
  camera.up.set(0, 1, 0);
  walker.feet = null; // przy następnym zablokowaniu wskaźnika walker stanie na podłodze pod kamerą
}
const cam = params.get('cam')?.split(',').map(Number);
if (cam?.length === 6) setCamera(cam.slice(0, 3), cam.slice(3));
else setCamera(START.pos, START.target);
applyMode();

addEventListener('resize', () => {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
  resizePipeline();
});

const timer = new THREE.Timer();
const gpuTimer = new GpuTimer(renderer.getContext());
window.__view = {
  THREE, renderer, scene, camera, walker, pipeline, colliders, gpuTimer, meta, dzwiek, setCamera,
  resetExposure: () => { pipeline.reset = true; },
  zrzut: () => renderer.domElement.toDataURL('image/jpeg', 0.93),
};
let frameSum = 0, frameCount = 0, perfAt = 0, frames = 0;
renderer.setAnimationLoop(() => {
  timer.update();
  const dt = Math.min(timer.getDelta(), 0.1);
  if (walker.active) walker.update(dt);
  dzwiek.update(camera.position);
  renderer.info.reset();
  gpuTimer.begin();
  if (mode === 'mask') renderer.render(scene, camera);
  else pipeline.render(scene, camera, dt);
  gpuTimer.end();
  frameSum += dt;
  frameCount++;
  if (performance.now() - perfAt > 500) {
    const size = renderer.getDrawingBufferSize(new THREE.Vector2());
    perf.textContent = `GPU ${gpuTimer.ms === null ? '—' : gpuTimer.ms.toFixed(1) + ' ms'} · klatka ${(1000 * frameSum / frameCount).toFixed(1)} ms · ` +
      `${size.x}×${size.y} (${Math.round(renderScale * 100)}%, Q) · ${renderer.info.render.calls} draw calli`;
    frameSum = frameCount = 0;
    perfAt = performance.now();
  }
  if (++frames === 5) window.__ready = true;
});
