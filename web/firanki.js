// Falowanie firanek: shader wybrzusza tkaninę w głąb izby, mocniej ku dołowi i przy otwartym oknie. Światło siedzi
// na wierzchołkach i nie zależy od normalnej, więc zostaje bez zmian.
import * as THREE from 'three';

const OKNA = ['okno_W1_l', 'okno_W2_l', 'okno_W3_l'];
const WIATR = { 'mgła': 0.55, deszcz: 1.35, burza: 1.8 }; // względem pochmurnego dnia

export class Firanki {
  constructor(skrzydla) {
    this.okna = OKNA.map((n) => skrzydla.poz(n));
    this.u = { firCzas: { value: 0 }, firWiatr: { value: new THREE.Vector3() } }; // faza fali; siła przy oknie W1, W2, W3
    this.czas = 0;
  }

  static dotyczy(m) { return /^(firanka|zaslona$)/.test(m.name); }

  naloz(material) {
    const przed = material.onBeforeCompile, klucz = material.customProgramCacheKey(), krotka = material.name === 'zaslona' ? '3.0' : '1.0';
    material.onBeforeCompile = (s, r) => {
      przed.call(material, s, r);
      Object.assign(s.uniforms, this.u);
      s.vertexShader = s.vertexShader.replace('void main() {', 'uniform float firCzas; uniform vec3 firWiatr;\nvoid main() {')
        .replace('#include <begin_vertex>', /* glsl */ `#include <begin_vertex>
        {
          // Siatki leżą w układzie świata: z wybiera okno, y mówi, jak daleko od karnisza
          vec3 p = transformed;
          float sila = p.z > -2.8 ? firWiatr.z : p.z > -4.9 ? firWiatr.y : firWiatr.x;
          float t = clamp((2.12 - p.y) / 1.3, 0.0, 1.25), zwis = t * sqrt(t) * ${krotka};
          float brzuch = 0.62 + 0.38 * sin(firCzas * 0.9 + p.z * 1.7) * sin(firCzas * 0.37 + 1.3);
          float fala = 0.20 * sin(p.z * 7.0 - firCzas * 2.3 + p.y * 2.6) + 0.10 * sin(p.z * 15.0 + firCzas * 3.7 - p.y * 5.0);
          transformed.x += sila * zwis * max(brzuch + fala, -0.05);
          transformed.y += 0.9 * sila * sila * zwis * brzuch; // wydęta firanka podnosi dolny brzeg
          transformed.z += sila * zwis * 0.12 * sin(firCzas * 1.3 + p.y * 3.0);
        }`);
    };
    material.customProgramCacheKey = () => `${klucz}|firanka${krotka}`;
  }

  // Siła = wychylenie dołu w metrach: szczelina w zamkniętym oknie, przeciąg w otwartym, do tego podmuch, który rusza skrzydłem
  update(dt, pogoda) {
    const w = this.u.firWiatr.value;
    this.czas += dt;
    this.okna.forEach((s, i) => {
      const t = this.czas + i * 17.3, zryw = 0.5 + 0.3 * Math.sin(t * 0.43) + 0.2 * Math.sin(t * 1.07 + 2), otw = s.t * s.t;
      const cel = 0.008 + otw * (i === 2 ? 0.6 : 1) * ( // w kuchni pod oknem stoi zastawiony stół
        0.15 * zryw * (WIATR[pogoda] ?? 1) + 0.16 * s.sila * Math.sin(Math.PI * s.podmuch) ** 2);
      w.setComponent(i, w.getComponent(i) + (cel - w.getComponent(i)) * (1 - Math.exp(-dt * 1.8)));
    });
    this.u.firCzas.value += dt * (0.7 + 3 * Math.max(w.x, w.y, w.z)); // silniejszy wiatr, szybsza fala
  }
}
