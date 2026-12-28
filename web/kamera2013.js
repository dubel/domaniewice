// „Kamera z 2013": obraz jak z nagrań, według których powstał dom. Zastępuje ostatni krok potoku (web/post.js) dwoma przejściami:
//   1. obiektyw i matryca: ostrzenie (rozmycie), balans bieli, twarda krzywa z przepalonymi oknami, szum w cieniach,
//   2. kodek: barwa w połowie rozdzielczości, wyostrzanie z obwódkami, szczegóły kwantowane w blokach 8×8, mocniej w ruchu.
// Automatyka działa jak w aparacie: spóźnia się i przestrzeliwuje. Kołysania kamery nie ma celowo.
import * as THREE from 'three';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';

const WIERZCH = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
const LOS = 'vec3 los3(vec2 p) { vec3 q = fract(p.xyx * vec3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yxz + 33.33); return fract((q.xxy + q.yzz) * q.zyx); }';

export class Kamera2013 {
  constructor() {
    this.wlaczona = false;
    this.cel = this.ostrosc = 0.5; // dioptrie: 1 / odległość [m]
    this.predkosc = 0;
    this.czeka = 0;
    this.biel = new THREE.Vector2(1, 1); // wzmocnienie R i B względem G
    this.ruch = 0;
    this.czas = 0;
    this.poprzednia = { p: new THREE.Vector3(), q: new THREE.Quaternion() };
    // rgb w gamma sRGB; mipmapa 3 to średnie bloków 8×8
    this.kadr = new THREE.WebGLRenderTarget(1, 1, { depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter });
    const material = (uniforms, fragmentShader) => new FullScreenQuad(new THREE.ShaderMaterial({ uniforms, vertexShader: WIERZCH, fragmentShader, depthTest: false, depthWrite: false }));
    this.optyka = material({ obraz: { value: null }, rozmycie: { value: 0 }, biel: { value: this.biel }, rozmiar: { value: new THREE.Vector2(1, 1) }, klatka: { value: 0 }, noc: { value: 0 } }, /* glsl */ `
      uniform sampler2D obraz; uniform float rozmycie, klatka, noc; uniform vec2 biel, rozmiar; varying vec2 vUv; ${LOS}
      void main() {
        vec3 c = texture2D(obraz, vUv).rgb;
        if (rozmycie > 0.4) { // krążek rozproszenia: spirala o równej gęstości
          float o = los3(gl_FragCoord.xy).x * 6.2832, w = 1.0;
          c = min(c, 4.0);
          for (int i = 1; i < 20; i++) { float f = float(i), a = f * 2.39996 + o; c += min(texture2D(obraz, vUv + sqrt(f / 20.0) * rozmycie * vec2(cos(a), sin(a)) / rozmiar).rgb, 4.0); w += 1.0; }
          c /= w;
        }
        vec2 d = (vUv - 0.5) * vec2(rozmiar.x / rozmiar.y, 1.0);
        c *= vec3(biel.x, 1.0, biel.y) * (1.0 - 0.22 * dot(d, d));
        float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
        c = max(mix(vec3(l), c, 0.92), 0.0);                     // tania matryca: barwy słabsze niż w naturze
        c = pow(min(c * 1.02, 1.0), vec3(1.0 / 2.2));            // bez ramienia: powyżej bieli wszystko jest białe
        c = mix(c, c * c * (3.0 - 2.0 * c), 0.78);
        vec2 k = floor(gl_FragCoord.xy / max(1.0, rozmiar.y / 720.0));
        vec3 n = los3(k + klatka * vec2(37.0, 17.0)) - 0.5;
        c += (0.75 * n.g + 0.45 * n) * (0.034 + 0.05 * noc) * (1.0 - smoothstep(0.05, 0.75, dot(c, vec3(0.3, 0.6, 0.1))));
        gl_FragColor = vec4(c + 0.004, 1.0);
      }`);
    this.kodek = material({ kadr: { value: null }, rozmiar: { value: new THREE.Vector2(1, 1) }, ruch: { value: 0 } }, /* glsl */ `
      uniform sampler2D kadr; uniform vec2 rozmiar; uniform float ruch; varying vec2 vUv;
      const vec3 Y = vec3(0.299, 0.587, 0.114);
      void main() {
        vec2 p = 1.0 / rozmiar, s = 1.4 * p * max(1.0, rozmiar.y / 1080.0);
        float y = dot(texture2D(kadr, vUv).rgb, Y);
        float obok = 0.25 * dot(texture2D(kadr, vUv + vec2(s.x, 0.0)).rgb + texture2D(kadr, vUv - vec2(s.x, 0.0)).rgb + texture2D(kadr, vUv + vec2(0.0, s.y)).rgb + texture2D(kadr, vUv - vec2(0.0, s.y)).rgb, Y);
        y += clamp(0.75 * (y - obok), -0.09, 0.09);              // wyostrzanie z obwódkami
        vec3 mala = textureLod(kadr, vUv, 1.6).rgb;              // 4:2:0
        vec3 blok = texelFetch(kadr, ivec2(gl_FragCoord.xy) >> 3, 3).rgb, gladko = textureLod(kadr, vUv, 3.0).rgb;
        float ciemno = 1.0 - smoothstep(0.1, 0.55, y);
        float baza = dot(mix(gladko, blok, 0.10 + 0.35 * ruch), Y), krok = mix(0.010, 0.022, ciemno) + 0.055 * ruch, r = y - baza;
        y = baza + sign(r) * krok * floor(abs(r) / krok + 0.42); // drobny szczegół poniżej progu znika, reszta skacze o krok
        vec3 b = mix(mala, mix(gladko, blok, 0.5), 0.35 * ruch); b -= dot(b, Y);
        gl_FragColor = vec4(clamp(y + b, 0.0, 1.0), 1.0);
      }`);
  }

  setSize(w, h) {
    this.kadr.setSize(w, h);
    for (const q of [this.optyka, this.kodek]) q.material.uniforms.rozmiar.value.set(w, h);
  }

  // odleglosc: metry do tego, co na środku kadru; wnetrze 0..1; ciecie: nowe ujęcie, automatyka od razu na miejscu
  update(dt, camera, odleglosc, wnetrze, zarowka, ciecie) {
    this.czas += dt;
    const { p, q } = this.poprzednia, cel = 1 / THREE.MathUtils.clamp(odleglosc, 0.25, 40);
    // Ruch obrazu w wysokościach kadru na sekundę: obrót i przesunięcie względem tego, na co patrzy
    const v = ciecie ? 0 : (camera.quaternion.angleTo(q) / THREE.MathUtils.degToRad(camera.fov) + camera.position.distanceTo(p) * cel) / Math.max(dt, 1e-3);
    this.ruch += (Math.min(v / 1.2, 1) - this.ruch) * (ciecie ? 1 : 1 - Math.exp(-dt * 9));
    p.copy(camera.position); q.copy(camera.quaternion);
    // Kontrastowy autofokus: zauważa zmianę po ułamku sekundy, jedzie za daleko i wraca
    if (ciecie) { this.cel = this.ostrosc = cel; this.predkosc = this.czeka = 0; }
    this.czeka = Math.abs(cel - this.cel) > 0.10 + 0.12 * this.cel ? this.czeka + dt : 0;
    if (this.czeka > 0.45 && this.ruch < 0.6) { this.cel = cel; this.czeka = 0; }
    for (let t = Math.min(dt, 0.1); t > 0; t -= 0.01) {
      const k = Math.min(t, 0.01);
      this.predkosc += (42 * (this.cel - this.ostrosc) - 4.6 * this.predkosc) * k;
      this.ostrosc += this.predkosc * k;
    }
    // Balans bieli płynie między chłodnym a żółtozielonym, w izbie wyraźniej; żarówkę koryguje tylko częściowo
    const fala = Math.sin(this.czas * 0.31) * 0.6 + Math.sin(this.czas * 0.13 + 1.7) * 0.4, a = 0.02 + 0.05 * wnetrze;
    const r = (1 - 0.03 * wnetrze + a * fala) * (zarowka ? 0.86 : 1), b = (1.03 + 0.05 * wnetrze - 1.4 * a * fala) * (zarowka ? 1.25 : 1), e = ciecie ? 1 : 1 - Math.exp(-dt * 0.9);
    this.biel.x += (r - this.biel.x) * e; this.biel.y += (b - this.biel.y) * e;
    this.optyka.material.uniforms.rozmycie.value = Math.min(Math.abs(this.ostrosc - cel) * 9, 11) * this.kadr.height / 1080;
  }

  render(renderer, obraz, klatka, noc) {
    const o = this.optyka.material.uniforms, k = this.kodek.material.uniforms;
    o.obraz.value = obraz; o.klatka.value = klatka; o.noc.value = noc;
    renderer.setRenderTarget(this.kadr);
    this.optyka.render(renderer);
    k.kadr.value = this.kadr.texture; k.ruch.value = this.ruch;
    renderer.setRenderTarget(null);
    this.kodek.render(renderer);
  }
}
