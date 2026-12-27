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

export async function loadProbeGrid(dir, info) {
  const raw = new Float32Array(await fetch(`${dir}/${info.file}`).then((r) => r.arrayBuffer()));
  const [nx, ny, nz] = info.dims;
  const count = nx * ny * nz;
  const toHalf = THREE.DataUtils.toHalfFloat;
  const textures = [0, 1, 2, 3, 4, 5].map((face) => { // +X -X +Y -Y +Z -Z
    const data = new Uint16Array(count * 4);
    for (let i = 0; i < count; ++i) {
      for (let k = 0; k < 3; ++k) data[i * 4 + k] = toHalf(raw[i * 18 + face * 3 + k]);
      data[i * 4 + 3] = toHalf(1);
    }
    const tex = new THREE.Data3DTexture(data, nx, ny, nz);
    Object.assign(tex, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter,
      magFilter: THREE.LinearFilter, wrapS: THREE.ClampToEdgeWrapping, wrapT: THREE.ClampToEdgeWrapping,
      wrapR: THREE.ClampToEdgeWrapping, unpackAlignment: 1 });
    tex.needsUpdate = true;
    return tex;
  });
  // Per probe, the mean of its six faces: light scattered by the air around it (used by the shafts).
  const meanData = new Uint16Array(count * 4);
  for (let i = 0; i < count; ++i) {
    for (let k = 0; k < 3; ++k) {
      let sum = 0;
      for (let face = 0; face < 6; ++face) sum += raw[i * 18 + face * 3 + k];
      meanData[i * 4 + k] = toHalf(sum / 6);
    }
    meanData[i * 4 + 3] = toHalf(1);
  }
  const meanTexture = new THREE.Data3DTexture(meanData, nx, ny, nz);
  Object.assign(meanTexture, { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter,
    wrapS: THREE.ClampToEdgeWrapping, wrapT: THREE.ClampToEdgeWrapping, wrapR: THREE.ClampToEdgeWrapping, unpackAlignment: 1 });
  meanTexture.needsUpdate = true;
  const origin = new THREE.Vector3(...info.origin);
  const extent = new THREE.Vector3(nx - 1, ny - 1, nz - 1).multiplyScalar(info.spacing);
  return { textures, meanTexture, origin, extent, dims: new THREE.Vector3(nx, ny, nz) };
}

// Shared scale for probe lighting (the viewer's "sun only" mode sets it to 0, like lightMapIntensity).
export const probeIntensity = { value: 1 };
// 1 = directional lightmap on, 0 = plain irradiance (for comparison).
export const directionalAmount = { value: 1 };

const DIFFUSE_IBL = 'iblIrradiance += getIBLIrradiance( geometryNormal );';
const SPECULAR_IBL = 'radiance += iblRadiance;';

// probes: result of loadProbeGrid for materials without a lightmap (null for lightmapped ones);
// lightMapDir: the baker's lightmap-dir.png texture (UV1), rescales lightmap irradiance for the
// normal-mapped normal: E * halfLambert(n, dir) / halfLambert(baked normal, dir).
// mirror: { texture, matrix } of a three.js Reflector lying on this surface (wet floors): smooth parts
// (low roughness) reflect the planar mirror image instead of the reflection map.
// box: { min, max, center } (Vector3 uniforms' values) turns on box projection of the reflection map:
// the reflected ray is intersected with the room's box and looked up from where the map was captured,
// so reflections stay put instead of sliding with the viewer.
// rgbmRange > 0: the lightmap is RGBM (rgb * a * range), decoded here.
// groups: [{ texture, range, gain }] lamp lightmaps (RGBM, UV1) added with a shared gain uniform each,
// so flickering a lamp group also flickers the light it bounced into the room.
export const droGamma = { value: 0.2 }; // 0 = fizycznie, wyżej = jaśniejsze cienie
export function useBakedIndirect(material, { probes = null, lightMapDir = null, mirror = null, box = null, rgbmRange = 0,
  groups = [], vertexIrr = false } = {}) {
  material.onBeforeCompile = (shader) => {
    groups.forEach((g, i) => {
      shader.uniforms[`lampMap${i}`] = { value: g.texture };
      shader.uniforms[`lampGain${i}`] = g.gain;
    });
    if (groups.length) {
      shader.fragmentShader = shader.fragmentShader.replace('void main() {',
        groups.map((_, i) => `uniform sampler2D lampMap${i};\nuniform float lampGain${i};`).join('\n') + '\nvoid main() {');
    }
    // vertexIrr: irradiance baked per vertex (attribute _irr): vines, twigs, leaves, cloth
    shader.uniforms.droGamma = droGamma;
    shader.fragmentShader = shader.fragmentShader.replace('void main() {', 'uniform float droGamma;\nvoid main() {');
    if (vertexIrr) {
      shader.vertexShader = shader.vertexShader.replace('void main() {', 'attribute vec3 _irr;\ncentroid varying vec3 vIrr;\nvoid main() {\nvIrr = _irr;');
      shader.fragmentShader = shader.fragmentShader.replace('void main() {', 'centroid varying vec3 vIrr;\nvoid main() {');
    }
    if (box) {
      Object.assign(shader.uniforms, { envBoxMin: { value: box.min }, envBoxMax: { value: box.max },
        envCapture: { value: box.center } });
      shader.vertexShader = shader.vertexShader
        .replace('void main() {', 'varying vec3 vBoxPos;\nvoid main() {')
        .replace('#include <project_vertex>', '#include <project_vertex>\nvBoxPos = (modelMatrix * vec4(transformed, 1.0)).xyz;');
      shader.fragmentShader = shader.fragmentShader.replace('#include <envmap_physical_pars_fragment>',
        'uniform vec3 envBoxMin, envBoxMax, envCapture;\nvarying vec3 vBoxPos;\n' +
        THREE.ShaderChunk.envmap_physical_pars_fragment.replace(
          'reflectVec = transformDirectionByInverseViewMatrix( reflectVec, viewMatrix );', /* glsl */ `
          reflectVec = transformDirectionByInverseViewMatrix( reflectVec, viewMatrix );
          {
            vec3 far = max((envBoxMax - vBoxPos) / reflectVec, (envBoxMin - vBoxPos) / reflectVec);
            float t = min(min(far.x, far.y), far.z);
            reflectVec = normalize(vBoxPos + reflectVec * t - envCapture);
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
        vec3 lightMapIrradiance = lightMapTexel.rgb * lightMapIntensity${rgbmRange ? ` * lightMapTexel.a * ${rgbmRange.toFixed(1)}` : ''};
        ${lightMapDir ? `{
          vec4 lmDir = texture2D(lightMapDir, vLightMapUv);
          vec3 dominant = lmDir.xyz * 2.0 - 1.0;
          float scale = (dot(inverseTransformDirection(normal, viewMatrix), dominant) * 0.5 + 0.5) / max(lmDir.w, 0.05);
          lightMapIrradiance *= mix(1.0, scale, directionalAmount);
        }` : ''}
        ${groups.map((g, i) => `{ vec4 lamp = texture2D(lampMap${i}, vLightMapUv);
          lightMapIrradiance += lamp.rgb * lamp.a * ${g.range.toFixed(1)} * lampGain${i} * lightMapIntensity; }`).join('\n')}`)
      .replace('#if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )', /* glsl */ `
        vec3 bakedIrradiance = vec3(0.0), fizyczna; // fizyczna: przed rozjaśnieniem cieni, do okluzji połysku
        #ifdef USE_LIGHTMAP
          bakedIrradiance = lightMapIrradiance;
        #endif
        ${vertexIrr ? 'bakedIrradiance = vIrr;\nirradiance += bakedIrradiance;' : ''}
        ${probes ? 'bakedIrradiance = probeIrradiance(vProbePos, inverseTransformDirection(normal, viewMatrix));\nirradiance += bakedIrradiance;' : ''}
        {
          // Jak kamera z nagrań: rozjaśnione cienie (DRO) i balans bieli. Działa na irradiancji, więc
          // wzór i kolor materiału zostaje nietknięty, a wnętrza tracą zielony odcień trawy zza okien.
          float eL = max(luminance(bakedIrradiance), 1e-4);
          fizyczna = bakedIrradiance;
          float ciemno = 1.0 - smoothstep(0.15, 1.6, eL);
          vec3 dro = mix(bakedIrradiance, vec3(eL), 0.6 * ciemno) * pow(max(1.4 / eL, 1.0), droGamma);
          irradiance += dro - bakedIrradiance;
          bakedIrradiance = dro;
        }
        #if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )
          float envIrradiance = luminance(getIBLIrradiance(geometryNormal));
          float specularOcclusion = clamp(luminance(fizyczna) / max(envIrradiance, 1e-4), 0.0, 1.0);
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
    if (probes) {
      Object.assign(shader.uniforms, {
        probePX: { value: probes.textures[0] }, probeNX: { value: probes.textures[1] },
        probePY: { value: probes.textures[2] }, probeNY: { value: probes.textures[3] },
        probePZ: { value: probes.textures[4] }, probeNZ: { value: probes.textures[5] }, probeOrigin: { value: probes.origin },
        probeExtent: { value: probes.extent }, probeDims: { value: probes.dims }, probeIntensity,
      });
      shader.vertexShader = shader.vertexShader
        .replace('void main() {', 'varying vec3 vProbePos;\nvoid main() {')
        .replace('#include <project_vertex>', '#include <project_vertex>\nvProbePos = (modelMatrix * vec4(transformed, 1.0)).xyz;');
      shader.fragmentShader = shader.fragmentShader.replace('void main() {', /* glsl */ `
        uniform sampler3D probePX, probeNX, probePY, probeNY, probePZ, probeNZ;
        uniform vec3 probeOrigin, probeExtent, probeDims;
        uniform float probeIntensity;
        varying vec3 vProbePos;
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
    shader.fragmentShader = shader.fragmentShader.replace('#include <lights_fragment_maps>', indirect);
  };
  material.customProgramCacheKey = () =>
    (vertexIrr ? 'baked-vertex' : probes ? 'baked-probes' : lightMapDir ? 'baked-lightmap-dir' : 'baked-lightmap') + (mirror ? '-mirror' : '') +
    (box ? '-box' : '') + (rgbmRange ? '-rgbm' : '') + (groups.length ? `-lamps${groups.length}` : '');
  material.needsUpdate = true;
}
