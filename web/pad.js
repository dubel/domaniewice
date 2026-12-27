// Pad w układzie „standard” (Xbox): lewa gałka chodzi, prawa rozgląda się, przyciski wywołują akcje z web/main.js.
// Nie wymaga blokady wskaźnika, więc przeglądarka czyta go od pierwszego wciśniętego przycisku.
const MARTWA = 0.14;
const LT = 6, L3 = 10;

// Martwa strefa kołowa, żeby po skosie nie było progu na każdej osi z osobna
function galka(x = 0, y = 0, potega = 1) {
  const r = Math.hypot(x, y);
  if (r < MARTWA) return [0, 0];
  const k = Math.min(1, (r - MARTWA) / (1 - MARTWA)) ** potega / r;
  return [x * k, y * k];
}

export class Pad {
  // akcje: { numer przycisku: funkcja }, wołane raz przy wciśnięciu
  constructor(walker, akcje) {
    Object.assign(this, { walker, akcje, wcisniete: new Set(), wUzyciu: false });
  }

  update() {
    const { stick } = this.walker, pady = [...(navigator.getGamepads?.() ?? [])].filter((p) => p?.connected);
    const p = pady.find((x) => x.mapping === 'standard') ?? pady[0];
    if (!p) { Object.assign(stick, { x: 0, y: 0, lookX: 0, lookY: 0, run: false }); this.wcisniete.clear(); return; }
    const [x, y] = galka(p.axes[0], p.axes[1]), [lookX, lookY] = galka(p.axes[2], p.axes[3], 1.8);
    const wcisniety = (i) => (p.buttons[i]?.value ?? 0) > 0.4 || !!p.buttons[i]?.pressed;
    Object.assign(stick, { x, y, lookX, lookY, run: wcisniety(LT) || wcisniety(L3) });
    if (x || y || lookX || lookY) this.wUzyciu = true;
    for (let i = 0; i < p.buttons.length; i++) {
      if (!wcisniety(i)) this.wcisniete.delete(i);
      else if (!this.wcisniete.has(i)) { this.wcisniete.add(i); this.wUzyciu = true; this.akcje[i]?.(); }
    }
  }
}
