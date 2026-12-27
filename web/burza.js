// Burza: co kilkanaście sekund wyładowanie na horyzoncie. Piorun to wstęga z łamaną i odnogami narysowana za wszystkim innym
// (zasłaniają ją drzewa i domy), rozjaśnienie chmur wokół liczy kopuła nieba, a błysk na scenie to mnożnik po ekspozycji
// (post.js): światło w burzy pochodzi z nieba, więc jego krótkie rozjaśnienie nie wymaga przeliczania wariantów.
// Grzmot przychodzi z opóźnieniem jak w naturze, 1 km ≈ 3 s.
import * as THREE from 'three';

const los = (a, b) => a + Math.random() * (b - a);
const BARWA = new THREE.Color(0.86, 0.93, 1.15);
const MAKS_ODCINKOW = 420;

// Łamana od a do b (kąty: azymut, wysokość) z przesunięciami środka odcinków
function lamana(a, b, glebokosc, rozrzut) {
  let p = [a, b];
  for (let i = 0, r = rozrzut; i < glebokosc; i++, r *= 0.54) {
    p = p.flatMap((q, k) => {
      const n = p[k + 1];
      return n ? [q, [(q[0] + n[0]) / 2 + los(-r, r), (q[1] + n[1]) / 2 + los(-r, r) * 0.45]] : [q];
    });
  }
  return p;
}

export class Burza {
  // niebo: Niebo (uniformy błysku kopuły); pipeline.blysk: Vector3; grzmot(km, azymut): dźwięk
  constructor(scene, niebo, pipeline, grzmot) {
    Object.assign(this, { niebo, pipeline, grzmot, trwa: false, doNastepnej: 0, wiek: 9, uderzenia: [], licznik: 0 });
    const g = this.siatka = new THREE.BufferGeometry(), n = MAKS_ODCINKOW * 4;
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute('brzeg', new THREE.BufferAttribute(new Float32Array(n * 2), 2).setUsage(THREE.DynamicDrawUsage)); // -1..1 w poprzek, jasność
    g.setIndex(Array.from({ length: MAKS_ODCINKOW }, (_, i) => [0, 1, 2, 2, 1, 3].map((k) => i * 4 + k)).flat());
    this.piorun = new THREE.Mesh(g, new THREE.ShaderMaterial({
      uniforms: { barwa: { value: new THREE.Color() } }, transparent: true, depthWrite: false, side: THREE.DoubleSide,
      blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor, // alfa celu = znacznik ruchu dla TAA
      vertexShader: 'attribute vec2 brzeg; varying vec2 vB; void main() { vB = brzeg; gl_Position = (projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position, 1.0)).xyww; }',
      fragmentShader: /* glsl */ `uniform vec3 barwa; varying vec2 vB;
        void main() {
          float x = abs(vB.x), rdzen = smoothstep(0.17, 0.09, x), luna = 0.05 * pow(1.0 - x, 3.0);
          gl_FragColor = vec4(barwa * vB.y * (rdzen + luna), 0.9);
        }`,
    }));
    this.piorun.frustumCulled = false;
    this.piorun.visible = false;
    this.piorun.renderOrder = -9; // zaraz po kopule
    scene.add(this.piorun);
  }

  // jasnosc: luminancja horyzontu; mgla: gęstość z pipeline (niebo za nią blednie, piorun ma zostać widoczny)
  ustaw(trwa, jasnosc, mgla) {
    if (trwa && !this.trwa) this.doNastepnej = 2.5;
    Object.assign(this, { trwa, jasnosc, przezMgle: Math.exp(mgla * 296) });
    if (!trwa) { this.wiek = 9; this.zgas(); }
  }

  zgas() {
    this.piorun.visible = false;
    this.pipeline.blysk.set(0, 0, 0);
    this.niebo.u.blysk.value.setRGB(0, 0, 0);
  }

  // Nowe wyładowanie w kierunku azymut [rad od +X ku +Z]; widoczne: z piorunem albo sam błysk za chmurami
  uderz(azymut, km = los(0.8, 6), widoczny = true) {
    this.wiek = 0;
    this.licznik++;
    this.sila = THREE.MathUtils.clamp(1.25 - km / 7, 0.4, 1.1);
    // Główne i najwyżej dwa słabsze powtórzenia: krótka seria, bez stroboskopu
    this.uderzenia = [[0, 1]];
    for (let t = 0, i = Math.floor(los(0, 3)); i > 0; i--) this.uderzenia.push([t += los(0.14, 0.3), los(0.35, 0.65)]);
    this.niebo.u.blyskKier.value.set(Math.cos(azymut), 0.25, Math.sin(azymut)).normalize();
    this.piorun.visible = widoczny;
    if (widoczny) this.rysuj(azymut, km);
    this.grzmot(km, azymut);
  }

  rysuj(azymut, km) {
    const { position, brzeg } = this.siatka.attributes, P = position.array, B = brzeg.array;
    let n = 0;
    const kier = ([a, w]) => new THREE.Vector3(Math.cos(a) * Math.cos(w), Math.sin(w), Math.sin(a) * Math.cos(w));
    const wstega = (pkt, szer, jasno, zanik) => {
      const d = pkt.map(kier);
      for (let i = 0; i + 1 < d.length && n < MAKS_ODCINKOW; i++, n++) {
        const bok = d[i + 1].clone().sub(d[i]).cross(d[i]).normalize();
        [[i, -1], [i, 1], [i + 1, -1], [i + 1, 1]].forEach(([k, s], j) => {
          const u = k / (d.length - 1), v = d[k].clone().addScaledVector(bok, s * szer * (1 - 0.6 * zanik * u)).multiplyScalar(200), o = n * 4 + j;
          v.toArray(P, o * 3);
          B[o * 2] = s; B[o * 2 + 1] = jasno * (1 - zanik * u);
        });
      }
    };
    const gora = THREE.MathUtils.clamp(0.62 - km * 0.055, 0.26, 0.6) * los(0.85, 1.15), szer = 0.0145 * THREE.MathUtils.clamp(1.25 - km / 9, 0.55, 1.1);
    const pien = lamana([azymut + los(-0.14, 0.14), gora], [azymut, -0.02], 6, 0.052 * gora / 0.4);
    wstega(pien, szer, 1, 0);
    for (let i = Math.floor(los(3, 7)); i > 0; i--) {
      const k = Math.floor(los(4, pien.length * 0.72)), [a, w] = pien[k], dl = los(0.10, 0.45) * w, bok = Math.random() < 0.5 ? -1 : 1;
      const galaz = lamana([a, w], [a + bok * dl * los(0.4, 1), w - dl], 4, 0.016);
      wstega(galaz, szer * 0.6, 0.5, 0.9);
      if (Math.random() < 0.5) { const [a2, w2] = galaz[6]; wstega(lamana([a2, w2], [a2 + bok * dl * 0.35, w2 - dl * 0.3], 3, 0.010), szer * 0.42, 0.28, 0.9); }
    }
    this.siatka.setDrawRange(0, n * 6);
    position.needsUpdate = brzeg.needsUpdate = true;
  }

  // zarowka: izba, w której stoi kamera, świeci własnym światłem, więc błysk z okna niewiele w niej zmienia
  update(dt, camera, zarowka) {
    if (!this.trwa) return;
    this.doNastepnej -= dt;
    if (this.doNastepnej <= 0) {
      const d = camera.getWorldDirection(new THREE.Vector3()), przed = Math.random() < 0.65; // częściej tam, gdzie się patrzy
      this.uderz(Math.atan2(d.z, d.x) + (przed ? los(-0.6, 0.6) : los(-Math.PI, Math.PI)), los(0.8, 6), Math.random() < 0.75);
      this.doNastepnej = 7 - Math.log(1 - Math.random()) * 8;
    }
    if (this.wiek > 2) return;
    this.wiek += dt;
    let j = 0;
    for (const [t, s] of this.uderzenia) if (this.wiek >= t) j = Math.max(j, s * Math.exp(-(this.wiek - t) / 0.085));
    if (this.wiek > 1.2) { this.wiek = 9; this.zgas(); return; }
    // Błysk ma stałą moc, więc im ciemniej, tym więcej razy przebija zastane światło
    const zysk = THREE.MathUtils.clamp(0.20 / this.jasnosc, 0.5, 9) * this.sila * j, { blysk } = this.pipeline;
    blysk.set(BARWA.r, BARWA.g, BARWA.b).multiplyScalar(zysk * (zarowka ? 0.12 : 1));
    const niebo = this.jasnosc * this.przezMgle * this.sila * j;
    this.niebo.u.blysk.value.copy(BARWA).multiplyScalar(niebo * 1.6);
    this.piorun.material.uniforms.barwa.value.copy(BARWA).multiplyScalar(this.jasnosc * this.przezMgle * 40 * Math.min(1, j * 1.6) / (1 + zysk * 0.5));
    if (j < 0.03) this.piorun.visible = false;
  }
}
