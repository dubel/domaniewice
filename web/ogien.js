// Ogień w piecu kuchennym: rozpala się po otwarciu drzwiczek paleniska (skrzydło typu „piec” z ruch.json), gaśnie po zamknięciu.
// Żar i płomienie to dwie instancjonowane siatki, a blask na izbie liczy jeden człon analityczny w web/probes.js.
import * as THREE from 'three';
import { ogien } from './probes.js';

export const SZUM = /* glsl */ `
  float los(vec3 p) { p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
  float szum(vec3 p) {
    vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(mix(los(i), los(i + vec3(1, 0, 0)), f.x), mix(los(i + vec3(0, 1, 0)), los(i + vec3(1, 1, 0)), f.x), f.y),
      mix(mix(los(i + vec3(0, 0, 1)), los(i + vec3(1, 0, 1)), f.x), mix(los(i + vec3(0, 1, 1)), los(i + vec3(1, 1, 1)), f.x), f.y), f.z);
  }`;
const ROZPALANIE = 3.2, GASNIECIE = 1.1; // sekundy

export class Ogien {
  constructor(scene, skrzydlo) {
    this.skrzydlo = skrzydlo;
    this.moc = 0;
    this.czas = 0;
    const [x0, y0, z0, x1, y1, z1] = skrzydlo.ogien; // komora w osiach three, otwór w płaszczyźnie z1
    ogien.lo.value.set(x0, y0, z0);
    ogien.hi.value.set(x1, y1, z1);
    this.u = { czas: { value: 0 }, moc: { value: 0 }, jasnosc: { value: 0.05 } }; // jasnosc: luminancja żaru wobec światła w izbie; ma świecić, ale nie wypalać się do bieli
    this.grupa = new THREE.Group();
    this.grupa.visible = false;
    scene.add(this.grupa);
    let ziarno = 7;
    const los = (a, b) => { ziarno = (ziarno * 16807) % 2147483647; return a + (ziarno / 2147483647) * (b - a); };
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), p = new THREE.Vector3(), s = new THREE.Vector3();

    const zar = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 1), new THREE.ShaderMaterial({ uniforms: this.u,
      vertexShader: /* glsl */ `${SZUM} varying vec3 vP; varying float vN;
        void main() {
          vec3 q = position * (0.75 + 0.5 * szum(position * 1.7 + instanceMatrix[3].xyz * 90.0));
          vec4 w = modelMatrix * instanceMatrix * vec4(q, 1.0); vP = w.xyz;
          vN = normalize(mat3(instanceMatrix) * normal).y; gl_Position = projectionMatrix * viewMatrix * w;
        }`,
      fragmentShader: /* glsl */ `${SZUM} uniform float czas, moc, jasnosc; varying vec3 vP; varying float vN;
        void main() {
          float n = szum(vP * 95.0) * 0.6 + szum(vP * 210.0) * 0.4, tchnienie = szum(vec3(vP.xz * 16.0, czas * 0.55));
          float g = smoothstep(0.30, 0.85, n + 0.55 * (tchnienie - 0.5) + 0.15 * vN) * moc; // spękana skorupa popiołu nad żarem
          gl_FragColor = vec4(vec3(0.0006) + mix(vec3(0.75, 0.05, 0.004), vec3(3.4, 0.95, 0.16), g) * g * jasnosc * 0.21, 1.0);
        }` }), 58);
    for (let i = 0; i < zar.count; i++) {
      const r = los(0.008, 0.017);
      p.set(los(x0 + 0.012, x1 - 0.012), y0 + 0.030 + r * 0.7 + 0.016 * los(0, 1), los(z0 + 0.03, z1 - 0.045));
      zar.setMatrixAt(i, m.compose(p, q.setFromEuler(e.set(los(0, 3), los(0, 6), los(0, 3))), s.set(r, r * 0.8, r * 1.15)));
    }

    const siatka = new THREE.PlaneGeometry(1, 1).translate(0, 0.5, 0), ile = 9, dane = new Float32Array(ile * 4);
    const plomien = new THREE.InstancedMesh(siatka, new THREE.ShaderMaterial({ uniforms: this.u, transparent: true, depthWrite: false, side: THREE.DoubleSide,
      blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor, // alfa celu = znacznik ruchu dla TAA
      vertexShader: /* glsl */ `attribute vec4 dane; uniform float moc; varying vec2 vUv; varying float vZ;
        void main() { // tafla obrócona do widza tylko wokół pionu
          vec3 o = instanceMatrix[3].xyz, k = cameraPosition - o; vec2 b = normalize(vec2(k.z, -k.x));
          vUv = vec2(uv.x * 2.0 - 1.0, uv.y); vZ = dane.x;
          gl_Position = projectionMatrix * viewMatrix * vec4(o + vec3(b.x, 0.0, b.y) * position.x * dane.y + vec3(0.0, position.y * dane.z * (0.35 + 0.65 * moc), 0.0), 1.0);
        }`,
      fragmentShader: /* glsl */ `${SZUM} uniform float czas, moc, jasnosc; varying vec2 vUv; varying float vZ;
        void main() {
          float t = czas * (1.0 + 0.25 * fract(vZ * 3.7)), y = vUv.y;
          float skret = (szum(vec3(vUv.x * 1.2, y * 2.2 - t * 2.1, vZ)) - 0.5) * 1.5 * y; // języki wiją się ku górze
          float n = szum(vec3((vUv.x + skret) * 2.6, y * 3.0 - t * 3.1, vZ + t * 0.35)) * 0.65 + szum(vec3((vUv.x + skret) * 6.0, y * 6.5 - t * 5.2, vZ + 9.0)) * 0.35;
          float ksztalt = (1.0 - pow(abs(vUv.x + skret), 1.6) * (1.0 + 2.2 * y)) * (1.0 - y);
          float a = smoothstep(0.30, 0.95, ksztalt * 0.95 + (n - 0.42) * 1.15) * smoothstep(0.0, 0.10, y) * smoothstep(1.0, 0.75, abs(vUv.x)) * moc;
          vec3 c = mix(vec3(0.95, 0.10, 0.006), vec3(3.2, 1.30, 0.22), smoothstep(0.10, 0.75, a)) * a;
          gl_FragColor = vec4(c * jasnosc * 0.24, min(1.0, a * 3.0));
        }` }), ile);
    for (let i = 0; i < ile; i++) {
      const f = i / (ile - 1);
      dane.set([los(0, 60), los(0.055, 0.10), los(0.10, 0.185), 0], i * 4);
      plomien.setMatrixAt(i, m.makeTranslation(los(x0 + 0.040, x1 - 0.040), y0 + 0.034, z0 + 0.05 + f * (z1 - z0 - 0.12)));
    }
    siatka.setAttribute('dane', new THREE.InstancedBufferAttribute(dane, 4));

    // Fajerki: żar prześwituje szczelinami między kręgami. Krążek leży tuż nad nimi i rysuje same szczeliny, rowek na pogrzebacz i poświatę na metalu
    const { fajerki, szczeliny } = skrzydlo, krag = new THREE.CircleGeometry(szczeliny.at(-1) + 0.03, 48).rotateX(-Math.PI / 2);
    krag.setAttribute('sila', new THREE.InstancedBufferAttribute(new Float32Array(fajerki.map((f) => f[3])), 1));
    const plyta = new THREE.InstancedMesh(krag, new THREE.ShaderMaterial({ uniforms: this.u, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -4, blending: plomien.material.blending,
      blendSrc: plomien.material.blendSrc, blendDst: plomien.material.blendDst, blendSrcAlpha: plomien.material.blendSrcAlpha, blendDstAlpha: plomien.material.blendDstAlpha,
      vertexShader: /* glsl */ `attribute float sila; varying vec3 vL, vK; varying float vS;
        void main() { vL = position; vS = sila; vec4 w = instanceMatrix * vec4(position, 1.0); vK = cameraPosition - w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: /* glsl */ `${SZUM} uniform float czas, moc, jasnosc; varying vec3 vL, vK; varying float vS;
        const float R[${szczeliny.length}] = float[](${szczeliny.map((r) => r.toFixed(4)).join(', ')});
        void main() {
          float r = length(vL.xz), px = max(length(fwidth(vL.xz)), 1e-5), swiatlo = 0.0, aureola = 0.0;
          vec3 k = vec3(vL.xz / max(r, 1e-4) * 1.6, vS * 9.0);
          for (int i = 0; i < ${szczeliny.length}; i++) { // żar przesuwa się pod kręgami, każda szczelina świeci nierówno
            float d = abs(r - R[i]), n = szum(k + vec3(0.0, 0.0, czas * 0.7 + float(i) * 3.0)), m = szum(k * 2.7 + vec3(czas * 1.9, float(i) * 5.0, -czas * 1.3));
            float z = (0.12 + 1.15 * smoothstep(0.28, 0.78, n * 0.6 + m * 0.4 + 0.06)) * (1.0 - 0.18 * float(i));
            swiatlo += z * clamp((0.0016 - d) / px + 0.5, 0.0, 1.0) * min(1.0, 0.0032 / px);
            aureola += z * exp(-d / 0.007);
          }
          vec2 q = abs(vL.xz) - vec2(0.0030, 0.0115);
          swiatlo += 0.8 * clamp(0.5 - max(q.x, q.y) / px, 0.0, 1.0) * min(1.0, 0.006 / px);
          float skos = mix(0.35, 1.0, normalize(vK).y); // pod małym kątem widać ściankę kręgu, a nie żar
          vec3 c = mix(vec3(1.0, 0.09, 0.006), vec3(3.0, 0.85, 0.12), clamp(swiatlo, 0.0, 1.0)) * swiatlo * skos + vec3(0.36, 0.030, 0.003) * aureola;
          float a = vS * moc * smoothstep(0.0, 0.012, ${(szczeliny.at(-1) + 0.03).toFixed(4)} - r);
          gl_FragColor = vec4(c * a * jasnosc, min(1.0, 2.0 * swiatlo * a));
        }` }), fajerki.length);
    fajerki.forEach(([x, y, z], i) => plyta.setMatrixAt(i, m.makeTranslation(x, y + 0.0006, z)));
    ogien.fajerka.value.fromArray(fajerki[0]);
    plyta.renderOrder = 4;
    for (const o of [zar, plomien, plyta]) { o.frustumCulled = false; this.grupa.add(o); }
    plomien.renderOrder = 5;
  }

  kolorBlasku() { return ogien.kolor.value; }

  get pali() { return this.skrzydlo.cel === 1; }

  // ciemno: noc bez żarówki, ekspozycja jest wtedy największa
  update(dt, ciemno = false) {
    this.u.jasnosc.value = ciemno ? 0.021 : 0.05;
    const s = this.skrzydlo, skok = s.t === 1 && this.dawne === 0; // przestawione od razu (ruch=palenisko, zrzuty)
    this.dawne = s.t;
    this.moc = THREE.MathUtils.clamp(skok ? 1 : this.moc + (this.pali && s.t > 0.35 ? dt / ROZPALANIE : this.pali ? 0 : -dt / GASNIECIE), 0, 1);
    this.grupa.visible = this.moc > 0;
    this.czas = this.u.czas.value = (this.czas + dt) % 600;
    const m = this.u.moc.value = THREE.MathUtils.smoothstep(this.moc, 0, 1), t = this.czas;
    const migot = 0.84 + 0.10 * Math.sin(t * 7.3 + 2 * Math.sin(t * 2.1)) + 0.06 * Math.sin(t * 17.9 + 1.7 * Math.sin(t * 5.3));
    // blask wychodzi otworem, więc uchylone drzwiczki go przysłaniają
    ogien.kolor.value.setRGB(1, 0.40, 0.11).multiplyScalar(0.3 * m * migot * THREE.MathUtils.smoothstep(s.t, 0.1, 0.9));
  }
}
