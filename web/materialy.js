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
  orto_front: ['drewno', 'zachod', 1.1, 0.28, 0.95, 0.7],
  orto_szczyt: ['drewno', 'poludnie', 1.1, 0.28, 0.95, 0.7],
  orto_tyl: ['drewno', 'zachod', 1.1, 0.28, 0.8, 0.6],
  orto_dach_tyl: ['ziemia', 'poziom', 0.9, 0.9, 0.8, 0.6],
  grunt: ['ziemia', 'poziom', 1.1, 1.1, 0.45, 0.35],
};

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
    const [name, plane, su, sv, lum, nor] = d, p = PLANES[plane], before = material.onBeforeCompile, key = material.customProgramCacheKey();
    material.onBeforeCompile = (shader, r) => {
      before.call(material, shader, r);
      shader.uniforms.detal = { value: tex[name] };
      shader.vertexShader = shader.vertexShader.replace('void main() {', 'varying vec3 vDet;\nvoid main() {')
        .replace('#include <project_vertex>', '#include <project_vertex>\nvDet = (modelMatrix * vec4(transformed, 1.0)).xyz;');
      shader.fragmentShader = shader.fragmentShader
        .replace('void main() {', 'uniform sampler2D detal;\nvarying vec3 vDet;\nvoid main() {')
        .replace('#include <map_fragment>', /* glsl */ `#include <map_fragment>
          vec3 det = texture2D(detal, ${p.uv} / vec2(${su.toFixed(3)}, ${sv.toFixed(3)})).rgb * 2.0 - 1.0;
          diffuseColor.rgb *= max(0.15, 1.0 + det.r * ${lum.toFixed(2)});`)
        .replace('#include <normal_fragment_maps>', /* glsl */ `#include <normal_fragment_maps>
          normal = normalize(normal - (viewMatrix * vec4(${p.u} * det.g + ${p.v} * det.b, 0.0)).xyz * ${nor.toFixed(2)});`);
    };
    material.customProgramCacheKey = () => `${key}|detal:${material.name}`;
    material.needsUpdate = true;
  };
}
