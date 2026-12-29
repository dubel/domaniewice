// Ujęcia trailera renderowane klatka po klatce z podglądu (web/), niezależnie od szybkości komputera.
//   node narzedzia/trailer.mjs build/trailer                  wszystkie ujęcia z narzedzia/trailer.json do plików mp4
//   node narzedzia/trailer.mjs build/trailer 03_szczyt,...    wybrane
//   PODGLAD=4 ...                                             po 4 małe klatki z ujęcia zamiast filmu
//
// Ujęcie: { nazwa, od: sekunda filmu (trwa do początku następnego + 1 s przenikania; ostatnie do `do`), pora, pogoda, lampy, fov, ruch: [skrzydła otwarte od początku], kamera: [[t, [x,y,z], [cel]], ...], akcje: [[t, rodzaj, argument]] }
// `probki`: gęstsze rozmycie dla szybkiej kamery blisko pędów i desek (domyślnie 16).
// `przyslona`: promień źrenicy obiektywu w metrach (domyślnie 0.006; 0 wyłącza głębię ostrości), `ostrosc`: [[t, metry], ...] albo jedna liczba; bez niej ostro na celu kamery.
// Głębia ostrości powstaje jak w obiektywie: kolejne kroki klatki patrzą z innych punktów źrenicy na tę samą płaszczyznę ostrości.
// `kolor`: filtr ffmpeg nakładany dopiero w montażu (narzedzia/trailer.py), bez ponownego renderu.
// Osie three (+X wschód, +Y góra, -Z północ). Czas w kluczach i akcjach liczony od początku ujęcia.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { openViewer } from './shot.mjs';

const [kat = 'build/trailer', wybor] = process.argv.slice(2), podglad = Number(process.env.PODGLAD ?? 0);
const FPS = 30, PROBKI = 16, PRZYSLONA = 0.006, W = podglad ? 1280 : 2560, H = podglad ? 536 : 1072; // PROBKI: kroki czasu na klatkę, uśrednione w rozmycie ruchu
const PRZENIKANIE = 1;
const ujecia = JSON.parse(fs.readFileSync(process.env.UJECIA ?? new URL('./trailer.json', import.meta.url)))
  .map((u, i, l) => ({ ...u, s: (l[i + 1] ? l[i + 1].od + PRZENIKANIE : u.do) - u.od })).filter((u) => !wybor || wybor.split(',').includes(u.nazwa));
fs.mkdirSync(kat, { recursive: true });
const { browser, page } = await openViewer(`hud=0&scale=1&mode=full&bake=${process.env.BAKE ?? '../build/bake/paczka'}`, { width: W, height: H });

await page.evaluate((W, H, PRZYSLONA) => {
  // Zegar sterowany z zewnątrz: strona robi krok dokładnie wtedy, kiedy o to prosimy
  let teraz = performance.now(), kolejka = [];
  performance.now = () => teraz;
  window.requestAnimationFrame = (f) => kolejka.push(f);
  const v = window.__view, { THREE } = v;
  const plotno = Object.assign(document.createElement('canvas'), { width: W, height: H }), c = plotno.getContext('2d', { alpha: false });
  const krok = (dt) => { teraz += dt * 1000; const l = kolejka; kolejka = []; for (const f of l) f(teraz); };
  let u, t, zrobione;
  // Krzywa Hermite'a przez klucze [t, kamera, cel] z ciągłą prędkością, także przy nierównych odstępach czasu
  const naKrzywej = (n, t) => {
    const k = u.kamera, nach = (i, o) => { const a = k[Math.max(i - 1, 0)], b = k[Math.min(i + 1, k.length - 1)]; return (b[n][o] - a[n][o]) / (b[0] - a[0]); };
    let i = 0;
    while (i < k.length - 2 && t > k[i + 1][0]) i++;
    const h = k[i + 1][0] - k[i][0], x = (t - k[i][0]) / h, y = 1 - x;
    return new THREE.Vector3(...[0, 1, 2].map((o) => (1 + 2 * x) * y * y * k[i][n][o] + x * y * y * h * nach(i, o) + x * x * (3 - 2 * x) * k[i + 1][n][o] - x * x * y * h * nach(i + 1, o)));
  };
  const liniowo = (k, t) => { let i = 0; while (i < k.length - 2 && t > k[i + 1][0]) i++; const x = THREE.MathUtils.smoothstep(t, k[i][0], k[i + 1][0]); return k[i][1] + (k[i + 1][1] - k[i][1]) * x; };
  // (x, y): punkt źrenicy w kole jednostkowym; przesunięte okno rzutu trzyma płaszczyznę ostrości w miejscu
  const ustawKamere = (t, x = 0, y = 0) => {
    const g0 = t + u.od, f = (a, b, g) => Math.sin(g0 * a + b) * g, p = naKrzywej(1, t), q = naKrzywej(2, t), d = p.distanceTo(q);
    v.camera.position.copy(p).add(new THREE.Vector3(f(0.9, 1, 0.004), f(1.3, 2, 0.004), f(1.1, 3, 0.004))); // oddech operatora
    v.camera.lookAt(q.x + f(0.7, 4, 0.0015) * d, q.y + f(0.9, 5, 0.0015) * d, q.z + f(0.8, 6, 0.0015) * d);
    const a = u.przyslona ?? PRZYSLONA, f0 = u.ostrosc === undefined ? d : Array.isArray(u.ostrosc) ? liniowo(u.ostrosc, t) : u.ostrosc;
    const s = a / f0 * H / (2 * Math.tan(THREE.MathUtils.degToRad(v.camera.fov) / 2));
    v.camera.translateX(x * a); v.camera.translateY(y * a);
    v.camera.setViewOffset(W, H, -x * s, y * s, W, H);
  };
  const akcja = async (rodzaj, a) => {
    if (rodzaj === 'skrzydlo') v.skrzydla.przelacz(v.skrzydla.poz(a));
    if (rodzaj === 'lampa') await v.przelaczLampe(a);
    if (rodzaj === 'piorun') v.burza.uderz(...a);
    if (rodzaj === 'powiew') v.skrzydla.powiew(v.skrzydla.poz(a), 1.2);
  };
  window.__film = {
    async start(x) {
      u = x; t = 0; zrobione = 0;
      for (const s of v.skrzydla.lista) if (!s.para || s.nazwa.endsWith('_l')) if (!!s.cel !== (!!s.start !== (u.ruch ?? []).includes(s.nazwa))) v.skrzydla.przelacz(s, true);
      await v.zmienSwiatlo({ pora: u.pora ?? 'dzień', pogoda: u.pogoda ?? 'pochmurno', lampy: new Set(u.lampy ?? []) });
      v.burza.doNastepnej = 1e9;
      v.setCamera(u.kamera[0][1], u.kamera[0][2], u.fov ?? 45);
      v.resetExposure();
      ustawKamere(t);
      for (let i = 0; i < 90; i++) krok(1 / 60); // firanki, ogień i wygładzanie zdążą się ustalić
    },
    async klatka(dt, probki, jakosc) {
      for (let i = 0; i < probki; i++) {
        t += dt / probki;
        while (zrobione < (u.akcje?.length ?? 0) && u.akcje[zrobione][0] <= t) { const [, r, a] = u.akcje[zrobione++]; await akcja(r, a); }
        const r = probki > 1 ? Math.sqrt((i + 0.5) / probki) : 0, k = i * 2.399963;
        ustawKamere(t, r * Math.cos(k), r * Math.sin(k));
        krok(dt / probki);
        c.globalAlpha = 1 / (i + 1);
        c.drawImage(v.renderer.domElement, 0, 0, W, H);
      }
      return plotno.toDataURL('image/jpeg', jakosc);
    },
  };
}, W, H, PRZYSLONA);

for (const u of ujecia) {
  const t0 = Date.now(), n = Math.round(u.s * FPS);
  await page.evaluate((u) => window.__film.start(u), u);
  const jpg = async (dt, probki, q) => Buffer.from((await page.evaluate((...a) => window.__film.klatka(...a), dt, probki, q)).split(',')[1], 'base64');
  if (podglad) {
    const ile = podglad;
    for (let i = 0, k = 0; k < ile; i++) { const teraz = i >= k * (u.s * 15 - 1) / (ile - 1) - 0.5, b = await jpg(1 / 15, teraz ? u.probki ?? PROBKI : 1, 0.92); if (teraz) fs.writeFileSync(path.join(kat, `${u.nazwa}_${k++}.jpg`), b); }
  } else {
    const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', String(FPS), '-i', '-',
      '-vf', 'scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '10', path.join(kat, `${u.nazwa}.mp4`)], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let i = 0; i < n; i++) if (!ff.stdin.write(await jpg(1 / FPS, u.probki ?? PROBKI, 0.96))) await new Promise((r) => ff.stdin.once('drain', r));
    ff.stdin.end();
    await new Promise((r) => ff.on('close', r));
  }
  console.log(u.nazwa, `${n} klatek`, `${((Date.now() - t0) / 1000).toFixed(1)} s`);
}
await browser.close();
