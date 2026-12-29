// Telewizor: E kolejno program I, II i wyłączenie, film leci, ekran świeci, dźwięk słychać w pokoju, a po wyłączeniu nic nie zostaje.
// Użycie: node narzedzia/tv_test.mjs ["bake=../build/bake/paczka"] [katalog na zrzuty]. Kod wyjścia 1, gdy coś nie działa. Ok. 40 s.
import fs from 'node:fs';
import { openViewer } from './shot.mjs';

const { browser, page } = await openViewer(`hud=0&${process.argv[2] ?? ''}`, { width: 960, height: 720 }), kat = process.argv[3];
const bledy = [], wyniki = [], proba = (nazwa, ok, info) => wyniki.push({ nazwa, ok: !!ok, info: JSON.stringify(info) });
page.on('pageerror', (e) => bledy.push(e.message));
page.on('console', (m) => { if (m.type() === 'error') bledy.push(m.text()); });
await page.mouse.click(700, 300); // gest dla dźwięku
await page.waitForFunction('window.__view.dzwiek.ctx?.state === "running" && !!window.__view.dzwiek.probki', { timeout: 15000 });
await page.evaluate(() => { const v = window.__view, d = v.dzwiek; v.setCamera([0.9, 1.4, -5.75], [0.56, 1.27, -6.8]); d.tvMiernik = new AnalyserNode(d.ctx, { fftSize: 32768 }); v.resetExposure(); });
const spij = (ms) => new Promise((r) => setTimeout(r, ms));
const stan = async (nazwa) => {
  const s = await page.evaluate(async () => {
    const { tv, celownik, dzwiek: d, renderer, camera, THREE } = window.__view, o = tv.odbiorniki[tv.program], t0 = o?.video.currentTime ?? 0;
    if (d.tv && !d.tv.mierzony) d.tv.mierzony = !!d.tv.pan.connect(d.tvMiernik);
    await new Promise((r) => setTimeout(r, 900));
    const b = new Float32Array(32768); d.tvMiernik.getFloatTimeDomainData(b);
    // średnia jasność środka ekranu na obrazie końcowym
    const p = tv.miejsce.clone().project(camera), c = Object.assign(document.createElement('canvas'), { width: 40, height: 30 }).getContext('2d'), k = renderer.domElement;
    c.drawImage(k, (p.x + 1) / 2 * k.width - k.width * 0.12, (1 - p.y) / 2 * k.height - k.height * 0.12, k.width * 0.24, k.height * 0.24, 0, 0, 40, 30);
    const px = c.getImageData(0, 0, 40, 30).data; let jasnosc = 0; for (let i = 0; i < px.length; i += 4) jasnosc += px[i + 1] / (px.length / 4);
    return { wl: tv.wl, program: tv.program, opis: celownik.sprawdz()?.opis, film_s: +((o?.video.currentTime ?? 0) - t0).toFixed(2), stoi: !o || o.video.paused, jasnosc: Math.round(jasnosc), blask: +window.__view.tv.u.tvMoc.value.toFixed(2),
      dB: +(10 * Math.log10(b.reduce((s, x) => s + x * x, 0) / b.length + 1e-12)).toFixed(1), szczyt: +b.reduce((s, x) => Math.max(s, Math.abs(x)), 0).toFixed(2) };
  });
  if (kat) { fs.mkdirSync(kat, { recursive: true }); fs.writeFileSync(`${kat}/${nazwa}.jpg`, Buffer.from((await page.evaluate(() => window.__view.zrzut())).split(',')[1], 'base64')); }
  return s;
};
await spij(1500);
const a = await stan('0_wylaczony');
proba('wyłączony: celownik, cisza, nic nie wczytane', a.opis === 'włącz telewizor' && !a.wl && a.dB < -100, a);
await page.keyboard.press('e'); await spij(800);
const b = await stan('1_nagrzewa'); await spij(3500);
const c = await stan('2_program1');
proba('E włącza program I, film leci', c.wl && c.program === 0 && c.film_s > 0.5 && c.opis === 'przełącz na program II', c);
proba('nagrzewa się stopniowo', b.blask < c.blask, { b: b.blask, c: c.blask });
proba('program I słychać bez przesteru', c.dB > -60 && c.szczyt < 1, c);
await page.keyboard.press('e'); await spij(250);
if (kat) await stan('3_strojenie'); await spij(1500);
const d = await stan('4_program2');
proba('E przełącza na program II', d.wl && d.program === 1 && d.film_s > 0.5 && d.opis === 'wyłącz telewizor', d);
// Orientacja: jasność siatki 8 × 6 na ekranie musi pasować do filmu, a nie do jego odbić
const orient = await page.evaluate(async () => {
  const { tv, renderer, camera } = window.__view, g = tv.ekran.geometry.boundingBox, k = renderer.domElement, V = tv.miejsce.constructor;
  const c = Object.assign(document.createElement('canvas'), { width: 8, height: 6 }).getContext('2d', { willReadFrequently: true });
  tv.odbiorniki[1].video.pause(); tv.odbiorniki[1].video.currentTime = 60; await new Promise((r) => setTimeout(r, 900));
  const szary = (f) => { f(); const d = c.getImageData(0, 0, 8, 6).data; return Array.from({ length: 48 }, (_, i) => d[4 * i]); };
  const film = szary(() => c.drawImage(tv.odbiorniki[1].video, 0, 0, 8, 6));
  const px = [[g.min.x, g.min.y], [g.max.x, g.max.y]].map(([x, y]) => new V(x, y, (g.min.z + g.max.z) / 2).applyMatrix4(tv.ekran.matrixWorld).project(camera)), X = px.map((p) => (p.x + 1) / 2 * k.width), Y = px.map((p) => (1 - p.y) / 2 * k.height);
  const ekran = szary(() => c.drawImage(k, Math.min(...X), Math.min(...Y), Math.abs(X[1] - X[0]), Math.abs(Y[1] - Y[0]), 0, 0, 8, 6));
  const kor = (f) => { const a = ekran, b = ekran.map((_, i) => film[f(i % 8, i >> 3)]), s = (v) => v.reduce((x, y) => x + y) / 48, ma = s(a), mb = s(b); return +(s(a.map((x, i) => (x - ma) * (b[i] - mb))) / Math.sqrt(s(a.map((x) => (x - ma) ** 2)) * s(b.map((x) => (x - mb) ** 2)))).toFixed(2); };
  tv.odbiorniki[1].video.play();
  return { prosto: kor((x, y) => x + 8 * y), pion: kor((x, y) => x + 8 * (5 - y)), lustro: kor((x, y) => 7 - x + 8 * y) };
});
proba('obraz nie jest odwrócony ani lustrzany', orient.prosto > 0.6 && orient.prosto > orient.pion + 0.1 && orient.prosto > orient.lustro + 0.1, orient);
proba('program I stoi, program II słychać', d.dB > -60 && d.szczyt < 1 && await page.evaluate(() => window.__view.tv.odbiorniki[0].video.paused), d);
proba('dźwięk cichnie w kuchni', await page.evaluate(async () => { const v = window.__view, g = v.dzwiek.tv.dal.gain, blisko = g.value; v.setCamera([2.4, 1.6, -1.6], [1, 1.5, -1.6]); await new Promise((r) => setTimeout(r, 700)); const daleko = g.value; v.setCamera([0.9, 1.4, -5.75], [0.56, 1.27, -6.8]); return daleko < blisko * 0.3; }));
await page.evaluate(() => window.__view.celownik.sprawdz());
await page.keyboard.press('e'); await spij(2600);
const e = await stan('5_zgaszony');
proba('E wyłącza: ciemno, cicho, filmy stoją', !e.wl && e.blask === 0 && e.stoi && e.dB < -70 && await page.evaluate(() => window.__view.tv.odbiorniki.every((o) => o.video.paused)), e);
proba('jasność: program II jaśniejszy niż zgaszony ekran', d.jasnosc > e.jasnosc + 15, { d: d.jasnosc, e: e.jasnosc });
proba('bez błędów konsoli', !bledy.length, bledy);
await browser.close();
console.table(wyniki);
process.exit(wyniki.every((w) => w.ok) ? 0 : 1);
