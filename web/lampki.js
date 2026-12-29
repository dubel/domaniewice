// Lampa naftowa na chlebaku i żarówka w lodówce. Obie świecą analitycznie (web/probes.js), więc nie potrzebują bake'u.
import * as THREE from 'three';
import { SZUM } from './ogien.js';
import { lampkaLodowki, nafta } from './probes.js';

const ZAPALKA = 0.95, ROZPALANIE = 1.6, GASNIECIE = 0.35; // sekundy: potarcie i przyłożenie zapałki, wzrost płomienia, zdmuchnięcie

// Płaski knot leży wzdłuż osi x (model lampy, blender/wnetrze.py), jego wierzch to `knot`; klosz: siatka z materiałem banka_lampy
export class LampaNaftowa {
  constructor(scene, klosz, dzwiek) {
    Object.assign(this, { klosz, dzwiek, pan: 0, wl: false, moc: 0, zwloka: 0, czas: 0, podmuch: 9, nastepny: 3 });
    klosz.geometry.computeBoundingBox();
    const b = klosz.geometry.boundingBox.clone().applyMatrix4(klosz.matrixWorld), s = b.getCenter(new THREE.Vector3());
    this.knot = new THREE.Vector3(s.x, b.min.y + 0.037, s.z);
    this.miejsce = nafta.miejsce.value.copy(this.knot).add(new THREE.Vector3(0, 0.016, 0));
    this.pudlo = new THREE.Box3(new THREE.Vector3(s.x - 0.075, b.min.y - 0.12, s.z - 0.075), new THREE.Vector3(s.x + 0.075, b.max.y, s.z + 0.075)); // cel dla celownika
    this.u = { czas: { value: 0 }, moc: { value: 0 }, chwianie: { value: 0 }, jasnosc: { value: 0 } };
    this.plomien = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).translate(0, 0.5, 0), new THREE.ShaderMaterial({ uniforms: this.u, transparent: true, depthWrite: false, side: THREE.DoubleSide,
      blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor, // alfa celu = znacznik ruchu dla TAA
      vertexShader: /* glsl */ `uniform float moc; varying vec2 vUv; varying float vBok;
        void main() { // tafla obrócona do widza wokół pionu; z boku knota płomień jest węższy
          vec3 o = modelMatrix[3].xyz, k = cameraPosition - o; vec2 b = normalize(vec2(k.z, -k.x));
          vBok = mix(0.55, 1.0, abs(b.x)); vUv = vec2(uv.x * 2.0 - 1.0, uv.y);
          gl_Position = projectionMatrix * viewMatrix * vec4(o + vec3(b.x, 0.0, b.y) * position.x * 0.056 + vec3(0.0, position.y * 0.062, 0.0), 1.0);
        }`,
      fragmentShader: /* glsl */ `${SZUM} uniform float czas, moc, chwianie, jasnosc; varying vec2 vUv; varying float vBok;
        void main() {
          float y = vUv.y;
          float wys = (0.30 + 0.42 * moc) * (1.0 + 0.10 * (szum(vec3(czas * 1.3, 2.0, 5.0)) - 0.5) + chwianie * 0.55 * (szum(vec3(czas * 9.0, 7.0, 1.0)) - 0.5)); // wysokość oddycha, w podmuchu skacze
          float h = y / wys, x = (vUv.x + (szum(vec3(czas * 1.1, y * 1.5 - czas * 0.8, 3.0)) - 0.5) * (0.16 + 1.6 * chwianie) * h * h) / vBok; // czubek pływa, podstawa siedzi na knocie
          float brzeg = 0.62 * pow(clamp(h + 0.08, 0.0, 1.0), 0.16) * pow(clamp(1.0 - h, 0.0, 1.0), 0.42) * (1.0 + 0.16 * sin(h * 3.1)); // liść: szeroki dół, zaokrąglony wierzch
          brzeg *= 1.0 - 0.10 * szum(vec3(x * 3.0, czas * 2.0, h * 2.0));
          float w = smoothstep(brzeg, brzeg * 0.55 - 0.04, abs(x)) * step(h, 1.0) * smoothstep(0.0, 0.05, y);
          float zolty = smoothstep(0.10, 0.42, h) * (0.75 + 0.25 * smoothstep(1.0, 0.6, h)), srodek = 1.0 - smoothstep(0.0, 0.7, abs(x) / max(brzeg, 0.01));
          vec3 c = mix(vec3(0.05, 0.10, 0.42) * (0.35 + 0.65 * (1.0 - srodek)), mix(vec3(2.4, 0.72, 0.07), vec3(3.9, 1.75, 0.30), srodek * smoothstep(0.15, 0.6, h)), zolty);
          gl_FragColor = vec4(c * w * jasnosc * smoothstep(0.0, 0.25, moc), min(1.0, w * 2.0) * step(0.001, moc));
        }` }));
    this.plomien.position.copy(this.knot);
    Object.assign(this.plomien, { frustumCulled: false, renderOrder: 5, visible: false });
    scene.add(this.plomien);
  }

  get opis() { return this.wl ? 'zgaś lampę naftową' : 'zapal lampę naftową'; }

  przelacz(natychmiast = false) {
    this.wl = !this.wl;
    if (natychmiast) { this.moc = this.wl ? 1 : 0; return; }
    this.zwloka = this.wl ? ZAPALKA : 0.12;
    this.dzwiek.lampaNaftowa(this.wl, ZAPALKA, this.pan);
  }

  // ciemno: noc bez żarówki, ekspozycja jest wtedy największa; pan: skąd słychać
  update(dt, { ciemno = false, pan = 0 } = {}) {
    this.pan = pan;
    this.zwloka = Math.max(0, this.zwloka - dt);
    if (!this.zwloka) this.moc = THREE.MathUtils.clamp(this.moc + (this.wl ? dt / ROZPALANIE : -dt / GASNIECIE), 0, 1);
    this.plomien.visible = this.moc > 0;
    const { emissive } = this.klosz.material;
    if (!this.moc) { nafta.kolor.value.setRGB(0, 0, 0); emissive.setRGB(0, 0, 0); return; }
    const t = this.czas = this.u.czas.value = (this.czas + dt) % 600;
    // Zwykle pali się równo i tylko lekko faluje; co kilka sekund przeciąg albo pęcherzyk nafty nim szarpnie
    this.podmuch += dt;
    if (this.podmuch > this.nastepny) { this.podmuch = 0; this.nastepny = 2.5 + 6 * Math.random(); this.sila = 0.35 + 0.65 * Math.random(); }
    const rozpala = this.wl ? 1 - this.moc : 0, ch = this.u.chwianie.value = Math.min(1, (this.sila ?? 0.5) * Math.exp(-this.podmuch * 2.2) * Math.min(1, this.podmuch * 8) + 0.6 * rozpala);
    const m = this.u.moc.value = THREE.MathUtils.smoothstep(this.moc, 0, 1);
    const migot = 0.93 + 0.045 * Math.sin(t * 2.3 + 1.6 * Math.sin(t * 0.9)) + 0.02 * Math.sin(t * 11.7 + 2 * Math.sin(t * 3.1)) + ch * 0.26 * Math.sin(t * 31 + 3 * Math.sin(t * 13)) - 0.10 * ch;
    this.u.jasnosc.value = (ciemno ? 0.018 : 0.040) * (0.9 + 0.1 * migot);
    nafta.kolor.value.setRGB(1, 0.50, 0.17).multiplyScalar(0.06 * m * migot);
    emissive.setRGB(1, 0.52, 0.18).multiplyScalar(0.006 * m * migot); // szkło łapie poświatę
    this.klosz.material.emissiveIntensity = 1;
  }
}

// Żaróweczka pod zamrażalnikiem: wyłącznik krańcowy zapala ją, gdy drzwi ledwo się uchylą
export class LampkaLodowki {
  constructor(scene, skrzydlo) {
    this.skrzydlo = skrzydlo;
    this.banka = new THREE.Mesh(new THREE.SphereGeometry(0.013, 20, 14).scale(1, 1.35, 1), new THREE.MeshBasicMaterial());
    this.banka.position.copy(lampkaLodowki.miejsce.value);
    const oprawka = new THREE.Mesh(new THREE.CylinderGeometry(0.0095, 0.0095, 0.022, 18).translate(0, 0.024, 0), new THREE.MeshBasicMaterial({ color: 0x2b2a26 }));
    this.banka.add(oprawka);
    this.oprawka = oprawka.material;
    scene.add(this.banka);
  }

  // Zwraca true w chwili, gdy wyłącznik krańcowy pstryknie
  update(ciemno = false) {
    const { t } = this.skrzydlo, wl = t > 0.04, pstryk = this.wl !== undefined && wl !== this.wl;
    this.wl = wl;
    this.banka.visible = t > 0;
    this.banka.material.color.setRGB(1, 0.80, 0.52).multiplyScalar(wl ? (ciemno ? 0.35 : 1.3) : 0.004);
    this.oprawka.color.setRGB(0.10, 0.08, 0.055).multiplyScalar(wl ? (ciemno ? 0.35 : 1) : 0.1);
    lampkaLodowki.kolor.value.setRGB(1, 0.80, 0.54).multiplyScalar(wl ? 0.042 : 0);
    lampkaLodowki.uchyl.value = THREE.MathUtils.smoothstep(t, 0.1, 0.8);
    return pstryk;
  }
}
