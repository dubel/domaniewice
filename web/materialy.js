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
            diffuseColor *= textureGrad(map, vMapUv + kier * gl, (dFdx(vMapUv) + kier * dFdx(gl)) * exp2(mipBias), (dFdy(vMapUv) + kier * dFdy(gl)) * exp2(mipBias));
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
          vec3 det = texture2D(detal, ${p.uv} / vec2(${su.toFixed(3)}, ${sv.toFixed(3)}), mipBias).rgb * 2.0 - 1.0;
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
  float chropO = 0.0;
  float odcO(vec2 p, vec2 a, vec2 b) { vec2 u = p - a, v = b - a; return length(u - v * clamp(dot(u, v) / dot(v, v), 0.0, 1.0)); }
  float szumO(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(losO(i), losO(i + vec2(1, 0)), f.x), mix(losO(i + vec2(0, 1)), losO(i + vec2(1, 1)), f.x), f.y); }`;
// Mipmapa uśrednia alfę cienkich gałązek poniżej progu i z daleka by znikały: krycie rośnie z poziomem mipmapy.
const ALFA = (k) => /* glsl */ `
  { vec2 t = vMapUv * vec2(textureSize(map, 0)), a = dFdx(t), b = dFdy(t); diffuseColor.a *= 1.0 + ${k} * max(0.0, 0.5 * log2(max(dot(a, a), dot(b, b))) + mipBias); }`;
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
// Kurz na poziomych powierzchniach; matowi też połysk (chropO)
const KURZ = /* glsl */ `{
    float g = inverseTransformDirection(normalize(vNormal), viewMatrix).y;
    chropO = smoothstep(0.6, 0.95, g) * (0.30 + 0.70 * szumO(vOdm.xz * 6.0)) * (0.75 + 0.25 * szumO(vOdm.xz * 70.0));
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.27, 0.245, 0.21), 0.34 * chropO);
    diffuseColor.rgb *= 1.0 - 0.35 * smoothstep(0.28, 0.0, vOdm.y + 0.12 * szumO(vOdm.xz * 9.0)) * (1.0 - smoothstep(0.3, 0.6, g));
  }`;
// Podłoga: na przejściach farba wytarta i wyślizgana, pod ścianami i meblami szary kurz. droga = odległość od ścieżek w metrach
const PODLOGA = (droga, wytarte, sila) => /* glsl */ `{
    vec2 p = vOdm.xz; float d = ${droga}, n = szumO(p * 4.0), m = szumO(p * vec2(30.0, 34.0));
    float w = smoothstep(0.62, 0.12, d + 0.5 * (n - 0.5));
    diffuseColor.rgb = mix(diffuseColor.rgb, ${wytarte} * (0.55 + 0.9 * m), ${sila} * w * (0.35 + 0.65 * m));
    chropO = (1.0 - w) * (0.35 + 0.65 * n) * 0.8;
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.15, 0.135, 0.115), 0.28 * chropO);
  }`;
const ODC = (ax, az, bx, bz) => `odcO(p, vec2(${ax.toFixed(2)}, ${az.toFixed(2)}), vec2(${bx.toFixed(2)}, ${bz.toFixed(2)}))`;
const BIALE = /* glsl */ `{
    float n = szumO(vec2(vOdm.x + vOdm.z, vOdm.y) * 5.0), m = szumO(vec2(vOdm.x * 1.3 - vOdm.z, vOdm.y * 0.5) * 38.0);
    float dol = smoothstep(0.45, 0.02, vOdm.y + 0.25 * n), rece = smoothstep(0.30, 0.0, abs(vOdm.y - 1.05)) * smoothstep(0.45, 0.8, n);
    diffuseColor.rgb *= mix(vec3(1.0), vec3(0.60, 0.54, 0.46), clamp((0.65 * dol + 0.35 * rece) * (0.4 + 0.8 * m) + 0.12 * m, 0.0, 1.0));
  }`;
const ODMIANY = {
  meblowe: KURZ, orzech: KURZ, krem: KURZ, stol_okragly: KURZ, boazeria: KURZ, drzwi_biale: BIALE,
  podl_kuchnia: PODLOGA(`min(${ODC(4.6, -1.5, 1.9, -1.9)}, ${ODC(1.9, -1.9, 1.86, -3.0)})`, 'vec3(0.105, 0.082, 0.062)', '0.55'),
  podl_pokoj: PODLOGA(`min(${ODC(1.86, -3.0, 1.9, -5.6)}, ${ODC(1.9, -4.4, 3.0, -5.4)})`, 'vec3(0.150, 0.092, 0.060)', '0.50'),
  sufit: /* glsl */ `{
    vec2 p = vOdm.xz; float n = szumO(p * 1.1 + 4.0) * 0.6 + szumO(p * 3.7) * 0.4, sadza = smoothstep(1.5, 0.2, distance(p, vec2(3.1, -2.4))) * step(-3.0, p.y);
    diffuseColor.rgb *= mix(vec3(1.0), vec3(0.70, 0.60, 0.47), clamp(0.55 * smoothstep(0.52, 0.80, n) + 0.55 * sadza * (0.5 + 0.7 * n), 0.0, 1.0));
  }`,
  tap_kuchnia: 'diffuseColor.rgb *= vec3(0.98, 1.13, 1.04);' + TAPETA('3.0', '0.105, 0.185, 0.205', '0.42'), // turkus z kadru 35 s
  trzon: 'diffuseColor.rgb *= mix(vec3(1.0), vec3(0.95, 1.16, 1.0), smoothstep(1.3, 2.0, diffuseColor.b / max(diffuseColor.r, 0.004)));', // ta sama tapeta na ściance przy trzonie
  tap_pokoj: TAPETA('2.0', '0.555, 0.490, 0.275', '0.30'),
  liscie: ALFA('0.24') + 'diffuseColor.rgb *= 0.78 + 0.5 * szumO(vOdm.xz * 1.7 + vOdm.y);',
  zboze: ALFA('0.14') + 'diffuseColor.rgb *= mix(vec3(1.15, 1.02, 1.35), vec3(1.55, 1.28, 1.65), szumO(vOdm.xz * 0.35));',
  las: ALFA('0.15') + 'diffuseColor.a *= step(0.05, fract(vMapUv.y * 2.0));', // góra kart jest pusta; bez cięcia mipmapy wnoszą tam dół drugiego pasa
  st_liscie: ALFA('0.24') + 'diffuseColor.rgb *= 0.8 + 0.45 * szumO(vOdm.xz * 1.3 + vOdm.y);',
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
ODMIANY.st_trawa = ODMIANY.laka;
ODMIANY.st_kepy = ALFA('0.14') + ODMIANY.laka + 'diffuseColor.rgb *= 0.82;';
// Cegła stacji: sadza i zawilgocenia dużymi plamami, ciemniej przy ziemi i pod okapem
ODMIANY.st_cegla = ODMIANY.st_cegla_j = /* glsl */ `{
    float w = vOdm.x + vOdm.z, n = 0.6 * szumO(vec2(w * 0.35, vOdm.y * 0.5)) + 0.4 * szumO(vec2(w * 1.9, vOdm.y * 0.9) + 7.0);
    float smuga = smoothstep(0.45, 0.9, szumO(vec2(w * 2.6, vOdm.y * 0.22) + 3.0)), dol = smoothstep(1.4, 0.2, vOdm.y + 0.8 * n);
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(dot(diffuseColor.rgb, vec3(0.3, 0.6, 0.1))), 0.22);
    diffuseColor.rgb *= mix(vec3(1.24, 1.22, 1.20), vec3(0.62, 0.61, 0.62), clamp(0.75 * smoothstep(0.42, 0.75, n) + 0.35 * smuga + 0.4 * dol, 0.0, 1.0));
  }`;
export function odmiana(material) {
  const kod = ODMIANY[material.name.replace(/_w$/, '')]; // _w: ten sam lakier, światło na wierzchołkach
  if (!kod) return;
  const przed = material.onBeforeCompile, klucz = material.customProgramCacheKey();
  material.onBeforeCompile = (shader, r) => {
    przed.call(material, shader, r);
    shader.vertexShader = shader.vertexShader.replace('void main() {', 'varying vec3 vOdm;\nvoid main() {')
      .replace('#include <project_vertex>', '#include <project_vertex>\nvOdm = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    shader.fragmentShader = shader.fragmentShader.replace('void main() {', `varying vec3 vOdm;\n${SZUM}\nvoid main() {`)
      .replace('#include <map_fragment>', `#include <map_fragment>\n${kod}`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, 0.95, 0.8 * chropO);');
  };
  material.customProgramCacheKey = () => `${klucz}|odmiana:${material.name}`;
  material.needsUpdate = true;
}
