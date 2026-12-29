// Pyłki i muszki na dworze oraz kurz w izbach. Kurz: drobiny widać tylko tam, gdzie pada na nie słońce. Smuga jest liczona wprost: drobina cofnięta wzdłuż
// kierunku słońca musi trafić w światło okna albo otwartych drzwi, więc nie trzeba mapy cieni.
import * as THREE from 'three';

const ILE = 5000, OTWORY = 4;

export class Kurz {
  // otwory: [{ min, max }] prostokąty w ścianach (osie three), jeden wymiar zerowy
  constructor(scene, otwory) {
    const g = new THREE.BufferGeometry(), los = new Float32Array(ILE * 4).map(() => Math.random());
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(ILE * 3), 3));
    g.setAttribute('los', new THREE.BufferAttribute(los, 4));
    this.u = { czas: { value: 0 }, slonceKier: { value: new THREE.Vector3(0, 1, 0) }, slonce: { value: new THREE.Color() }, wysokosc: { value: 900 },
      oMin: { value: otwory.map((o) => o.min) }, oMax: { value: otwory.map((o) => o.max) } };
    this.siatka = new THREE.Points(g, new THREE.ShaderMaterial({
      uniforms: this.u, transparent: true, depthWrite: false,
      blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor, // alfa celu = znacznik ruchu dla TAA
      vertexShader: /* glsl */ `
        attribute vec4 los; uniform float czas, wysokosc; uniform vec3 slonceKier, oMin[${OTWORY}], oMax[${OTWORY}]; varying float vA;
        void main() {
          const vec3 LO = vec3(0.2, -0.2, -7.2), ROZ = vec3(7.0, 2.5, 7.0);
          vec3 q = los.xyz * ROZ + vec3(0.012, -0.004, 0.009) * czas * (los.w - 0.4);
          q += 0.05 * vec3(sin(czas * 0.31 + los.w * 40.0), sin(czas * 0.23 + los.x * 50.0), cos(czas * 0.27 + los.y * 45.0));
          vec3 p = LO + mod(q, ROZ);
          float smuga = 0.0;
          for (int i = 0; i < ${OTWORY}; i++) {
            bool front = oMax[i].x - oMin[i].x < 0.01;
            float t = front ? (oMin[i].x - p.x) / min(slonceKier.x, -1e-3) : (oMin[i].z - p.z) / max(slonceKier.z, 1e-3);
            vec3 h = p + slonceKier * t;
            vec3 brzeg = min(h - oMin[i], oMax[i] - h);
            smuga = max(smuga, step(0.0, t) * smoothstep(0.0, 0.05, front ? min(brzeg.y, brzeg.z) : min(brzeg.x, brzeg.y)));
          }
          vec4 v = viewMatrix * vec4(p, 1.0);
          float d = -v.z, px = wysokosc * 0.0011 * (0.5 + los.w * los.w) / max(d, 0.1);
          // mniejsze niż piksel: stały rozmiar i słabsza jasność; błysk przy obracaniu się drobiny
          vA = smuga * smoothstep(0.25, 0.7, d) * smoothstep(5.0, 2.5, d) * min(1.0, px * px) * (0.35 + 0.65 * pow(0.5 + 0.5 * sin(czas * (0.6 + los.x) + los.y * 60.0), 3.0));
          gl_PointSize = clamp(px, 1.0, 5.0) + 1.0;
          gl_Position = vA > 0.002 ? projectionMatrix * v : vec4(2.0, 2.0, 2.0, 1.0);
        }`,
      fragmentShader: 'uniform vec3 slonce; varying float vA; void main() { float a = vA * smoothstep(0.5, 0.15, length(gl_PointCoord - 0.5)); gl_FragColor = vec4(slonce * a, min(1.0, 4.0 * a)); }',
    }));
    this.siatka.frustumCulled = false;
    this.siatka.visible = false;
    scene.add(this.siatka);
  }

  ustaw(slonce) { // metadane wariantu ze słońcem albo null
    this.siatka.visible = !!slonce;
    if (!slonce) return;
    this.u.slonceKier.value.set(...slonce.sunDirection);
    this.u.slonce.value.setRGB(...slonce.sunColor).multiplyScalar(slonce.sunIrradiance * 0.07);
  }

  update(dt, wysokosc) { this.u.czas.value += dt; this.u.wysokosc.value = wysokosc; }
}

// Majowe powietrze na dworze: jasne pyłki niesione wiatrem i roje muszek pod drzewami. Drobiny krążą w sześcianie wokół kamery.
export class Pylki {
  constructor(scene, dom) { // dom: Box3 budynku, w środku drobin nie ma
    const N = 1400, BOK = 14, g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 3), 3));
    g.setAttribute('los', new THREE.BufferAttribute(new Float32Array(N * 4).map(() => Math.random()), 4));
    this.u = { czas: { value: 0 }, wysokosc: { value: 900 }, barwa: { value: new THREE.Color() }, wiatr: { value: 1 }, domMin: { value: dom.min }, domMax: { value: dom.max } };
    this.siatka = new THREE.Points(g, new THREE.ShaderMaterial({
      uniforms: this.u, transparent: true, depthWrite: false,
      blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor,
      vertexShader: /* glsl */ `
        attribute vec4 los; uniform float czas, wysokosc, wiatr; uniform vec3 domMin, domMax; varying float vA, vMucha;
        void main() {
          vMucha = step(0.88, los.w);
          vec3 q = los.xyz * ${BOK.toFixed(1)}, p;
          if (vMucha > 0.5) { // rój: osiem punktów stałych w świecie, muszki krążą nerwowo wokół nich
            float r = floor(los.x * 8.0); vec3 o = vec3(-6.0 + 5.0 * r + 2.0 * sin(r * 5.1), 1.7 + 0.5 * sin(r * 2.3), mix(-8.6, 5.0, step(4.0, mod(r * 3.0, 8.0))) + sin(r * 7.7));
            float t = czas * (1.1 + los.y * 1.6) + los.z * 60.0;
            p = o + vec3(sin(t * 1.3) + 0.4 * sin(t * 4.1), 0.6 * sin(t * 1.7 + 1.0) + 0.25 * sin(t * 5.3), cos(t * 1.1) + 0.4 * cos(t * 3.7)) * (0.2 + 0.35 * los.y);
          } else {
            q += vec3(0.22, -0.02 - 0.03 * los.w, 0.09) * wiatr * czas * (0.6 + los.w) + 0.18 * vec3(sin(czas * 0.7 + los.w * 40.0), sin(czas * 0.9 + los.x * 50.0), cos(czas * 0.6 + los.y * 45.0));
            p = mod(q - cameraPosition, ${BOK.toFixed(1)}) - ${(BOK / 2).toFixed(1)} + cameraPosition;
          }
          vec3 w = step(domMin, p) * step(p, domMax);
          vec4 v = viewMatrix * vec4(p, 1.0);
          float d = -v.z, px = wysokosc * mix(0.0016, 0.0022, vMucha) * (0.6 + 0.8 * los.z) / max(d, 0.1);
          vA = (1.0 - w.x * w.y * w.z) * smoothstep(0.4, 1.0, d) * smoothstep(${(BOK / 2).toFixed(1)}, 4.0, d * (1.0 - 0.5 * vMucha)) * min(1.0, px * px) * mix(0.55, 0.8, vMucha);
          gl_PointSize = clamp(px, 1.0, 5.0) + 1.0;
          gl_Position = vA > 0.004 ? projectionMatrix * v : vec4(2.0, 2.0, 2.0, 1.0);
        }`,
      fragmentShader: 'uniform vec3 barwa; varying float vA, vMucha; void main() { float a = vA * smoothstep(0.5, 0.2, length(gl_PointCoord - 0.5)); gl_FragColor = vec4(barwa * mix(1.0, 0.03, vMucha) * a, a); }',
    }));
    this.siatka.frustumCulled = false;
    scene.add(this.siatka);
  }

  ustaw(widac, barwa, wiatr) { this.siatka.visible = widac; this.u.barwa.value.copy(barwa); this.u.wiatr.value = wiatr; }

  update(dt, wysokosc) { this.u.czas.value += dt; this.u.wysokosc.value = wysokosc; }
}
