// HDR pipeline: scene into an FP16 multisampled target (with depth), optional sun shafts (single
// scattering ray-marched through the sun's shadow map at half resolution), automatic exposure from the
// luminance (mip chain down to 1x1, adapted over time), temporal antialiasing (jittered projection, depth reprojection) before metering, bloom on the exposed image, then AgX to screen.
// The scene, fog, shafts and bloom run at the render size (setSize: skala), TAA accumulates them into the full output size.
import * as THREE from 'three';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { Kamera2013 } from './kamera2013.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';

const LUM_SIZE = 256; // luminance target; its last mip (level 8) is the average
const MARCH_STEPS = 32;
// Udział średniej logarytmicznej w pomiarze: jasne okno w ciemnej izbie ma się przepalić jak w nagraniu.
const METER_LOG = '0.75';
// Zieleń i błękit kolejnych, coraz szerszych stopni poświaty: im dalej od okna, tym cieplej (halacja)
const POSWIATA = [[1, 1], [0.98, 0.94], [0.94, 0.85], [0.90, 0.77], [0.87, 0.71]];
// Ciąg Haltona (2, 3): przesunięcia kadru w pikselach dla kolejnych klatek TAA
const halton = (i, b) => { let f = 1, r = 0; for (; i > 0; i = Math.floor(i / b)) { f /= b; r += f * (i % b); } return r; };
const DRGANIA = Array.from({ length: 64 }, (_, i) => [halton(i + 1, 2) - 0.5, halton(i + 1, 3) - 0.5]);
export const WARSTWA_GLEBI = 4; // siatki rysowane najpierw samą głębią, gdy kamera jest w domu
// Ekspozycja z pomiaru i jasności w izbie i nocą; wspólna dla obrazu i dla wejścia poświaty
const naswietlVertex = /* glsl */ `
  uniform sampler2D adapted; uniform float key, limit, compensation, adapt0, adaptJasne, reference; uniform vec3 blysk;
  varying vec2 vUv; flat varying vec3 vEkspozycja; // ta sama w całym kadrze, więc liczy się tylko w wierzchołkach
  const float PROG_JASNY = 0.12;
  void main() {
    vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0);
    float average = max(textureLod(adapted, vec2(0.5), 0.0).r, 1e-4);
    // Kadr jaśniejszy niż w pochmurny dzień (> PROG_JASNY) ma też tak wyglądać: ekspozycja nadąża słabiej
    float ciemny = min(average, PROG_JASNY);
    float metered = pow(ciemny, adapt0) * pow(max(reference, 1e-4), 1.0 - adapt0) * pow(average / ciemny, adaptJasne);
    vEkspozycja = clamp(key / metered, 0.25, limit) * compensation * (1.0 + blysk); // piorun: oko nie zdąży przywyknąć
  }`;
const NASWIETL = /* glsl */ `
  uniform float wnetrze, noc; uniform vec3 blysk; varying vec2 vUv; flat varying vec3 vEkspozycja;
  const float PROG = 0.42, RAMIE = 0.085;
  vec3 naswietl(vec3 c) {
    c *= vEkspozycja;
    // W izbie: logarytmiczne ramię powyżej bieli, żeby za oknem zostały drzewa i niebo zamiast plamy.
    float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
    if (l > PROG) {
      float k = PROG + RAMIE * log(1.0 + (l - PROG) / RAMIE);
      vec3 stlumione = c * (k / l);
      c = mix(c, mix(stlumione, vec3(k), 0.55 * smoothstep(PROG, 5.0 * PROG, l)), wnetrze); // przepalone traci też barwę
    }
    // Nocą oko widzi prawie bez barw, z przesunięciem w błękit; to, co oświetla żarówka, zostaje kolorowe.
    return mix(c, l * vec3(0.72, 0.95, 1.35), 0.8 * noc * (1.0 - smoothstep(0.06, 0.30, l)) / (1.0 + blysk.g));
  }`;
const quadVertex = /* glsl */ `varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;

function halfFloatTarget(w, h, options = {}) {
  return new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, depthBuffer: false, ...options });
}

export class HdrPipeline {
  // key: middle grey the metered luminance is mapped to; ev: exposure compensation in stops.
  // adapt: how far the exposure follows the metered luminance (1 = fully, like a camera's auto mode;
  // 0.6 = interiors stay ~2 EV darker than full adaptation, as the eye/film sees them coming from outside);
  // reference: luminance where partial adaptation matches full adaptation (outdoor average).
  // sun: DirectionalLight with a PCF shadow map, enables the shafts; density: scattering per metre.
  constructor(renderer, { taa = true, key = 0.24, ev = 0, adaptRate = 1.5, bloom = 0.012, sun = null, density = 0.02,
    maxDistance = 40, adapt = 1, reference = 0.18 } = {}) {
    this.renderer = renderer;
    this.key = key;
    this.limit = 64; // największa ekspozycja; decyduje o jasności ciemnych izb
    this.ev = ev;
    this.adaptRate = adaptRate;
    this.reset = true;
    this.sun = sun;
    this.density = density;
    this.adapt = adapt;
    this.reference = reference;
    this.noc = 0;
    this.film = 0; // 0..1: ziarno, winieta, rozszczepienie barw, cieplejsza poświata
    this.wnetrze = 0; // 0 dwór, 1 izba: ile przygasić przepalone okna
    this.mgla = { color: new THREE.Color(), density: 0 };
    this.blysk = new THREE.Vector3(); // ile zastanego światła dodaje błyskawica (web/burza.js)

    this.sceneTarget = halfFloatTarget(1, 1, { depthBuffer: true, samples: taa ? 0 : 4 });
    this.sceneTarget.depthTexture = new THREE.DepthTexture(1, 1); // unsigned int: matches the 24-bit multisampled depth for the resolve blit
    this.air = halfFloatTarget(1, 1, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
    // Temporal accumulation of the shafts: the march jitter changes every frame and the history is
    // reprojected with last frame's camera, so few steps converge to smooth beams without banding.
    this.airHistory = [0, 1].map(() => halfFloatTarget(1, 1, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }));
    this.previousViewProjection = new THREE.Matrix4();
    this.frame = 0;
    this.composed = halfFloatTarget(1, 1);
    // TAA: kadr drga o ułamek piksela (dlatego MSAA nie jest potrzebne, a kosztowałoby 2-3 ms), a klatki sumują się w historii przeliczonej na bieżące położenie kamery
    this.taa = taa;
    this.zebrane = 0; // 0 = zacznij historię od nowa (cięcie kamery, zmiana światła lub rozmiaru)
    this.historia = [0, 1].map(() => halfFloatTarget(1, 1, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }));
    this.poprzedniWidok = new THREE.Matrix4();
    this.exposed = halfFloatTarget(1, 1); // cały obraz dla kamery z 2013
    this.doPoswiaty = halfFloatTarget(1, 1); // bez niej wystarcza wejście poświaty w połowie rozmiaru
    this.samaGlebia = new THREE.MeshBasicMaterial({ colorWrite: false, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 2 }); // odsunięta, bo inny shader może dać głębię różną o ostatni bit
    this.lum = halfFloatTarget(LUM_SIZE, LUM_SIZE, {
      generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter,
    });
    this.adapted = [halfFloatTarget(1, 1), halfFloatTarget(1, 1)];

    this.airQuad = new FullScreenQuad(new THREE.ShaderMaterial({
      defines: { STEPS: MARCH_STEPS },
      uniforms: {
        depthTex: { value: null }, shadowMap: { value: null }, shadowMatrix: { value: new THREE.Matrix4() },
        invProjection: { value: new THREE.Matrix4() }, cameraWorld: { value: new THREE.Matrix4() },
        eye: { value: new THREE.Vector3() }, sunDir: { value: new THREE.Vector3() },
        sunRadiance: { value: new THREE.Color() }, density: { value: density },
        maxDistance: { value: maxDistance }, g: { value: 0.55 }, frame: { value: 0 },
        probeMean: { value: null }, probeOrigin: { value: new THREE.Vector3() },
        probeExtent: { value: new THREE.Vector3(1, 1, 1) }, probeDims: { value: new THREE.Vector3(1, 1, 1) },
        useProbes: { value: 0 },
      },
      vertexShader: quadVertex,
      fragmentShader: /* glsl */ `
        uniform sampler2D depthTex; uniform sampler2DShadow shadowMap; uniform sampler3D probeMean;
        uniform mat4 shadowMatrix, invProjection, cameraWorld;
        uniform vec3 eye, sunDir, sunRadiance, probeOrigin, probeExtent, probeDims;
        uniform float density, maxDistance, g, useProbes, frame;
        vec3 ambientRadiance(vec3 p) {
          vec3 t = clamp((p - probeOrigin) / probeExtent, 0.0, 1.0);
          return texture(probeMean, (t * (probeDims - 1.0) + 0.5) / probeDims).rgb * (useProbes / 3.14159265);
        }
        varying vec2 vUv;
        float ign(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
        void main() {
          vec4 v = invProjection * vec4(vUv * 2.0 - 1.0, texture2D(depthTex, vUv).r * 2.0 - 1.0, 1.0);
          vec3 world = (cameraWorld * vec4(v.xyz / v.w, 1.0)).xyz;
          vec3 ray = world - eye;
          float len = min(length(ray), maxDistance);
          ray = normalize(ray);
          float stepLen = len / float(STEPS), jitter = ign(gl_FragCoord.xy + frame * 5.588238);
          float lit = 0.0;
          vec3 around = vec3(0.0);
          for (int i = 0; i < STEPS; ++i) {
            float t = (float(i) + jitter) * stepLen;
            vec3 p = eye + ray * t;
            vec4 s = shadowMatrix * vec4(p, 1.0);
            float visible = all(greaterThan(s.xyz, vec3(0.0))) && all(lessThan(s.xyz, vec3(1.0)))
              ? texture(shadowMap, vec3(s.xy, s.z - 0.0005)) : 1.0;
            float transmitted = exp(-density * t);
            lit += visible * transmitted;
            around += ambientRadiance(p) * transmitted;
          }
          float cosTheta = dot(ray, sunDir);
          float phase = (1.0 - g * g) / (12.5663706 * pow(1.0 + g * g - 2.0 * g * cosTheta, 1.5)); // Henyey-Greenstein
          float transmittance = exp(-density * len);
          // Single scattering of the sun plus light from the surroundings (isotropic, from the probes).
          vec3 inscatter = (sunRadiance * phase * lit + around) * density * stepLen;
          gl_FragColor = vec4(inscatter, transmittance);
        }`,
    }));
    this.resolveQuad = new FullScreenQuad(new THREE.ShaderMaterial({
      uniforms: {
        current: { value: null }, history: { value: null }, depthTex: { value: null },
        invProjection: { value: new THREE.Matrix4() }, cameraWorld: { value: new THREE.Matrix4() },
        previousViewProjection: { value: new THREE.Matrix4() }, texel: { value: new THREE.Vector2() },
        blend: { value: 1 },
      },
      vertexShader: quadVertex,
      fragmentShader: /* glsl */ `
        uniform sampler2D current, history, depthTex;
        uniform mat4 invProjection, cameraWorld, previousViewProjection;
        uniform vec2 texel; uniform float blend;
        varying vec2 vUv;
        void main() {
          vec4 now = texture2D(current, vUv);
          // Clamp the history to this frame's 3x3 neighbourhood: kills most ghosting on disocclusion.
          vec4 lo = now, hi = now;
          for (int y = -1; y <= 1; ++y) for (int x = -1; x <= 1; ++x) {
            vec4 n = texture2D(current, vUv + vec2(x, y) * texel);
            lo = min(lo, n); hi = max(hi, n);
          }
          vec4 v = invProjection * vec4(vUv * 2.0 - 1.0, texture2D(depthTex, vUv).r * 2.0 - 1.0, 1.0);
          vec4 prev = previousViewProjection * cameraWorld * vec4(v.xyz / v.w, 1.0);
          vec2 prevUv = prev.xy / prev.w * 0.5 + 0.5;
          bool inside = all(greaterThan(prevUv, vec2(0.0))) && all(lessThan(prevUv, vec2(1.0)));
          vec4 old = clamp(texture2D(history, prevUv), lo, hi);
          gl_FragColor = inside ? mix(old, now, blend) : now;
        }`,
    }));
    this.composeQuad = new FullScreenQuad(new THREE.ShaderMaterial({
      uniforms: { scene: { value: null }, air: { value: null }, useAir: { value: 0 }, depthTex: { value: null },
        invProjection: { value: new THREE.Matrix4() }, mglaKolor: { value: this.mgla.color }, mglaGestosc: { value: 0 } },
      vertexShader: quadVertex,
      fragmentShader: /* glsl */ `
        uniform sampler2D scene, air, depthTex; uniform float useAir, mglaGestosc; uniform mat4 invProjection; uniform vec3 mglaKolor; varying vec2 vUv;
        void main() {
          vec4 obraz = texture2D(scene, vUv);
          vec3 c = obraz.rgb;
          if (mglaGestosc > 0.0) { // od 4 m, żeby nie wchodziła do izb
            vec4 v = invProjection * vec4(vUv * 2.0 - 1.0, texture2D(depthTex, vUv).r * 2.0 - 1.0, 1.0);
            c = mix(mglaKolor * 0.9, c, exp(-mglaGestosc * max(length(v.xyz / v.w) - 4.0, 0.0)));
          }
          vec4 a = mix(vec4(0.0, 0.0, 0.0, 1.0), texture2D(air, vUv), useAir);
          gl_FragColor = vec4(c * a.a + a.rgb, obraz.a); // alfa < 1: krople i kurz, które TAA ma przepuścić
        }`,
    }));
    this.taaQuad = new FullScreenQuad(new THREE.ShaderMaterial({
      uniforms: { klatka: { value: null }, historia: { value: null }, depthTex: { value: null }, adapted: { value: null }, key: { value: key },
        powrot: { value: new THREE.Matrix4() }, rozmiar: { value: new THREE.Vector2(1, 1) }, rozmiarK: { value: new THREE.Vector2(1, 1) }, drganie: { value: new THREE.Vector2() }, odNowa: { value: true } },
      vertexShader: 'uniform sampler2D adapted; uniform float key; varying vec2 vUv; flat varying float skala; void main() { vUv = uv; skala = key / max(textureLod(adapted, vec2(0.5), 0.0).r, 1e-4); gl_Position = vec4(position.xy, 0.0, 1.0); }',
      // Klatka może być mniejsza od historii: każdy jej piksel to próbka w znanym miejscu (drganie), a waga próbki maleje z odległością
      // od środka piksela wyniku. Alfa historii = suma wag, więc po cięciu i odsłonięciu obraz zbiega się zwykłą średnią.
      fragmentShader: /* glsl */ `
        uniform sampler2D klatka, historia, depthTex; uniform mat4 powrot; uniform vec2 rozmiar, rozmiarK, drganie; uniform bool odNowa;
        varying vec2 vUv;
        const float WAGA_MAX = 14.0, OSTROSC = 3.0; // pamięć historii w pełnych próbkach; spadek wagi z kwadratem odległości w pikselach wyniku
        flat varying float skala; // przybliżona ekspozycja: mieszanie i przycinanie w skali jasności zbliżonej do ekranu
        const vec3 LUM = vec3(0.2126, 0.7152, 0.0722);
        vec3 doYC(vec3 c) { c /= 1.0 + skala * dot(c, LUM); return vec3(dot(c, vec3(0.25, 0.5, 0.25)), dot(c, vec3(0.5, 0.0, -0.5)), dot(c, vec3(-0.25, 0.5, -0.25))); }
        vec3 zYC(vec3 y) { float t = y.x - y.z; vec3 c = max(vec3(t + y.y, y.x + y.z, t - y.y), 0.0); return c / max(1.0 - skala * dot(c, LUM), 1e-3); }
        // Catmull-Rom w 5 odczytach: zwykły dwuliniowy odczyt historii rozmywa obraz z każdą klatką ruchu. W alfie suma wag
        vec4 ostro(vec2 uv) {
          vec2 p = uv * rozmiar, s = floor(p - 0.5) + 0.5, f = p - s;
          vec2 w0 = f * (-0.5 + f * (1.0 - 0.5 * f)), w1 = 1.0 + f * f * (-2.5 + 1.5 * f), w2 = f * (0.5 + f * (2.0 - 1.5 * f)), w3 = f * f * (-0.5 + 0.5 * f);
          vec2 w12 = w1 + w2, a = (s - 1.0) / rozmiar, b = (s + w2 / w12) / rozmiar, c = (s + 2.0) / rozmiar;
          vec4 srodek = texture2D(historia, b);
          vec4 r = vec4(srodek.rgb, 1.0) * w12.x * w12.y
            + vec4(texture2D(historia, vec2(b.x, a.y)).rgb, 1.0) * w12.x * w0.y + vec4(texture2D(historia, vec2(b.x, c.y)).rgb, 1.0) * w12.x * w3.y
            + vec4(texture2D(historia, vec2(a.x, b.y)).rgb, 1.0) * w0.x * w12.y + vec4(texture2D(historia, vec2(c.x, b.y)).rgb, 1.0) * w3.x * w12.y;
          return vec4(max(r.rgb / r.a, 0.0), srodek.a);
        }
        void main() {
          vec2 p = vUv * rozmiarK - drganie; // gdzie w drgającej klatce leży środek tego piksela
          ivec2 kres = ivec2(rozmiarK) - 1, px = clamp(ivec2(floor(p)), ivec2(0), kres);
          vec2 odl = vec2(px) + 0.5 - p;
          // Ruch bierze z najbliższego sąsiada, żeby krawędź gałązki szła razem z gałązką, a nie z niebem za nią
          float d = texelFetch(depthTex, px, 0).r;
          for (int i = 0; i < 4; ++i) d = min(d, texelFetch(depthTex, clamp(px + ivec2((i & 1) * 2 - 1, (i & 2) - 1), ivec2(0), kres), 0).r);
          vec4 q = powrot * vec4(vUv * 2.0 - 1.0, d * 2.0 - 1.0, 1.0);
          vec2 uv = q.xy / q.w * 0.5 + 0.5;
          bool nowe = odNowa || q.w <= 0.0 || any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0)));
          vec4 stare = nowe ? vec4(0.0) : ostro(uv);
          // Świeży piksel nie ma skąd brać szczegółu, więc wygładza sąsiadów w skali klatki; z czasem waga się zwęża do piksela wyniku
          float gesto = rozmiar.x / rozmiarK.x, waska = OSTROSC * gesto * gesto, spadek = mix(OSTROSC, waska, min(stare.a, 1.0));
          vec3 c = vec3(0.0), m1 = vec3(0.0), m2 = vec3(0.0); float suma = 0.0, alfa = 1.0;
          for (int y = -1; y <= 1; ++y) for (int x = -1; x <= 1; ++x) {
            vec4 t = texelFetch(klatka, clamp(px + ivec2(x, y), ivec2(0), kres), 0);
            vec3 s = doYC(t.rgb); vec2 o = odl + vec2(x, y); float w = exp(-spadek * dot(o, o));
            c += s * w; suma += w; m1 += s; m2 += s * s;
            if (x == 0 && y == 0) alfa = t.a;
          }
          c /= suma; m1 /= 9.0;
          float waga = exp(-waska * dot(odl, odl)) + 1e-3;
          if (!nowe) {
            // Historia przycięta do rozrzutu sąsiadów: w ruchu ciasno (bez smug), w spoczynku luźniej, żeby cienkie gałązki nie znikały co drugą klatkę
            float ruch = length((uv - vUv) * rozmiar);
            vec3 sigma = sqrt(max(m2 / 9.0 - m1 * m1, 0.0)) * mix(1.75, 1.1, smoothstep(0.0, 1.5, ruch)) + 1e-4;
            vec3 h = doYC(stare.rgb), o = h - m1, k = abs(o / sigma);
            h = m1 + o / max(max(k.x, max(k.y, k.z)), 1.0);
            stare.a = mix(stare.a, 0.1 * waga, smoothstep(0.0, 0.12, 1.0 - alfa)); // krople, kurz, płomień, odbicie: prawie sama bieżąca klatka
            c = mix(h, c, waga / (stare.a + waga));
          }
          gl_FragColor = vec4(zYC(c), min(stare.a + waga, WAGA_MAX));
        }`,
    }));
    this.lumQuad = new FullScreenQuad(new THREE.ShaderMaterial({
      uniforms: { scene: { value: null } },
      vertexShader: quadVertex,
      fragmentShader: /* glsl */ `
        uniform sampler2D scene; varying vec2 vUv;
        void main() {
          float l = min(dot(texture2D(scene, vUv).rgb, vec3(0.2126, 0.7152, 0.0722)), 1e3);
          gl_FragColor = vec4(log(max(l, 1e-4)), l, 0.0, 1.0); // mips average both
        }`,
    }));
    this.adaptQuad = new FullScreenQuad(new THREE.ShaderMaterial({
      uniforms: { lum: { value: null }, previous: { value: null }, blend: { value: 1 }, blendJasno: { value: 1 } },
      vertexShader: quadVertex,
      fragmentShader: /* glsl */ `
        uniform sampler2D lum, previous; uniform float blend, blendJasno;
        void main() {
          // Metering: a pure log-average lets large dark areas push the exposure up by orders of
          // magnitude (Sponza's arcades); weighting it towards the arithmetic mean meters like a
          // camera's matrix mode and keeps sunlit stone from clipping.
          vec2 m = textureLod(lum, vec2(0.5), ${Math.log2(LUM_SIZE).toFixed(1)}).rg;
          float current = exp(${METER_LOG} * m.r + (1.0 - ${METER_LOG}) * log(max(m.g, 1e-4)));
          float before = texture2D(previous, vec2(0.5)).r;
          gl_FragColor = vec4(mix(before, current, current > before ? blendJasno : blend), 0.0, 0.0, 1.0); // do jasnego wzrok przywyka szybciej
        }`,
    }));
    const naswietlenie = this.naswietlenie = { adapted: { value: null }, key: { value: key }, limit: { value: 64 }, compensation: { value: 1 },
      adapt0: { value: adapt }, adaptJasne: { value: adapt }, reference: { value: reference }, wnetrze: { value: 0 }, noc: { value: 0 }, blysk: { value: this.blysk } };
    this.exposeQuad = new FullScreenQuad(new THREE.ShaderMaterial({
      uniforms: { ...naswietlenie, scene: { value: null } },
      vertexShader: naswietlVertex,
      fragmentShader: `uniform sampler2D scene; ${NASWIETL}\n void main() { gl_FragColor = vec4(naswietl(texture2D(scene, vUv).rgb), 1.0); }`,
    }));
    this.outputQuad = new FullScreenQuad(new THREE.ShaderMaterial({
      uniforms: { ...naswietlenie, image: { value: null }, poswiata: { value: null }, film: { value: 0 }, klatka: { value: 0 }, rozmiar: { value: new THREE.Vector2(1, 1) } },
      vertexShader: naswietlVertex,
      fragmentShader: /* glsl */ `
        uniform sampler2D image, poswiata; uniform float film, klatka; uniform vec2 rozmiar; ${NASWIETL}
        vec3 los3(vec2 p) { vec3 q = fract(p.xyx * vec3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yxz + 33.33); return fract((q.xxy + q.yzz) * q.zyx); }
        void main() {
          vec2 d = vUv - 0.5, f = d * vec2(rozmiar.x / rozmiar.y, 1.0);
          float r2 = dot(f, f) / dot(0.5 * rozmiar / rozmiar.y, 0.5 * rozmiar / rozmiar.y); // 1 w rogu kadru
          vec3 c = texture2D(image, vUv).rgb;
          if (film > 0.0) {
            vec2 o = d * r2 * 0.0022 * film; // rozszczepienie barw rośnie ku brzegom, w środku go nie ma
            c.r = texture2D(image, vUv - o).r;
            c.b = texture2D(image, vUv + o).b;
          }
          c = naswietl(c) + texture2D(poswiata, vUv).rgb;
          float w = 1.0 + 0.17 * film * r2; // spadek jasności jak cos^4 obiektywu
          c /= w * w;
          gl_FragColor = vec4(c + 0.004, 1.0); // czernie kamery nie schodzą do zera
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
          // Ziarno matrycy: najmocniejsze w półcieniach, trochę barwne, komórka ok. 1/900 wysokości; przy okazji usuwa pasy na niebie
          vec2 k = floor(gl_FragCoord.xy / max(1.0, floor(rozmiar.y / 900.0)));
          vec3 n = los3(k + klatka * vec2(37.0, 17.0)) + los3(k + klatka * vec2(23.0, 41.0) + 311.0) - 1.0;
          float l = dot(gl_FragColor.rgb, vec3(0.2126, 0.7152, 0.0722));
          float sila = mix(0.002, (0.020 + 0.022 * noc) * smoothstep(-0.05, 0.18, l) * (1.0 - 0.75 * l), film);
          gl_FragColor.rgb += (0.65 * n.g + 0.35 * n) * sila;
        }`,
      toneMapped: true,
    }));
    // Bloom works on the exposed image, so its threshold means "brighter than display white".
    this.bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), bloom, 0.2, 2.5);
    this.poswiata = bloom;
    this.kamera = new Kamera2013(); // zastępuje ostatnie przejście, gdy włączona
  }

  // Debug readback of the adapted average luminance (stalls the GPU; not for every frame).
  readAverage() {
    const out = new Uint16Array(4);
    this.renderer.readRenderTargetPixels(this.adapted[0], 0, 0, 1, 1, out);
    return THREE.DataUtils.fromHalfFloat(out[0]);
  }

  // w, h: rozmiar obrazu na ekranie; skala: ile z tego (w każdym wymiarze) ma rysowana scena, resztę składa TAA
  setSize(w, h, skala = 1) {
    const kw = Math.max(1, Math.round(w * skala)), kh = Math.max(1, Math.round(h * skala));
    this.sceneTarget.setSize(kw, kh);
    this.air.setSize(Math.max(1, kw >> 1), Math.max(1, kh >> 1));
    for (const t of this.airHistory) t.setSize(Math.max(1, kw >> 1), Math.max(1, kh >> 1));
    this.resolveQuad.material.uniforms.texel.value.set(1 / Math.max(1, kw >> 1), 1 / Math.max(1, kh >> 1));
    this.reset = true;
    this.composed.setSize(kw, kh);
    this.exposed.setSize(kw, kh);
    this.doPoswiaty.setSize(Math.ceil(kw / 2), Math.ceil(kh / 2));
    this.bloom.setSize(kw, kh);
    this.kamera.setSize(kw, kh);
    for (const t of this.historia) t.setSize(w, h);
    this.taaQuad.material.uniforms.rozmiarK.value.set(kw, kh);
    this.taaQuad.material.uniforms.rozmiar.value.set(w, h);
    this.zebrane = 0;
    this.outputQuad.material.uniforms.rozmiar.value.set(w, h);
  }

  render(scene, camera, dt) {
    const r = this.renderer, { width: szer, height: wys } = this.sceneTarget;
    camera.updateMatrixWorld();
    const widok = new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    if (this.taa) {
      // Im mniejsza klatka, tym więcej różnych przesunięć potrzeba, żeby trafić w każdy piksel wyniku
      const ile = Math.min(DRGANIA.length, Math.ceil(16 * (this.historia[0].width / szer) ** 2)), [x, y] = DRGANIA[this.frame % ile], e = camera.projectionMatrix.elements;
      this.taaQuad.material.uniforms.drganie.value.set(x, y);
      e[8] += 2 * x / szer;
      e[9] += 2 * y / wys;
      camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
    }
    r.setRenderTarget(this.sceneTarget);
    // W domu ściany i meble zasłaniają prawie wszystko: najpierw sama głębia, żeby drogie materiały liczyły się raz. Na dworze to się nie zwraca.
    const zGlebia = this.wnetrze > 0.5, warstwy = camera.layers.mask, czysci = r.autoClear;
    if (zGlebia) {
      camera.layers.set(WARSTWA_GLEBI);
      scene.overrideMaterial = this.samaGlebia;
      r.render(scene, camera);
      scene.overrideMaterial = null;
      camera.layers.mask = warstwy;
      r.autoClear = false;
    }
    r.render(scene, camera);
    r.autoClear = czysci;
    if (this.taa) camera.updateProjectionMatrix();

    const shadow = this.sun?.visible && this.sun.shadow.map?.depthTexture;
    const useAir = shadow && this.density > 0;
    if (useAir) {
      const a = this.airQuad.material.uniforms;
      a.depthTex.value = this.sceneTarget.depthTexture;
      a.shadowMap.value = shadow;
      a.shadowMatrix.value.copy(this.sun.shadow.matrix);
      a.invProjection.value.copy(camera.projectionMatrixInverse);
      a.cameraWorld.value.copy(camera.matrixWorld);
      a.eye.value.setFromMatrixPosition(camera.matrixWorld);
      a.sunDir.value.subVectors(this.sun.position, this.sun.target.position).normalize();
      a.sunRadiance.value.copy(this.sun.color).multiplyScalar(this.sun.intensity);
      a.density.value = this.density;
      a.frame.value = this.frame % 64;
      r.setRenderTarget(this.air);
      this.airQuad.render(r);
      const [history, out] = this.airHistory;
      const v = this.resolveQuad.material.uniforms;
      v.current.value = this.air.texture;
      v.history.value = history.texture;
      v.depthTex.value = this.sceneTarget.depthTexture;
      v.invProjection.value.copy(camera.projectionMatrixInverse);
      v.cameraWorld.value.copy(camera.matrixWorld);
      v.previousViewProjection.value.copy(this.previousViewProjection);
      v.blend.value = this.reset ? 1 : 0.12;
      r.setRenderTarget(out);
      this.resolveQuad.render(r);
      this.airHistory.reverse();
    }
    let obraz = this.sceneTarget;
    if (useAir || this.mgla.density > 0) { // bez smug i mgły to przejście tylko by kopiowało
      const c = this.composeQuad.material.uniforms;
      c.scene.value = this.sceneTarget.texture;
      c.air.value = this.airHistory[0].texture; // the target just resolved into
      c.useAir.value = useAir ? 1 : 0;
      c.depthTex.value = this.sceneTarget.depthTexture;
      c.invProjection.value.copy(camera.projectionMatrixInverse);
      c.mglaGestosc.value = this.mgla.density;
      r.setRenderTarget(this.composed);
      this.composeQuad.render(r);
      obraz = this.composed;
    }
    const klatka = obraz;
    if (this.taa) {
      const u = this.taaQuad.material.uniforms, [stara, nowa] = this.historia;
      u.odNowa.value = this.reset || !this.zebrane;
      this.zebrane = 1;
      u.klatka.value = obraz.texture;
      u.historia.value = stara.texture;
      u.depthTex.value = this.sceneTarget.depthTexture;
      u.adapted.value = this.adapted[0].texture;
      u.powrot.value.copy(widok).invert().premultiply(this.poprzedniWidok);
      r.setRenderTarget(nowa);
      this.taaQuad.render(r);
      this.historia.reverse();
      this.poprzedniWidok.copy(widok);
      obraz = nowa;
    }

    this.lumQuad.material.uniforms.scene.value = obraz.texture;
    r.setRenderTarget(this.lum);
    this.lumQuad.render(r);

    const [prev, next] = this.adapted;
    const u = this.adaptQuad.material.uniforms;
    u.lum.value = this.lum.texture;
    u.previous.value = prev.texture;
    const tempo = this.adaptRate * (this.kamera.wlaczona ? 1.8 : 1); // automat aparatu jest szybszy niż oko
    u.blend.value = this.reset ? 1 : 1 - Math.exp(-dt * tempo);
    u.blendJasno.value = this.reset ? 1 : 1 - Math.exp(-dt * tempo * 2);
    this.reset = false;
    this.frame++;
    this.previousViewProjection.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    r.setRenderTarget(next);
    this.adaptQuad.render(r);
    this.adapted.reverse();

    const e = this.naswietlenie;
    this.exposeQuad.material.uniforms.scene.value = (this.kamera.wlaczona ? obraz : klatka).texture; // rozmyta poświata nie potrzebuje wygładzonego obrazu, a jest kilka razy mniejszy
    e.adapted.value = next.texture;
    e.compensation.value = 2 ** this.ev;
    e.adapt0.value = this.adapt;
    e.limit.value = this.limit;
    e.adaptJasne.value = this.adaptJasne ?? this.adapt;
    e.reference.value = this.reference;
    e.wnetrze.value = this.kamera.wlaczona ? 0 : this.wnetrze; // aparat przepala okna
    e.noc.value = this.noc;
    const cel = this.kamera.wlaczona ? this.exposed : this.doPoswiaty;
    r.setRenderTarget(cel);
    this.exposeQuad.render(r);

    const { film } = this, poswiata = this.bloom.compositeMaterial.uniforms.bloomTintColors.value;
    POSWIATA.forEach(([g, b], i) => poswiata[i].set(1, 1 + (g - 1) * film, 1 + (b - 1) * film));
    this.bloom.strength = this.poswiata * (1 + 0.6 * film);
    this.bloom.blendMaterial.visible = this.kamera.wlaczona; // poza nią poświatę dodaje ostatnie przejście
    this.bloom.render(r, null, cel, dt, false);

    if (this.kamera.wlaczona) { this.kamera.render(r, this.exposed.texture, this.frame % 61, this.noc); return; }
    const w = this.outputQuad.material.uniforms;
    w.image.value = obraz.texture;
    w.poswiata.value = this.bloom.renderTargetsHorizontal[0].texture; // tam UnrealBloomPass składa stopnie
    w.film.value = film;
    w.klatka.value = this.frame % 61;
    r.setRenderTarget(null);
    this.outputQuad.render(r);
  }
}
