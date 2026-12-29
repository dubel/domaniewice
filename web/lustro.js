// Lustro w pokoju: odbicie płaskie w małym buforze. Kamera stoi w odbiciu oka za taflą, a jej ostrosłup przechodzi dokładnie
// przez brzegi tafli, więc rysuje się tylko to, co w lustrze widać. Rysowane są wyłącznie siatki z wnętrza domu i tylko wtedy,
// gdy tafla jest w kadrze, od strony izby; rozdzielczość idzie za rozmiarem lustra na ekranie.
import * as THREE from 'three';

const WARSTWA = 3, BOK = [448, 1216]; // rozmiar bufora przy lustrze na całą wysokość ekranu
const DOM = new THREE.Box3(new THREE.Vector3(0.1, 0, -7.4), new THREE.Vector3(4.5, 2.6, -0.1));

export class Lustro {
  constructor(root, wlaczone = true) {
    root.updateMatrixWorld(true);
    let tafla = null;
    root.traverse((o) => { if (o.isMesh && o.material.name === 'lustro') tafla = o; });
    this.tafla = wlaczone ? tafla : null;
    if (!this.tafla) return;
    const { position: p, normal: n } = tafla.geometry.attributes, M = tafla.matrixWorld;
    this.n = new THREE.Vector3().fromBufferAttribute(n, 0).transformDirection(M);
    this.prawo = new THREE.Vector3(0, 1, 0).cross(this.n).normalize(); // patrząc na lustro z izby
    this.gora = this.n.clone().cross(this.prawo);
    this.srodek = new THREE.Vector3();
    for (let i = 0; i < p.count; i++) this.srodek.add(new THREE.Vector3().fromBufferAttribute(p, i).applyMatrix4(M));
    this.srodek.divideScalar(p.count);
    this.pol = new THREE.Vector2();
    for (let i = 0; i < p.count; i++) {
      const d = new THREE.Vector3().fromBufferAttribute(p, i).applyMatrix4(M).sub(this.srodek);
      this.pol.max(new THREE.Vector2(Math.abs(d.dot(this.prawo)), Math.abs(d.dot(this.gora))));
    }
    this.pudlo = new THREE.Box3().setFromObject(tafla);
    // Wszystko, co ma coś do pokazania wewnątrz domu; okna są na tej samej ścianie co lustro, więc dworu w nim nie widać
    root.traverse((o) => {
      if (!o.isMesh || o === tafla) return;
      const b = new THREE.Box3().setFromObject(o), r = b.getSize(new THREE.Vector3());
      if (b.intersectsBox(DOM) && r.x < 12 && r.z < 12 && r.y < 6) o.layers.enable(WARSTWA);
    });
    this.cel = new THREE.WebGLRenderTarget(...BOK, { type: THREE.HalfFloatType, samples: 2 });
    this.kamera = new THREE.PerspectiveCamera();
    this.kamera.layers.set(WARSTWA);
    this.kamera.matrixAutoUpdate = false;
    this.u = { odbicie: { value: this.cel.texture }, skala: { value: 1 }, srodek: { value: this.srodek }, prawo: { value: this.prawo }, gora: { value: this.gora }, pol: { value: this.pol } };
    tafla.material = new THREE.ShaderMaterial({
      name: 'lustro', uniforms: this.u,
      vertexShader: `uniform vec3 srodek, prawo, gora; uniform vec2 pol; varying vec2 vUv;
        void main() { vec4 w = modelMatrix * vec4(position, 1.0); vec3 d = w.xyz - srodek; vUv = vec2(dot(d, prawo), dot(d, gora)) / pol * 0.5 + 0.5; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: /* glsl */ `uniform sampler2D odbicie; uniform float skala; varying vec2 vUv;
        vec3 obraz(vec2 p) { return texture2D(odbicie, vec2(1.0 - p.x, p.y) * skala).rgb; } // kamera zza tafli ma prawo i lewo zamienione
        float los(vec2 p) { vec3 q = fract(p.xyx * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
        float szum(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(los(i), los(i + vec2(1, 0)), f.x), mix(los(i + vec2(0, 1)), los(i + vec2(1, 1)), f.x), f.y); }
        void main() {
          // Stare szkło: lekko faluje, po brzegach poczerniałe srebro, na całości kurz
          vec2 m = vUv * vec2(0.45, 1.24), fala = vec2(szum(m * 9.0), szum(m * 9.0 + 7.0)) - 0.5;
          vec3 c = obraz(clamp(vUv + fala * 0.004, 0.002, 0.998));
          vec2 b = min(vUv, 1.0 - vUv) * vec2(0.45, 1.24);
          float brzeg = min(b.x, b.y), plamy = szum(m * 60.0) * 0.6 + szum(m * 160.0) * 0.4;
          float czarne = smoothstep(0.012 + 0.030 * plamy, 0.0, brzeg) * 0.85 + 0.5 * smoothstep(0.80, 0.90, plamy) * smoothstep(0.10, 0.0, brzeg);
          vec3 kurz = 0.35 * (obraz(vec2(0.5, 0.35)) + obraz(vec2(0.3, 0.7)));
          c = mix(c * vec3(0.80, 0.83, 0.77), kurz, 0.035 + 0.05 * szum(m * 5.0));
          gl_FragColor = vec4(c * (1.0 - min(czarne, 0.9)), 0.94); // alfa < 1: TAA cofa się wzdłuż tafli, a odbicie rusza się inaczej
        }`,
    });
  }

  // Przed rysowaniem klatki; zwraca, czy odbicie zostało odświeżone
  odbij(renderer, scene, camera, wys) { // wys: wysokość rysowanej klatki
    if (!this.tafla) return this.narysowane = false;
    camera.updateMatrixWorld();
    const oko = new THREE.Vector3().setFromMatrixPosition(camera.matrixWorld), dal = oko.clone().sub(this.srodek).dot(this.n);
    const kadr = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    if (dal < 0.02 || dal > 4.6 || !DOM.containsPoint(oko) || !kadr.intersectsBox(this.pudlo)) return this.narysowane = false;

    const k = this.kamera, e = oko.addScaledVector(this.n, -2 * dal), d = this.srodek.clone().sub(e), x = d.dot(this.prawo), y = d.dot(this.gora);
    // Zza tafli patrzy wzdłuż normalnej, więc jej prawa strona to nasza lewa
    k.matrix.makeBasis(this.prawo.clone().negate(), this.gora, this.n.clone().negate()).setPosition(e);
    k.matrixWorld.copy(k.matrix);
    k.matrixWorldInverse.copy(k.matrix).invert();
    k.near = dal;
    k.far = dal + 8;
    k.projectionMatrix.makePerspective(-x - this.pol.x, -x + this.pol.x, y + this.pol.y, y - this.pol.y, k.near, k.far, k.coordinateSystem, k.reversedDepth);
    k.projectionMatrixInverse.copy(k.projectionMatrix).invert();

    // Ile pikseli wysokości ma lustro na ekranie: tyle samo wystarczy w odbiciu
    const ekran = wys * this.pol.y / (Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * Math.max(dal, 0.3));
    const s = THREE.MathUtils.clamp(Math.ceil(ekran / BOK[1] * 16) / 16, 0.25, 1);
    this.u.skala.value = s;
    const stary = renderer.getRenderTarget();
    this.cel.viewport.set(0, 0, BOK[0] * s, BOK[1] * s);
    this.cel.scissor.copy(this.cel.viewport);
    this.cel.scissorTest = true;
    renderer.setRenderTarget(this.cel);
    renderer.render(scene, k);
    renderer.setRenderTarget(stary);
    return this.narysowane = true;
  }
}
