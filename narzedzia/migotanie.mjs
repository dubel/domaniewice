// Migotanie w ruchu: kamera obraca się o ułamek piksela na klatkę, a miarą jest druga różnica jasności kolejnych klatek
// (płynne przesuwanie się obrazu daje blisko zera, zapalanie i gaśnięcie pikseli dużo). Porównuje obraz bez TAA i z TAA.
// Druga miara to smuga: po szybkim obrocie i zatrzymaniu różnica pierwszych klatek względem ustalonego obrazu.
// Użycie: node narzedzia/migotanie.mjs ["bake=../build/bake/paczka"]
import { openViewer } from './shot.mjs';

const KADRY = { drzewa: [[-1.9, 1.55, 4.5], [-8, 3.2, -14]], pnacza: [[1.5, 1.6, 3.2], [2.5, 1.9, 0]], trawa: [[-4, 1.6, 3], [-14, 0.2, 0]], kuchnia: [[3.2, 1.65, -1.2], [0.5, 1.2, -2.4]] };
const { browser, page } = await openViewer(`hud=0&film=0&${process.argv[2] ?? ''}`, { width: 1600, height: 900 });
const wyniki = await page.evaluate(async (kadry) => {
  const v = window.__view, gl = v.renderer.getContext(), W = 800, H = 450, n = W * H, wy = [];
  const buf = new Uint8Array(n * 4), klatka = () => new Promise((r) => requestAnimationFrame(r));
  const zdjecie = () => { gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.readPixels(400, 225, W, H, gl.RGBA, gl.UNSIGNED_BYTE, buf); const l = new Float32Array(n); for (let i = 0; i < n; i++) l[i] = 0.2126 * buf[i * 4] + 0.7152 * buf[i * 4 + 1] + 0.0722 * buf[i * 4 + 2]; return l; };
  const piksel = (v.camera.fov * Math.PI / 180) / 900;
  for (const [nazwa, [poz, cel]] of Object.entries(kadry)) {
    const w = { nazwa };
    for (const taa of [false, true]) {
      v.pipeline.taa = taa; v.setCamera(poz, cel); v.resetExposure();
      for (let i = 0; i < 40; i++) await klatka();
      const os = new v.THREE.Vector3(0, 1, 0), obroc = (px) => { v.camera.rotateOnWorldAxis(os, px * piksel); };
      let a = null, b = null, s = 0, ile = 0;
      for (let i = 0; i < 24; i++) { obroc(0.13); await klatka(); const c = zdjecie(); if (a && i > 3) { let q = 0; for (let k = 0; k < n; k++) q += Math.abs(c[k] - 2 * b[k] + a[k]); s += q / n; ile++; } a = b; b = c; }
      for (let i = 0; i < 12; i++) { obroc(14); await klatka(); }
      const po = []; for (let i = 0; i < 3; i++) { await klatka(); po.push(zdjecie()); }
      for (let i = 0; i < 40; i++) await klatka();
      const k0 = zdjecie(), r = (x) => { let q = 0; for (let k = 0; k < n; k++) q += Math.abs(x[k] - k0[k]); return +(q / n).toFixed(2); };
      w[taa ? 'migotanie_taa' : 'migotanie_bez'] = +(s / ile).toFixed(3);
      w[taa ? 'smuga_taa' : 'smuga_bez'] = r(po[0]);
    }
    wy.push(w);
  }
  return wy;
}, KADRY);
await browser.close();
console.table(wyniki);
