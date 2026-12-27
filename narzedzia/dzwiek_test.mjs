// Sprawdza dźwięki otoczenia w headless Chrome: start po kliknięciu, głośność na dworze, w kuchni i po wyciszeniu (M),
// odgłos kroku na każdym podłożu trasy, plan pociągu, psa i kota oraz kołysanie kamery.
// Użycie: node narzedzia/dzwiek_test.mjs ["bake=../build/bake/paczka"]. Kod wyjścia 1, gdy coś nie działa.
import { openViewer } from './shot.mjs';

const { browser, page } = await openViewer(`hud=0&${process.argv[2] ?? ''}`, { width: 480, height: 270 });
const przed = await page.evaluate(() => !!window.__view.dzwiek.ctx);
await page.mouse.click(240, 135);
await page.waitForFunction('window.__view.dzwiek.ctx?.state === "running"', { timeout: 5000 });
const poziom = (gdzie) => page.evaluate(async (gdzie) => {
  const { dzwiek: d, camera } = window.__view;
  if (!d.miernik) d.wyjscie.connect(d.miernik = new AnalyserNode(d.ctx, { fftSize: 32768 }));
  if (gdzie) window.__view.setCamera(...gdzie);
  await new Promise((r) => setTimeout(r, 2500));
  const b = new Float32Array(32768);
  let s = 0, szczyt = 0;
  for (let k = 0; k < 4; k++) {
    d.miernik.getFloatTimeDomainData(b);
    for (const x of b) { s += x * x; szczyt = Math.max(szczyt, Math.abs(x)); }
    await new Promise((r) => setTimeout(r, 700));
  }
  return { dB: +(10 * Math.log10(s / 4 / b.length + 1e-12)).toFixed(1), szczyt: +szczyt.toFixed(3), poz: camera.position.toArray().map((x) => +x.toFixed(1)) };
}, gdzie);
const dwor = await poziom([[-1.9, 1.55, 4.5], [3, 1.35, 0]]);
const kuchnia = await poziom([[2.4, 1.7, -1.6], [1, 1.5, -1.6]]);
await page.waitForFunction('!!window.__view.dzwiek.probki', { timeout: 15000 });
// Chód w miejscach o znanym podłożu: [x, z, oczekiwane podłoże]
const kroki = await page.evaluate(() => {
  const { walker: w, camera, dzwiek: d, setCamera } = window.__view, wy = [];
  for (const [x, z, pod] of [[5.0, 2.0, 'beton'], [2.0, 6.5, 'trawa'], [5.9, -1.5, 'klepisko'], [3.0, -1.5, 'drewno'], [2.2, -5.0, 'drewno']]) {
    setCamera([x, 1.7, z], [x, 1.7, z - 1]);
    w.place();
    let dol = 9, gora = -9, bok = 0;
    d.krokow = Math.floor(w.phase / Math.PI);
    const przed = d.dziennik.length;
    for (let i = 0; i < 90; i++) {
      w.held = new Set([i % 90 < 45 ? 'f' : 'b']);
      w.update(1 / 60, true);
      d.update(camera.position, w);
      dol = Math.min(dol, w.offset.y); gora = Math.max(gora, w.offset.y); bok = Math.max(bok, Math.hypot(w.offset.x, w.offset.z));
    }
    w.held.clear();
    const l = d.dziennik.slice(przed).filter((n) => n in { drewno: 1, beton: 1, trawa: 1, klepisko: 1 });
    wy.push({ pod, material: w.ground?.object.material.name, dzwieki: l.join(' '), pion_mm: +((gora - dol) * 1000).toFixed(1), bok_mm: +(bok * 1000).toFixed(1), ok: l.length >= 2 && l.every((n) => n === pod) });
  }
  return wy;
});
const plan = await page.evaluate(() => { // przyspieszony zegar: każde zdarzenie ma zagrać i zaplanować następne
  const { dzwiek: d, camera, walker } = window.__view, t = d.ctx.currentTime, przed = d.dziennik.length;
  Object.assign(d.plan, { pies: t - 1, kot: t - 1, pociag: t - 1 });
  d.update(camera.position, walker);
  return { zagrane: d.dziennik.slice(przed), za_s: Object.fromEntries(['pies', 'kot', 'pociag'].map((n) => [n, Math.round(d.plan[n] - t)])) };
});
console.table(kroki);
console.log(plan);
await page.keyboard.press('m');
const cisza = await poziom();
await browser.close();
console.log({ przed, dwor, kuchnia, cisza });
const ok = !przed && dwor.dB > -60 && dwor.szczyt < 1 && kuchnia.dB < dwor.dB - 3 && cisza.dB < -70
  && kroki.every((k) => k.ok && k.pion_mm > 3 && k.pion_mm < 30) && ['pies', 'kot', 'pociag'].every((n) => plan.zagrane.includes(n)) && plan.za_s.pociag >= 899;
console.log(ok ? 'OK' : 'ŹLE');
process.exit(ok ? 0 : 1);
