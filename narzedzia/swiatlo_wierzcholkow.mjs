// Światło wierzchołków z bake'u: zapis RGB9E5 i wygładzenie styków oziminy. Wspólne dla paczki przeglądarki (spakuj.mjs) i Unity (unity_dane.mjs).
export const WARIANTY = ['rano', 'dzien', 'wieczor', 'zlota', 'kuchnia', 'pokoj'];

// v: trójki float → uint32 na trójkę
export function rgb9e5(v) {
  const wy = new Uint32Array(v.length / 3);
  for (let i = 0; i < wy.length; i++) {
    const [r, g, b] = [v[i * 3], v[i * 3 + 1], v[i * 3 + 2]].map((x) => Math.min(Math.max(x, 0), 65408)), m = Math.max(r, g, b);
    if (m < 1e-5) continue;
    let e = Math.max(-16, Math.floor(Math.log2(m))) + 16;
    if (Math.round(m / 2 ** (e - 24)) > 511) e++;
    const s = 2 ** (e - 24);
    wy[i] = (Math.round(r / s) | (Math.round(g / s) << 9) | (Math.round(b / s) << 18) | (e << 27)) >>> 0;
  }
  return wy;
}

// Baker wygładza światło wierzchołków w każdej siatce osobno, więc na stykach siatek oziminy zostają proste krawędzie.
// Na pasie gruntu przy stacji i do 15 m od niego światło jest średnią ważoną odległością ze wszystkich siatek: zależy tylko
// od położenia, więc po obu stronach styku jest takie samo. Wierzchołki zakopane (czarne) nie biorą udziału.
// czesci: [{ nazwa, poz, irr }]; wynik: funkcja, która poprawia w miejscu tablice świateł w tej samej kolejności
export function zszywacz(czesci) {
  const ozimina = czesci.map((c, i) => [c, i]).filter(([c]) => /^(otoczenie|stacja_grunt\d+)_pole$/.test(c.nazwa)).flatMap(([{ nazwa, poz, irr }, i]) => {
    const pas = nazwa.startsWith('stacja');
    return Array.from({ length: poz.length / 3 }, (_, k) => ({ i, k: k * 3, x: poz[k * 3], z: poz[k * 3 + 2], pas, jasny: irr[k * 3 + 1] > 1e-3 })).filter((w) => w.jasny);
  });
  for (const w of ozimina) {
    const d = w.pas ? 0 : Math.min(...ozimina.filter((q) => q.pas).map((q) => Math.hypot(q.x - w.x, q.z - w.z)));
    const t = Math.min(Math.max((d - 3) / 12, 0), 1);
    w.udzial = 1 - t * t * (3 - 2 * t);
    if (w.udzial) w.sasiedzi = ozimina.map((q) => [q, Math.exp(-((q.x - w.x) ** 2 + (q.z - w.z) ** 2) / 72)]).filter(([, g]) => g > 1e-3);
  }
  return (irr) => {
    const nowe = ozimina.filter((w) => w.udzial).map((w) => {
      const suma = [0, 0, 0]; let waga = 0;
      for (const [q, g] of w.sasiedzi) { waga += g; for (let c = 0; c < 3; c++) suma[c] += irr[q.i][q.k + c] * g; }
      return [w, suma.map((v) => v / waga)];
    });
    for (const [w, v] of nowe) for (let c = 0; c < 3; c++) irr[w.i][w.k + c] += (v[c] - irr[w.i][w.k + c]) * w.udzial;
    return irr;
  };
}
