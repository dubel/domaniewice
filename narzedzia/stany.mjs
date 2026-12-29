// Zrzuty stanów światła i skrzydeł w jednej sesji przeglądarki.
// Użycie: node narzedzia/stany.mjs katalog "query" stany.json     stany: {kamery: [{nazwa, pos, target, fov, pora, pogoda, lampy, ruch, nafta, tv, aparat, piorun}]} (osie blender);
// ten sam plik czyta player Unity: narzedzia/unity.sh zrzuty stany.json katalog
import fs from 'node:fs';
import path from 'node:path';
import { openViewer } from './shot.mjs';

const [kat, query, plik] = process.argv.slice(2);
fs.mkdirSync(kat, { recursive: true });
const { browser, page } = await openViewer(`hud=0&${query}`, { width: 1280, height: 720 });
for (const s of JSON.parse(fs.readFileSync(plik, 'utf8')).kamery) {
  const jpg = await page.evaluate(async (s) => {
    const v = window.__view, os = ([x, y, z]) => [x, z, -y];
    for (const k of v.skrzydla.lista) if (!!k.cel !== (!!k.start !== !!s.ruch?.includes(k.nazwa)) && (!k.para || k.nazwa.endsWith('_l'))) v.skrzydla.przelacz(k, true);
    await v.swiatlo.ustaw({ pora: s.pora ?? 'dzień', pogoda: s.pogoda ?? 'pochmurno', lampy: new Set(s.lampy ?? []) });
    if (v.nafta.wl !== !!s.nafta) v.nafta.przelacz(true);
    if ((v.tv.wl ? v.tv.program + 1 : 0) !== (s.tv ?? 0)) v.tv.ustaw(s.tv ? s.tv - 1 : null, true);
    v.pipeline.kamera.wlaczona = !!s.aparat;
    v.setCamera(os(s.pos), os(s.target), s.fov ?? 65);
    if (s.tv) await new Promise((r) => setTimeout(r, 1500));
    await new Promise((r) => setTimeout(r, 200));
    v.resetExposure();
    await new Promise((r) => setTimeout(r, 350));
    if (s.piorun) { v.burza.uderz(s.piorun, 1.5, true); await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))); }
    return v.zrzut();
  }, s);
  fs.writeFileSync(path.join(kat, `${s.nazwa}.jpg`), Buffer.from(jpg.split(',')[1], 'base64'));
}
await browser.close();
process.exit(0);
