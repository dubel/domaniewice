// Niebo i deszcz. Kopuła ma ten sam rozkład jasności co niebo w bakerze (horyzont → zenit z pierwiastkiem z wysokości),
// do tego chmury, tarcza słońca i gwiazdy. Deszcz to smugi w pudle wokół kamery, bez tych pod dachem.
import * as THREE from 'three';
import { pada } from './swiatlo.js';

const SZUM = /* glsl */ `
  float los(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
  float szum(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(los(i), los(i + vec2(1, 0)), f.x), mix(los(i + vec2(0, 1)), los(i + vec2(1, 1)), f.x), f.y); }
  float fbm(vec2 p) { float s = 0.0, a = 0.5; for (int i = 0; i < 5; i++) { s += a * szum(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p; a *= 0.5; } return s; }`;

export class Niebo {
  constructor(scene) {
    const u = this.u = { zenit: { value: new THREE.Color() }, horyzont: { value: new THREE.Color() }, slonceKier: { value: new THREE.Vector3(0, 1, 0) },
      slonce: { value: new THREE.Color(0, 0, 0) }, chmury: { value: 1 }, gwiazdy: { value: 0 }, noc: { value: 0 },
      burza: { value: 0 }, blysk: { value: new THREE.Color(0, 0, 0) }, blyskKier: { value: new THREE.Vector3(1, 0, 0) } };
    const kopula = new THREE.Mesh(new THREE.SphereGeometry(280, 48, 24), new THREE.ShaderMaterial({
      uniforms: u, side: THREE.BackSide, depthWrite: false, depthTest: true,
      vertexShader: 'varying vec3 vKier; void main() { vKier = position; vec4 p = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position, 1.0); gl_Position = p.xyww; }',
      fragmentShader: /* glsl */ `
        varying vec3 vKier; uniform vec3 zenit, horyzont, slonceKier, slonce, blysk, blyskKier; uniform float chmury, gwiazdy, noc, burza;
        ${SZUM}
        void main() {
          vec3 d = normalize(vKier);
          float y = max(d.y, 0.0);
          vec3 c = mix(horyzont, zenit, sqrt(y));
          float jasnosc = dot(horyzont, vec3(0.3333));
          vec2 p = d.xz / (y + 0.18);
          // pochmurno: warstwa o łagodnych różnicach; słonecznie: rozproszone obłoki
          float f = fbm(p * 1.3 + 7.0), g = smoothstep(0.52, 0.82, f) * smoothstep(0.02, 0.25, y);
          float cosS = max(dot(d, slonceKier), 0.0);
          vec3 oblok = jasnosc * vec3(1.35) + slonce * 0.10 * (0.6 + pow(cosS, 4.0));
          c = mix(mix(c, oblok, g * 0.75 * (1.0 - 0.8 * noc)), c * mix(0.86 + 0.28 * f, 0.35 + 1.25 * smoothstep(0.25, 0.8, f), burza), chmury);
          if (blysk.g > 0.0) { // chmury podświetlone od środka wokół wyładowania
            float b = max(dot(d, blyskKier), 0.0);
            c += blysk * (0.10 + 0.5 * pow(b, 6.0) + 1.3 * pow(b, 40.0)) * (0.3 + 1.4 * f);
          }
          c += slonce * ((1.0 - chmury) * (pow(cosS, 900.0) * 6.0 + pow(cosS, 60.0) * 0.25 + pow(cosS, 6.0) * 0.05));
          if (gwiazdy > 0.0) {
            vec2 q = vec2(atan(d.z, d.x) * 90.0, asin(d.y) * 90.0), k = floor(q);
            float s = los(k), r = length(fract(q) - 0.5 - 0.3 * (vec2(los(k + 9.0), los(k + 17.0)) - 0.5));
            c += gwiazdy * vec3(0.9, 0.95, 1.0) * step(0.985, s) * smoothstep(0.16, 0.0, r) * (0.3 + 60.0 * (s - 0.985)) * smoothstep(0.03, 0.3, d.y);
          }
          gl_FragColor = vec4(c, 1.0);
        }`,
    }));
    kopula.frustumCulled = false;
    kopula.renderOrder = -10; // przed szybami; głębię i tak ma najdalszą
    scene.add(kopula);

    const N = 9000, g = new THREE.InstancedBufferGeometry(), los = new Float32Array(N * 4).map(() => Math.random());
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0]), 3));
    g.setAttribute('los', new THREE.InstancedBufferAttribute(los, 4));
    g.setIndex([0, 1, 2, 0, 2, 3]);
    g.instanceCount = N;
    this.deszcz = new THREE.Mesh(g, new THREE.ShaderMaterial({
      uniforms: { czas: { value: 0 }, wysokosc: { value: 900 }, barwa: u.horyzont }, transparent: true, depthWrite: false, side: THREE.DoubleSide,
      blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor, // alfa celu = znacznik ruchu dla TAA
      vertexShader: /* glsl */ `attribute vec4 los; uniform float czas, wysokosc; varying float vA, vBok;
        void main() {
          const vec3 PUDLO = vec3(16.0, 9.0, 16.0);
          vec3 p = los.xyz * PUDLO; p.y -= czas * (7.5 + los.w * 1.5);
          p = mod(p - cameraPosition, PUDLO) - PUDLO * 0.5 + cameraPosition;
          vec3 bok = normalize(cross(p - cameraPosition, vec3(0, 1, 0)));
          float d = length(p - cameraPosition);
          bool dach = p.z < 0.25 && p.z > -7.6 && p.x > -0.35 && p.x < (p.z > -4.1 ? 7.5 : 5.2) && p.y < 4.2; // pod połaciami sucho
          vA = dach || d < 0.6 ? 0.0 : smoothstep(8.0, 4.0, d) * smoothstep(0.6, 2.0, d) * 0.26;
          // Kreska ma ok. piksela szerokości: rysuje się szersza, z miękkim brzegiem i odpowiednio słabsza, inaczej wychodzą schodki
          float pol = max(0.0008, d * 0.0005), miekka = max(pol, 2.4 * d / (projectionMatrix[1][1] * wysokosc));
          vA *= min(1.0, 2.0 * pol / miekka); vBok = position.x;
          p += bok * position.x * miekka + vec3(0.015, 0.26, 0.01) * position.y;
          gl_Position = vA > 0.0 ? projectionMatrix * viewMatrix * vec4(p, 1.0) : vec4(2.0, 2.0, 2.0, 1.0);
        }`,
      fragmentShader: 'uniform vec3 barwa; varying float vA, vBok; void main() { gl_FragColor = vec4(barwa * 1.25, vA * (1.0 - abs(vBok))); }',
    }));
    this.deszcz.frustumCulled = false;
    this.deszcz.visible = false;
    scene.add(this.deszcz);
  }

  ustaw(swiatlo) {
    const { u } = this, { zenit, horyzont, slonce } = swiatlo.niebo, noc = swiatlo.pora === 'noc', pogodnie = swiatlo.pogoda === 'słońce';
    u.zenit.value.copy(zenit);
    u.horyzont.value.copy(horyzont);
    u.chmury.value = pogodnie ? 0 : 1;
    u.gwiazdy.value = noc && pogodnie ? 0.05 : 0;
    u.noc.value = noc ? 1 : 0;
    if (noc && pogodnie) { u.zenit.value.multiplyScalar(0.25); u.horyzont.value.multiplyScalar(0.6); }
    u.slonce.value.setRGB(0, 0, 0);
    if (slonce) {
      u.slonceKier.value.set(...slonce.sunDirection);
      u.slonce.value.setRGB(...slonce.sunColor).multiplyScalar(slonce.sunIrradiance);
    }
    this.deszcz.visible = pada(swiatlo.pogoda);
    u.burza.value = swiatlo.pogoda === 'burza' ? 1 : 0;
  }

  update(dt, wysokosc) { this.deszcz.material.uniforms.wysokosc.value = wysokosc; this.deszcz.material.uniforms.czas.value = (this.deszcz.material.uniforms.czas.value + dt) % 600; }
}
