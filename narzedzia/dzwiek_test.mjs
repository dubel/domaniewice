// Sprawdza dźwięki otoczenia w headless Chrome: start po kliknięciu, głośność na dworze, w kuchni i po wyciszeniu (M),
// ogień w piecu, grzmot, odgłos kroku na każdym podłożu trasy, plan pociągu, psa i kota oraz kołysanie kamery.
// Użycie: node narzedzia/dzwiek_test.mjs ["bake=../build/bake/paczka"]. Kod wyjścia 1, gdy coś nie działa.
import { openViewer } from './shot.mjs';

const { browser, page } = await openViewer(`${process.argv[2] ?? ''}`, { width: 480, height: 270 });
const przed = await page.evaluate(() => !!window.__view.dzwiek.ctx);
await page.mouse.click(470, 135);
await page.waitForFunction('window.__view.dzwiek.ctx?.state === "running"', { timeout: 5000 });
const menuZnika = await page.evaluate(() => document.getElementById('menu').hidden);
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
  for (const [x, z, pod] of [[5.0, 2.0, 'beton'], [2.0, 6.5, 'trawa'], [5.9, -1.5, 'klepisko'], [3.0, -1.5, 'drewno'], [1.5, -4.9, 'drewno']]) {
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
// Okna: skrzypnięcie przy ruchu i na wietrze razem z wychyleniem skrzydła, w sumie bez przesterowania
const okna = await page.evaluate(async () => {
  const v = window.__view, { dzwiek: d, skrzydla: k, walker, camera } = v, s = k.poz('okno_W3_l'), czekaj = (ms) => new Promise((r) => setTimeout(r, ms));
  v.setCamera([1.6, 1.6, -1.7], [0, 1.3, -1.7]);
  const lista = async (f) => { const n = d.dziennik.length; await f(); return d.dziennik.slice(n).filter((x) => /zawias|drzwi|drewno/.test(x)); };
  const otwiera = await lista(() => v.przelaczSkrzydlo(s));
  let szczyt = 0; const b = new Float32Array(32768);
  for (let i = 0; i < 4; i++) { await czekaj(500); d.miernik.getFloatTimeDomainData(b); for (const x of b) szczyt = Math.max(szczyt, Math.abs(x)); }
  const kat = () => Math.acos(Math.min(1, (s.obrot.elements[0]))) * 180 / Math.PI, przed = kat(); let ruch = 0;
  const wiatr = await lista(async () => { d.plan.powiew = 0; for (let i = 0; i < 14; i++) { await czekaj(200); ruch = Math.max(ruch, Math.abs(kat() - przed)); } });
  const zamyka = await lista(() => v.przelaczSkrzydlo(s));
  return { otwiera, wiatr, zamyka, wychylenie_st: +ruch.toFixed(1), szczyt: +szczyt.toFixed(3) };
});
const oknaOk = okna.otwiera.join() === 'zawias' && okna.wiatr.includes('zawias') && okna.zamyka.join() === 'zawias,drewno' && okna.wychylenie_st > 2 && okna.wychylenie_st < 14 && okna.szczyt < 1;
const lodowka = await page.evaluate(async () => { // otwarcie od razu, domknięcie dopiero pod koniec ruchu
  const v = window.__view, { dzwiek: d } = v, s = v.skrzydla.poz('lodowka'), n = d.dziennik.length, czekaj = () => new Promise((r) => setTimeout(r, 1500));
  v.przelaczSkrzydlo(s); await czekaj();
  let szczyt = 0; const b = new Float32Array(32768); d.miernik.getFloatTimeDomainData(b); for (const x of b) szczyt = Math.max(szczyt, Math.abs(x));
  v.przelaczSkrzydlo(s); await czekaj();
  return { dzwieki: d.dziennik.slice(n).filter((x) => /lodowka/.test(x)).join(), szczyt: +szczyt.toFixed(3) };
});
const lodowkaOk = lodowka.dzwieki === 'lodowka_otw,lodowka_zam' && lodowka.szczyt < 1;
// Szafki, szafa i lampa naftowa: komplet dźwięków przy każdej czynności i szczyt bez przesterowania
const sprzety = await page.evaluate(async () => {
  const v = window.__view, { dzwiek: d } = v, b = new Float32Array(32768), wy = {}, czekaj = (ms) => new Promise((r) => setTimeout(r, ms));
  const lista = async (n, ms, f) => {
    const od = d.dziennik.length; f(); await czekaj(ms);
    d.miernik.getFloatTimeDomainData(b); let szczyt = 0; for (const x of b) szczyt = Math.max(szczyt, Math.abs(x));
    wy[n] = { dzwieki: d.dziennik.slice(od).filter((x) => /zawias|drewno|pstryk|brzek|szklo|zapalka|dmuch/.test(x)).join(), szczyt: +szczyt.toFixed(3) };
  };
  v.setCamera([2.6, 1.6, -1.6], [3, 1.3, -0.4]);
  const s = v.skrzydla.poz('kredens_gora1'), c = v.skrzydla.poz('szafa_prawe');
  for (const n of ['otwiera', 'zamyka']) await lista(`szafka ${n}`, 1100, () => v.przelaczSkrzydlo(s));
  for (const n of ['otwiera', 'zamyka']) await lista(`szafa ${n}`, 1700, () => v.przelaczSkrzydlo(c));
  await lista('lampa zapala', 1900, () => v.nafta.przelacz()); await lista('lampa gaśnie', 500, () => v.nafta.przelacz());
  return wy;
});
const sprzetyOk = Object.values(sprzety).every((x) => x.szczyt > 0.01 && x.szczyt < 1) && Object.values(sprzety).map((x) => x.dzwieki).join(' ') === 'pstryk,zawias,brzek zawias,drewno,brzek pstryk,zawias zawias,drewno szklo,zapalka,szklo dmuch';
// Włącznik pstryka przy zapaleniu i zgaszeniu. Ogień: przed piecem głośniej niż przy zimnym, po zgaszeniu znów cicho
const przyPiecu = [[3.0, 1.6, -1.6], [3.48, 0.57, -2.1]], rozpal = () => page.evaluate(() => { const v = window.__view; v.przelaczSkrzydlo(v.ogien.skrzydlo); return new Promise((r) => setTimeout(r, 4500)); });
const ogien = { zimny: await poziom(przyPiecu) };
await rozpal(); ogien.pali = await poziom(przyPiecu);
await rozpal(); ogien.zgaszony = await poziom(przyPiecu);
const pstryk = await page.evaluate(async () => { const v = window.__view, n = v.dzwiek.dziennik.length; await v.przelaczLampe('kuchnia'); await v.przelaczLampe('kuchnia'); return v.dzwiek.dziennik.slice(n).filter((x) => x === 'pstryk').length; });
const ogienOk = pstryk === 2 && ogien.pali.dB > ogien.zimny.dB + 3 && ogien.pali.szczyt < 1 && ogien.zgaszony.dB < ogien.pali.dB - 3;
// Grzmot: bliski razem z ulewą głośniejszy od niej i bez przesterowania, daleki cichszy i później
const burza = await page.evaluate(async () => {
  const v = window.__view, { dzwiek: d } = v, b = new Float32Array(32768), wy = {}, czekaj = (ms) => new Promise((r) => setTimeout(r, ms)), za = new AnalyserNode(d.ctx, { fftSize: 32768 }), c = new Float32Array(32768);
  d.sufit.connect(za); // szczyt za limiterem i sufitem: to, co idzie do głośników
  v.setCamera([-1.9, 1.55, 4.5], [3, 1.35, 0]);
  await v.zmienSwiatlo({ pogoda: 'burza' });
  v.burza.doNastepnej = 1e9;
  await czekaj(4000);
  const mierz = async () => { let s = 0, m = 0; for (let k = 0; k < 5; k++) { await czekaj(700); d.miernik.getFloatTimeDomainData(b); for (const x of b) s += x * x; za.getFloatTimeDomainData(c); for (const x of c) m = Math.max(m, Math.abs(x)); } return { dB: +(10 * Math.log10(s / 5 / b.length + 1e-12)).toFixed(1), szczyt: +m.toFixed(3) }; };
  wy.ulewa = await mierz();
  const n = d.dziennik.length;
  d.grzmot(0.4, 0.3); await czekaj(1200);
  wy.bliski = await mierz(); wy.zagrane = d.dziennik.slice(n).filter((x) => x === 'grzmot').length;
  await v.zmienSwiatlo({ pogoda: 'pochmurno' });
  return wy;
});
const burzaOk = burza.zagrane === 1 && burza.bliski.dB > burza.ulewa.dB + 3 && burza.bliski.szczyt < 1;
console.table(sprzety); console.log({ sprzetyOk });
console.log(burza, burzaOk);
console.log(ogien, { pstryk }, ogienOk);
console.log(lodowka, lodowkaOk);
console.log(okna, oknaOk);
console.table(kroki);
console.log(plan);
await page.keyboard.press('m');
const cisza = await poziom();
await browser.close();
console.log({ menuZnika, przed, dwor, kuchnia, cisza });
const ok = menuZnika && sprzetyOk && burzaOk && oknaOk && lodowkaOk && ogienOk && !przed && dwor.dB > -60 && dwor.szczyt < 1 && kuchnia.dB < dwor.dB - 3 && cisza.dB < -70
  && kroki.every((k) => k.ok && k.pion_mm > 3 && k.pion_mm < 30) && ['pies', 'kot', 'pociag'].every((n) => plan.zagrane.includes(n)) && plan.za_s.pociag >= 899;
console.log(ok ? 'OK' : 'ŹLE');
process.exit(ok ? 0 : 1);
