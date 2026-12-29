// Lokalne odbicia: każda izba ma własną mapę otoczenia zdjętą ze swojego środka (env-<izba>.hdr z bakera), a połysk wybiera
// ją dla każdego piksela po położeniu. Mapy leżą w jednym atlasie: kolumna na izbę, w niej kafle coraz bardziej rozmyte.
// Na dworze zostaje zwykła mapa otoczenia (scene.environment).
import * as THREE from 'three';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';

export const IZBY = ['kuchnia', 'pokoj', 'sien'];
const SZER = 512, KAFLE = 5; // kafel k ma rozmiar (512 × 256) / 2^k

const wek = (...a) => a.map((v) => new THREE.Vector3(...v));
export const izby = {
  izbyMapa: { value: null },
  izbyWl: { value: 0 },
  // Wnętrza izb: na te ściany rzutowany jest odbity promień
  izbaLo: { value: wek([0.18, 0.14, -2.92], [0.18, 0.14, -7.20], [4.60, 0, -2.72]) },
  izbaHi: { value: wek([4.42, 2.38, -0.18], [4.42, 2.38, -3.08], [7.30, 2.40, -0.08]) },
  izbaSrodek: { value: wek([0, 0, 0], [0, 0, 0], [0, 0, 0]) }, // z rooms.json
  // Żarówka jest punktem, więc mapa z bakera jej nie zawiera; jej odblask liczy się wprost. Położenie jak w narzedzia/warianty.sh
  zarowkaPoz: { value: wek([2.3, 1.93, -1.45], [2.75, 1.92, -3.95]) },
  zarowkaMoc: { value: wek([0, 0, 0], [0, 0, 0]) }, // [W/sr], zero = zgaszona
};
export const ZAROWKA = [0.30, 0.18, 0.08]; // natężenie w bake'u

export const izbyGlsl = /* glsl */ `
  uniform sampler2D izbyMapa; uniform float izbyWl;
  uniform vec3 izbaLo[3], izbaHi[3], izbaSrodek[3], zarowkaPoz[2], zarowkaMoc[2];
  // Izba, w której leży punkt widziany z v (szyba i ościeże należą do strony, z której się patrzy); -1 = dwór
  int ktoraIzba(vec3 p, vec3 v) {
    p += 0.2 * v;
    if (izbyWl < 0.5 || p.x < 0.1 || p.x > 7.33 || p.z > -0.06 || p.z < -7.25 || p.y > 2.43 || p.y < -0.3) return -1;
    if (p.x > 4.55) return p.z > -2.75 ? 2 : -1;
    return p.z > -3.0 ? 0 : 1;
  }
  vec3 izbaKafel(int i, vec2 uv, float k) {
    vec2 r = vec2(${SZER}.0, ${SZER / 2}.0) * exp2(-k);
    vec2 px = vec2(float(i) * ${SZER}.0, ${SZER}.0 - ${SZER}.0 * exp2(-k)) + 1.0 + uv * (r - 2.0);
    return textureLod(izbyMapa, px / vec2(${SZER * IZBY.length}.0, ${SZER}.0), 0.0).rgb;
  }
  vec3 izbaOdbicie(int i, vec3 d, float roughness) {
    vec2 uv = vec2(atan(d.z, d.x) * 0.15915494 + 0.5, asin(clamp(d.y, -1.0, 1.0)) * 0.31830989 + 0.5);
    float k = clamp(roughness * (2.0 - roughness), 0.0, 1.0) * ${KAFLE - 1}.0, k0 = min(floor(k), ${KAFLE - 2}.0);
    return mix(izbaKafel(i, uv, k0), izbaKafel(i, uv, k0 + 1.0), k - k0);
  }
`;

export class MapyIzb {
  constructor(renderer) {
    this.renderer = renderer;
    this.cel = new THREE.WebGLRenderTarget(SZER * IZBY.length, SZER, { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
    izby.izbyMapa.value = this.cel.texture;
    this.kafle = new FullScreenQuad(new THREE.ShaderMaterial({
      uniforms: { mapa: { value: null }, maksLod: { value: 0 }, x0: { value: 0 } }, depthTest: false, blending: THREE.NoBlending,
      vertexShader: 'void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }',
      fragmentShader: /* glsl */ `uniform samplerCube mapa; uniform float maksLod, x0;
        void main() {
          vec2 px = gl_FragCoord.xy - vec2(x0, 0.0);
          float k = clamp(floor(-log2(1.0 - px.y / ${SZER}.0)), 0.0, ${KAFLE - 1}.0);
          vec2 r = vec2(${SZER}.0, ${SZER / 2}.0) * exp2(-k), uv = (px - vec2(0.0, ${SZER}.0 - ${SZER}.0 * exp2(-k)) - 1.0) / (r - 2.0); // z obwódką na filtrowanie
          float lon = (uv.x - 0.5) * 6.2831853, lat = (uv.y - 0.5) * 3.14159265;
          gl_FragColor = vec4(textureLod(mapa, vec3(cos(lon) * cos(lat), sin(lat), sin(lon) * cos(lat)), maksLod * k / ${KAFLE - 1}.0).rgb, 1.0);
        }`,
    }));
  }

  // pozycje: { izba: [x, y, z] } punktów, z których zdjęto mapy
  wlacz(pozycje) {
    IZBY.forEach((n, i) => izby.izbaSrodek.value[i].fromArray(pozycje[n]));
    izby.izbyWl.value = 1;
  }

  // i: numer izby; pmrem: rozmyta mapa sześcienna
  wstaw(i, pmrem) {
    const stary = this.renderer.getRenderTarget(), u = this.kafle.material.uniforms;
    u.mapa.value = pmrem.texture;
    u.maksLod.value = pmrem.texture.mipmaps.length - 1;
    u.x0.value = i * SZER;
    this.cel.viewport.set(i * SZER, 0, SZER, SZER);
    this.cel.scissor.copy(this.cel.viewport);
    this.cel.scissorTest = true;
    this.renderer.setRenderTarget(this.cel);
    this.kafle.render(this.renderer);
    this.renderer.setRenderTarget(stary);
  }
}
