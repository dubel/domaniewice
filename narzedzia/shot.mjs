// Zrzuty podglądu (web/) z prawdziwego GPU, bez serwera: headless Chrome (Vulkan) przez puppeteer-core,
// żądania do http://dom.local/ obsługiwane z dysku projektu.
//
//   node narzedzia/shot.mjs wyj.png "bake=../build/bake/dom&cam=x,y,z,tx,ty,tz"     jeden zrzut (1600x900)
//   node narzedzia/shot.mjs --gpu "bake=../build/bake/dom&cam=..."                   czas GPU klatki w 1600x900
//   node narzedzia/shot.mjs --kamery kamery.json katalog_wyj ["bake=..."]            zrzut na każdą kamerę
//
// Plik kamer: lista [{ "nazwa", "pos": [x,y,z], "target": [x,y,z], "fov_pionowy_deg", "w", "h" }]
// albo { "osie": "three"|"blender", "kamery": [...] }. Osie domyślnie three (+X wschód, +Y góra, -Z północ);
// "blender" (+X wschód, +Y północ, +Z góra) przelicza (x, y, z) -> (x, z, -y). Kadry z filmu: 1920x1080,
// fov pionowy z ogniskowej w pikselach: 2*atan(540/f).
// Zmienne: CHROME (ścieżka przeglądarki), W, H (rozmiar dla trybu jednego zrzutu i --gpu), WAIT (ms przed zrzutem).
import fs from 'node:fs';
import path from 'node:path';
import puppeteer from 'puppeteer-core';

const root = path.resolve(import.meta.dirname, '..');
const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json',
  '.gltf': 'model/gltf+json', '.bin': 'application/octet-stream', '.hdr': 'application/octet-stream', '.jpg': 'image/jpeg',
  '.png': 'image/png', '.webp': 'image/webp' };
const W = Number(process.env.W ?? 1600), H = Number(process.env.H ?? 900);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export async function openViewer(query, { width = W, height = H } = {}) {
  const browser = await puppeteer.launch({
    executablePath: process.env.CHROME ?? '/opt/google/chrome/chrome', headless: 'new',
    args: ['--use-angle=vulkan', '--enable-features=Vulkan', '--ignore-gpu-blocklist', '--enable-gpu', '--disable-gpu-vsync',
      '--disable-frame-rate-limit'],
    defaultViewport: { width, height },
  });
  const page = await browser.newPage();
  await page.setRequestInterception(true);
  page.on('request', (req) => {
    const url = new URL(req.url());
    if (url.host !== 'dom.local') return req.abort();
    const file = path.join(root, decodeURIComponent(url.pathname));
    if (!file.startsWith(root) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) return req.respond({ status: 404, body: 'not found' });
    req.respond({ status: 200, contentType: types[path.extname(file)] ?? 'application/octet-stream', body: fs.readFileSync(file) });
  });
  page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) console.log('[console]', m.type(), m.text().slice(0, 300)); });
  page.on('pageerror', (e) => console.log('[pageerror]', e.message));
  await page.goto(`http://dom.local/web/index.html?${query}`, { waitUntil: 'load', timeout: 60000 });
  await page.waitForFunction('window.__ready === true', { timeout: 120000 });
  return { browser, page };
}

// Czeka n klatek podglądu (requestAnimationFrame).
export const frames = (page, n) => page.evaluate((n) => new Promise((done) => {
  const step = () => (--n <= 0 ? done() : requestAnimationFrame(step));
  requestAnimationFrame(step);
}), n);

async function single(out, query) {
  const { browser, page } = await openViewer(query);
  await frames(page, 10);
  await sleep(Number(process.env.WAIT ?? 300));
  await page.screenshot({ path: out });
  await browser.close();
  console.log('zapisano', out);
}

async function gpu(query) {
  const { browser, page } = await openViewer(query, { width: 1600, height: 900 });
  const info = await page.evaluate(() => {
    const gl = window.__view.renderer.getContext();
    const dbg = gl.getExtension('WEBGL_debug_renderer_info');
    return { ext: !!gl.getExtension('EXT_disjoint_timer_query_webgl2'),
      gpu: dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER),
      size: window.__view.renderer.getDrawingBufferSize(new window.__view.THREE.Vector2()).toArray() };
  });
  await sleep(4000); // rozgrzewka: kompilacja shaderów zawyża pierwsze odczyty
  const samples = [];
  const t0 = Date.now();
  while (Date.now() - t0 < 4000) {
    await sleep(500);
    samples.push(await page.evaluate(() => ({ gpu: window.__view.gpuTimer.ms, calls: window.__view.renderer.info.render.calls })));
  }
  const frameMs = await page.evaluate(() => new Promise((done) => {
    let n = 0; const t = performance.now();
    const step = () => (++n === 120 ? done((performance.now() - t) / 120) : requestAnimationFrame(step));
    requestAnimationFrame(step);
  }));
  await browser.close();
  const valid = samples.map((s) => s.gpu).filter((v) => v !== null && v > 0);
  const median = valid.length ? valid.sort((a, b) => a - b)[valid.length >> 1] : null;
  console.log(JSON.stringify({ ...info, timerQuery: info.ext, gpuMsMedian: median, gpuSamples: samples.map((s) => s.gpu),
    drawCalls: samples.at(-1)?.calls, rafFrameMs: Number(frameMs.toFixed(2)) }, null, 1));
  if (median === null) console.log('UWAGA: timer query nie zwrócił czasu (null/0) - w tym trybie czasu GPU nie da się zmierzyć');
}

async function cameras(file, outDir, query) {
  const spec = JSON.parse(fs.readFileSync(file, 'utf8'));
  const list = Array.isArray(spec) ? spec : spec.kamery;
  const blender = !Array.isArray(spec) && spec.osie === 'blender';
  const conv = (v) => (blender ? [v[0], v[2], -v[1]] : v);
  fs.mkdirSync(outDir, { recursive: true });
  const first = list[0] ?? {};
  const { browser, page } = await openViewer(`hud=0&${query}`, { width: first.w ?? 1920, height: first.h ?? 1080 });
  for (const c of list) {
    const width = c.w ?? 1920, height = c.h ?? 1080;
    const vp = page.viewport();
    if (vp.width !== width || vp.height !== height) {
      await page.setViewport({ width, height });
      await frames(page, 3);
    }
    await page.evaluate((pos, target, fov) => {
      window.__view.setCamera(pos, target, fov);
      window.__view.resetExposure();
    }, conv(c.pos), conv(c.target), c.fov_pionowy_deg ?? 65);
    await frames(page, 8);
    const out = path.join(outDir, `${c.nazwa}.png`);
    await page.screenshot({ path: out });
    console.log('zapisano', out);
  }
  await browser.close();
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const args = process.argv.slice(2);
  if (args[0] === '--gpu') await gpu(args[1] ?? '');
  else if (args[0] === '--kamery') await cameras(args[1], args[2] ?? 'build/zrzuty/kamery', args[3] ?? '');
  else await single(args[0] ?? 'shot.png', args[1] ?? '');
}
