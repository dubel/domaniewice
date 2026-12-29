// Test akcji: E na drzwiach, oknach i włącznikach (przez celownik), kolizja zamkniętych drzwi, L, T, P, kucanie i pad
// (podstawione navigator.getGamepads, bez prawdziwego urządzenia).
// Użycie: node narzedzia/akcje_test.mjs ["bake=../build/bake/test"]. Kod wyjścia 1, gdy któraś próba zawiedzie.
// CZESC=1, 2 i 3 można puścić równolegle (po ok. 45 s).
import { openViewer } from './shot.mjs';

const { browser, page, errors = [] } = await openViewer(`hud=0&${process.argv[2] ?? ''}`, { width: 480, height: 270 });
const wyniki = [];
const proba = (nazwa, ok, info = '') => wyniki.push({ nazwa, ok: !!ok, info: typeof info === 'string' ? info : JSON.stringify(info) });
const celuj = (skad, dokad) => page.evaluate((s, d) => {
  window.__view.setCamera(s, d);
  window.__view.camera.updateMatrixWorld(true);
  const c = window.__view.celownik.sprawdz();
  return c && { opis: c.opis, co: c.skrzydlo?.nazwa ?? c.izba ?? c.rzecz?.constructor.name };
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

const czesc = process.env.CZESC; // 1: skrzydła, światło, ogień, firanki; 2: kucanie, burza, odbicia, kamera, pad; 3: szafki, szafa, lampa naftowa, lampka lodówki; bez niej wszystko
if (!czesc || czesc === '1') {
// Drzwi: [nazwa, z którego miejsca, przejście od -> do]; środek otwartego skrzydła jest w ruch.json
const DRZWI = [['drzwi_dwor', [5.3, 1.6, -0.9], [5.32, 1.2], [5.32, -1.0]], ['drzwi_kuchnia', [5.4, 1.6, -1.6], [5.4, -1.55], [3.4, -1.55]], ['drzwi_pokoj', [1.7, 1.6, -4.4], [1.84, -2.2], [1.84, -4.2]]];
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
// Lodówka: E otwiera i zamyka, uchylone drzwiczki nie blokują przejścia do pokoju
{
  const c = await celuj([1.9, 1.6, -2.3], [0.8, 0.9, -2.6]);
  proba('lodówka: celownik', c?.co === 'lodowka' && c.opis === 'otwórz lodówkę', c);
  await page.keyboard.press('e');
  await spoczynek();
  proba('lodówka: E otwiera', (await stan()).skrzydla.lodowka.otwarte);
  proba('lodówka: otwarta przepuszcza do pokoju', await idz([1.84, -2.2], [1.84, -4.2]));
  const d = await celuj([1.9, 1.6, -2.0], await page.evaluate(() => window.__view.skrzydla.poz('lodowka').miejsce.value.toArray()));
  proba('lodówka: celownik na otwartych drzwiczkach', d?.opis === 'zamknij lodówkę', d);
  await page.keyboard.press('e');
  await spoczynek();
  proba('lodówka: E zamyka', !(await stan()).skrzydla.lodowka.otwarte);
}
// Szeroki zakres: po E bez ruchu kamery jest od razu czynność odwrotna, na tym samym skrzydle
{
  const zle = [];
  for (const [skad, dokad, co] of [[[5.3, 1.6, -1.4], [5.3, 1.2, 0], 'drzwi_dwor'], [[5.4, 1.6, 1.3], [5.3, 1.1, 0], 'drzwi_dwor'], [[3.4, 1.6, -1.5], [4.6, 1.2, -1.55], 'drzwi_kuchnia'], [[5.6, 1.5, -1.5], [4.6, 1.2, -1.55], 'drzwi_kuchnia'],
    [[1.84, 1.6, -2.0], [1.84, 1.2, -3.0], 'drzwi_pokoj'], [[1.8, 1.6, -4.3], [1.84, 1.2, -3.0], 'drzwi_pokoj'], [[1.5, 1.6, -6.0], [0, 1.4, -6.0], 'okno_W1'], [[1.6, 1.6, -4.1], [0, 1.3, -3.9], 'okno_W2'], [[1.5, 1.6, -1.7], [0, 1.4, -1.7], 'okno_W3'],
    [[1.9, 1.6, -2.4], [0.8, 0.9, -2.6], 'lodowka'], [[3.45, 1.55, -1.2], [3.45, 0.6, -2.1], 'palenisko'], [[3.45, 1.55, -1.0], [3.35, 0.95, -2.1], 'palenisko']]) {
    const a = await celuj(skad, dokad);
    await page.keyboard.press('e');
    await spoczynek();
    const b = await celuj(skad, dokad);
    await page.keyboard.press('e');
    await spoczynek();
    const c = await celuj(skad, dokad);
    if (!a?.co?.startsWith(co) || !b?.co?.startsWith(co) || a.opis === b.opis || c?.opis !== a.opis) zle.push([co, a, b, c]);
  }
  proba('szeroki zakres: E tam i z powrotem bez ruchu', !zle.length, zle);
  // Rozgląda się po izbach: zawsze najwyżej jeden cel, nigdy zza ściany i nigdy zamiast tego, w co się celuje wprost
  const sito = await page.evaluate(() => {
    const v = window.__view, { celownik: c, skrzydla: k, THREE } = v, r = new THREE.Raycaster(), wy = { cele: 0, wszystkie: 0, inne: 0, daleko: 0 };
    r.firstHitOnly = true;
    for (const p of [[2.4, 1.6, -1.6], [3.3, 1.6, -1.2], [1.6, 1.6, -4.5], [2.6, 1.6, -5.6], [5.4, 1.4, -1.3]]) for (let i = 0; i < 72; i++) for (const y of [-0.5, -0.2, 0, 0.2]) {
      const a = i * Math.PI / 36; v.setCamera(p, [p[0] + Math.cos(a), p[1] + y, p[2] + Math.sin(a)]); v.camera.updateMatrixWorld(true);
      const x = c.sprawdz(); wy.wszystkie++; if (!x) continue;
      wy.cele++; if (x.dl > c.zasieg) wy.daleko++;
      r.set(v.camera.position, v.camera.getWorldDirection(new THREE.Vector3())); r.far = c.zasieg;
      const t = r.intersectObjects([...c.przeszkody, ...k.lista.flatMap((s) => s.siatki)], false)[0]?.object.userData.skrzydlo;
      if (t && x.skrzydlo && (t.para ?? t.nazwa) !== (x.skrzydlo.para ?? x.skrzydlo.nazwa)) wy.inne++;
    }
    return wy;
  });
  proba('szeroki zakres: celowanie wprost wygrywa', sito.inne === 0 && sito.daleko === 0 && sito.cele > 0.1 * sito.wszystkie, sito);
}
// Palenisko: E otwiera drzwiczki i rozpala, żar i blask narastają, ponowne E gasi; przycisk w menu robi to samo
{
  const skad = [3.45, 1.55, -1.35], ogien = () => page.evaluate(() => { const o = window.__view.ogien; return { moc: +o.moc.toFixed(2), widac: o.grupa.visible, blask: +o.kolorBlasku().r.toFixed(3) }; });
  const c = await celuj(skad, await page.evaluate(() => window.__view.skrzydla.poz('palenisko').srodek));
  proba('palenisko: celownik', c?.co === 'palenisko' && c.opis === 'rozpal ogień w piecu', c);
  await page.keyboard.press('e');
  await page.waitForFunction(() => window.__view.ogien.moc === 1, { timeout: 15000 }).catch(() => {});
  const pali = await ogien();
  proba('palenisko: E rozpala', pali.moc === 1 && pali.widac && pali.blask > 0.15, pali);
  const d = await celuj(skad, await page.evaluate(() => window.__view.skrzydla.poz('palenisko').miejsce.value.toArray()));
  proba('palenisko: celownik na otwartych drzwiczkach', d?.opis === 'zgaś ogień', d);
  await page.keyboard.press('e');
  await page.waitForFunction(() => window.__view.ogien.moc === 0, { timeout: 15000 }).catch(() => {});
  const gasnie = await ogien();
  proba('palenisko: E gasi', gasnie.moc === 0 && !gasnie.widac && gasnie.blask === 0, gasnie);
  const menu = await page.evaluate(() => { const b = document.querySelector('[data-pole=ogien]'), v = window.__view; b.click(); const w = v.ogien.pali && b.getAttribute('aria-pressed') === 'true'; b.click(); return w && !v.ogien.pali; });
  proba('palenisko: przycisk w menu', menu);
}
// Firanki: przy otwartych oknach (otwarte wyżej) wiatr wydyma je mocniej niż przy zamkniętym
{
  const f = await page.evaluate(async () => {
    const v = window.__view, k = v.skrzydla, s = v.firanki, 
      krok = () => { // średnia z 40 s: wiatr ma przerwy, więc pojedyncza chwila nic nie mówi
        const suma = [0, 0, 0];
        for (let i = 0; i < 2700; i++) { s.update(1 / 60, 'pochmurno'); if (i >= 300) s.u.firWiatr.value.toArray().forEach((x, k) => { suma[k] += x / 2400; }); }
        return suma.map((x) => +x.toFixed(4));
      };
    const otwarte = krok(); k.przelacz(k.poz('okno_W2_l'), true);
    return { otwarte, zamkniete_W2: krok() };
  });
  proba('firanki: falują mocniej przy otwartym oknie', f.otwarte.every((x) => x > 0.03) && f.zamkniete_W2[1] < 0.012 && f.zamkniete_W2[0] > 0.03, f);
}
for (const [izba, skad, wl] of [['kuchnia', [3.3, 1.65, -1.2], [4.42, 1.56, -1.02]], ['pokoj', [1.46, 1.65, -4.6], [1.27, 1.56, -3.04]]]) {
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
// Złota godzina zdejmuje chmury na swój czas i oddaje poprzednią pogodę
{
  const z = await page.evaluate(async () => {
    const v = window.__view, s = v.swiatlo, wy = [];
    await v.zmienSwiatlo({ pora: 'dzień', pogoda: 'pochmurno' });
    for (const pora of ['złota godzina', 'noc']) { await v.zmienSwiatlo({ pora }); wy.push(`${s.pora}, ${s.pogoda}`); }
    await v.zmienSwiatlo({ pora: 'dzień' });
    return wy;
  });
  proba('złota godzina: słońce, potem znów chmury', z[0] === 'złota godzina, słońce' && z[1] === 'noc, pochmurno', z);
}
}
if (!czesc || czesc === '2') {
// Kucanie: wysokość oczu, wolniejszy chód, wstawanie pod niskim stropem
const kucanie = await page.evaluate(() => {
  const { walker: w, camera, setCamera, colliders, THREE } = window.__view, krok = (n) => { for (let i = 0; i < n; i++) w.update(1 / 60, true); };
  const start = () => { setCamera([1.9, 1.7, -5.2], [1.9, 1.7, -7]); w.place(); };
  const droga = () => { start(); const z = camera.position.z; w.held = new Set(['f']); krok(30); w.held.clear(); return z - camera.position.z; };
  start(); krok(60);
  const stoi = camera.position.y - w.feet, d1 = droga();
  w.crouching = true; krok(60);
  const kuca = camera.position.y - w.feet, d2 = droga();
  // deska 1,2 m nad podłogą: spod niej nie da się wstać
  const deska = new THREE.Mesh(new THREE.BoxGeometry(3, 0.05, 3), new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }));
  deska.position.set(camera.position.x, w.feet + 1.2, camera.position.z); deska.updateMatrixWorld(true); colliders.push(deska);
  w.crouching = false; krok(60);
  const pod = camera.position.y - w.feet;
  colliders.pop(); krok(60);
  return Object.fromEntries(Object.entries({ stoi, kuca, pod, wstal: camera.position.y - w.feet, d1, d2 }).map(([k, v]) => [k, +v.toFixed(3)]));
});
proba('kucanie: oczy niżej i z powrotem', Math.abs(kucanie.stoi - 1.65) < 0.02 && Math.abs(kucanie.kuca - 0.95) < 0.02 && Math.abs(kucanie.wstal - 1.65) < 0.02, kucanie);
proba('kucanie: wolniejszy chód', kucanie.d2 > 0.1 && kucanie.d2 < 0.65 * kucanie.d1, kucanie);
proba('kucanie: pod deską nie wstaje', kucanie.pod < 1.2, kucanie);
// Burza: wyładowanie rozjaśnia scenę, gaśnie do zera i woła grzmot; po zmianie pogody nic z niego nie zostaje
const burza = await page.evaluate(async () => {
  const v = window.__view, { burza: b, pipeline: p, camera } = v, wy = {};
  await v.zmienSwiatlo({ pogoda: 'burza' });
  v.setCamera([-1.9, 1.55, 4.5], [3, 1.6, 0]);
  b.doNastepnej = 1e9; b.zgas(); b.wiek = 9;
  const n = v.dzwiek.dziennik.length, km = []; const g = b.grzmot; b.grzmot = (...a) => { km.push(a[0]); g(...a); };
  b.uderz(0.5, 2);
  b.update(0.016, camera, false);
  Object.assign(wy, { blysk: +p.blysk.y.toFixed(2), widac: b.piorun.visible, odcinki: b.siatka.drawRange.count / 6, niebo: v.niebo.u.blysk.value.g > 0 });
  for (let i = 0; i < 100; i++) b.update(0.016, camera, false);
  Object.assign(wy, { zgasl: p.blysk.y === 0 && !b.piorun.visible && v.niebo.u.blysk.value.g === 0 });
  b.doNastepnej = 0; b.update(0.016, camera, false);
  Object.assign(wy, { samo: km.length === 2, przerwa: +b.doNastepnej.toFixed(1), deszcz: v.niebo.deszcz.visible });
  await v.zmienSwiatlo({ pogoda: 'pochmurno' });
  Object.assign(wy, { po: p.blysk.y === 0 && !b.piorun.visible && !v.niebo.deszcz.visible });
  b.grzmot = g;
  return wy;
});
proba('burza: piorun, błysk i grzmot', burza.blysk > 0.2 && burza.widac && burza.niebo && burza.odcinki > 80 && burza.odcinki <= 420 && burza.samo && burza.przerwa >= 7 && burza.deszcz, burza);
proba('burza: gaśnie, a po zmianie pogody znika', burza.zgasl && burza.po, burza);
// Lustro rysuje się tylko wtedy, gdy je widać
const lustro = await page.evaluate(async () => {
  const v = window.__view, wy = {};
  for (const [n, a, b] of [['przed', [1.7, 1.6, -5.0], [0.2, 1.35, -5.1]], ['tylem', [1.7, 1.6, -5.0], [4, 1.35, -5.1]], ['kuchnia', [2.5, 1.6, -1.6], [0.2, 1.35, -5.1]], ['dwor', [-3, 1.6, -5.1], [0.2, 1.35, -5.1]]]) {
    v.setCamera(a, b); await new Promise((r) => setTimeout(r, 200)); wy[n] = v.lustro.narysowane;
  }
  return wy;
});
proba('lustro: odbicie tylko w kadrze', lustro.przed && !lustro.tylem && !lustro.dwor, lustro);
// Mapy odbić izb: każda ma własną treść, a żarówka rozjaśnia tylko swoją izbę i gaśnie do zera
const odbicia = await page.evaluate(async () => {
  const v = window.__view, { izby } = await import('/web/izby.js'), cel = v.swiatlo.mapyIzb.cel, b = new Uint16Array(4 * 64 * 32);
  const srednia = (i) => { v.renderer.readRenderTargetPixels(cel, i * 512 + 1, 449, 62, 30, b); let s = 0; for (let k = 0; k < 62 * 30; k++) s += v.THREE.DataUtils.fromHalfFloat(b[k * 4 + 1]); return s / 62 / 30; };
  const stan = async (z) => { await v.zmienSwiatlo(z); return [0, 1, 2].map(srednia); };
  const wy = { wl: izby.izbyWl.value, dzien: await stan({ pora: 'dzień', pogoda: 'pochmurno', lampy: new Set() }) };
  wy.noc = await stan({ pora: 'noc' });
  wy.lampa = await stan({ lampy: new Set(['kuchnia']) }); wy.moc = izby.zarowkaMoc.value.map((x) => x.x > 0);
  await stan({ pora: 'dzień', lampy: new Set() }); wy.po = izby.zarowkaMoc.value.every((x) => x.x === 0);
  return wy;
});
proba('odbicia izb: idą za porą i żarówką', odbicia.wl === 1 && odbicia.dzien.every((x) => x > 0) && odbicia.noc.every((x, i) => x < 0.05 * odbicia.dzien[i]) && odbicia.lampa[0] > 20 * odbicia.noc[0]
  && odbicia.lampa[0] > 5 * odbicia.lampa[1] && odbicia.moc[0] && !odbicia.moc[1] && odbicia.po, odbicia);
// Kamera z 2013: K włącza i wyłącza, ostrość jest od razu na ścianie przed kamerą, a po przeniesieniu wzroku dojeżdża z opóźnieniem
const k2013 = await page.evaluate(async () => {
  const v = window.__view, { kamera } = v.pipeline, czekaj = (ms) => new Promise((r) => setTimeout(r, ms));
  const klawisz = () => dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyK', key: 'k' }));
  v.setCamera([2.5, 1.5, -6.0], [0.1, 1.5, -6.9]); klawisz(); await czekaj(400);
  const wy = { wlaczona: kamera.wlaczona, daleko: kamera.ostrosc };
  v.camera.position.set(0.8, 1.5, -6.6); await czekaj(200); wy.zaraz = kamera.ostrosc; await czekaj(2600); wy.blisko = kamera.ostrosc; wy.cel = kamera.cel;
  klawisz(); wy.wylaczona = !kamera.wlaczona;
  return wy;
});
proba('kamera z 2013: K przełącza, ostrość dojeżdża z opóźnieniem', k2013.wlaczona && k2013.wylaczona && k2013.daleko < 0.8 && Math.abs(k2013.zaraz - k2013.daleko) < 0.15
  && k2013.blisko > 0.9 && Math.abs(k2013.blisko - k2013.cel) < 0.1, k2013);
// Pad: Menu wchodzi bez blokady wskaźnika, gałki ruszają i obracają, B kuca, A używa, Menu wychodzi
const pad = await page.evaluate(async () => {
  const v = window.__view, { walker: w, camera } = v, g = { connected: true, mapping: 'standard', axes: [0, 0, 0, 0], buttons: Array.from({ length: 17 }, () => ({ pressed: false, value: 0 })) };
  navigator.getGamepads = () => [g];
  const czekaj = (ms) => new Promise((r) => setTimeout(r, ms));
  const wcisnij = async (i) => { g.buttons[i] = { pressed: true, value: 1 }; await czekaj(120); g.buttons[i] = { pressed: false, value: 0 }; await czekaj(120); };
  const kier = () => { const e = new v.THREE.Euler().setFromQuaternion(camera.quaternion, 'YXZ'); return e.y; };
  v.setCamera([1.9, 1.7, -5.2], [1.9, 1.7, -7]);
  await wcisnij(9);
  const wy = { wszedl: w.active, bezBlokady: !document.pointerLockElement };
  const z = camera.position.z; g.axes[1] = -1; await czekaj(500); g.axes[1] = 0; wy.przeszedl = +(z - camera.position.z).toFixed(2);
  const z2 = camera.position.z; g.axes[0] = 0.09; g.axes[1] = 0.09; await czekaj(300); g.axes[0] = g.axes[1] = 0; wy.dryf = +Math.abs(camera.position.z - z2).toFixed(3);
  const k = kier(); g.axes[2] = 1; await czekaj(400); g.axes[2] = 0; wy.obrot = +(k - kier()).toFixed(2);
  await wcisnij(1); await czekaj(700); wy.oczy = +(camera.position.y - w.feet).toFixed(2); await wcisnij(1);
  v.setCamera([1.5, 1.6, -5.9], v.skrzydla.poz('okno_W1_l').srodek); w.place();
  const okno = v.skrzydla.poz('okno_W1_l'), byl = okno.cel; camera.lookAt(okno.miejsce.value.x, okno.miejsce.value.y, okno.miejsce.value.z);
  await wcisnij(0); wy.akcja = okno.cel !== byl || v.dzwiek.dziennik.includes('zawias');
  await wcisnij(9); wy.wyszedl = !w.active;
  return wy;
});
proba('pad: Menu wchodzi bez blokady wskaźnika', pad.wszedl && pad.bezBlokady, pad);
proba('pad: lewa gałka chodzi, martwa strefa trzyma', pad.przeszedl > 0.3 && pad.dryf < 0.02, pad);
proba('pad: prawa gałka obraca w prawo', pad.obrot > 0.4, pad);
proba('pad: B kuca, A używa, Menu wychodzi', pad.oczy < 1.1 && pad.akcja && pad.wyszedl, pad);
}
if (!czesc || czesc === '3') {
const wneka = (n) => page.evaluate((x) => { const w = window.__view.skrzydla.wneki.find((k) => k.nazwa === x); return { widac: w.siatki.every((o) => o.visible), nic: w.siatki.every((o) => !o.visible), ile: w.siatki.length, poza: w.poza.value }; }, n);
// Kredens: każde z ośmiu drzwiczek otwiera się i zamyka z tego samego miejsca, bez ruchu kamery; za zamkniętymi nic się nie rysuje
{
  const zle = [];
  for (const [n, y] of [['dol0', 1.2], ['dol1', 1.2], ['dol2', 1.2], ['bok0', 1.55], ['bok1', 1.55], ['gora0', 1.65], ['gora1', 1.65], ['gora2', 1.65]].map(([a, b]) => [`kredens_${a}`, b])) {
    const srodek = await page.evaluate((x) => window.__view.skrzydla.poz(x).srodek, n), skad = [srodek[0], y, srodek[2] - 1.25];
    const a = await celuj(skad, srodek), w0 = await wneka(n);
    await page.keyboard.press('e');
    await spoczynek();
    const b = await celuj(skad, srodek), w1 = await wneka(n);
    await page.keyboard.press('e');
    await spoczynek();
    const w2 = await wneka(n);
    if (a?.co !== n || a.opis !== 'otwórz szafkę' || b?.co !== n || b.opis !== 'zamknij szafkę' || !w0.ile || !w0.nic || !w1.widac || w1.poza !== 1 || !w2.nic) zle.push([n, a, b, w0, w1, w2]);
  }
  proba('kredens: osiem drzwiczek tam i z powrotem', !zle.length, zle);
  proba('kredens: przed zamkniętym można przejść', await idz([4.2, -1.3], [2.4, -1.3]));
  await page.evaluate(() => { const k = window.__view.skrzydla; for (const s of k.lista) if (s.typ === 'szafka') k.przelacz(s, true); });
  proba('kredens: otwarty nie łapie, ale do środka się nie wejdzie', await idz([4.2, -1.3], [2.4, -1.3]) && !(await idz([3.16, -1.5], [3.16, -0.4])));
}
// Szafa: środkowe drzwi na starcie otwarte jak na nagraniu, prawe zamknięte; wspólne wnętrze znika dopiero, gdy zamknie się oba
{
  const s = (await stan()).skrzydla, skad = [2.0, 1.6, -5.0], w = [await wneka('szafa')];
  proba('szafa: stan z nagrania', s.szafa_srodek.otwarte && !s.szafa_prawe.otwarte && w[0].widac && w[0].poza === 0.5, [s.szafa_srodek, s.szafa_prawe, w[0]]);
  const srodek = await page.evaluate(() => ['szafa_prawe', 'szafa_srodek'].map((n) => window.__view.skrzydla.poz(n).srodek)), cele = [];
  for (const p of srodek) { cele.push(await celuj(skad, p)); await page.keyboard.press('e'); await spoczynek(); w.push(await wneka('szafa')); }
  cele.push(await celuj(skad, srodek[0])); await page.keyboard.press('e'); await spoczynek(); w.push(await wneka('szafa'));
  proba('szafa: E otwiera i zamyka oba skrzydła', cele[0]?.co === 'szafa_prawe' && cele[0].opis === 'otwórz szafę' && cele[1]?.co === 'szafa_srodek' && cele[1].opis === 'zamknij szafę' && cele[2]?.opis === 'zamknij szafę', cele);
  proba('szafa: wnętrze widać, póki coś jest otwarte', w[1].poza === 1 && w[2].poza === 0.5 && w[3].nic && w[3].poza === 0, w);
}
// Lampa naftowa: E zapala po zapałce, płomień i blask migoczą, E gasi; to samo robi przycisk w menu
{
  const skad = [1.5, 1.65, -2.2], lampa = () => page.evaluate(() => { const l = window.__view.nafta; return { wl: l.wl, moc: +l.moc.toFixed(2), widac: l.plomien.visible, emisja: +l.klosz.material.emissive.r.toFixed(4) }; });
  const blask = () => page.evaluate(async () => { const { nafta } = await import('/web/probes.js'), v = window.__view, wy = []; for (let i = 0; i < 1200; i++) { v.nafta.update(1 / 60); wy.push(nafta.kolor.value.r); } return { min: Math.min(...wy), max: Math.max(...wy), srednia: wy.reduce((a, b) => a + b) / wy.length }; });
  const cel = await page.evaluate(() => window.__view.nafta.miejsce.toArray()), c = await celuj(skad, cel);
  proba('lampa naftowa: celownik', c?.co === 'LampaNaftowa' && c.opis === 'zapal lampę naftową', c);
  await page.keyboard.press('e');
  const zaraz = await lampa();
  await page.waitForFunction(() => window.__view.nafta.moc === 1, { timeout: 15000 }).catch(() => {});
  const pali = await lampa(), b = await blask();
  proba('lampa naftowa: E zapala, najpierw zapałka', zaraz.wl && zaraz.moc < 0.2 && pali.moc === 1 && pali.widac && pali.emisja > 0, [zaraz, pali]);
  proba('lampa naftowa: płomień migocze, ale nie gaśnie', b.min > 0.6 * b.srednia && b.max < 1.3 * b.srednia && b.max - b.min > 0.06 * b.srednia, b);
  const d = await celuj(skad, cel);
  await page.keyboard.press('e');
  await page.waitForFunction(() => window.__view.nafta.moc === 0, { timeout: 15000 }).catch(() => {});
  const gasnie = await lampa(), ciemno = await blask();
  proba('lampa naftowa: E gasi', d?.opis === 'zgaś lampę naftową' && !gasnie.widac && !gasnie.emisja && ciemno.max === 0, [d, gasnie, ciemno]);
  proba('lampa naftowa: przycisk w menu', await page.evaluate(() => { const p = document.querySelector('[data-pole=nafta]'), v = window.__view; p.click(); const w = v.nafta.wl && p.getAttribute('aria-pressed') === 'true'; p.click(); return w && !v.nafta.wl; }));
}
// Lampka w lodówce świeci tylko przy uchylonych drzwiczkach
{
  const l = () => page.evaluate(async () => { const { lampkaLodowki: u } = await import('/web/probes.js'), v = window.__view; await new Promise((r) => setTimeout(r, 200)); return { kolor: u.kolor.value.r, uchyl: u.uchyl.value, banka: v.lampkaLodowki.banka.visible }; });
  const przelacz = () => page.evaluate(() => { const k = window.__view.skrzydla; k.przelacz(k.poz('lodowka'), true); });
  const a = await l(); await przelacz(); const b = await l(); await przelacz(); const c = await l();
  proba('lodówka: lampka świeci po otwarciu', !a.kolor && !a.banka && b.kolor > 0 && b.uchyl === 1 && b.banka && !c.kolor && !c.banka, [a, b, c]);
}
}
await browser.close();
console.table(wyniki);
const ok = wyniki.every((w) => w.ok);
console.log(ok ? 'OK' : 'BŁĄD');
process.exit(ok ? 0 : 1);
