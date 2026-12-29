// Baked indirect light for three.js materials:
//  - lightmapped materials take diffuse indirect from the lightmap; the environment map only adds
//    glossy reflections, dimmed where the lightmap is darker than the environment's own irradiance
//    (specular occlusion: the reflection map is captured in one open spot and would otherwise light
//    shaded corners with sky);
//  - materials without a lightmap (moving objects, two-sided cloth and leaves, whose single lightmap
//    texel cannot hold both sides) take diffuse indirect from the probe grid: an ambient cube per
//    probe (irradiance along +-X, +-Y, +-Z, six 3D textures, trilinear), E(n) = sum n_i^2 E(+-axis_i),
//    with the same specular occlusion.
import * as THREE from 'three';
import { izby, izbyGlsl } from './izby.js';

export async function loadProbeData(dir, info) {
  return new Float32Array(await fetch(`${dir}/${info.file}`).then((r) => r.arrayBuffer()));
}

// Six 3D textures (+X -X +Y -Y +Z -Z), filled by updateProbeGrid.
export function probeGrid(info) {
  const [nx, ny, nz] = info.dims;
  const textures = Array.from({ length: 6 }, () => {
    const tex = new THREE.Data3DTexture(new Uint16Array(nx * ny * nz * 4), nx, ny, nz);
    return Object.assign(tex, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter,
      magFilter: THREE.LinearFilter, wrapS: THREE.ClampToEdgeWrapping, wrapT: THREE.ClampToEdgeWrapping,
      wrapR: THREE.ClampToEdgeWrapping, unpackAlignment: 1 });
  });
  const origin = new THREE.Vector3(...info.origin);
  const extent = new THREE.Vector3(nx - 1, ny - 1, nz - 1).multiplyScalar(info.spacing);
  return { textures, origin, extent, dims: new THREE.Vector3(nx, ny, nz) };
}

// parts: [[raw probe data, [r, g, b] gain], ...], summed.
export function updateProbeGrid(grid, parts) {
  const toHalf = THREE.DataUtils.toHalfFloat;
  grid.textures.forEach((tex, face) => {
    const data = tex.image.data;
    for (let i = 0; i < data.length / 4; ++i) {
      for (let k = 0; k < 3; ++k) {
        let v = 0;
        for (const [raw, gain] of parts) v += raw[i * 18 + face * 3 + k] * gain[k];
        data[i * 4 + k] = toHalf(v);
      }
      data[i * 4 + 3] = toHalf(1);
    }
    tex.needsUpdate = true;
  });
}

// Shared scale for probe lighting (the viewer's "sun only" mode sets it to 0, like lightMapIntensity).
export const probeIntensity = { value: 1 };
// 1 = directional lightmap on, 0 = plain irradiance (for comparison).
export const directionalAmount = { value: 1 };

const DIFFUSE_IBL = 'iblIrradiance += getIBLIrradiance( geometryNormal );';
const SPECULAR_IBL = 'radiance += iblRadiance;';

// probes: result of probeGrid for materials without a lightmap (null for lightmapped ones);
// With MSAA a pixel centre can lie outside the triangle it shades. On slivers seen edge-on, such as the sides of
// boards, the lightmap UV was then extrapolated into a neighbouring chart and drew bright dots; centroid keeps it inside.
for (const chunk of ['uv_pars_vertex', 'uv_pars_fragment'])
  THREE.ShaderChunk[chunk] = THREE.ShaderChunk[chunk].replace('varying vec2 vLightMapUv;', 'centroid varying vec2 vLightMapUv;');

// lightMapDir: the baker's lightmap-dir.png texture (UV1), rescales lightmap irradiance for the
// normal-mapped normal: E * halfLambert(n, dir) / halfLambert(baked normal, dir).
// mirror: { texture, matrix } of a three.js Reflector lying on this surface (wet floors): smooth parts
// (low roughness) reflect the planar mirror image instead of the reflection map.
// box: { min, max, center } (Vector3 uniforms' values) turns on box projection of the reflection map:
// the reflected ray is intersected with the room's box and looked up from where the map was captured,
// so reflections stay put instead of sliding with the viewer. Inside the house the map and the box are the room's own (web/izby.js).
// ruch: { probes, obrot, poza } for doors and window wings baked in their rest pose: away from it (poza > 0) the light comes
// from the probes at the new place. Geometry is in rest-pose world space; obrot (Matrix3) is the turn, poza a { value } 0..1, srodek a { value } with the wing's centre in the world.
// ruch.wneka: a cavity behind such wings: 'wypalona' was baked with them open, poza dims it as they close; 'sondy' (the fridge)
// has no usable bake, so it takes the probe at srodek, a point in front of its opening. ruch.udzial: share of that light reaching a wing in a dark corner.
// mokro: the surface gets wet in the rain (uniform `mokrosc`).

// Scena rysowana mniejsza niż ekran (web/post.js: skala) bierze ostrzejsze mipmapy, bo TAA składa z niej pełną rozdzielczość; log2(skala)
export const mipBias = { value: 0 };
THREE.ShaderChunk.map_pars_fragment = `uniform float mipBias;\n${THREE.ShaderChunk.map_pars_fragment}`;
THREE.ShaderChunk.map_fragment = THREE.ShaderChunk.map_fragment.replace('texture2D( map, vMapUv )', 'texture2D( map, vMapUv, mipBias )');
THREE.ShaderChunk.normal_fragment_maps = THREE.ShaderChunk.normal_fragment_maps.replaceAll('texture2D( normalMap, vNormalMapUv )', 'texture2D( normalMap, vNormalMapUv, mipBias )');
export const droGamma = { value: 0.2 }; // 0 = fizycznie, wyżej = jaśniejsze cienie
export const droOdbarwienie = { value: 0.6 }; // balans bieli cieni przy pochmurnym niebie; przy słońcu i żarówkach mniej
export const mokrosc = { value: 0 }; // 0 sucho, 1 deszcz
// Blask paleniska (web/ogien.js): kolor × natężenie [W/sr] otworu komory lo..hi, który świeci na południe (+z)
export const ogien = { kolor: { value: new THREE.Color(0, 0, 0) }, lo: { value: new THREE.Vector3() }, hi: { value: new THREE.Vector3() }, fajerka: { value: new THREE.Vector3() } }; // fajerka: środek kręgów nad paleniskiem
// Poświata kineskopu (web/telewizor.js): średnia luminancja ekranu, jego środek i kierunek; świeci tylko w pokoju
export const telewizor = { kolor: { value: new THREE.Color(0, 0, 0) }, miejsce: { value: new THREE.Vector3() }, kierunek: { value: new THREE.Vector3(0, 0, 1) } };
// Lampa naftowa i żarówka w lodówce (web/lampki.js): kolor × światłość; uchyl: ile światła wypuszczają drzwi lodówki
export const nafta = { kolor: { value: new THREE.Color(0, 0, 0) }, miejsce: { value: new THREE.Vector3() } };
export const lampkaLodowki = { kolor: { value: new THREE.Color(0, 0, 0) }, miejsce: { value: new THREE.Vector3(0.675, 1.018, -2.59) }, uchyl: { value: 0 } };
export const zamknietaSien = { value: 0 }; // 1 = zamknięte drzwi na dwór, w sieni ciemno
const SIEN = 'step(4.6, p.x) * step(p.x, 7.32) * step(-2.74, p.z) * step(p.z, -0.06) * step(p.y, 2.4)';
export function useBakedIndirect(material, { probes = null, lightMapDir = null, mirror = null, box = null,
  ruch = null, mokro = false, vertexIrr = false } = {}) {
  material.onBeforeCompile = (shader) => {
    // vertexIrr: irradiance baked per vertex (attribute _irr): vines, twigs, leaves, cloth
    Object.assign(shader.uniforms, { droGamma, droOdbarwienie, mokrosc, zamknietaSien, mipBias });
    shader.fragmentShader = shader.fragmentShader.replace('void main() {', 'uniform float droGamma, droOdbarwienie, mokrosc, zamknietaSien;\nvoid main() {');
    if (vertexIrr) {
      shader.vertexShader = shader.vertexShader.replace('void main() {', 'attribute vec3 _irr;\ncentroid varying vec3 vIrr;\nvoid main() {\nvIrr = _irr;');
      shader.fragmentShader = shader.fragmentShader.replace('void main() {', 'centroid varying vec3 vIrr;\nvoid main() {');
    }
    if (box) {
      Object.assign(shader.uniforms, { ogienKolor: ogien.kolor, ogienLo: ogien.lo, ogienHi: ogien.hi, ogienFajerka: ogien.fajerka, tvKolor: telewizor.kolor, tvMiejsce: telewizor.miejsce, tvKierunek: telewizor.kierunek, naftaKolor: nafta.kolor, naftaMiejsce: nafta.miejsce, lodKolor: lampkaLodowki.kolor, lodMiejsce: lampkaLodowki.miejsce, lodUchyl: lampkaLodowki.uchyl, envBoxMin: { value: box.min }, envBoxMax: { value: box.max },
        envCapture: { value: box.center } }, izby);
      shader.vertexShader = shader.vertexShader
        .replace('void main() {', 'varying vec3 vBoxPos;\nvoid main() {')
        .replace('#include <project_vertex>', '#include <project_vertex>\nvBoxPos = (modelMatrix * vec4(transformed, 1.0)).xyz;');
      shader.fragmentShader = shader.fragmentShader.replace('#include <envmap_physical_pars_fragment>',
        `uniform vec3 envBoxMin, envBoxMax, envCapture, ogienKolor, ogienLo, ogienHi, ogienFajerka, tvKolor, tvMiejsce, tvKierunek, naftaKolor, naftaMiejsce, lodKolor, lodMiejsce;
uniform float lodUchyl;
varying vec3 vBoxPos;
// 1 w cieniu rzuconym w dół przez poziomą krawędź prostokąta (x, z) na wysokości y: chlebak i lodówka pod lampą
float podBlatem(vec3 zr, vec3 p, float y, vec4 r) {
  if (p.y > y) return 0.0;
  vec2 q = mix(zr.xz, p.xz, (zr.y - y) / (zr.y - p.y)), d = min(q - r.xy, r.zw - q); // przecięcie promienia z płaszczyzną blatu
  return smoothstep(-0.02, 0.02, min(d.x, d.y));
}
` + izbyGlsl +
        THREE.ShaderChunk.envmap_physical_pars_fragment.replace('vec4 envMapColor = textureLod( envMap, envMapRotation * worldNormal, ENVMAP_MAX_LOD );', /* glsl */ `
          int nr = ktoraIzba(vBoxPos, normalize(cameraPosition - vBoxPos));
          vec4 envMapColor = nr < 0 ? textureLod(envMap, envMapRotation * worldNormal, ENVMAP_MAX_LOD) : vec4(izbaOdbicie(nr, worldNormal, 1.0), 1.0);`)
        .replace('vec4 envMapColor = textureLod( envMap, envMapRotation * reflectVec, roughnessToMip( roughness ) );', /* glsl */ `
          vec4 envMapColor = nr < 0 ? textureLod(envMap, envMapRotation * reflectVec, roughnessToMip(roughness)) : vec4(izbaOdbicie(nr, reflectVec, roughness), 1.0);`)
        .replace(
          'reflectVec = transformDirectionByInverseViewMatrix( reflectVec, viewMatrix );', /* glsl */ `
          reflectVec = transformDirectionByInverseViewMatrix( reflectVec, viewMatrix );
          int nr = ktoraIzba(vBoxPos, normalize(cameraPosition - vBoxPos));
          {
            vec3 lo = nr < 0 ? envBoxMin : izbaLo[nr], hi = nr < 0 ? envBoxMax : izbaHi[nr], p = nr < 0 ? vBoxPos : clamp(vBoxPos, lo + 0.01, hi - 0.01);
            vec3 far = max((hi - p) / reflectVec, (lo - p) / reflectVec);
            float t = min(min(far.x, far.y), far.z);
            reflectVec = normalize(p + reflectVec * t - (nr < 0 ? envCapture : izbaSrodek[nr]));
          }`));
    }
    if (mirror) {
      Object.assign(shader.uniforms, { mirrorMap: { value: mirror.texture }, mirrorMatrix: { value: mirror.matrix } });
      shader.vertexShader = shader.vertexShader
        .replace('void main() {', 'uniform mat4 mirrorMatrix;\nvarying vec4 vMirrorUv;\nvoid main() {')
        .replace('#include <project_vertex>', '#include <project_vertex>\nvMirrorUv = mirrorMatrix * modelMatrix * vec4(transformed, 1.0);');
      shader.fragmentShader = shader.fragmentShader.replace('void main() {',
        'uniform sampler2D mirrorMap;\nvarying vec4 vMirrorUv;\nvoid main() {');
    }
    if (lightMapDir) {
      Object.assign(shader.uniforms, { lightMapDir: { value: lightMapDir }, directionalAmount });
      shader.fragmentShader = shader.fragmentShader.replace('void main() {',
        'uniform sampler2D lightMapDir;\nuniform float directionalAmount;\nvoid main() {');
    }
    // `bakedIrradiance` is the baked diffuse irradiance at this pixel, from the lightmap or the probes.
    let indirect = THREE.ShaderChunk.lights_fragment_maps
      .replace(DIFFUSE_IBL, '')
      .replace('vec3 lightMapIrradiance = lightMapTexel.rgb * lightMapIntensity;', /* glsl */ `
        vec3 lightMapIrradiance = lightMapTexel.rgb * lightMapIntensity;
        ${lightMapDir ? `{
          vec4 lmDir = texture2D(lightMapDir, vLightMapUv);
          vec3 dominant = lmDir.xyz * 2.0 - 1.0;
          float scale = (dot(${ruch ? 'inverseTransformDirection(normal, viewMatrix) * ruchObrot' : 'inverseTransformDirection(normal, viewMatrix)'}, dominant) * 0.5 + 0.5) / max(lmDir.w, 0.05);
          lightMapIrradiance *= mix(1.0, scale, directionalAmount);
        }` : ''}`)
      .replace('#if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )', /* glsl */ `
        vec3 bakedIrradiance = vec3(0.0), fizyczna; // fizyczna: przed rozjaśnieniem cieni, do okluzji połysku
        #ifdef USE_LIGHTMAP
          bakedIrradiance = lightMapIrradiance;
        #endif
        ${vertexIrr ? 'bakedIrradiance = vIrr;\nirradiance += bakedIrradiance;' : ''}
        ${probes ? 'bakedIrradiance = probeIrradiance(vProbePos, inverseTransformDirection(normal, viewMatrix));\nirradiance += bakedIrradiance;' : ''}
        ${ruch?.wneka === 'wypalona' ? `{
          vec3 przed = bakedIrradiance;
          bakedIrradiance *= ruchPoza;
          irradiance += bakedIrradiance - przed;
        }` : ruch ? `{ // przestawione skrzydło: światło z sond w nowym miejscu zamiast wypalonego w starym
          vec3 przed = bakedIrradiance, nP = inverseTransformDirection(nonPerturbedNormal, viewMatrix);
          // Sześć kierunków sondy przesadza z reliefem: normalna osłabiona
          vec3 nS = normalize(mix(nP, inverseTransformDirection(normal, viewMatrix), 0.35)), zSond = vec3(0.0);
          ${ruch.wneka ? `// Komora lodówki stoi w miejscu, a światło wpada tylko przodem: im głębiej, tym ciemniej
          zSond = probeIrradiance(ruchSrodek, nS) * mix(1.0, 0.35, smoothstep(0.0, 0.5, ruchSrodek.x - 0.35 - vProbePos.x));`
    : `// Kilka punktów przed skrzydłem i najjaśniejszy z nich: sonda zagrzebana w murze lub piecu tylko przyciemnia
          for (int i = 0; i < 4; ++i) zSond = max(zSond, probeIrradiance(ruchSrodek + nP * (0.5 + 0.3 * float(i)), nS));
          zSond *= ${(ruch.udzial ?? 1).toFixed(2)};`}
          zSond = mix(zSond, vec3(dot(zSond, vec3(0.2126, 0.7152, 0.0722))), droOdbarwienie);
          bakedIrradiance = mix(bakedIrradiance, zSond, smoothstep(0.0, 0.35, ruchPoza));
          irradiance += bakedIrradiance - przed;
        }` : ''}
        ${box ? `{
          vec3 p = vBoxPos, przed = bakedIrradiance;
          bakedIrradiance *= 1.0 - 0.75 * zamknietaSien * ${SIEN};
          irradiance += bakedIrradiance - przed;
        }` : ''}
        {
          // Jak kamera z nagrań: rozjaśnione cienie (DRO) i balans bieli. Działa na irradiancji, więc
          // wzór i kolor materiału zostaje nietknięty, a wnętrza tracą zielony odcień trawy zza okien.
          float eL = max(luminance(bakedIrradiance), 1e-4);
          fizyczna = bakedIrradiance;
          float ciemno = 1.0 - smoothstep(0.15, 1.6, eL);
          vec3 dro = mix(bakedIrradiance, vec3(eL), droOdbarwienie * ciemno) * pow(max(1.4 / eL, 1.0), droGamma);
          irradiance += dro - bakedIrradiance;
          bakedIrradiance = dro;
        }
        ${box ? `if (ogienKolor.r > 0.0) {
          vec3 o = vec3(0.5 * (ogienLo.xy + ogienHi.xy), ogienHi.z), d = o - vBoxPos;
          float r2 = dot(d, d), blask = 0.0;
          if (all(greaterThan(vBoxPos, ogienLo - 0.012)) && all(lessThan(vBoxPos, ogienHi + 0.012))) blask = 0.2 * (1.15 - (vBoxPos.y - ogienLo.y) / (ogienHi.y - ogienLo.y));
          else if (vBoxPos.x > 0.0 && vBoxPos.x < 4.45 && vBoxPos.y < 2.45 && abs(vBoxPos.z + 1.565) < 1.415) { // tylko kuchnia: ściany zatrzymują
            vec3 l = d / sqrt(r2), g = ogienFajerka - vBoxPos, n = inverseTransformDirection(normal, viewMatrix);
            float g2 = dot(g, g) + 1e-4; vec3 h = g / sqrt(g2);
            blask = max(-l.z, 0.0) * max(dot(n, l), 0.0) / (r2 + 0.06) + 0.02 * max(-h.y, 0.0) * max(dot(n, h) + 0.15, 0.0) / (g2 + 0.01) + 0.03; // otwór, szczeliny fajerek i 0,03: światło odbite w izbie (strumień otworu, 45 m² ścian, albedo 0,3)
          }
          irradiance += ogienKolor * blask;
        }
        if (naftaKolor.r + lodKolor.r > 0.0 && vBoxPos.x > 0.0 && vBoxPos.x < 4.5 && vBoxPos.y < 2.45 && abs(vBoxPos.z + 1.565) < 1.415) { // znów tylko kuchnia
          vec3 p = vBoxPos, n = inverseTransformDirection(normal, viewMatrix);
          vec3 d = naftaMiejsce - p; float r2 = dot(d, d); vec3 l = d / sqrt(r2 + 1e-6);
          float cien = max(podBlatem(naftaMiejsce, p, 1.588, vec4(0.32, -2.778, 0.56, -2.362)), podBlatem(naftaMiejsce, p, 1.395, vec4(0.24, -2.882, 0.80, -2.298)));
          cien = max(cien, smoothstep(0.62, 0.78, l.y)); // zbiornik i palnik pod płomieniem
          if (p.y < naftaMiejsce.y - 0.045 || p.y > naftaMiejsce.y + 0.15 || length(d.xz) > 0.047) irradiance += naftaKolor * (max(dot(n, l), 0.0) * (1.0 - cien) / (r2 + 0.02) + 0.10); // 0,10: światło odbite od ścian; klosz jest przezroczysty, więc sam się nie oświetla
          if (lodKolor.r > 0.0) {
            d = lodMiejsce - p; r2 = dot(d, d); l = d / sqrt(r2 + 1e-6);
            float wprost = max(dot(n, l), 0.0) / (r2 + 0.012);
            if (p.x < 0.772 && p.x > 0.32 && p.y > 0.208 && p.y < 1.378 && p.z > -2.878 && p.z < -2.302) irradiance += lodKolor * (p.y < 1.055 ? wprost + 1.6 : 0.5 + 0.5 * n.x); // białe wnętrze rozprasza światło; zamrażalnik ma tylko odbite
            else if (p.x > 0.70) { // do izby wychodzi otworem: promień musi przeciąć jego prostokąt, reszta to świecące białe wnętrze
              vec2 q = mix(lodMiejsce.zy, p.zy, (0.768 - lodMiejsce.x) / max(p.x - lodMiejsce.x, 0.05)), w = min(q - vec2(-2.845, 0.25), vec2(-2.335, 1.06) - q);
              vec3 o = vec3(0.768, clamp(p.y, 0.35, 0.95), -2.59) - p; float o2 = dot(o, o); o /= sqrt(o2 + 1e-6);
              irradiance += lodKolor * lodUchyl * (wprost * smoothstep(-0.015, 0.03, min(w.x, w.y)) + 0.30 * max(-o.x + 0.25, 0.0) * max(dot(n, o) + 0.1, 0.0) / (o2 + 0.12));
            }
          }
        }
        if (tvKolor.g > 0.0 && vBoxPos.x > 0.0 && vBoxPos.x < 4.5 && vBoxPos.y < 2.45 && vBoxPos.z < -2.95 && vBoxPos.z > -7.35) {
          vec3 d = tvMiejsce - vBoxPos, n = inverseTransformDirection(normal, viewMatrix); // ekran 37 × 29 cm = 0,09 m², dalej światło odbite od ścian
          float r2 = dot(d, d); vec3 l = d / sqrt(r2 + 1e-6);
          irradiance += tvKolor * (0.09 * max(dot(-l, tvKierunek), 0.0) * max(dot(n, l), 0.0) / (r2 + 0.045) + 0.008 + 0.25 * smoothstep(0.30, 0.20, length(d)) * max(dot(n, l) + 0.3, 0.0));
        }` : ''}
        #if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )
          float envIrradiance = luminance(getIBLIrradiance(geometryNormal));
          float specularOcclusion = clamp(luminance(fizyczna) / max(envIrradiance, 1e-4), 0.0, 1.0);
          ${box ? `{ // odblask żarówki; w cieniu lightmapa jest ciemniejsza, niż dałaby sama żarówka
            int nr = ktoraIzba(vBoxPos, normalize(cameraPosition - vBoxPos));
            if ((nr == 0 || nr == 1) && zarowkaMoc[nr].r > 0.0) {
              vec3 d = zarowkaPoz[nr] - vBoxPos;
              float d2 = dot(d, d);
              vec3 l = normalize((viewMatrix * vec4(d, 0.0)).xyz), e = zarowkaMoc[nr] * max(dot(geometryNormal, l), 0.0) / max(d2, 0.02);
              reflectedLight.directSpecular += e * smoothstep(0.4, 0.9, luminance(fizyczna) / max(luminance(e), 1e-6)) * BRDF_GGX(l, geometryViewDir, geometryNormal, material);
            }
          }` : ''}
        #endif
        #if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )`)
      .replace(SPECULAR_IBL, mirror ? /* glsl */ `
        {
          // Ripple the mirror image with the normal map; blend by roughness to the reflection map.
          vec3 nW = inverseTransformDirection(normal, viewMatrix);
          vec4 uv = vMirrorUv + vec4(nW.x, nW.z, 0.0, 0.0) * 0.04 * vMirrorUv.w;
          vec3 mirrored = texture2DProj(mirrorMap, uv).rgb;
          // Only up-facing parts mirror: a floor material can also cover skirtings or wall pieces.
          float mirrorWeight = (1.0 - smoothstep(0.05, 0.45, material.roughness)) * smoothstep(0.85, 0.95, nW.y);
          radiance += mix(iblRadiance * specularOcclusion, mirrored, mirrorWeight);
        }` : 'radiance += iblRadiance * specularOcclusion;');
    const siatka = probes ?? ruch?.probes;
    if (siatka) {
      Object.assign(shader.uniforms, {
        probePX: { value: siatka.textures[0] }, probeNX: { value: siatka.textures[1] },
        probePY: { value: siatka.textures[2] }, probeNY: { value: siatka.textures[3] },
        probePZ: { value: siatka.textures[4] }, probeNZ: { value: siatka.textures[5] }, probeOrigin: { value: siatka.origin },
        probeExtent: { value: siatka.extent }, probeDims: { value: siatka.dims }, probeIntensity,
      });
      shader.vertexShader = shader.vertexShader
        .replace('void main() {', 'varying vec3 vProbePos;\nvoid main() {')
        .replace('#include <project_vertex>', '#include <project_vertex>\nvProbePos = (modelMatrix * vec4(transformed, 1.0)).xyz;');
      if (ruch) Object.assign(shader.uniforms, { ruchObrot: { value: ruch.obrot }, ruchPoza: ruch.poza, ruchSrodek: ruch.srodek });
      shader.fragmentShader = shader.fragmentShader.replace('void main() {', /* glsl */ `
        uniform sampler3D probePX, probeNX, probePY, probeNY, probePZ, probeNZ;
        uniform vec3 probeOrigin, probeExtent, probeDims;
        uniform float probeIntensity;
        varying vec3 vProbePos;
        ${ruch ? 'uniform mat3 ruchObrot; uniform float ruchPoza; uniform vec3 ruchSrodek;' : ''}
        vec3 probeIrradiance(vec3 p, vec3 n) {
          vec3 t = clamp((p - probeOrigin) / probeExtent, 0.0, 1.0);
          vec3 uvw = (t * (probeDims - 1.0) + 0.5) / probeDims; // texel centres sit on the probes
          vec3 n2 = n * n;
          vec3 ex = n.x > 0.0 ? texture(probePX, uvw).rgb : texture(probeNX, uvw).rgb;
          vec3 ey = n.y > 0.0 ? texture(probePY, uvw).rgb : texture(probeNY, uvw).rgb;
          vec3 ez = n.z > 0.0 ? texture(probePZ, uvw).rgb : texture(probeNZ, uvw).rgb;
          return (n2.x * ex + n2.y * ey + n2.z * ez) * probeIntensity;
        }
        void main() {`);
    }
    if (mokro) {
      // Mokre ciemnieje i zaczyna odbijać niebo; tylko to, na co pada z góry
      shader.fragmentShader = shader.fragmentShader.replace('#include <metalnessmap_fragment>', /* glsl */ `#include <metalnessmap_fragment>
        {
          float gora = mokrosc * smoothstep(0.0, 0.8, inverseTransformDirection(normalize(vNormal), viewMatrix).y);
          diffuseColor.rgb *= 1.0 - 0.45 * max(gora, 0.5 * mokrosc);
          roughnessFactor = mix(roughnessFactor, 0.28, gora);
        }`);
    }
    shader.fragmentShader = shader.fragmentShader.replace('#include <lights_fragment_maps>', indirect);
  };
  material.customProgramCacheKey = () =>
    (vertexIrr ? 'baked-vertex' : probes ? 'baked-probes' : lightMapDir ? 'baked-lightmap-dir' : 'baked-lightmap') + (mirror ? '-mirror' : '') +
    (box ? '-box' : '') + (ruch ? '-ruch' : '') + (ruch?.wneka ? `-wneka-${ruch.wneka}` : ruch?.udzial ? `-udzial-${ruch.udzial}` : '') + (mokro ? '-mokro' : '');
  material.needsUpdate = true;
}
