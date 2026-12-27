// Test akcji klawiaturą: E na drzwiach, oknach i włącznikach (przez celownik), kolizja zamkniętych drzwi, L, T, P.
// Użycie: node narzedzia/akcje_test.mjs ["bake=../build/bake/test"]. Kod wyjścia 1, gdy któraś próba zawiedzie.
import { openViewer } from './shot.mjs';

const { browser, page, errors = [] } = await openViewer(`hud=0&${process.argv[2] ?? ''}`, { width: 480, height: 270 });
const wyniki = [];
const proba = (nazwa, ok, info = '') => wyniki.push({ nazwa, ok: !!ok, info: typeof info === 'string' ? info : JSON.stringify(info) });
const celuj = (skad, dokad) => page.evaluate((s, d) => {
  window.__view.setCamera(s, d);
  window.__view.camera.updateMatrixWorld(true);
  const c = window.__view.celownik.sprawdz();
  return c && { opis: c.opis, co: c.skrzydlo?.nazwa ?? c.izba };
}, skad, dokad);
const stan = () => page.evaluate(() => {
  const v = window.__view;
  return { skrzydla: Object.fromEntries(v.skrzydla.lista.map((s) => [s.nazwa, { cel: s.cel, otwarte: v.skrzydla.otwarte(s) }])), lampy: [...v.swiatlo.lampy], pora: v.swiatlo.pora, pogoda: v.swiatlo.pogoda };
});
const spoczynek = () => page.waitForFunction(() => window.__view.skrzydla.lista.every((s) => s.t === s.cel), { timeout: 15000 });
// Idzie prosto przez maks. 6 s; zwraca, czy doszedł
const idz = (od, dokad) => page.evaluate((a, b) => {
  const { walker: w, camera, setCamera } = window.__view;
  setCamera([a[0], 1.7, a[1]], [b[0], 1.7, b[1]]);
  w.place();
  for (let i = 0; i < 360; i++) {
    if (Math.hypot(b[0] - camera.position.x, b[1] - camera.position.z) < 0.15) break;
    camera.lookAt(b[0], camera.position.y, b[1]);
    w.held = new Set(['f']);
    w.update(1 / 60, true);
  }
  w.held.clear();
  return Math.hypot(b[0] - camera.position.x, b[1] - camera.position.z) < 0.2;
}, od, dokad);

// Drzwi: [nazwa, z którego miejsca, przejście od -> do]; środek otwartego skrzydła jest w ruch.json
const DRZWI = [['drzwi_dwor', [5.3, 1.6, -0.9], [5.32, 1.2], [5.32, -1.0]], ['drzwi_kuchnia', [5.4, 1.6, -1.6], [5.4, -1.55], [3.4, -1.55]], ['drzwi_pokoj', [2.2, 1.6, -4.4], [2.0, -2.2], [2.0, -4.2]]];
for (const [nazwa, skad, a, b] of DRZWI) {
  proba(`${nazwa}: otwarte przepuszczają`, await idz(a, b));
  const srodek = await page.evaluate((n) => window.__view.skrzydla.poz(n).srodek, nazwa);
  const c = await celuj(skad, srodek);
  proba(`${nazwa}: celownik`, c?.co === nazwa, c);
  await page.keyboard.press('e');
  await spoczynek();
  const s = (await stan()).skrzydla[nazwa];
  proba(`${nazwa}: E zamyka`, !s.otwarte, s);
  proba(`${nazwa}: zamknięte zatrzymują`, !(await idz(a, b)));
  await page.evaluate((n) => { const v = window.__view; if (!v.skrzydla.otwarte(v.skrzydla.poz(n))) v.przelaczSkrzydlo(v.skrzydla.poz(n)); }, nazwa);
  await spoczynek();
  proba(`${nazwa}: znów przepuszczają`, await idz(a, b));
}
for (const [nazwa, skad] of [['okno_W1_l', [1.5, 1.6, -5.9]], ['okno_W2_l', [1.5, 1.6, -4.0]], ['okno_W3_l', [1.5, 1.6, -1.7]]]) {
  const srodek = await page.evaluate((n) => window.__view.skrzydla.poz(n).srodek, nazwa);
  const c = await celuj([skad[0], skad[1], srodek[2]], [srodek[0], srodek[1] + 0.1, srodek[2]]);
  proba(`${nazwa}: celownik ze środka`, c?.co?.startsWith(nazwa.slice(0, 7)), c);
  await page.keyboard.press('e');
  await spoczynek();
  const s = (await stan()).skrzydla;
  proba(`${nazwa}: otwiera się para`, s[nazwa].otwarte && s[nazwa.replace(/l$/, 'p')].otwarte);
}
for (const [izba, skad, wl] of [['kuchnia', [3.3, 1.65, -2.17], [4.42, 1.53, -2.17]], ['pokoj', [1.46, 1.65, -4.2], [1.46, 1.53, -3.02]]]) {
  const c = await celuj(skad, wl);
  proba(`włącznik ${izba}: celownik`, c?.co === izba, c);
  await page.keyboard.press('e');
  await page.waitForFunction((n) => window.__view.swiatlo.lampy.has(n), { timeout: 15000 }, izba).then(() => proba(`włącznik ${izba}: świeci`, true), () => proba(`włącznik ${izba}: świeci`, false));
}
await page.keyboard.press('l');
await page.waitForFunction(() => !window.__view.swiatlo.lampy.has('pokoj'), { timeout: 15000 }).then(() => proba('L gasi w izbie', true), () => proba('L gasi w izbie', false));
for (const [k, pole] of [['t', 'pora'], ['p', 'pogoda']]) {
  const przed = (await stan())[pole];
  await page.keyboard.press(k);
  await page.waitForFunction((f, x) => window.__view.swiatlo[f] !== x, { timeout: 15000 }, pole, przed).then(() => {}, () => {});
  const po = (await stan())[pole];
  proba(`${k.toUpperCase()} zmienia: ${pole}`, po !== przed, `${przed} -> ${po}`);
}
await browser.close();
console.table(wyniki);
const ok = wyniki.every((w) => w.ok);
console.log(ok ? 'OK' : 'BŁĄD');
process.exit(ok ? 0 : 1);
