// Sprawdza dźwięki otoczenia w headless Chrome: start po kliknięciu, głośność na dworze, w kuchni i po wyciszeniu (M).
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
await page.keyboard.press('m');
const cisza = await poziom();
await browser.close();
console.log({ przed, dwor, kuchnia, cisza });
const ok = !przed && dwor.dB > -60 && dwor.szczyt < 1 && kuchnia.dB < dwor.dB - 3 && cisza.dB < -70;
console.log(ok ? 'OK' : 'ŹLE');
process.exit(ok ? 0 : 1);
