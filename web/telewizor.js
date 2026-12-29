// Telewizor „Lazuryt 102” w pokoju: włączanie, dwa programy (tyle nadawano w Polsce w latach 70.), obraz czarno-białego kineskopu i jego poświata.
// Obraz to emisja dodana do materiału szyby (tv_ekran), więc odbicia pokoju zostają na ekranie; blask na izbie liczy jeden człon analityczny w web/probes.js.
// Filmy: narzedzia/wideo.sh. Wczytują się dopiero po włączeniu, wyłączony telewizor nic nie kosztuje.
import * as THREE from 'three';
import { telewizor } from './probes.js';

export const PROGRAMY = ['program I', 'program II'];
const NAGRZEWANIE = 4.2, GASNIECIE = 2.4, STROJENIE = 0.9; // sekundy; prawdziwe lampy potrzebowały kilkunastu
const { clamp, smoothstep } = THREE.MathUtils;

const KINESKOP = /* glsl */ `
  uniform sampler2D tvObraz; uniform float tvCzas, tvMoc, tvPion, tvPoziom, tvSnieg, tvZryw, tvPlama; varying vec2 vEkran;
  float tvLos(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
  float tvProbka(vec2 p) { return texture2D(tvObraz, vec2(p.x, fract(p.y))).r; }
  vec3 kineskop() {
    vec2 u = vEkran - 0.5, p = u / vec2(tvPoziom, tvPion);
    vec2 px = fwidth(vEkran);
    float pole = smoothstep(0.5, 0.485, abs(p.x)) * smoothstep(0.5, 0.485, abs(p.y));
    p.x -= 0.0012 * sin(p.y * 9.0 + tvCzas * 2.3) + tvZryw * (0.10 * sin(p.y * 5.0 + tvCzas * 31.0) + 0.05 * (tvLos(vec2(floor(p.y * 90.0), floor(tvCzas * 25.0))) - 0.5)); // zerwana synchronizacja przy przełączaniu
    p = p * 0.97 + 0.5; // ramka kadru zasłania brzegi, jak w każdym telewizorze
    p.y += tvZryw * fract(tvCzas * 1.7);
    // Pasmo ok. 5 MHz: obraz miękki w poziomie, z cieniem za konturem i słabym odbiciem fali („duchem”)
    float v = 0.38 * tvProbka(p) + 0.24 * (tvProbka(p - vec2(0.0028, 0.0)) + tvProbka(p + vec2(0.0028, 0.0))) + 0.20 * tvProbka(p - vec2(0.0062, 0.0)) - 0.10 * tvProbka(p - vec2(0.0115, 0.0)) + 0.04 * tvProbka(p - vec2(0.031, 0.0));
    vec2 ziarno = vec2(floor(vEkran.x * 330.0), floor(vEkran.y * 288.0));
    float szum = tvLos(ziarno + floor(tvCzas * 25.0) * vec2(17.0, 59.0));
    float gesto = max(px.x * 330.0, px.y * 288.0); // z daleka ziarno się uśrednia
    szum = mix(szum, 0.5, smoothstep(0.7, 2.5, gesto) * 0.8);
    v = mix(v + 0.10 * (szum - 0.5), szum * szum * 1.1, tvSnieg);
    v = pow(clamp(0.03 + 0.97 * v, 0.0, 1.1), 2.3);
    float linie = 1.0 - 0.42 * (0.5 + 0.5 * cos(6.2831853 * vEkran.y * 288.0)) * smoothstep(0.55, 0.25, px.y * 288.0);
    float prad = 1.0 + 0.045 * sin(6.2831853 * (vEkran.y * 0.8 - tvCzas * 0.23)); // przydźwięk sieci: szeroki pas wędrujący w górę
    float winieta = 1.0 - 0.75 * dot(u, u);
    float jasno = v * linie * prad * winieta * pole * tvMoc / max(tvPion * tvPoziom, 0.05);
    float plama = tvPlama * exp(-dot(u * vec2(1.28, 1.0), u * vec2(1.28, 1.0)) / 0.00035);
    return vec3(0.84, 0.97, 1.16) * min(jasno, 6.0) + vec3(0.95, 1.0, 1.05) * plama; // luminofor P4, chłodna biel
  }`;

export class Telewizor {
  // ekran: siatka z materiałem tv_ekran (po useBakedIndirect); dzwiek: web/dzwiek.js
  constructor(ekran, dzwiek, katalog = '../build/wideo') {
    Object.assign(this, { ekran, dzwiek, katalog, wl: false, program: 0, cieplo: 0, wygaszanie: 1, strojenie: 0, czas: 0, srednia: 0.3, pomiar: 0, odbiorniki: [] });
    this.u = { tvObraz: { value: new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1) }, tvJasnosc: { value: 0.05 },
      ...Object.fromEntries(['tvCzas', 'tvMoc', 'tvPion', 'tvPoziom', 'tvSnieg', 'tvZryw', 'tvPlama'].map((n) => [n, { value: 0 }])) };
    this.u.tvObraz.value.needsUpdate = true;
    const m = ekran.material, przed = m.onBeforeCompile, klucz = m.customProgramCacheKey();
    m.onBeforeCompile = (s, r) => {
      przed.call(m, s, r);
      Object.assign(s.uniforms, this.u);
      // glTF liczy V od góry, film od dołu
      s.vertexShader = s.vertexShader.replace('void main() {', 'varying vec2 vEkran;\nvoid main() {\nvEkran = vec2(uv.x, 1.0 - uv.y);');
      s.fragmentShader = s.fragmentShader.replace('void main() {', `uniform float tvJasnosc;\n${KINESKOP}\nvoid main() {`)
        .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\nif (tvMoc + tvPlama > 0.0) totalEmissiveRadiance += kineskop() * tvJasnosc;')
        .replace('#include <opaque_fragment>', '#include <opaque_fragment>\nif (tvMoc + tvPlama > 0.0) gl_FragColor.a = 0.94;'); // alfa = znacznik ruchu dla TAA
    };
    m.customProgramCacheKey = () => `${klucz}|kineskop`;
    m.needsUpdate = true;

    ekran.geometry.computeBoundingBox();
    const n = ekran.geometry.attributes.normal, srodek = Math.floor(n.count / 2);
    this.miejsce = ekran.geometry.boundingBox.getCenter(new THREE.Vector3()).applyMatrix4(ekran.matrixWorld);
    telewizor.miejsce.value.copy(this.miejsce);
    telewizor.kierunek.value.fromBufferAttribute(n, srodek).normalize();
    this.pudlo = new THREE.Box3().setFromCenterAndSize(this.miejsce, new THREE.Vector3(0.66, 0.43, 0.2)); // cel dla celownika
    this.maly = Object.assign(document.createElement('canvas'), { width: 16, height: 12 }).getContext('2d', { willReadFrequently: true });
  }

  get opis() { return !this.wl ? 'włącz telewizor' : this.program === 0 ? 'przełącz na program II' : 'wyłącz telewizor'; }

  // Bez podanego programu po kolei: program I, program II, wyłączony
  przelacz(program = !this.wl ? 0 : this.program === 0 ? 1 : null) { this.ustaw(program); }

  // program: 0, 1 albo null = wyłączony; odRazu: bez nagrzewania (zrzuty, testy)
  ustaw(program, odRazu = false) {
    const byl = this.wl;
    this.wl = program !== null;
    if (this.wl) {
      this.program = program;
      this.wygaszanie = 0;
      if (byl) this.strojenie = STROJENIE;
      for (const [i, o] of this.odbiorniki.entries()) if (i !== program) o?.video.pause();
      this.odbiornik(program).then((o) => { if (this.wl && this.program === program) this.graj(o); }).catch((e) => console.error('telewizor:', e));
      if (odRazu) { this.cieplo = 1; this.strojenie = 0; }
    } else if (byl) for (const o of this.odbiorniki) o?.video.pause();
    // Klawisz sieciowy; przełącznik kanałów to bęben, przeskakuje po kilka pozycji
    if (byl && this.wl) for (let i = 0; i < 4; i++) this.dzwiek.graj('pstryk', { glosnosc: 0.55, wysokosc: 0.55 + 0.04 * (i % 2), za: i * 0.085 });
    else if (byl !== this.wl) this.dzwiek.graj('pstryk', { glosnosc: 0.6, wysokosc: this.wl ? 0.72 : 0.64 });
  }

  // Plik wczytany w całości, bo zwykły serwer plików (npm start) nie umie podać kawałka, a bez tego film nie daje się przewinąć
  odbiornik(i) {
    return this.wczytane ??= [], this.wczytane[i] ??= (async () => {
      const r = await fetch(`${this.katalog}/program${i + 1}.webm`);
      if (!r.ok) throw new Error(`${r.url}: ${r.status}`);
      const video = Object.assign(document.createElement('video'), { src: URL.createObjectURL(await r.blob()), loop: true, playsInline: true, muted: true, preload: 'auto' });
      await new Promise((ok, zle) => { video.onloadeddata = ok; video.onerror = () => zle(video.error); });
      const mapa = Object.assign(new THREE.VideoTexture(video), { colorSpace: THREE.NoColorSpace, generateMipmaps: false });
      return this.odbiorniki[i] = { video, mapa };
    })().catch((e) => { this.wczytane[i] = null; throw e; });
  }

  // Program leci niezależnie od telewizora: po powrocie film jest dalej, niż był
  graj({ video, mapa }) {
    video.currentTime = (performance.now() / 1000) % video.duration;
    this.u.tvObraz.value = mapa;
    video.play().catch(() => { video.muted = true; return video.play(); }).catch(() => {});
  }

  // ciemno: noc bez żarówki, ekspozycja jest wtedy największa; dal [m] i pan: skąd słychać
  update(dt, { ciemno = false, dal = 0, pan = 0 } = {}) {
    const u = this.u;
    this.cieplo = this.wl ? Math.min(1, this.cieplo + dt / NAGRZEWANIE) : 0;
    this.wygaszanie = this.wl ? 0 : Math.min(1, this.wygaszanie + dt / GASNIECIE);
    if (!this.wl && this.wygaszanie === 1) { // zgaszony
      if (telewizor.kolor.value.g || this.gral) { u.tvMoc.value = u.tvPlama.value = 0; telewizor.kolor.value.setRGB(0, 0, 0); this.dzwiek.telewizor(null, 0, 0, 0); this.gral = false; }
      return;
    }
    this.gral = true;
    this.czas = u.tvCzas.value = (this.czas + dt) % 600;
    this.strojenie = Math.max(0, this.strojenie - dt);
    const o = this.odbiorniki[this.program], jest = !!o && o.video.readyState >= 2 && u.tvObraz.value === o.mapa, s = this.wygaszanie * GASNIECIE;
    const obraz = this.wl ? smoothstep(this.cieplo, 0.45, 1) : 1; // katoda musi się rozgrzać
    const strojony = smoothstep(this.strojenie, 0, 0.35);
    u.tvJasnosc.value = ciemno ? 0.026 : 0.10; // luminancja bieli wobec światła w izbie
    u.tvPion.value = this.wl ? 0.86 + 0.14 * obraz : Math.max(0.006, 1 - smoothstep(s, 0, 0.13)); // po wyłączeniu pas, potem gasnąca plamka
    u.tvPoziom.value = this.wl ? 1 : Math.max(0.01, 1 - smoothstep(s, 0.10, 0.30));
    u.tvMoc.value = this.wl ? obraz * (1 - 0.35 * strojony) : 1 - smoothstep(s, 0.18, 0.32);
    u.tvPlama.value = this.wl ? 0 : 7 * smoothstep(s, 0.12, 0.28) * Math.exp(-3.2 * Math.max(0, s - 0.28)) * (1 - smoothstep(s, 1.6, GASNIECIE));
    u.tvSnieg.value = jest || !this.wl ? 0.9 * strojony : 1;
    u.tvZryw.value = 0.8 * strojony + (this.wl ? 0.5 * (1 - smoothstep(this.cieplo, 0.5, 0.8)) : 0);

    this.pomiar += dt; // średnia jasność obrazu steruje blaskiem w pokoju
    if (jest && this.wl && this.pomiar > 0.08) {
      this.pomiar = 0;
      this.maly.drawImage(o.video, 0, 0, 16, 12);
      const d = this.maly.getImageData(0, 0, 16, 12).data;
      let suma = 0;
      for (let i = 0; i < d.length; i += 4) suma += (d[i] / 255) ** 2.3;
      this.nowa = suma / (d.length / 4);
    }
    this.srednia += ((u.tvSnieg.value > 0.5 ? 0.33 : this.nowa ?? 0.3) - this.srednia) * (1 - Math.exp(-dt * 25));
    // W ciemności mocniej, niż wynika z powierzchni ekranu: oko przyzwyczaja się do mroku, ekspozycja stoi na jasnym ekranie
    telewizor.kolor.value.setRGB(0.84, 0.97, 1.16).multiplyScalar(u.tvJasnosc.value * u.tvMoc.value * (ciemno ? 13 : 1.5) * this.srednia * (this.wl ? 1 : u.tvPion.value));

    const cichy = this.wl ? smoothstep(this.cieplo, 0.3, 0.6) : 0;
    this.dzwiek.telewizor(jest ? o.video : null, cichy * (1 - strojony), cichy * (jest ? strojony : 1), dal, pan);
  }
}
