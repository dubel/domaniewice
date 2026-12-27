// Zmierzona średnia jasność kadru (przed ekspozycją) dla stanów z pliku jak w stany.mjs.
// Użycie: node narzedzia/ekspozycja.mjs "bake=../build/bake/test" stany.json
import fs from 'node:fs';
import { openViewer } from './shot.mjs';
const { browser, page } = await openViewer(`hud=0&${process.argv[2] ?? ''}`, { width: 640, height: 360 });
for (const s of JSON.parse(fs.readFileSync(process.argv[3], 'utf8'))) {
  const wynik = await page.evaluate(async (s) => {
    const v = window.__view, b = ([x, y, z]) => [x, z, -y];
    await v.swiatlo.ustaw({ pora: s.pora ?? 'dzień', pogoda: s.pogoda ?? 'pochmurno', lampy: new Set(s.lampy ?? []) });
    v.setCamera(b(s.poz), b(s.cel), s.fov ?? 62);
    v.pipeline.reset = true;
    for (let i = 0; i < 5; i++) await new Promise(requestAnimationFrame);
    return v.pipeline.readAverage();
  }, s);
  console.log(s.nazwa.padEnd(18), (s.pora ?? 'dzień').padEnd(8), (s.pogoda ?? 'pochmurno').padEnd(10), wynik.toFixed(4));
}
await browser.close();
process.exit(0);
