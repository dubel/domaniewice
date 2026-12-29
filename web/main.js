// Spacer po domu z wypalonym GI (wynik gi-bakera): lightmapa kierunkowa (niebo + odbicia), sondy dla
// materiałów dwustronnych (szyby), mapa otoczenia z okluzją speculara, bufor HDR z auto-ekspozycją, AgX.
// Całe światło, także słońce i żarówki, jest wypalone w wariantach sumowanych przy zmianie stanu (web/swiatlo.js).
//
// Parametry URL:
//   bake=<katalog względem web/>   wynik bake'u (domyślnie ../build/bake/paczka)
//   cam=x,y,z,tx,ty,tz              kamera w osiach three (+X wschód, +Y góra, -Z północ); bez tego start na podjeździe
//   fov=<stopnie>                   pionowy kąt widzenia (domyślnie 65)
//   hud=0|1                         bez napisów | z panelem technicznym (klawisz H)
//   ev=<przysłony>                  korekta auto-ekspozycji
//   adapt=0..1                      jak mocno ekspozycja nadąża za jasnością kadru (1 = w pełni;
//                                   domyślnie 1.08: percentyle jasności jak w kadrach, narzedzia/tony.py)
//   mode=full                       także okolica: stacja kolejowa (bez tego sam dom); widoki techniczne: klawisze 1-3
//   scale=1|0.75|0.5                skala rysowanej sceny, resztę składa TAA (klawisz Q; domyślnie wg rozmiaru okna: do 2,1 mln pikseli)
//   dro=0..0.5                      rozjaśnienie cieni jak w kamerze (domyślnie 0.2)
//   detal=0                         bez mikrodetalu na ortofoto i zmienności roślin (web/materialy.js)
//   ukryj=<regex>                   bez materiałów o tej nazwie (profilowanie)
//   dir=0                           lightmapa bez kierunku
//   pora=rano|dzień|wieczór|złota godzina|noc     pogoda=pochmurno|słońce|deszcz|burza|mgła     lampy=kuchnia,pokoj
//   ruch=okno_W3_l,drzwi_dwor       skrzydła przestawione na starcie (nazwy z ruch.json); ruch=palenisko = ogień w piecu
//   kolysanie=0..2                  siła kołysania kamery przy chodzeniu i oddechu w miejscu (domyślnie 1)
//   tv=1|2                          telewizor w pokoju od razu włączony na tym programie
//   nafta=1                         lampa naftowa na lodówce od razu zapalona
//   start=0                         szafa na starcie zamknięta (domyślnie środkowe drzwi otwarte, jak na nagraniu)
//   lustro=0                        lustro w pokoju bez odbicia (profilowanie)
//   taa=0                           bez wygładzania w czasie, za to MSAA 4× (porównania, profilowanie)
//   film=0..1                       ziarno, winieta, rozszczepienie barw i poświata obiektywu (domyślnie 1, klawisz F)
//   kamera=2013                     obraz jak z nagrań: balans bieli, ostrzenie, przepalenia, kompresja (klawisz K)
// Sterowanie: klik = chodzenie (pointer lock), WASD / strzałki, Shift bieg, C kucanie, Esc koniec; E drzwi, okna, szafki, włączniki, telewizor, lampa naftowa i ogień w piecu,
// L żarówka w izbie, T pora dnia, P pogoda, M dźwięk, F obraz filmowy/surowy, H panel, [ ] ekspozycja.
// Pad Xbox: gałki chodzenie i rozglądanie, LT lub L3 bieg, A drzwi/okna/włączniki, B kucanie, X żarówka, Y pora dnia,
// RB pogoda, LB dźwięk, krzyżak w górę obraz filmowy, View panel, Menu wejście i wyjście.
// window.__view: kamera, walker, pipeline, setCamera(pos, target, fovDeg), resetExposure() (zrzuty, testy).
// window.__ready = true po wczytaniu i kilku klatkach.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { HdrPipeline, WARSTWA_GLEBI } from './post.js';
import { Walker } from './walk.js';
import { GpuTimer } from './gputimer.js';
import { Dzwiek } from './dzwiek.js';
import { Swiatlo, PORY, POGODY, LAMPY, pada } from './swiatlo.js';
import { Niebo } from './niebo.js';
import { Burza } from './burza.js';
import { Lustro } from './lustro.js';
import { Celownik, CZAS_RUCHU, Skrzydla } from './akcje.js';
import { Firanki } from './firanki.js';
import { Kurz, Pylki } from './kurz.js';
import { Ogien } from './ogien.js';
import { LampaNaftowa, LampkaLodowki } from './lampki.js';
import { PROGRAMY, Telewizor } from './telewizor.js';
import { Pad } from './pad.js';
import { odmiana, wczytajDetale } from './materialy.js';
import { directionalAmount, droGamma, droOdbarwienie, mipBias, mokrosc, probeIntensity, useBakedIndirect, zamknietaSien } from './probes.js';

const params = new URLSearchParams(location.search);
const bakeDir = (params.get('bake') ?? '../build/bake/paczka').replace(/\/$/, '');
const MODES = ['full', 'irradiance', 'mask'];
const MODE_LABEL = {
  full: 'lightmapa (GI)',
  irradiance: 'irradiancja z lightmapy (bez kolorów materiałów)',
  mask: 'maska tekseli: biały policzony, czerwony odrzucony, czarny poza atlasem',
};
let mode = MODES[0];
const OKOLICA = params.get('mode') === 'full'; // stacja, tory i drzewa przy nich
// Start: podjazd przed szczytem, tam skąd kręcono drabinę i turkusowe drzwi (kamera drzwi w build/kamery.json).
const MIEJSCA = { dom: { pos: [-1.9, 1.55, 4.5], target: [3.0, 1.35, 0.0] }, stacja: { pos: [-243.82, 1.35, -126.21], target: [-253.69, 2.95, -146.02] } };

const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
const SKALE = [0, 1, 0.75, 0.5], PIKSELE = 2.1e6; // 0 = tyle, ile mieści się w PIKSELE, czyli 1080p rysuje się w całości
let skala = SKALE.includes(Number(params.get('scale'))) ? Number(params.get('scale')) : 0;
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setSize(innerWidth, innerHeight);
// Neutral: liniowo w cieniach i półtonach, przepalone niebo i okna, czyli jak kamera z nagrań (AgX był zbyt płaski).
renderer.toneMapping = params.has('agx') ? THREE.AgXToneMapping : THREE.NeutralToneMapping;
renderer.info.autoReset = false; // licznik draw calli z całej klatki (reset w pętli)
const pipeline = new HdrPipeline(renderer, { taa: params.get('taa') !== '0', ev: Number(params.get('ev') ?? -0.15) });
pipeline.density = 0; // bez smug
pipeline.film = Number(params.get('film') ?? 1);
const resizePipeline = () => {
  const s = renderer.getDrawingBufferSize(new THREE.Vector2());
  const k = skala || Math.min(1, Math.max(0.5, Math.sqrt(PIKSELE / (s.x * s.y))));
  pipeline.setSize(s.x, s.y, k);
  mipBias.value = Math.log2(k);
};
resizePipeline();
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(Number(params.get('fov') ?? 65), innerWidth / innerHeight, 0.05, 800);

// Katalog z narzedzia/spakuj.mjs ma scene.glb, stacja.glb (pobierana tylko w mode=full) i lightmapy w WebP, surowy wynik bake'u scene.gltf i PNG.
const meta = await fetch(`${bakeDir}/bake.json`).then((r) => r.json());
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const czesc = async (plik) => { const o = await fetch(`${bakeDir}/${plik}`); if (!o.ok) throw new Error(`${o.url}: ${o.status}`); return o.blob(); };
const glb = async (n) => loader.parseAsync(await new Blob(await Promise.all(Array.from({ length: meta.pliki[n] }, (_, i) => czesc(`${n}.glb${i ? `.${i}` : ''}`)))).arrayBuffer(), `${bakeDir}/`);
const [gltf, stacja] = meta.paczka ? await Promise.all([glb('scene'), OKOLICA && meta.pliki.stacja ? glb('stacja') : null]) : [await loader.loadAsync(`${bakeDir}/scene.gltf`)];
const mapa = (n) => `${bakeDir}/${n}.${meta.paczka ? 'webp' : 'png'}`;
const root = gltf.scene;
scene.add(root);
const swiatlo = new Swiatlo(renderer, scene, bakeDir, meta);
await swiatlo.start([{ gltf, irr: 'irr.bin' }, ...(stacja ? [{ gltf: stacja, irr: 'irr-stacja.bin' }] : [])]);
if (stacja) { // materiały wspólne z domem mają w stacja.glb samą nazwę
  const domowe = new Map();
  root.traverse((o) => { if (o.isMesh) domowe.set(o.material.name, o.material); });
  stacja.scene.traverse((o) => { if (o.isMesh) o.material = domowe.get(o.material.name) ?? o.material; });
  root.add(stacja.scene);
}
const { lightmap } = swiatlo;
const niebo = new Niebo(scene);
// Skrzydła drzwi i okien: po podliczeniu wierzchołków, bo zmienia rodziców siatek
const skrzydla = new Skrzydla(await fetch(`${bakeDir}/ruch.json`).then((r) => r.json()), root);

const maskTex = await new THREE.TextureLoader().loadAsync(mapa('lightmap-mask')).catch(() => null);
if (maskTex) {
  Object.assign(maskTex, { flipY: false, channel: 1, magFilter: THREE.NearestFilter, minFilter: THREE.NearestFilter });
  maskTex.colorSpace = THREE.SRGBColorSpace;
}
const lightMapDir = swiatlo.kierunek;
directionalAmount.value = params.get('dir') === '0' ? 0 : 1;
if (params.has('dro')) droGamma.value = Number(params.get('dro'));
const maskMaterial = new THREE.MeshBasicMaterial({ map: maskTex, side: THREE.DoubleSide });

// Sondy: rozproszone światło dla szyb i przeliczenie światła skrzydeł w nowej pozie.
const probes = swiatlo.sondy;
const envBox = {
  min: new THREE.Vector3(...meta.probes.origin),
  max: new THREE.Vector3(...meta.probes.dims).subScalar(1).multiplyScalar(meta.probes.spacing).add(new THREE.Vector3(...meta.probes.origin)),
  center: new THREE.Vector3(...meta.environment.position),
};

// Szyby: baker zamienia BLEND na maskę alfa 0,5 (przepuszcza światło), w podglądzie wracają jako
// półprzezroczyste. Rozpoznawane po nazwie materiału zawierającej "szyba" albo "glass".
// Siatka ogrodzenia, koronkowe firanki i zacieki na tapecie: z maską alfa oczka znikają albo się zlewają, więc zostają półprzezroczyste.
const isMesh = (m) => /^(siatka|firanka)/.test(m.name);
const isGlass = (m) => /szyba|glass/i.test(m.name);
const isBanka = (m) => m.name.startsWith('banka_'); // szkło żarówki: zabrudzenia z tekstury, reszta przezroczysta
const detal = await wczytajDetale(renderer);
function odblaskBezKrycia(m) {
  const poprzedni = m.onBeforeCompile, klucz = m.customProgramCacheKey();
  m.onBeforeCompile = (s, r) => {
    poprzedni.call(m, s, r);
    s.fragmentShader = s.fragmentShader.replace('#include <premultiplied_alpha_fragment>', 'gl_FragColor.rgb -= totalDiffuse * (1.0 - gl_FragColor.a);');
  };
  m.customProgramCacheKey = () => `${klucz}|szyba`;
}
const MOKRE = /^(grunt|ziemia|papa|orto_dach_tyl|beton|slup_beton|schodek|gruz_beton|orto_szczyt|orto_wejscie|orto_front|orto_tyl|cegla|cegla_komin|pustak|blacha|sciolka|kora|stodola|kamien_brama|brama|laka|st_(cegla|cegla_j|beton|papa|asfalt|trelinka|tluczen|podklad|trawa|plyta|tynk|drewno))$/;
const firanki = new Firanki(skrzydla);
const materials = new Map(); // materiał -> { lit, white }
root.traverse((o) => {
  if (!o.isMesh || !(o.geometry.attributes.uv1 || o.geometry.attributes._irr)) return;
  if (o.material.name === 'plamy') { // zacieki przyciemniają tapetę pod spodem, same nie mają światła
    o.material = new THREE.ShaderMaterial({
      name: 'plamy', uniforms: { map: { value: o.material.map } }, transparent: true, depthWrite: false, side: THREE.DoubleSide,
      blending: THREE.CustomBlending, blendSrc: THREE.ZeroFactor, blendDst: THREE.SrcColorFactor,
      vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: 'uniform sampler2D map; varying vec2 vUv; void main() { vec4 c = texture2D(map, vUv); gl_FragColor = vec4(mix(vec3(1.0), min(c.rgb * 6.0, 1.0), c.a), 1.0); }',
    });
    return;
  }
  const vertexIrr = !!o.geometry.attributes._irr;
  // Skrzydła mają własne kopie materiałów (własny obrót w shaderze), program zostaje wspólny
  const { skrzydlo, wneka } = o.userData, ruch = skrzydlo ? { probes, obrot: skrzydlo.obrot, poza: skrzydlo.poza, srodek: skrzydlo.miejsce, udzial: skrzydlo.typ === 'szafka' ? 0.55 : undefined }
    : wneka ? { probes, obrot: new THREE.Matrix3(), poza: wneka.poza, srodek: { value: new THREE.Vector3(...wneka.skrzydla[0].przed ?? [0, 0, 0]) }, wneka: vertexIrr ? 'wypalona' : 'sondy' } : null;
  if (ruch) o.material = Object.assign(o.material.clone(), { userData: { ruch: true } });
  const lit = o.material;
  if (isGlass(lit) && !lit.userData.glass) {
    Object.assign(lit, { alphaTest: 0, transparent: true, depthWrite: false, side: THREE.DoubleSide });
    // Szyba tylko odbija i lekko przyciemnia. Okna skrzynkowe: cztery powierzchnie szkła odbijają na wprost ~15%,
    // stąd „metal” o takim F0. Odblask dodaje się w całości (premultiplikacja), krycie dotyczy tylko tła.
    Object.assign(lit, { opacity: 0.15, metalness: 1, roughness: 0.05, premultipliedAlpha: true });
    lit.color.setRGB(0.14, 0.15, 0.155);
    lit.userData.glass = true;
  }
  if (isBanka(lit)) Object.assign(lit, { alphaTest: 0, transparent: true, depthWrite: false, premultipliedAlpha: true });
  // Pędy, gałązki i źdźbła mają po kilka pikseli: mapy normalnych nie widać, a kosztuje ~1 ms GPU.
  if (/^(pnacza|galezie|liscie|zdzbla|zboze|kielki|st_liscie|st_kepy)$/.test(lit.name)) Object.assign(lit, { normalMap: null, roughnessMap: null, metalnessMap: null, roughness: 0.9, metalness: 0 });
  if (isMesh(lit)) Object.assign(lit, { alphaTest: 0, transparent: true, depthWrite: false, side: THREE.DoubleSide });
  const viaProbes = !vertexIrr && !wneka &&
    (meta.probeMaterials ? meta.probeMaterials.includes(lit.name) : lit.side === THREE.DoubleSide);
  lit.lightMap = viaProbes || vertexIrr ? null : lightmap;
  lit.lightMapIntensity = 1;
  if (!materials.has(lit)) {
    const white = lit.clone();
    Object.assign(white, { map: null, metalness: 0, roughness: 1, normalMap: null });
    white.color.set(0xffffff);
    const mokro = MOKRE.test(lit.name);
    const baked = vertexIrr ? { vertexIrr: true, box: envBox, ruch, mokro } : viaProbes ? { probes, box: envBox } : { lightMapDir, box: envBox, ruch, mokro };
    useBakedIndirect(lit, baked);
    if (params.get('detal') !== '0') { detal(lit); odmiana(lit); }
    if (isGlass(lit) || isBanka(lit)) odblaskBezKrycia(lit);
    useBakedIndirect(white, baked);
    if (Firanki.dotyczy(lit)) { firanki.naloz(lit); firanki.naloz(white); }
    materials.set(lit, { lit, white });
  }
  if (lit.side === THREE.FrontSide && !lit.transparent && !(lit.alphaTest > 0) && !Firanki.dotyczy(lit)) o.layers.enable(WARSTWA_GLEBI);
});

// Kolizje: wszystko z lightmapą (szyby nie, ale okna i tak blokuje ściana pod parapetem) i duże sprzęty
// z GI na wierzchołkach (lodówka, wałek tapczanu, pufa), do tego pole i stacja. Firanki, ubrania i rośliny nie zatrzymują.
const SOLID = /^(emalia|skaj|tv_(politura|ramka|panel|maska)|panterka|pole|laka|st_(cegla|cegla_j|beton|asfalt|trelinka|tluczen|podklad|trawa|tynk|plyta|okno|wagon|czarny))$/;
// Surowy bake ma wszystko w jednym pliku, więc stację trzeba w nim ukryć. Grunt pasa i las za torami zostają, bo zamykają pole.
if (!OKOLICA) {
  root.traverse((o) => { if (o.isMesh && /^stacja_(?!grunt|las)/.test(o.geometry.userData.nazwa ?? '')) o.visible = false; });
  swiatlo.odslonZ = /^stacja_grunt.*trawa/; // sam teren stacji; ozimina obok ma prawdziwy cień działki
}
const colliders = [];
root.traverse((o) => {
  if (o.userData.skrzydlo?.typ.startsWith('szaf')) { // drzwiczki mebli: otwarte nie wadzą, a do środka i tak się nie wchodzi, więc zatrzymuje bryła w pozie zamkniętej
    colliders.push(Object.assign(new THREE.Mesh(o.geometry, o.material), { userData: { skrzydlo: o.userData.skrzydlo } }));
    return;
  }
  if (o.isMesh && o.visible && ((o.geometry.attributes.uv1 && o.material.lightMap) || SOLID.test(o.material.name))) colliders.push(o);
});
if (params.has('ukryj')) { // profilowanie: ile kosztuje dany materiał
  const re = new RegExp(params.get('ukryj'));
  root.traverse((o) => { if (o.isMesh && re.test(o.material.name)) o.visible = false; });
}
const walker = new Walker(camera, renderer.domElement, colliders, { eye: 1.65, step: 0.25, radius: 0.3, sway: Number(params.get('kolysanie') ?? 1) });
renderer.domElement.addEventListener('click', () => {
  if (!walker.controls.isLocked) walker.controls.lock();
});
// Pod dachem: dom i przybudówka (osie three: północ = −Z)
const wewnatrz = (p) => p.z < 0 && p.z > -7.45 && p.x > 0 && p.x < (p.z > -2.75 ? 7.3 : 4.6);
const izba = (p) => (!wewnatrz(p) || p.x > 4.6 ? null : p.z > -3 ? 'kuchnia' : 'pokoj');
// Jak bardzo słychać dwór: otwarte okna izby, a w sieni drzwi
const otwarcie = (p) => {
  const nazwy = { kuchnia: ['okno_W3_l', 'drzwi_kuchnia'], pokoj: ['okno_W1_l', 'okno_W2_l'] }[izba(p)] ?? ['drzwi_dwor'];
  return Math.min(1, nazwy.reduce((s, n) => { const x = skrzydla.poz(n); return s + (x && skrzydla.otwarte(x) ? (n === 'drzwi_kuchnia' ? 0.25 : 0.6) : 0); }, 0));
};
const dzwiek = new Dzwiek(wewnatrz, otwarcie);
let ekran = null, klosz = null;
root.traverse((o) => { if (o.isMesh && o.material.name === 'tv_ekran') ekran = o; if (o.isMesh && o.material.name === 'banka_lampy') klosz = o; });
const tv = ekran ? new Telewizor(ekran, dzwiek) : null; // brak w starszych bake'ach
const nafta = klosz ? new LampaNaftowa(scene, klosz, dzwiek) : null;
const celownik = new Celownik(camera, skrzydla, colliders, swiatlo, [tv, nafta].filter(Boolean));
for (const s of skrzydla.lista) for (const o of s.siatki) o.geometry.boundsTree ??= (o.geometry.computeBoundsTree(), o.geometry.boundsTree);

// Wiatr szarpie najbliższym otwartym oknem; w deszczu mocniej
const kierunekPan = (p) => {
  const d = p.clone().sub(camera.position), prawo = new THREE.Vector3(1, 0, 0).applyQuaternion(camera.quaternion);
  return THREE.MathUtils.clamp(0.8 * d.normalize().dot(prawo), -0.8, 0.8);
};
dzwiek.powiew = () => {
  const dal = (s) => s.miejsce.value.distanceTo(camera.position);
  const s = skrzydla.lista.filter((x) => x.typ === 'okno' && x.t === 1 && x.podmuch === 1).sort((a, b) => dal(a) - dal(b))[0];
  if (!s || dal(s) > 9) return null;
  const sila = ({ deszcz: 1.3, burza: 1.6 }[swiatlo.pogoda] ?? 0.85) * (0.7 + 0.5 * Math.random());
  skrzydla.powiew(s, sila);
  return { sila, blisko: 1 / (1 + (dal(s) / 2.5) ** 2), pan: kierunekPan(s.miejsce.value) };
};

// Otwory, przez które słońce wpada do środka: światło okien z siatek skrzydeł i drzwi wejściowe
const otwory = ['okno_W1', 'okno_W2', 'okno_W3'].map((para) => {
  const b = new THREE.Box3();
  for (const s of skrzydla.lista) if (s.para === para) for (const o of s.siatki) b.union(o.geometry.boundingBox ?? (o.geometry.computeBoundingBox(), o.geometry.boundingBox));
  b.min.x = b.max.x = 0;
  return b;
});
const ogien = skrzydla.poz('palenisko') ? new Ogien(scene, skrzydla.poz('palenisko')) : null; // brak w starszych bake'ach
const lampkaLodowki = skrzydla.poz('lodowka') ? new LampkaLodowki(scene, skrzydla.poz('lodowka')) : null;
const kurz = new Kurz(scene, [...otwory, new THREE.Box3(new THREE.Vector3(4.93, -0.2, 0), new THREE.Vector3(5.72, 1.5, 0))]);
const pylki = new Pylki(scene, new THREE.Box3(new THREE.Vector3(-0.1, -1, -7.6), new THREE.Vector3(7.3, 4, 0.05)));

const burza = new Burza(scene, niebo, pipeline, (km, a) => dzwiek.grzmot(km, kierunekPan(camera.position.clone().add(new THREE.Vector3(Math.cos(a), 0, Math.sin(a))))));
const lustro = new Lustro(root, params.get('lustro') !== '0');

// Stan światła: suma wariantów, ekspozycja, niebo, mokre powierzchnie, żarówki, ptaki
const bazaEkspozycji = { adapt: Number(params.get('adapt') ?? 1.08) };
swiatlo.poZmianie = () => {
  const noc = swiatlo.pora === 'noc', pal = swiatlo.lampy.size > 0;
  niebo.ustaw(swiatlo);
  kurz.ustaw(pipeline.film > 0 ? swiatlo.niebo.slonce : null);
  pylki.ustaw(params.get('pylki') !== '0' && !noc && !pada(swiatlo.pogoda) && swiatlo.pogoda !== 'mgła', (swiatlo.niebo.slonce ? swiatlo.niebo.horyzont.clone().multiplyScalar(1.6) : swiatlo.niebo.horyzont), swiatlo.niebo.slonce ? 0.7 : 1);
  scene.background = null;
  // Punkt odniesienia częściowej adaptacji: średnia jasność kadru na dworze (~połowa luminancji horyzontu) w pochmurny dzień
  pipeline.reference = 0.35;
  pipeline.adapt = noc ? 0.72 : swiatlo.pora === 'dzień' ? bazaEkspozycji.adapt : 0.95;
  // 64 daje w pochmurny dzień jasność izb z kadrów (narzedzia/tony.py); przy ciemniejszym niebie odpowiednio więcej, z lekkim niedoświetleniem
  const lum = (c) => 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b, { zenit, horyzont } = swiatlo.niebo;
  pipeline.limit = noc ? 64 : 64 * Math.max(1, 1.68 / (lum(zenit) + lum(horyzont))) ** 0.8;
  pipeline.adaptJasne = swiatlo.pogoda === 'słońce' && !noc ? 0.6 : null;
  pipeline.mgla.color.copy(swiatlo.niebo.horyzont);
  pipeline.mgla.density = { 'mgła': 0.055, deszcz: 0.007, burza: 0.006, 'słońce': swiatlo.pora === 'złota godzina' ? 0.0012 : 0 }[swiatlo.pogoda] ?? 0; // o zachodzie lekka, złota zamglona dal
  mokrosc.value = pada(swiatlo.pogoda) ? 1 : 0;
  burza.ustaw(swiatlo.pogoda === 'burza', lum(horyzont), pipeline.mgla.density);
  droOdbarwienie.value = pal ? 0.08 : swiatlo.pogoda === 'słońce' && !noc ? 0.15 : 0.6;
  for (const { lit } of materials.values()) {
    // Żarnik jest cienki i bardzo jasny, a blask wypełnia całą bańkę
    const [, czesc, n] = /^(zarowka|banka)_(kuchnia|pokoj)$/.exec(lit.name) ?? [];
    if (n) { lit.emissive.setRGB(1, 0.62, 0.28); lit.emissiveIntensity = !swiatlo.lampy.has(n) ? 0 : czesc === 'zarowka' ? 220 : 0.7; }
  }
  pipeline.zebrane = 0;
  dzwiek.nastroj(swiatlo.pora, swiatlo.pogoda);
  applyMode();
};
// Złota godzina to przede wszystkim słońce: zdejmuje chmury na swój czas, chyba że wybrano inną pogodę
let pogodaPrzed = null;
const zmienSwiatlo = async (zmiany) => {
  if (zmiany.pogoda) pogodaPrzed = null;
  else if (zmiany.pora === 'złota godzina' && swiatlo.pogoda === 'pochmurno') { pogodaPrzed = swiatlo.pogoda; zmiany = { ...zmiany, pogoda: 'słońce' }; }
  else if (zmiany.pora && zmiany.pora !== 'złota godzina' && pogodaPrzed) { zmiany = { ...zmiany, pogoda: pogodaPrzed }; pogodaPrzed = null; }
  try { await swiatlo.ustaw(zmiany); } catch (e) { console.error(e); komunikat('brak tego wariantu światła w bake\'u'); }
};
const przelaczLampe = (n) => {
  const l = new Set(swiatlo.lampy);
  if (!l.delete(n)) l.add(n);
  dzwiek.graj('pstryk', { glosnosc: 0.5, wysokosc: l.has(n) ? 1 : 0.93 }); // gaszenie odrobinę niżej
  return zmienSwiatlo({ lampy: l });
};
const przelaczSkrzydlo = (s) => {
  skrzydla.przelacz(s);
  dzwiek.skrzydlo(s.typ, !skrzydla.otwarte(s), CZAS_RUCHU[s.typ], kierunekPan(s.miejsce.value), s.nazwa.startsWith('kredens_gora'));
  if (s.typ === 'piec') applyMode(); // przycisk w menu
};
const przelaczRzecz = (r, ...co) => { dzwiek.start(); r.przelacz(...co); applyMode(); }; // telewizor, lampa naftowa
const nastepny = (lista, x) => lista[(lista.indexOf(x) + 1) % lista.length];
walker.onchange = () => { if (walker.active) dzwiek.start(); applyMode(); };
for (const n of ['pointerdown', 'keydown']) addEventListener(n, () => { if (dzwiek.ctx) dzwiek.start(); }); // wznowienie po starcie padem

const hud = document.getElementById('hud');
const podpowiedz = document.getElementById('podpowiedz'), menu = document.getElementById('menu');
let komunikatDo = 0;
function komunikat(tekst) { podpowiedz.textContent = tekst; podpowiedz.hidden = false; komunikatDo = performance.now() + 1600; }
// Menu przed wejściem: pora dnia, pogoda i żarówki
const grupy = [['pora', 'Pora', PORY], ['pogoda', 'Pogoda', POGODY], ['lampy', 'Światło', LAMPY]];
for (const [pole, nazwa, opcje] of grupy) {
  const rzad = menu.appendChild(document.createElement('div'));
  rzad.append(Object.assign(document.createElement('span'), { textContent: nazwa }));
  for (const o of opcje) {
    const b = rzad.appendChild(Object.assign(document.createElement('button'), { textContent: o === 'pokoj' ? 'pokój' : o, type: 'button' }));
    Object.assign(b.dataset, { pole, o });
    b.onclick = () => (pole === 'lampy' ? przelaczLampe(o) : zmienSwiatlo({ [pole]: o }));
  }
}
if (ogien) {
  const b = menu.lastElementChild.appendChild(Object.assign(document.createElement('button'), { textContent: 'ogień w piecu', type: 'button' }));
  b.dataset.pole = 'ogien';
  b.onclick = () => przelaczSkrzydlo(ogien.skrzydlo);
}
if (nafta) {
  const b = menu.lastElementChild.appendChild(Object.assign(document.createElement('button'), { textContent: 'lampa naftowa', type: 'button' }));
  b.dataset.pole = 'nafta';
  b.onclick = () => przelaczRzecz(nafta);
}
if (tv) {
  const rzad = menu.appendChild(document.createElement('div'));
  rzad.append(Object.assign(document.createElement('span'), { textContent: 'Telewizor' }));
  PROGRAMY.forEach((n, i) => {
    const b = rzad.appendChild(Object.assign(document.createElement('button'), { textContent: n, type: 'button' }));
    Object.assign(b.dataset, { pole: 'tv', o: i });
    b.onclick = () => przelaczRzecz(tv, tv.wl && tv.program === i ? null : i);
  });
}
if (OKOLICA) {
  const miejsca = menu.appendChild(document.createElement('div'));
  miejsca.append(Object.assign(document.createElement('span'), { textContent: 'Miejsce' }));
  for (const n of Object.keys(MIEJSCA)) miejsca.appendChild(Object.assign(document.createElement('button'), { textContent: n, type: 'button' })).onclick = () => idzDo(n);
}
menu.appendChild(document.createElement('div')).append(Object.assign(document.createElement('a'), {
  textContent: 'autorzy modeli, dźwięków i licencje', href: 'https://github.com/dubel/domaniewice/blob/master/docs/CREDITS.md', target: '_blank', rel: 'noopener' }));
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
  const j = OKOLICA ? ' · J stacja/dom' : '', opis = walker.active ? `WASD chodzenie · Shift bieg · C kucanie · E drzwi, okna, szafki, światło · T pora · P pogoda · M dźwięk · F obraz · K kamera z 2013${j} · H panel · Esc koniec`
    : `kliknij, aby wejść (na padzie: Menu)\nWASD i mysz, Shift bieg, C kucanie · E drzwi, okna, szafki, włączniki, telewizor, lampa · L żarówka\nT pora dnia · P pogoda · M dźwięk · F obraz filmowy · K kamera z 2013${j} · H panel · Esc koniec\n` +
      `Pad: gałki, LT bieg, B kucanie · A drzwi, okna, szafki, włączniki · X żarówka\nY pora dnia · RB pogoda · LB dźwięk · View panel${OKOLICA ? ' · krzyżak w dół stacja/dom' : ''} · Menu koniec`;
  menu.hidden = walker.active || params.get('hud') === '0';
  for (const b of menu.querySelectorAll('button[data-pole]')) b.setAttribute('aria-pressed', b.dataset.pole === 'ogien' ? ogien.pali : b.dataset.pole === 'nafta' ? nafta.wl : b.dataset.pole === 'tv' ? tv.wl && tv.program === Number(b.dataset.o) : b.dataset.pole === 'lampy' ? swiatlo.lampy.has(b.dataset.o) : swiatlo[b.dataset.pole] === b.dataset.o);
  hud.textContent = !panel ? opis : `${MODE_LABEL[mode]}\n` +
    `bake: ${meta.width}×${meta.height}, ${meta.spp} spp, ${meta.bounces} odbić, ${meta.seconds} s\n` +
    `ekspozycja ${pipeline.ev >= 0 ? '+' : ''}${pipeline.ev.toFixed(2)} EV · 1 pełny · 2 irradiancja · 3 maska · [ ] EV · Q skala\n${opis}`;
  perf.style.display = panel ? '' : 'none';
  hud.style.display = params.get('hud') === '0' || (walker.active && !panel) ? 'none' : '';
}

// Kamera z 2013 (klawisz K): ostrzy na środek kadru
const promien = new THREE.Raycaster();
promien.firstHitOnly = true;
let odleglosc = 3, pomiarAt = 0, cieciePrzed = true;
pipeline.kamera.wlaczona = params.get('kamera') === '2013';
function ostrz(dt) {
  if (!pipeline.kamera.wlaczona) return;
  const ciecie = cieciePrzed || pipeline.reset;
  if (ciecie || performance.now() - pomiarAt > 120) {
    pomiarAt = performance.now();
    camera.updateMatrixWorld(); // po skoku kamery macierz jest jeszcze z poprzedniej klatki
    promien.setFromCamera(new THREE.Vector2(), camera);
    odleglosc = promien.intersectObjects(colliders, false)[0]?.distance ?? 40;
  }
  pipeline.kamera.update(dt, camera, odleglosc, pipeline.wnetrze, swiatlo.lampy.has(izba(camera.position)), ciecie);
  cieciePrzed = false;
}

// Akcje wspólne dla klawiatury i pada
const zmien = (pole, lista) => zmienSwiatlo({ [pole]: nastepny(lista, swiatlo[pole]) }).then(() => komunikat(`${swiatlo.pora}, ${swiatlo.pogoda}`));
const akcje = {
  KeyE: () => {
    const c = celownik.sprawdz();
    if (c?.rzecz) przelaczRzecz(c.rzecz);
    else if (c?.izba) przelaczLampe(c.izba);
    else if (c) przelaczSkrzydlo(c.skrzydlo);
  },
  KeyT: () => zmien('pora', PORY),
  KeyP: () => zmien('pogoda', POGODY),
  KeyL: () => { if (izba(camera.position)) przelaczLampe(izba(camera.position)); },
  KeyM: () => { dzwiek.ustaw(!dzwiek.wlaczony); komunikat(dzwiek.wlaczony ? 'dźwięk włączony' : 'dźwięk wyłączony'); },
  KeyF: () => { pipeline.film = pipeline.film > 0 ? 0 : 1; kurz.ustaw(pipeline.film > 0 ? swiatlo.niebo.slonce : null); komunikat(pipeline.film > 0 ? 'obraz filmowy' : 'obraz surowy'); },
  KeyK: () => { pipeline.kamera.wlaczona = !pipeline.kamera.wlaczona; cieciePrzed = true; komunikat(pipeline.kamera.wlaczona ? 'kamera z 2013' : 'obraz filmowy'); },
  KeyJ: () => { if (!OKOLICA) return; const dom = Math.hypot(camera.position.x, camera.position.z) < 60; idzDo(dom ? 'stacja' : 'dom'); komunikat(dom ? 'stacja Domaniewice' : 'dom'); },
  KeyH: () => { panel = !panel; applyMode(); },
};
const pad = new Pad(walker, {
  0: () => (walker.active ? akcje.KeyE() : walker.start()), 1: () => { if (walker.active) walker.crouching = !walker.crouching; }, 2: akcje.KeyL, 3: akcje.KeyT,
  4: akcje.KeyM, 5: akcje.KeyP, 8: akcje.KeyH, 9: () => (walker.active ? walker.stop() : walker.start()), 12: akcje.KeyF, 13: akcje.KeyJ,
});

addEventListener('keydown', (e) => {
  const i = '123'.indexOf(e.key);
  if (i >= 0) mode = MODES[i];
  if (e.key === '[') pipeline.ev -= 0.5;
  if (e.key === ']') pipeline.ev += 0.5;
  if (e.key === 'q') {
    skala = nastepny(SKALE, skala);
    resizePipeline();
  }
  if (!e.repeat && !e.ctrlKey && !e.metaKey) { pad.wUzyciu = false; akcje[e.code]?.(); }
  if (i >= 0 || '[]'.includes(e.key)) applyMode();
});

function setCamera(pos, target, fovDeg, up = [0, 1, 0]) {
  pipeline.zebrane = 0;
  walker.offset.set(0, 0, 0);
  walker.roll = walker.pitch = 0;
  camera.position.set(...pos);
  camera.up.set(...up);
  if (fovDeg) camera.fov = fovDeg;
  camera.updateProjectionMatrix();
  camera.lookAt(...target);
  camera.up.set(0, 1, 0);
  walker.feet = null; // przy następnym zablokowaniu wskaźnika walker stanie na podłodze pod kamerą
}
// Skok do stacji i z powrotem: polem to minuta biegu
function idzDo(nazwa) {
  const m = MIEJSCA[nazwa] ?? MIEJSCA.dom;
  setCamera(m.pos, m.target);
  pipeline.reset = true;
  if (walker.active) walker.place();
}
const cam = params.get('cam')?.split(',').map(Number);
if (cam?.length === 6) setCamera(cam.slice(0, 3), cam.slice(3));
else idzDo(OKOLICA ? params.get('miejsce') : 'dom');
if (params.get('start') !== '0') skrzydla.naStart();
for (const n of params.get('ruch')?.split(',') ?? []) if (skrzydla.poz(n)) skrzydla.przelacz(skrzydla.poz(n), true);
if (tv && ['1', '2'].includes(params.get('tv'))) tv.ustaw(Number(params.get('tv')) - 1, true);
if (nafta && params.get('nafta') === '1') nafta.przelacz(true);
const zListy = (n, l, d) => (l.includes(params.get(n)) ? params.get(n) : d);
await swiatlo.ustaw({ pora: zListy('pora', PORY, 'dzień'), pogoda: zListy('pogoda', POGODY, params.get('pora') === 'złota godzina' ? 'słońce' : 'pochmurno'),
  lampy: new Set((params.get('lampy') ?? '').split(',').filter((n) => LAMPY.includes(n))) });

addEventListener('resize', () => {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
  resizePipeline();
});

const timer = new THREE.Timer();
const gpuTimer = new GpuTimer(renderer.getContext());
window.__view = {
  THREE, renderer, scene, camera, walker, pipeline, colliders, gpuTimer, meta, dzwiek, swiatlo, skrzydla, celownik, pad, kurz, firanki, ogien, tv, nafta, lampkaLodowki, niebo, burza, lustro, zmienSwiatlo, przelaczLampe, przelaczSkrzydlo, setCamera,
  resetExposure: () => { pipeline.reset = true; },
  zrzut: () => renderer.domElement.toDataURL('image/jpeg', 0.93),
};
let frameSum = 0, frameCount = 0, perfAt = 0, frames = 0, celAt = 0;
renderer.setAnimationLoop(() => {
  timer.update();
  const dt = Math.min(timer.getDelta(), 0.1);
  pad.update();
  if (walker.active) walker.update(dt);
  skrzydla.update(dt);
  const dwor = skrzydla.poz('drzwi_dwor');
  zamknietaSien.value = dwor ? dwor.t : 0;
  niebo.update(dt, pipeline.sceneTarget.height);
  firanki.update(dt, swiatlo.pogoda);
  kurz.update(dt, pipeline.sceneTarget.height);
  pylki.update(dt, pipeline.sceneTarget.height);
  dzwiek.update(camera.position, walker);
  const ciemnaKuchnia = swiatlo.pora === 'noc' && !swiatlo.lampy.has('kuchnia');
  if (nafta) nafta.update(dt, { ciemno: ciemnaKuchnia, pan: kierunekPan(nafta.miejsce) });
  if (lampkaLodowki?.update(ciemnaKuchnia)) dzwiek.graj('pstryk', { glosnosc: 0.12, wysokosc: 1.5, pan: kierunekPan(lampkaLodowki.skrzydlo.miejsce.value) }); // wyłącznik krańcowy
  if (ogien) {
    ogien.update(dt, ciemnaKuchnia);
    const piec = ogien.skrzydlo.miejsce.value;
    dzwiek.ogien(ogien.moc, camera.position.distanceTo(piec) * (izba(camera.position) === 'kuchnia' ? 1 : 2.5), kierunekPan(piec)); // zza ściany ciszej
  }
  if (tv) tv.update(dt, { ciemno: swiatlo.pora === 'noc' && !swiatlo.lampy.has('pokoj'), dal: camera.position.distanceTo(tv.miejsce) * (izba(camera.position) === 'pokoj' ? 1 : 2.2), pan: kierunekPan(tv.miejsce) });
  pipeline.wnetrze += ((wewnatrz(camera.position) ? 1 : 0) - pipeline.wnetrze) * (pipeline.reset ? 1 : 1 - Math.exp(-dt * 3));
  const jasnaIzba = swiatlo.lampy.has(izba(camera.position)) || ((ogien?.moc > 0.5 || nafta?.moc > 0.5) && izba(camera.position) === 'kuchnia') || (tv?.wl && izba(camera.position) === 'pokoj'), noc = swiatlo.pora === 'noc' && !jasnaIzba ? 1 : 0; // przy żarówce i ogniu oko widzi barwy
  burza.update(dt, camera, jasnaIzba);
  ostrz(dt);
  pipeline.noc += (noc - pipeline.noc) * (pipeline.reset ? 1 : 1 - Math.exp(-dt * 2));
  if (walker.active && performance.now() - celAt > 90) {
    celAt = performance.now();
    const c = celownik.sprawdz();
    if (performance.now() > komunikatDo) { podpowiedz.hidden = !c; if (c) podpowiedz.textContent = `${pad.wUzyciu ? 'A' : 'E'}  ${c.opis}`; }
  } else if (!walker.active && performance.now() > komunikatDo) podpowiedz.hidden = true;
  renderer.info.reset();
  gpuTimer.begin();
  lustro.odbij(renderer, scene, camera, pipeline.sceneTarget.height);
  if (mode === 'mask') renderer.render(scene, camera);
  else pipeline.render(scene, camera, dt);
  gpuTimer.end();
  frameSum += dt;
  frameCount++;
  if (performance.now() - perfAt > 500) {
    const { sceneTarget: k, historia: [h] } = pipeline;
    perf.textContent = `GPU ${gpuTimer.ms === null ? '—' : gpuTimer.ms.toFixed(1) + ' ms'} · klatka ${(1000 * frameSum / frameCount).toFixed(1)} ms · ` +
      `${h.width}×${h.height} z ${k.width}×${k.height} (${Math.round(100 * k.width / h.width)}%${skala ? '' : ' auto'}, Q) · ${renderer.info.render.calls} draw calli`;
    frameSum = frameCount = 0;
    perfAt = performance.now();
  }
  if (++frames === 5) window.__ready = true;
});
