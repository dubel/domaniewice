// Dźwięki otoczenia liczone na żywo w WebAudio (żadnych nagrań): wiatr, ptaki, kroki i skrzypienie podłogi.
// Startują po pierwszym kliknięciu (przeglądarka nie pozwala wcześniej), klawisz M wycisza.
export class Dzwiek {
  // wewnatrz(p): czy punkt jest pod dachem; tam wiatr i ptaki cichną i tracą górę pasma, a podłoga skrzypi
  constructor(wewnatrz) {
    this.wewnatrz = wewnatrz;
    this.wlaczony = localStorage.getItem('dzwiek') !== '0';
    this.droga = 0;
  }

  start() {
    if (this.ctx) return;
    const ctx = this.ctx = new AudioContext();
    this.wyjscie = new GainNode(ctx, { gain: 0 });
    this.wyjscie.connect(ctx.destination);
    this.dwor = new BiquadFilterNode(ctx, { type: 'lowpass', frequency: 9000 });
    this.dworGlosnosc = new GainNode(ctx, { gain: 1 });
    this.dwor.connect(this.dworGlosnosc).connect(this.wyjscie);

    // szum 8 s w pętli; brąz (całkowany) na wiatr, biały na trzaski i kroki
    const n = ctx.sampleRate * 8, braz = ctx.createBuffer(2, n, ctx.sampleRate);
    this.bialy = ctx.createBuffer(1, n, ctx.sampleRate);
    const b = this.bialy.getChannelData(0);
    for (let i = 0; i < n; i++) b[i] = Math.random() * 2 - 1;
    for (let c = 0; c < 2; c++) {
      const d = braz.getChannelData(c);
      let v = 0;
      for (let i = 0; i < n; i++) d[i] = v = v * 0.985 + (Math.random() * 2 - 1) * 0.09;
      for (let i = 0; i < 4000; i++) d[n - 4000 + i] = d[n - 4000 + i] * (1 - i / 4000) + d[i] * (i / 4000); // styk pętli
    }
    // dwie warstwy: niski pomruk i szelest gałęzi, każda z własnymi powolnymi podmuchami
    for (const [typ, f, q, poziom, okres] of [['lowpass', 260, 0.4, 0.5, 11], ['bandpass', 1500, 0.5, 0.16, 7]]) {
      const zrodlo = new AudioBufferSourceNode(ctx, { buffer: braz, loop: true });
      const filtr = new BiquadFilterNode(ctx, { type: typ, frequency: f, Q: q }), g = new GainNode(ctx, { gain: poziom });
      for (const [k, sila] of [[1, 0.35], [2.7, 0.2]]) {
        const lfo = new OscillatorNode(ctx, { frequency: k / okres }), m = new GainNode(ctx, { gain: poziom * sila });
        lfo.connect(m).connect(g.gain);
        lfo.start();
      }
      zrodlo.connect(filtr).connect(g).connect(this.dwor);
      zrodlo.start();
    }
    this.nastepnyPtak = ctx.currentTime + 1.5;
    this.ustaw(this.wlaczony);
  }

  ustaw(wlaczony) {
    this.wlaczony = wlaczony;
    localStorage.setItem('dzwiek', wlaczony ? '1' : '0');
    this.wyjscie?.gain.setTargetAtTime(wlaczony ? 0.55 : 0, this.ctx.currentTime, 0.25);
  }

  // Świergot: kilka krótkich gwizdów z opadającą albo falującą wysokością, z losowego kierunku
  ptak(t) {
    const { ctx } = this, los = (a, b) => a + Math.random() * (b - a);
    const pan = new StereoPannerNode(ctx, { pan: los(-0.9, 0.9) }), g = new GainNode(ctx, { gain: los(0.015, 0.06) });
    g.connect(pan).connect(this.dwor);
    const f0 = los(2600, 5200), ile = Math.round(los(2, 8)), krok = los(0.09, 0.22), opad = los(0.7, 1.25);
    for (let i = 0; i < ile; i++) {
      const s = t + i * krok * los(0.92, 1.08), d = krok * los(0.4, 0.75);
      const o = new OscillatorNode(ctx, { type: 'sine', frequency: f0 }), e = new GainNode(ctx, { gain: 0 });
      o.frequency.setValueAtTime(f0 * los(0.95, 1.1), s);
      o.frequency.exponentialRampToValueAtTime(f0 * opad * los(0.9, 1.1), s + d);
      e.gain.setValueAtTime(0, s);
      e.gain.linearRampToValueAtTime(1, s + d * 0.2);
      e.gain.exponentialRampToValueAtTime(0.001, s + d);
      o.connect(e).connect(g);
      o.start(s);
      o.stop(s + d + 0.02);
      if (i === ile - 1) o.onended = () => pan.disconnect();
    }
  }

  szum(t, czas, typ, f, q, poziom) {
    const { ctx } = this, z = new AudioBufferSourceNode(ctx, { buffer: this.bialy }), e = new GainNode(ctx, { gain: 0 });
    e.gain.setValueAtTime(poziom, t);
    e.gain.exponentialRampToValueAtTime(0.0005, t + czas);
    z.connect(new BiquadFilterNode(ctx, { type: typ, frequency: f, Q: q })).connect(e).connect(this.wyjscie);
    z.start(t, Math.random() * 7, czas + 0.05);
  }

  // Deska: rezonans drewna pobudzany seriami drobnych zacięć o zmiennym rytmie
  skrzyp(t) {
    const { ctx } = this, f = 320 + Math.random() * 380, czas = 0.2 + Math.random() * 0.35;
    const o = new OscillatorNode(ctx, { type: 'sawtooth', frequency: 38 }), e = new GainNode(ctx, { gain: 0 });
    o.frequency.setValueAtTime(30 + Math.random() * 25, t);
    o.frequency.linearRampToValueAtTime(70 + Math.random() * 60, t + czas);
    e.gain.setValueAtTime(0, t);
    e.gain.linearRampToValueAtTime(0.05 + Math.random() * 0.05, t + czas * 0.4);
    e.gain.linearRampToValueAtTime(0, t + czas);
    for (const k of [1, 2.3]) o.connect(new BiquadFilterNode(ctx, { type: 'bandpass', frequency: f * k, Q: 9 })).connect(e);
    e.connect(this.wyjscie);
    o.start(t);
    o.stop(t + czas + 0.02);
  }

  update(p) {
    if (!this.ctx) return;
    const { ctx } = this, t = ctx.currentTime, w = this.wewnatrz(p);
    if (w !== this.bylWewnatrz) {
      this.dwor.frequency.setTargetAtTime(w ? 650 : 9000, t, 0.35);
      this.dworGlosnosc.gain.setTargetAtTime(w ? 0.45 : 1, t, 0.35);
      this.bylWewnatrz = w;
    }
    if (t > this.nastepnyPtak) {
      this.ptak(t + 0.05);
      this.nastepnyPtak = t + 0.6 - Math.log(1 - Math.random()) * 3.2;
    }
    if (this.ostatni) this.droga += Math.min(Math.hypot(p.x - this.ostatni.x, p.z - this.ostatni.z), 0.5);
    this.ostatni = { x: p.x, z: p.z };
    if (this.droga > 0.72) {
      this.droga = 0;
      if (w) {
        this.szum(t, 0.12, 'lowpass', 170, 0.8, 0.5);
        if (Math.random() < 0.3) this.skrzyp(t + 0.03);
      } else this.szum(t, 0.16, 'bandpass', 900 + Math.random() * 500, 0.6, 0.05);
    }
  }
}
