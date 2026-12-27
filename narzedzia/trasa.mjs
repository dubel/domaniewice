// Test przechodniości trasy: w headless Chrome walker z podglądu (te same kolizje three-mesh-bvh, krok
// 1/60 s, chód 1,5 m/s) idzie kolejno do punktów trasy; po każdym kroku raycast od poprzedniej do nowej
// pozycji (kolana, pas, głowa) sprawdza, czy nie przeniknął przez geometrię. Dodatkowo próby negatywne:
// marsz prosto w ścianę / okno musi zostać zatrzymany.
// Użycie: node narzedzia/trasa.mjs ["bake=../build/bake/dom"] [trasa.json]
// trasa.json (opcjonalnie): { "start": [x,y,z], "punkty": [[x,z], ...], "sciany": [{ "nazwa", "od": [x,z], "do": [x,z] }] }
// w osiach three (+X wschód, -Z północ). Kod wyjścia 1, gdy trasa nieprzechodnia albo coś przeniknęło.
import fs from 'node:fs';
import { openViewer } from './shot.mjs';

const [query = '', file] = process.argv.slice(2);
const spec = file ? JSON.parse(fs.readFileSync(file, 'utf8')) : {
  // Podjazd -> turkusowe drzwi -> sień -> drzwi x=4,6 -> kuchnia -> drzwi y=2,98 -> żółty pokój.
  start: [5.3, 1.7, 5.0],
  punkty: [[5.32, 0.8], [5.32, -1.1], [5.0, -1.55], [3.4, -1.55], [1.86, -1.95], [1.86, -3.5], [1.75, -4.6]],
  sciany: [
    { nazwa: 'kuchnia -> ściana y=2,98 (za lodówką)', od: [1.2, -2.0], do: [1.2, -5.0] },
    { nazwa: 'kuchnia -> ściana płd.', od: [3.3, -1.5], do: [3.3, 3.0] },
    { nazwa: 'pokój -> okno zach. W1', od: [1.6, -5.9], do: [-3.0, -5.9] },
    { nazwa: 'pokój -> ściana płn.', od: [2.0, -4.6], do: [2.0, -10.0] },
    { nazwa: 'sień -> komórka', od: [5.8, -1.5], do: [5.8, -5.0] },
    { nazwa: 'dwór -> ściana zach.', od: [-3.0, -3.0], do: [3.0, -3.0] },
    { nazwa: 'dwór -> szczyt płd.', od: [2.4, 4.0], do: [2.4, -3.0] },
  ],
};

const { browser, page } = await openViewer(`hud=0&${query}`, { width: 640, height: 360 });
const result = await page.evaluate((spec) => {
  const { THREE, walker, camera, colliders } = window.__view;
  const ray = new THREE.Raycaster();
  ray.firstHitOnly = true;
  const dt = 1 / 60;
  // Przeniknięcie: coś na odcinku między pozycjami w kroku (na trzech wysokościach nad stopami).
  function crossed(a, b, feet) {
    const d = new THREE.Vector3(b.x - a.x, 0, b.z - a.z);
    const len = d.length();
    if (len < 1e-6) return null;
    d.normalize();
    for (const h of [0.3, 1.0, 1.55]) {
      ray.set(new THREE.Vector3(a.x, feet + h, a.z), d);
      ray.far = len;
      const hit = ray.intersectObjects(colliders, false)[0];
      if (hit) return { h, at: hit.point.toArray().map((v) => +v.toFixed(3)), mesh: hit.object.name };
    }
    return null;
  }
  // Idzie w stronę (x, z) do skutku; zwraca, czy doszedł, i ślad.
  function walkTo(x, z, maxSteps = 3000) {
    let best = Infinity, sinceBest = 0, penetration = null;
    const feetLog = [];
    for (let i = 0; i < maxSteps; ++i) {
      const p = camera.position;
      const dist = Math.hypot(x - p.x, z - p.z);
      if (dist < 0.12) return { reached: true, steps: i, penetration, feetLog };
      if (dist < best - 1e-3) { best = dist; sinceBest = 0; } else if (++sinceBest > 120) break;
      camera.lookAt(x, p.y, z);
      const prev = p.clone(), feet = walker.feet;
      walker.held = new Set(['f']);
      walker.update(dt, true);
      penetration ??= crossed(prev, camera.position, feet);
      feetLog.push(walker.feet);
    }
    return { reached: false, steps: maxSteps, penetration, feetLog, stuckAt: camera.position.toArray().map((v) => +v.toFixed(3)) };
  }
  function place(x, y, z) {
    camera.position.set(x, y, z);
    walker.feet = null;
    walker.place();
  }

  const out = { route: [], walls: [] };
  place(...spec.start);
  let feetMin = walker.feet, feetMax = walker.feet, maxRise = 0, last = walker.feet;
  for (const [x, z] of spec.punkty) {
    const r = walkTo(x, z);
    for (const f of r.feetLog) { feetMin = Math.min(feetMin, f); feetMax = Math.max(feetMax, f); maxRise = Math.max(maxRise, f - last); last = f; }
    out.route.push({ cel: [x, z], doszedl: r.reached, kroki: r.steps, przenikniecie: r.penetration, utknal: r.stuckAt ?? null,
      pozycja: camera.position.toArray().map((v) => +v.toFixed(3)), stopy: +walker.feet.toFixed(3) });
  }
  out.feet = { min: +feetMin.toFixed(3), max: +feetMax.toFixed(3), maxRisePerStep: +maxRise.toFixed(3) };
  for (const w of spec.sciany) {
    place(w.od[0], 1.7, w.od[1]);
    const r = walkTo(w.do[0], w.do[1], 600);
    out.walls.push({ nazwa: w.nazwa, zatrzymany: !r.reached && !r.penetration, przenikniecie: r.penetration,
      koniec: camera.position.toArray().map((v) => +v.toFixed(3)) });
  }
  walker.held = new Set();
  return out;
}, spec);
await browser.close();

let ok = true;
for (const r of result.route) {
  const flag = r.doszedl && !r.przenikniecie ? 'OK ' : 'BŁĄD';
  if (flag !== 'OK ') ok = false;
  console.log(`${flag} -> [${r.cel}] kroki ${r.kroki}, pozycja [${r.pozycja}], stopy ${r.stopy}` +
    (r.przenikniecie ? `, PRZENIKNIĘCIE ${JSON.stringify(r.przenikniecie)}` : '') + (r.utknal ? `, utknął w [${r.utknal}]` : ''));
}
console.log(`stopy: min ${result.feet.min}, max ${result.feet.max}, największy skok w górę w kroku ${result.feet.maxRisePerStep} m`);
for (const w of result.walls) {
  if (!w.zatrzymany) ok = false;
  console.log(`${w.zatrzymany ? 'OK ' : 'BŁĄD'} ściana: ${w.nazwa}, koniec [${w.koniec}]` +
    (w.przenikniecie ? ` PRZENIKNIĘCIE ${JSON.stringify(w.przenikniecie)}` : ''));
}
console.log(ok ? 'trasa przechodnia, bez przenikania' : 'TRASA NIE PRZESZŁA TESTU');
process.exit(ok ? 0 : 1);
