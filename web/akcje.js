// Ruchome skrzydła drzwi i okien (build/dom/ruch.json) oraz włączniki: celownik na środku ekranu, klawisz E.
import * as THREE from 'three';

const NAZWA = { okno: ['otwórz okno', 'zamknij okno'], drzwi: ['otwórz drzwi', 'zamknij drzwi'], lodowka: ['otwórz lodówkę', 'zamknij lodówkę'], piec: ['rozpal ogień w piecu', 'zgaś ogień'], szafka: ['otwórz szafkę', 'zamknij szafkę'], szafa: ['otwórz szafę', 'zamknij szafę'] };
export const CZAS_RUCHU = { okno: 1.6, drzwi: 1.9, lodowka: 1.1, piec: 1.0, szafka: 0.9, szafa: 1.5 }, CZAS_PODMUCHU = 2.6; // sekundy, dopasowane do skrzypnięć
// O ile [rad] można chybić, z odległości ramienia i dalej
const LUZ = { okno: 0.35, drzwi: 0.45, lodowka: 0.4, piec: 0.4, szafka: 0.2, szafa: 0.3 };
const PION = new THREE.Vector3(0, 1, 0);
// Włączniki na ścianach (wnetrze.py): izba, której żarówkę zapala, i miejsce w osiach three
export const WLACZNIKI = [['kuchnia', new THREE.Vector3(4.42, 1.56, -1.02)], ['pokoj', new THREE.Vector3(1.27, 1.56, -3.04)]];

export class Skrzydla {
  // spis: ruch.json; siatki: siatki ruch_<nazwa>_<materiał> (nazwa w extras prymitywu) z geometrią w układzie świata w pozie z bake'u
  constructor(spis, root) {
    this.lista = spis.map((r) => {
      const grupa = new THREE.Group();
      grupa.matrixAutoUpdate = false;
      root.add(grupa);
      return { ...r, grupa, os: new THREE.Vector3(...r.os), t: 0, cel: 0, obrot: new THREE.Matrix3(), poza: { value: 0 }, podmuch: 1, sila: 0, miejsce: { value: new THREE.Vector3(...r.srodek) }, siatki: [] };
    });
    const siatki = [];
    root.traverse((o) => { if (o.isMesh && o.geometry.userData.nazwa?.startsWith('ruch_')) siatki.push(o); });
    // Wnętrza (lodówka, kredens, szafa) stoją w miejscu: widać je dopiero po uchyleniu któregoś ze skrzydeł, a światła wpada tyle, ile jest otwarte
    this.wneki = [...new Set(this.lista.map((x) => x.wneka ?? x.nazwa))].map((nazwa) => ({ nazwa, skrzydla: this.lista.filter((x) => (x.wneka ?? x.nazwa) === nazwa), siatki: [], poza: { value: 0 } }));
    root.traverse((o) => {
      if (!o.isMesh || !o.geometry.userData.nazwa?.startsWith('wneka_')) return;
      const w = this.wneki.find((x) => o.geometry.userData.nazwa.startsWith(`wneka_${x.nazwa}_`));
      w.siatki.push(o);
      o.userData.wneka = w;
      o.visible = false;
    });
    this.wneki = this.wneki.filter((w) => w.siatki.length);
    for (const o of siatki) {
      const s = this.lista.find((x) => o.geometry.userData.nazwa.startsWith(`ruch_${x.nazwa}_`));
      if (!s) continue;
      s.grupa.add(o);
      s.siatki.push(o);
      o.userData.skrzydlo = s;
    }
  }

  // Stan z nagrania, gdy różni się od pozy z bake'u (środkowe drzwi szafy)
  naStart() { for (const s of this.lista) if (s.start && !s.cel) this.przelacz(s, true); }

  // Poza z bake'u nie zawsze znaczy „zamknięte”: okna i lodówka wypalone zamknięte, drzwi otwarte
  otwarte(s) { return s.typ === 'drzwi' ? s.cel === 0 : s.cel === 1; }

  przelacz(s, natychmiast = false) {
    const cel = s.cel ? 0 : 1;
    for (const x of this.lista) if (x === s || (s.para && x.para === s.para)) { x.cel = cel; if (natychmiast) x.t = cel; }
    if (natychmiast) this.update(0, true);
  }

  update(dt, wymus = false) {
    let ruch = false;
    for (const s of this.lista) {
      if (s.t === s.cel && s.podmuch === 1 && !wymus) continue;
      s.t = THREE.MathUtils.clamp(s.t + Math.sign(s.cel - s.t) * dt / CZAS_RUCHU[s.typ], 0, 1);
      s.podmuch = Math.min(1, s.podmuch + dt / CZAS_PODMUCHU);
      if (Math.abs(s.t - s.cel) < 1e-3) s.t = s.cel;
      const wychylenie = 0.09 * s.sila * Math.sin(Math.PI * s.podmuch) ** 2; // wiatr przymyka skrzydło i puszcza
      const m = s.grupa.matrix.copy(this.macierz(s, THREE.MathUtils.smootherstep(s.t, 0, 1) - wychylenie));
      s.obrot.setFromMatrix4(m);
      s.poza.value = s.t;
      s.miejsce.value.set(...s.srodek).applyMatrix4(m);
      s.grupa.updateMatrixWorld(true);
      ruch = true;
    }
    if (ruch) for (const w of this.wneki) {
      w.poza.value = w.skrzydla.reduce((a, s) => a + THREE.MathUtils.smoothstep(s.t, 0, 0.7), 0) / w.skrzydla.length;
      for (const o of w.siatki) o.visible = w.poza.value > 0;
    }
    return ruch;
  }

  // Obrót wokół zawiasów o ułamek u pełnego kąta
  macierz(s, u) {
    const m = new THREE.Matrix4().makeRotationAxis(PION, THREE.MathUtils.degToRad(s.kat) * u), c = s.os.clone().applyMatrix4(m);
    return m.setPosition(s.os.x - c.x, 0, s.os.z - c.z);
  }

  // Wiatr rusza otwartym oknem (kąt liczony od pozy z bake'u, więc drzwi zostają w spokoju)
  powiew(s, sila = 1) { if (s.podmuch === 1 && s.t === 1) Object.assign(s, { podmuch: 0, sila }); }

  poz(nazwa) { return this.lista.find((s) => s.nazwa === nazwa); }
}

export class Celownik {
  // rzeczy: [{ nazwa, pudlo, opis }] stojące w miejscu (telewizor)
  constructor(camera, skrzydla, przeszkody, swiatlo, rzeczy = [], zasieg = 2.3) {
    Object.assign(this, { camera, skrzydla, swiatlo, rzeczy, zasieg, promien: new THREE.Raycaster(), cel: null });
    this.przeszkody = przeszkody.filter((x) => !x.userData.skrzydlo);
    this.promien.firstHitOnly = true;
    // Cel to skrzydło w bieżącej pozie i otwór, który zamyka (para okna to jeden otwór): po otwarciu drzwi patrzy się w otwór.
    // Pudła liczone w pozie zamkniętej, bo wtedy skrzydło leży wzdłuż osi; drzwi są wypalone otwarte.
    const pary = new Map(), p = new THREE.Vector3();
    for (const s of skrzydla.lista) {
      const zamk = s.typ === 'drzwi' ? skrzydla.macierz(s, 1) : new THREE.Matrix4(), b = new THREE.Box3();
      for (const { geometry: { attributes: { position: a } } } of s.siatki) for (let i = 0; i < a.count; i++) b.expandByPoint(p.fromBufferAttribute(a, i).applyMatrix4(zamk));
      Object.assign(s, { pudlo: b.clone(), odZamk: zamk.invert() });
      const k = s.para ?? s.nazwa;
      pary.set(k, pary.get(k)?.union(b) ?? b);
      s.otwor = pary.get(k);
    }
  }

  // Kąt [rad] między promieniem a najbliższym mu punktem pudła i ten punkt; poza: macierz pudła (brak = stoi w miejscu)
  doPudla(o, k, b, poza) {
    const odwr = poza?.clone().invert();
    const p = odwr ? o.clone().applyMatrix4(odwr) : o, w = odwr ? k.clone().transformDirection(odwr) : k, q = new THREE.Vector3(), r = new THREE.Vector3();
    const wprost = new THREE.Ray(p, w).intersectBox(b, r);
    if (wprost) return { kat: 0, dl: r.distanceTo(p), punkt: poza ? r.applyMatrix4(poza) : r };
    let naj = { kat: 9 };
    for (let i = 0, t = b.distanceToPoint(p); i < 12; i++, t += this.zasieg / 12) { // punkt promienia, najbliższy mu punkt pudła
      b.clampPoint(r.copy(p).addScaledVector(w, t), q);
      const d = q.clone().sub(p), dl = d.length(), kat = dl < 0.05 ? 0 : d.angleTo(w);
      if (kat < naj.kat) naj = { kat, dl, punkt: poza ? q.clone().applyMatrix4(poza) : q.clone() };
    }
    return naj;
  }

  zasloniete(o, cel, zapas) {
    const d = cel.clone().sub(o), dl = d.length();
    if (dl < 0.25) return false;
    this.promien.set(o, d.divideScalar(dl));
    this.promien.far = dl - zapas;
    return !!this.promien.intersectObjects(this.przeszkody, false)[0];
  }

  // Jeden cel, najlepiej pasujący do patrzenia: { izba | skrzydlo | rzecz, dl, opis } albo null. To, w co się celuje wprost, zawsze wygrywa;
  // dopiero gdy niczego takiego nie ma, liczy się najmniejsze odchylenie od środka ekranu (z bliska dużo, z daleka mało).
  sprawdz() {
    const o = this.camera.getWorldPosition(new THREE.Vector3()), k = this.camera.getWorldDirection(new THREE.Vector3());
    const cele = [];
    for (const [izba, p] of WLACZNIKI) {
      const d = p.clone().sub(o), dl = d.length(), kat = d.angleTo(k);
      if (dl < this.zasieg) cele.push({ izba, dl, punkt: p, ocena: kat < Math.atan(0.13 / dl) ? -1 : kat, luz: Math.atan(0.32 / dl) });
    }
    this.promien.set(o, k);
    this.promien.far = this.zasieg;
    const wprost = this.promien.intersectObjects(this.skrzydla.lista.flatMap((x) => x.siatki), false)[0];
    if (wprost) cele.push({ skrzydlo: wprost.object.userData.skrzydlo, dl: wprost.distance, punkt: wprost.point, ocena: -0.5, luz: 0 });
    for (const s of this.skrzydla.lista) {
      for (const q of [this.doPudla(o, k, s.pudlo, s.grupa.matrix.clone().multiply(s.odZamk)), this.doPudla(o, k, s.otwor)])
        if (q.dl < this.zasieg) cele.push({ skrzydlo: s, dl: q.dl, punkt: q.punkt, ocena: q.kat + 0.02 * q.dl, luz: LUZ[s.typ] });
    }
    for (const rzecz of this.rzeczy) {
      const q = this.doPudla(o, k, rzecz.pudlo);
      if (q.dl < this.zasieg) cele.push({ rzecz, dl: q.dl, punkt: q.punkt, ocena: q.kat ? q.kat + 0.02 * q.dl : -0.4, luz: 0.25 });
    }
    cele.sort((a, b) => a.ocena - b.ocena);
    const naj = cele.find((c) => (c.ocena < 0 || c.ocena < c.luz) && !this.zasloniete(o, c.punkt, 0.12)); // przez ścianę się nie da
    if (!naj) return this.cel = null;
    const { izba, skrzydlo, rzecz, dl } = naj;
    const opis = rzecz ? rzecz.opis : izba ? (this.swiatlo.lampy.has(izba) ? 'zgaś światło' : 'zapal światło') : NAZWA[skrzydlo.typ][this.skrzydla.otwarte(skrzydlo) ? 1 : 0];
    return this.cel = { izba, skrzydlo, rzecz, dl, opis };
  }
}
