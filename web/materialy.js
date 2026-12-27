// Mikrodetal dla ortofoto z nagrań (elewacje, dach, grunt): ortofoto ma ~3 mm (grunt ~8 mm) na piksel i z bliska
// jest rozmyte. Kafel detalu (narzedzia/detal.py): R = jasność względem średniej (0,5 = bez zmian),
// G,B = nachylenie wzdłuż u i v. Mapowanie w metrach świata; z daleka mipmapy sprowadzają je do zera.
import * as THREE from 'three';

// płaszczyzna: u, v jako osie świata (three: +X wschód, +Y góra, −Z północ)
const PLANES = {
  zachod: { uv: 'vec2(vDet.z, vDet.y)', u: 'vec3(0.,0.,1.)', v: 'vec3(0.,1.,0.)' },
  poludnie: { uv: 'vec2(vDet.x, vDet.y)', u: 'vec3(1.,0.,0.)', v: 'vec3(0.,1.,0.)' },
  poziom: { uv: 'vec2(vDet.x, -vDet.z)', u: 'vec3(1.,0.,0.)', v: 'vec3(0.,0.,-1.)' },
};
// materiał → [kafel, płaszczyzna, rozmiar u m, rozmiar v m, siła jasności, siła normalnej]
const DETAL = {
  orto_front: ['drewno', 'zachod', 1.1, 0.28, 0.6, 0.5],
  orto_szczyt: ['drewno', 'poludnie', 1.1, 0.28, 0.6, 0.5],
  orto_wejscie: ['drewno', 'poludnie', 1.1, 0.28, 0.3, 0.35], // ujęcia z bliska, ok. 1 mm na piksel
  orto_tyl: ['drewno', 'zachod', 1.1, 0.28, 0.8, 0.6],
  orto_dach_tyl: ['ziemia', 'poziom', 0.9, 0.9, 0.8, 0.6],
  grunt: ['ziemia', 'poziom', 1.1, 1.1, 0.45, 0.35],
};

// Ortofoto rzutowane na ścianki bocznych głębokości (ościeża okien, czoła belek) dałoby smugi. Tam, gdzie ścianka
// stoi bokiem do płaszczyzny rzutu, współrzędna głębokości przesuwa odczyt po zdjęciu, więc widać drewno, nie smugi.
const ROZMIAR = { orto_front: [8.3, 2.9], orto_szczyt: [8.15, 4.8], orto_wejscie: [5.12, 2.65] }; // szerokość i wysokość ortofoto w metrach
const BOKI = (p, [w, h]) => /* glsl */ `
          #ifdef USE_MAP
          {
            vec3 nD = abs(normalize(cross(dFdx(vDet), dFdy(vDet))));
            vec3 os = cross(${p.u}, ${p.v});
            float bok = 1.0 - step(0.5, dot(nD, abs(os))), pozioma = step(0.5, dot(nD, abs(${p.v}))), gl = dot(vDet, os);
            vec2 kier = bok * vec2((1.0 - pozioma) / ${w.toFixed(2)}, pozioma / ${h.toFixed(2)});
            diffuseColor *= textureGrad(map, vMapUv + kier * gl, dFdx(vMapUv) + kier * dFdx(gl), dFdy(vMapUv) + kier * dFdy(gl));
          }
          #endif`;

export async function wczytajDetale(renderer, base = '../build/tekstury') {
  const loader = new THREE.TextureLoader();
  const names = [...new Set(Object.values(DETAL).map((d) => d[0]))];
  const tex = Object.fromEntries(await Promise.all(names.map(async (n) => {
    const t = await loader.loadAsync(`${base}/detal_${n}.png`);
    Object.assign(t, { wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, colorSpace: THREE.NoColorSpace,
      anisotropy: Math.min(8, renderer.capabilities.getMaxAnisotropy()) });
    return [n, t];
  })));
  return (material) => {
    const d = DETAL[material.name];
    if (!d) return;
    const boki = ROZMIAR[material.name];
    const [name, plane, su, sv, lum, nor] = d, p = PLANES[plane], before = material.onBeforeCompile, key = material.customProgramCacheKey();
    material.onBeforeCompile = (shader, r) => {
      before.call(material, shader, r);
      shader.uniforms.detal = { value: tex[name] };
      shader.vertexShader = shader.vertexShader.replace('void main() {', 'varying vec3 vDet;\nvoid main() {')
        .replace('#include <project_vertex>', `#include <project_vertex>\nvDet = ${material.userData.ruch ? 'transformed' : '(modelMatrix * vec4(transformed, 1.0)).xyz'};`);
      shader.fragmentShader = shader.fragmentShader
        .replace('void main() {', 'uniform sampler2D detal;\nvarying vec3 vDet;\nvoid main() {')
        .replace('#include <map_fragment>', /* glsl */ `${boki ? BOKI(p, boki) : '#include <map_fragment>'}
          vec3 det = texture2D(detal, ${p.uv} / vec2(${su.toFixed(3)}, ${sv.toFixed(3)})).rgb * 2.0 - 1.0;
          diffuseColor.rgb *= max(0.15, 1.0 + det.r * ${lum.toFixed(2)});`)
        .replace('#include <normal_fragment_maps>', /* glsl */ `#include <normal_fragment_maps>
          normal = normalize(normal - (viewMatrix * vec4(${p.u} * det.g + ${p.v} * det.b, 0.0)).xyz * ${nor.toFixed(2)});`);
    };
    material.customProgramCacheKey = () => `${key}|detal:${material.name}${material.userData.ruch ? ':ruch' : ''}`;
    material.needsUpdate = true;
  };
}

// Rośliny i pole: zmienność, której nie ma w powtarzalnej teksturze, i alfa odporna na mipmapy.
const SZUM = /* glsl */ `
  float losO(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
  float szumO(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(losO(i), losO(i + vec2(1, 0)), f.x), mix(losO(i + vec2(0, 1)), losO(i + vec2(1, 1)), f.x), f.y); }`;
// Mipmapa uśrednia alfę cienkich gałązek poniżej progu i z daleka by znikały: krycie rośnie z poziomem mipmapy.
const ALFA = (k) => /* glsl */ `
  { vec2 t = vMapUv * vec2(textureSize(map, 0)), a = dFdx(t), b = dFdy(t); diffuseColor.a *= 1.0 + ${k} * max(0.0, 0.5 * log2(max(dot(a, a), dot(b, b)))); }`;
// Tapeta: brytom nadaje własny odcień i styk, wzór miejscami blaknie, spod sufitu schodzą zacieki, przy podłodze zbiera się brud.
// n = brytów na kafel, tło = barwa papieru bez wzoru, sila = jak mocno wzór blaknie.
const TAPETA = (n, tlo, sila) => /* glsl */ `{
    vec2 s = vec2(vMapUv.x * ${n}, vOdm.y); float nr = floor(s.x), x = fract(s.x), w = vOdm.x * 1.3 + vOdm.z * 1.7;
    float duze = szumO(vec2(w * 0.55 + 3.0, s.y * 0.6)), srednie = szumO(vec2(w * 2.6, s.y * 2.1) + 11.0), drobne = szumO(vec2(w, s.y) * 13.0);
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(${tlo}), ${sila} * (0.45 + 0.75 * duze));
    diffuseColor.rgb *= 0.94 + 0.12 * losO(vec2(nr, 7.0)) + 0.16 * (srednie - 0.5);
    float styk = min(x, 1.0 - x) / max(fwidth(s.x), 1e-4);
    diffuseColor.rgb *= 1.0 - 0.30 * smoothstep(1.2, 0.0, styk) * (0.3 + 0.7 * srednie) * smoothstep(0.02, 0.004, fwidth(s.x));
    float zaciek = smoothstep(0.62, 0.95, szumO(vec2(w * 3.1, 2.0)) * 0.65 + szumO(vec2(w * 9.0, s.y * 0.7)) * 0.45) * smoothstep(1.1, 2.25, s.y + 0.5 * szumO(vec2(w * 6.0, 4.0)));
    float gora = smoothstep(2.0, 2.4, s.y) * (0.35 + 0.65 * srednie), dol = smoothstep(0.55, 0.0, s.y) * (0.3 + 0.7 * drobne);
    diffuseColor.rgb *= mix(vec3(1.0), vec3(0.66, 0.54, 0.40), clamp(0.75 * zaciek + 0.35 * gora, 0.0, 1.0));
    diffuseColor.rgb *= mix(vec3(1.0), vec3(0.62, 0.57, 0.52), 0.55 * dol + 0.20 * smoothstep(0.72, 0.9, drobne) * srednie);
  }`;
const ODMIANY = {
  tap_kuchnia: TAPETA('3.0', '0.115, 0.170, 0.190', '0.45'),
  tap_pokoj: TAPETA('2.0', '0.555, 0.490, 0.275', '0.30'),
  liscie: ALFA('0.24') + 'diffuseColor.rgb *= 0.78 + 0.5 * szumO(vOdm.xz * 1.7 + vOdm.y);',
  zboze: ALFA('0.14') + 'diffuseColor.rgb *= mix(vec3(1.15, 1.02, 1.35), vec3(1.55, 1.28, 1.65), szumO(vOdm.xz * 0.35));',
  las: ALFA('0.15'),
  pnacza: '{ float o = szumO(vOdm.zy * 2.3 + vOdm.x * 3.1), p = szumO(vOdm.zy * 9.0 + 5.0); diffuseColor.rgb *= mix(vec3(0.62, 0.60, 0.62), vec3(1.55, 1.38, 1.22), o * 0.7 + p * 0.3); }',
  kora: 'diffuseColor.rgb *= mix(vec3(0.72, 0.74, 0.70), vec3(1.25, 1.22, 1.18), szumO(vec2(vOdm.x * 2.0 + vOdm.z * 2.0, vOdm.y * 0.8)));',
  laka: 'diffuseColor.rgb = dot(diffuseColor.rgb, vec3(0.3, 0.6, 0.1)) * vec3(0.92, 1.12, 0.52) * mix(vec3(0.70, 0.78, 0.72), vec3(1.35, 1.18, 1.05), 0.6 * szumO(vOdm.xz * 0.22) + 0.4 * szumO(vOdm.xz * 1.3));',
  tuja: 'diffuseColor.rgb *= 0.35 + 1.3 * szumO(vec2(vOdm.x + vOdm.z, vOdm.y * 0.6) * 90.0);',
  // Ozimina: rzędy z tekstury, koleiny opryskiwacza co 15 m, plamy wzrostu; pod ostrym kątem widać same źdźbła, nie ziemię
  pole: /* glsl */ `{
    vec2 q = vec2(vOdm.x, -vOdm.z);
    vec3 v = normalize(cameraPosition - vOdm);
    float dal = length(cameraPosition - vOdm), skos = 1.0 - smoothstep(0.03, 0.42, v.y);
    float plamy = 0.55 * szumO(q * vec2(0.045, 0.07)) + 0.30 * szumO(q * vec2(0.16, 0.24) + 3.0) + 0.15 * szumO(q * vec2(0.6, 1.1));
    vec3 zdzblo = mix(vec3(0.080, 0.130, 0.052), vec3(0.128, 0.182, 0.076), plamy);
    float k = abs(mod(q.y + 0.6 * sin(q.x * 0.03) - 13.4, 15.0) - 7.5), s = fwidth(q.y) + 0.10, slad = (1.0 - smoothstep(0.16, 0.16 + s, abs(k - 0.9))) * min(1.0, 0.32 / s);
    diffuseColor.rgb = mix(diffuseColor.rgb * (0.7 + 0.7 * plamy) * mix(0.55, 1.0, smoothstep(12.0, 15.8, q.y)), zdzblo, 0.92 * skos * mix(0.35, 1.0, smoothstep(11.0, 15.8, q.y)));
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.085, 0.075, 0.055), slad * mix(0.8, 0.45, skos) * smoothstep(9.0, 11.0, q.y));
  }`,
};
export function odmiana(material) {
  const kod = ODMIANY[material.name];
  if (!kod) return;
  const przed = material.onBeforeCompile, klucz = material.customProgramCacheKey();
  material.onBeforeCompile = (shader, r) => {
    przed.call(material, shader, r);
    shader.vertexShader = shader.vertexShader.replace('void main() {', 'varying vec3 vOdm;\nvoid main() {')
      .replace('#include <project_vertex>', '#include <project_vertex>\nvOdm = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    shader.fragmentShader = shader.fragmentShader.replace('void main() {', `varying vec3 vOdm;\n${SZUM}\nvoid main() {`)
      .replace('#include <map_fragment>', `#include <map_fragment>\n${kod}`);
  };
  material.customProgramCacheKey = () => `${klucz}|odmiana:${material.name}`;
  material.needsUpdate = true;
}
