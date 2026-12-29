// Dźwięki spaceru: nagrania CC0 z build/dzwieki (narzedzia/dzwieki.py) i cichy wiatr z szumu liczony na żywo.
// Startują po pierwszym kliknięciu (przeglądarka nie pozwala wcześniej), klawisz M wycisza.
const los = (a, b) => a + Math.random() * (b - a);
const wykladniczo = (srednio) => -Math.log(1 - Math.random()) * srednio;

// Podjazd z wylewki (maska z narzedzia/grunt.py; x, y układu domu), reszta gruntu to trawa i ziemia
const PODJAZD = [[-3.1, -0.55], [-1.2, -0.8], [3, -0.72], [6.5, -0.62], [8.8, -0.4], [9.3, 4.6], [13.5, 3.8], [17, 1], [15.5, -3], [13, -2.95], [-3, -3], [-5.6, -3.3], [-14, -4.4], [-14, -2.7], [-5, -1.5]];
function naPodjezdzie(x, y) {
  let w = false;
  for (let i = 0, j = PODJAZD.length - 1; i < PODJAZD.length; j = i++) {
    const [xi, yi] = PODJAZD[i], [xj, yj] = PODJAZD[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) w = !w;
  }
  return w;
}

// Podłoże pod stopami z materiału, na którym stoi walker
export function podloze(trafienie) {
  const m = trafienie?.object.material.name ?? '', p = trafienie?.point;
  if (/^(klepisko|st_tluczen|st_podklad)$/.test(m)) return 'klepisko';
  if (/^(podl_|chodnik|deski|drzwi_biale|orzech)/.test(m)) return 'drewno';
  if (/beton|schodek|plyt|asfalt|trelinka/.test(m) || (m === 'grunt' && naPodjezdzie(p.x, -p.z))) return 'beton';
  return 'trawa';
}

// głośność kroku, dolnoprzepust (chodnik na deskach tłumi górę), rozrzut wysokości
const KROK = { drewno: [0.50, 6000, 0.07], beton: [0.34, 9000, 0.06], klepisko: [0.42, 2600, 0.08], trawa: [0.26, 7000, 0.12] };

export class Dzwiek {
  // wewnatrz(p): czy punkt jest pod dachem; otwarcie(): 0..1, jak bardzo dom jest otwarty na dwór
  constructor(wewnatrz, otwarcie = () => 0, katalog = '../build/dzwieki') {
    Object.assign(this, { wewnatrz, otwarcie, katalog, wlaczony: localStorage.getItem('dzwiek') !== '0', krokow: 0, dziennik: [], pora: 'dzień', pogoda: 'pochmurno' });
  }

  async start() {
    if (this.ctx) { if (this.ctx.state === 'suspended') this.ctx.resume(); return; } // pad nie zawsze liczy się jako gest
    const ctx = this.ctx = new AudioContext();
    this.wyjscie = new GainNode(ctx, { gain: 0 });
    this.limiter = new DynamicsCompressorNode(ctx, { threshold: -9, ratio: 6 });
    // Kompresor 6:1 przepuszcza szczyty bliskiego grzmotu ponad 1, więc za nim stoi miękki sufit: do 0,8 bez zmian, dalej łagodnie do 0,98
    const krzywa = Float32Array.from({ length: 4097 }, (_, i) => { const x = i / 1024 - 2, a = Math.abs(x); return a <= 0.8 ? x : Math.sign(x) * (0.8 + 0.18 * Math.tanh((a - 0.8) / 0.18)); });
    this.sufit = new WaveShaperNode(ctx, { curve: krzywa }); // krzywa obejmuje ±2, stąd połowa głośności na wejściu
    this.wyjscie.connect(this.limiter).connect(new GainNode(ctx, { gain: 0.5 })).connect(this.sufit).connect(ctx.destination);
    this.dwor = new BiquadFilterNode(ctx, { type: 'lowpass', frequency: 16000 });
    this.dworGlosnosc = new GainNode(ctx, { gain: 1 });
    this.dwor.connect(this.dworGlosnosc).connect(this.wyjscie);
    this.wiatr();
    this.ustaw(this.wlaczony);

    const plik = async (n) => ctx.decodeAudioData(await fetch(`${this.katalog}/${n}.ogg`).then((r) => r.arrayBuffer()));
    const [indeks, petla, deszcz, ogien, kroki, zdarzenia] = await Promise.all([fetch(`${this.katalog}/indeks.json`).then((r) => r.json()), ...['petla', 'deszcz', 'ogien', 'kroki', 'zdarzenia'].map(plik)]);
    this.probki = {};
    for (const [bufor, spis] of [[kroki, indeks.kroki], [zdarzenia, indeks.zdarzenia]]) for (const [n, l] of Object.entries(spis)) this.probki[n] = l.map(([od, ile]) => ({ bufor, od, ile }));
    this.petle = Object.fromEntries([['ptaki', petla], ['deszcz', deszcz]].map(([n, buffer]) => {
      const z = new AudioBufferSourceNode(ctx, { buffer, loop: true }), g = new GainNode(ctx, { gain: 0 });
      z.connect(g).connect(this.dwor);
      z.start(0, los(0, buffer.duration));
      return [n, g];
    }));
    this.palenisko = { bylo: 0, glos: new GainNode(ctx, { gain: 0 }), pan: new StereoPannerNode(ctx) };
    const zar = new AudioBufferSourceNode(ctx, { buffer: ogien, loop: true });
    zar.connect(this.palenisko.glos).connect(this.palenisko.pan).connect(this.wyjscie);
    zar.start(0, los(0, ogien.duration));
    const t = ctx.currentTime; // pies po chwili, pociąg najwcześniej po paru minutach
    this.plan = { pies: t + los(40, 120), kot: t + los(90, 240), pociag: t + los(180, 600), skrzyp: 0, powiew: t + los(8, 20) };
    this.nastroj();
  }

  // Wiatr: szum brązowy w dwóch pasmach z powolnymi podmuchami
  wiatr() {
    const { ctx } = this, n = ctx.sampleRate * 8, braz = ctx.createBuffer(2, n, ctx.sampleRate);
    for (let c = 0; c < 2; c++) {
      const d = braz.getChannelData(c);
      let v = 0;
      for (let i = 0; i < n; i++) d[i] = v = v * 0.985 + (Math.random() * 2 - 1) * 0.09;
      for (let i = 0; i < 4000; i++) d[n - 4000 + i] = d[n - 4000 + i] * (1 - i / 4000) + d[i] * (i / 4000); // styk pętli
    }
    for (const [typ, f, q, poziom, okres] of [['lowpass', 260, 0.4, 0.22, 11], ['bandpass', 1500, 0.5, 0.07, 7]]) {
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
  }

  // Palenisko: moc 0..1, dal [m] od drzwiczek
  ogien(moc, dal, pan) {
    if (!this.palenisko) return;
    const t = this.ctx.currentTime, g = 2.2 * moc / (1 + (dal / 1.3) ** 2);
    if (Math.abs(g - this.palenisko.bylo) < 0.004 && (g || !this.palenisko.bylo)) return;
    this.palenisko.bylo = g;
    this.palenisko.glos.gain.setTargetAtTime(g, t, 0.12);
    this.palenisko.pan.pan.setTargetAtTime(pan, t, 0.1);
  }

  // Telewizor: film z <video> przez mały głośnik w drewnianej skrzynce, szum między programami i cichy przydźwięk sieci; dal [m]
  telewizor(video, glos, szum, dal, pan = 0) {
    if (!this.wyjscie || this.ctx.state !== 'running') return;
    const { ctx } = this, t = ctx.currentTime;
    if (!this.tv) {
      if (!glos && !szum) return;
      const n = ctx.sampleRate * 2, bufor = ctx.createBuffer(1, n, ctx.sampleRate), d = bufor.getChannelData(0);
      for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
      const tv = this.tv = { filmy: new Map(), film: new GainNode(ctx, { gain: 0 }), szum: new GainNode(ctx, { gain: 0 }), brum: new GainNode(ctx, { gain: 0 }), glosnik: new BiquadFilterNode(ctx, { type: 'highpass', frequency: 170, Q: 0.6 }), dal: new GainNode(ctx, { gain: 0 }), pan: new StereoPannerNode(ctx) };
      const z = new AudioBufferSourceNode(ctx, { buffer: bufor, loop: true }), b = new OscillatorNode(ctx, { type: 'triangle', frequency: 100 });
      z.connect(tv.szum).connect(tv.glosnik);
      b.connect(tv.brum).connect(tv.dal);
      tv.film.connect(tv.glosnik).connect(new BiquadFilterNode(ctx, { type: 'peaking', frequency: 900, Q: 0.7, gain: 5 })).connect(new BiquadFilterNode(ctx, { type: 'lowpass', frequency: 4300, Q: 0.5 })).connect(tv.dal);
      tv.dal.connect(tv.pan).connect(this.wyjscie);
      z.start();
      b.start();
    }
    const { tv } = this;
    if (video && !tv.filmy.has(video)) { // element można podłączyć tylko raz; do tej chwili grał bez dźwięku
      tv.filmy.set(video, new MediaElementAudioSourceNode(ctx, { mediaElement: video }));
      tv.filmy.get(video).connect(tv.film);
      video.muted = false;
    }
    const nowe = [0.9 * glos, 0.06 * szum, 0.012 * Math.max(glos, szum), 1 / (1 + (dal / 1.6) ** 2), pan];
    [tv.film.gain, tv.szum.gain, tv.brum.gain, tv.dal.gain, tv.pan.pan].forEach((p, i) => { if (Math.abs(nowe[i] - (tv.bylo?.[i] ?? 0)) > 0.002 || (!nowe[i] && tv.bylo?.[i])) p.setTargetAtTime(nowe[i], t, 0.05); else nowe[i] = tv.bylo?.[i] ?? 0; });
    tv.bylo = nowe;
  }

  ustaw(wlaczony) {
    this.wlaczony = wlaczony;
    localStorage.setItem('dzwiek', wlaczony ? '1' : '0');
    this.wyjscie?.gain.setTargetAtTime(wlaczony ? 0.8 : 0, this.ctx.currentTime, 0.25);
  }

  // Pora i pogoda: ptaki śpiewają najgłośniej rano, milkną nocą i w deszczu
  nastroj(pora = this.pora, pogoda = this.pogoda) {
    Object.assign(this, { pora, pogoda });
    if (!this.petle) return;
    const t = this.ctx.currentTime;
    const ptaki = { rano: 1.25, 'dzień': 1, 'wieczór': 0.7, 'złota godzina': 0.85, noc: 0 }[pora] * ({ deszcz: 0.25, burza: 0, 'mgła': 0.6 }[pogoda] ?? 1);
    this.petle.ptaki.gain.setTargetAtTime(ptaki, t, 1.5);
    this.petle.deszcz.gain.setTargetAtTime({ deszcz: 1.6, burza: 1.75 }[pogoda] ?? 0, t, 1.2);
  }

  // Jedna próbka; pasmo = dolnoprzepust [Hz], dwor = przez tłumienie ścian
  // za = opóźnienie [s], dlugosc = po ilu sekundach wyciszyć
  graj(nazwa, { glosnosc = 1, wysokosc = 1, pasmo = 0, pan = 0, dwor = false, za = 0, dlugosc = 0 } = {}) {
    if (!this.probki) return null;
    const lista = this.probki[nazwa];
    let i = Math.floor(Math.random() * lista.length);
    if (lista.length > 1 && lista[i] === this.ostatnia) i = (i + 1) % lista.length; // bez dwóch takich samych pod rząd
    const { bufor, od, ile } = this.ostatnia = lista[i], { ctx } = this;
    const z = new AudioBufferSourceNode(ctx, { buffer: bufor, playbackRate: wysokosc }), g = new GainNode(ctx, { gain: glosnosc }), p = new StereoPannerNode(ctx, { pan });
    let wezel = z;
    if (pasmo) wezel = wezel.connect(new BiquadFilterNode(ctx, { type: 'lowpass', frequency: pasmo, Q: 0.4 }));
    wezel.connect(g).connect(p).connect(dwor ? this.dwor : this.wyjscie);
    z.start(ctx.currentTime + za, od, ile);
    if (dlugosc) g.gain.setTargetAtTime(0, ctx.currentTime + za + dlugosc, 0.09);
    z.onended = () => p.disconnect();
    this.dziennik.push(nazwa);
    return ile / wysokosc;
  }

  // Grzmot po czasie, w jakim dźwięk pokona km: z bliska ostry trzask, z daleka zostaje pomruk
  grzmot(km, pan = 0) {
    return this.graj('grzmot', { glosnosc: 1.7 / (1 + (km / 2.6) ** 1.5), wysokosc: los(0.88, 1.04), pasmo: 9000 / (1 + km * km * 0.9) + 220, pan, dwor: true, za: km / 0.343 });
  }

  // Lampa naftowa: zdjęty klosz, potarta zapałka (płomień łapie po zapalka [s]) i klosz z powrotem; gaśnie dmuchnięciem w komin
  lampaNaftowa(zapala, zapalka, pan = 0) {
    if (!zapala) { this.graj('dmuch', { glosnosc: 0.5, wysokosc: los(0.92, 1.08), pan }); return; }
    this.graj('szklo', { glosnosc: 0.16, wysokosc: los(0.95, 1.05), pan });
    this.graj('zapalka', { glosnosc: 0.55, wysokosc: los(0.94, 1.06), pan, za: Math.max(0, zapalka - 0.5) });
    this.graj('szklo', { glosnosc: 0.24, wysokosc: los(0.88, 0.96), pan, za: zapalka + 0.75 });
  }

  // Skrzypienie zawiasów przez cały ruch skrzydła, na koniec zamykania stuk o futrynę; naczynia: za szybką brzęknie porcelana
  skrzydlo(typ, zamyka, czas, pan = 0, naczynia = false) {
    if (typ === 'lodowka') { // uszczelka puszcza od razu, domyka się na końcu ruchu
      this.graj(zamyka ? 'lodowka_zam' : 'lodowka_otw', { glosnosc: los(0.75, 0.95), wysokosc: los(0.9, 1), pan, za: zamyka ? Math.max(0, czas * 0.95 - 0.3) : 0 });
      return;
    }
    if (typ === 'piec') { // żeliwne drzwiczki: krótki, wysoki zgrzyt i stuk
      this.graj('zawias', { glosnosc: 0.30, wysokosc: los(1.5, 1.8), pan, dlugosc: czas * 0.8 });
      this.graj('drewno', { glosnosc: 0.24, wysokosc: los(2.3, 2.7), pan, za: zamyka ? czas * 0.93 : 0 });
      return;
    }
    if (typ === 'szafka') { // zatrzask puszcza, małe zawiasy piszczą krótko, drzwiczki stukają o ramę
      if (!zamyka) this.graj('pstryk', { glosnosc: 0.20, wysokosc: los(0.70, 0.80), pan });
      this.graj('zawias', { glosnosc: los(0.12, 0.18), wysokosc: los(1.7, 2.1), pan, dlugosc: czas * 0.75 });
      if (zamyka) this.graj('drewno', { glosnosc: 0.32, wysokosc: los(1.6, 1.9), pan, za: czas * 0.93 });
      if (naczynia) this.graj('brzek', { glosnosc: zamyka ? 0.20 : 0.10, wysokosc: los(0.92, 1.1), pan, za: zamyka ? czas * 0.94 : 0.12 });
      return;
    }
    if (typ === 'szafa') { // duże, lekkie skrzydło ze sklejki: niski jęk i pudło rezonansowe
      if (!zamyka) this.graj('pstryk', { glosnosc: 0.28, wysokosc: los(0.55, 0.62), pan });
      this.graj('zawias', { glosnosc: los(0.26, 0.34), wysokosc: los(0.80, 0.92), pan, dlugosc: czas * 0.85 });
      if (zamyka) this.graj('drewno', { glosnosc: 0.50, wysokosc: los(0.95, 1.05), pan, za: czas * 0.93 });
      return;
    }
    const okno = typ === 'okno';
    this.graj(okno ? 'zawias' : 'drzwi', { glosnosc: okno ? los(0.26, 0.34) : los(0.34, 0.44), wysokosc: okno ? los(1.12, 1.35) : los(0.9, 1.08), pan, dlugosc: czas + 0.1 });
    if (zamyka) this.graj('drewno', { glosnosc: okno ? 0.22 : 0.5, wysokosc: okno ? 1.9 : 0.75, pan, za: czas * 0.93 });
  }

  // walker: faza chodu i trafiona podłoga (web/walk.js)
  update(p, walker) {
    if (!this.ctx) return;
    const t = this.ctx.currentTime, w = this.wewnatrz(p), otw = w ? this.otwarcie(p) : 1, stan = w ? 1 + otw : 0;
    if (stan !== this.stan) {
      this.dwor.frequency.setTargetAtTime(w ? 900 + 5000 * otw : 16000, t, 0.35);
      this.dworGlosnosc.gain.setTargetAtTime(w ? 0.30 + 0.45 * otw : 1, t, 0.35);
      this.stan = stan;
    }
    if (!this.probki) return;
    const kroki = Math.floor(walker.phase / Math.PI);
    if (kroki !== this.krokow) {
      this.krokow = kroki;
      const pod = podloze(walker.ground), [glosnosc, pasmo, rozrzut] = KROK[pod], dywan = walker.ground?.object.material.name === 'chodnik';
      this.podloze = pod;
      this.graj(pod, { glosnosc: glosnosc * los(0.75, 1) * (dywan ? 0.55 : 1) * ({ run: 1.3, crouch: 0.45 }[walker.gait] ?? 1), wysokosc: los(1 - rozrzut, 1 + rozrzut), pasmo: dywan ? 1100 : pasmo, pan: kroki & 1 ? 0.07 : -0.07 });
      if (pod === 'drewno' && t > this.plan.skrzyp && Math.random() < 0.12) {
        this.graj('skrzyp', { glosnosc: los(0.05, 0.14), wysokosc: los(0.8, 1.15), pan: los(-0.2, 0.2) });
        this.plan.skrzyp = t + 4;
      }
    }
    // Wiatr porusza otwartym oknem: skrzypnięcie i lekki ruch skrzydła
    if (t > this.plan.powiew) {
      this.plan.powiew = t + 9 + wykladniczo(16);
      const o = this.powiew?.();
      if (o) this.graj('zawias', { glosnosc: 0.16 * o.sila * o.blisko, wysokosc: los(0.95, 1.3), pan: o.pan, pasmo: 3500 + 5000 * o.blisko, dlugosc: 2.2 });
    }
    // Rzadkie odgłosy okolicy, z losowego kierunku i z daleka
    if (t > this.plan.pies) {
      this.graj('pies', { glosnosc: los(0.05, 0.13), wysokosc: los(0.92, 1.05), pasmo: los(1300, 2600), pan: los(-0.8, 0.8), dwor: true });
      this.plan.pies = t + (Math.random() < 0.35 ? los(3, 7) : 100 + wykladniczo(200)); // czasem odszczeka drugi raz
    }
    if (t > this.plan.kot) {
      this.graj('kot', { glosnosc: los(0.05, 0.12), wysokosc: los(0.93, 1.07), pasmo: 4000, pan: los(-0.7, 0.7), dwor: true });
      this.plan.kot = t + 240 + wykladniczo(300);
    }
    if (t > this.plan.pociag) {
      this.graj('pociag', { glosnosc: los(0.14, 0.22), wysokosc: los(0.94, 1.02), pasmo: 700, pan: los(-0.5, 0.5), dwor: true });
      this.plan.pociag = t + 900 + wykladniczo(900); // słabo uczęszczana linia: średnio co pół godziny
    }
  }
}
