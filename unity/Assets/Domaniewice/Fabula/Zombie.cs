using System.Collections.Generic;
using UnityEngine;
using Random = UnityEngine.Random;

namespace Domaniewice
{
    /// <summary>
    /// Jeden z tych, którzy chcą wejść. Wszyscy mają tę samą twarz. Łopata przewraca go na chwilę, krzyż pali na dobre.
    /// Ruch postaci w klipach jest w miejscu, przesuwa ją ten kod.
    /// </summary>
    public class Zombie : IWrog
    {
        public enum Stan { Nic, Wylazi, Idzie, Wali, Atak, Trafiony, Pada, Lezy, Wstaje, Okno, Plonie, Stoi, Wchodzi, Wpada }
        const float ZASIEG = 1.05f, PROMIEN = 0.24f;
        static readonly int ZAR = Shader.PropertyToID("_Zar"), TRAFIENIE = Shader.PropertyToID("_Trafienie");

        readonly Szturm sz;
        readonly GameObject g;
        readonly Animation an;
        readonly CharacterController cc;
        readonly Renderer[] siatki;
        readonly Material[] mat; // ciało i włosy
        readonly List<Droga.Krok> kroki = new();
        public Stan stan { get; private set; }
        public Vector3 Miejsce => g.transform.position;
        public Vector3 Piers => Miejsce + Vector3.up * (stan is Stan.Lezy or Stan.Pada ? 0.25f : 1.25f);
        public Vector3 Glowa => glowa ? glowa.position : Miejsce + Vector3.up * 1.7f;
        public bool Zyje => stan != Stan.Nic && stan != Stan.Plonie;
        public bool Napastnik => Zyje && stan is not (Stan.Stoi or Stan.Wchodzi);
        /// <summary>Przejście, przy którym stoi</summary>
        public Przejscie przy { get; private set; }

        readonly Transform glowa;
        float t, hp, zar, przypieka, blysk, nowaDroga, jek, stoi, lezyDo, predkosc, fazaWalenia, spadek;
        Vector3 cel, od, dokad, byl, odrzut;
        string chod;
        bool trafil, duch, naBrzuchu, barkiem;
        int siatka = -1;
        public readonly Dictionary<Przejscie, float> upodobanie = new();

        public Zombie(Szturm sz, GameObject wzor, Transform rodzic)
        {
            this.sz = sz;
            g = Object.Instantiate(wzor, rodzic);
            g.name = "Zombie";
            foreach (var x in g.GetComponentsInChildren<Transform>(true)) { x.gameObject.layer = Skrzydla.POSTACIE; if (x.name.ToLowerInvariant().EndsWith("head")) glowa = x; }
            an = g.GetComponentInChildren<Animation>(true);
            siatki = g.GetComponentsInChildren<Renderer>(true);
            mat = System.Array.ConvertAll(siatki[0].sharedMaterials, m => new Material(m));
            siatki[0].sharedMaterials = mat;
            cc = g.AddComponent<CharacterController>();
            (cc.radius, cc.height, cc.center, cc.stepOffset, cc.slopeLimit, cc.skinWidth) = (PROMIEN, 1.6f, new Vector3(0, 0.85f, 0), 0.38f, 60, 0.03f);
            cc.excludeLayers = ~(1 | 1 << Skrzydla.POSTACIE);
            foreach (var p in sz.przejscia) upodobanie[p] = 0;
            Zniknij();
        }

        public void Zwolnij() { Object.Destroy(g); foreach (var m in mat) Object.Destroy(m); }

        public void Zniknij() { stan = Stan.Nic; cc.enabled = false; g.SetActive(false); przy = null; }

        /// <summary>Gęstość siatki z odległości; wbudowany dobór nie widzi rozmiaru skórowanej postaci i zawsze bierze najgęstszą</summary>
        void Siatka(float odleglosc)
        {
            float l = Mathf.Clamp(1.4f * Mathf.Log(Mathf.Max(odleglosc, 0.1f) / 1.5f, 2), 0, 3);
            if (Mathf.Abs(l - siatka) > 0.7f) siatki[0].forceMeshLod = (short)(siatka = Mathf.RoundToInt(l)); // zapas, żeby na granicy nie przeskakiwała tam i z powrotem
        }

        void Ustaw(int pole, float ile) { foreach (var m in mat) m.SetFloat(pole, ile); }

        void Graj(string klip, float przejscie = 0.22f, float tempo = 1)
        {
            var s = an[klip];
            if (!s) return;
            s.speed = tempo;
            if (!an.IsPlaying(klip)) { if (przejscie <= 0) { an.Stop(); s.time = 0; an.Play(klip); } else an.CrossFade(klip, przejscie); }
        }
        void OdNowa(string klip, float przejscie = 0.12f, float tempo = 1) { var s = an[klip]; if (!s) return; s.time = 0; s.speed = tempo; if (an.IsPlaying(klip)) an.Rewind(klip); an.CrossFade(klip, przejscie); }
        float Dlugosc(string klip) => an[klip] ? an[klip].length : 1;

        void Pojaw(Vector3 p, Vector3 kierunek)
        {
            g.SetActive(true);
            g.transform.SetPositionAndRotation(p, Quaternion.LookRotation(Droga.Plasko(kierunek)));
            (hp, zar, przypieka, blysk, t, stoi, spadek, duch, odrzut, nowaDroga, przy) = (100, 0, 0, 0, 0, 0, 0, false, Vector3.zero, 0, null);
            jek = Random.Range(0.5f, 4);
            foreach (var x in sz.przejscia) upodobanie[x] = Random.Range(0f, 15);
            bool wolny = Random.value < 0.35f;
            (chod, predkosc) = wolny ? ("chod2", 0.74f) : ("chod1", 1.05f);
            Ustaw(ZAR, 0);
        }

        /// <summary>Wychodzi z rozdarcia</summary>
        public void Wylaz(Vector3 brzeg, Vector3 dokad)
        {
            Pojaw(brzeg - dokad * 0.44f, dokad);
            (stan, od, this.dokad) = (Stan.Wylazi, g.transform.position, dokad);
            Graj("wylazi", 0);
        }

        /// <summary>Stoi i patrzy (za płotem, w zakończeniu)</summary>
        public void Postaw(Vector3 p, Vector3 naCo) { Pojaw(p, naCo - p); NaZiemi(1); stan = Stan.Stoi; Graj("stoi_spokojnie", 0); }
        /// <summary>Spokojnie idzie w to miejsce</summary>
        public void Wejdz(Vector3 dokad) { if (!Zyje) return; (stan, cel, chod, predkosc) = (Stan.Wchodzi, dokad, "chod1", 0.95f); cc.enabled = false; }
        public void Uspokoj() { if (Zyje) { stan = Stan.Stoi; cc.enabled = false; Graj("stoi_spokojnie", 1.2f); } }

        /// <summary>Kto stał, rusza na gracza</summary>
        public void Napadnij() => Idz();

        void Idz() { stan = Stan.Idzie; cc.enabled = true; (nowaDroga, stoi, przy, byl) = (0, 0, null, g.transform.position); }

        /// <summary>Cios łopatą; true, gdy się przewrócił</summary>
        public bool Trafiony(float ile, Vector3 kierunek)
        {
            if (!Napastnik || stan == Stan.Wylazi && t < 1.6f) return false;
            blysk = 1;
            sz.czastki.Cios(Piers, kierunek);
            sz.dom.dzwiek.Odtworz("lopata_cialo", Piers, 1.1f, Random.Range(0.92f, 1.08f), 5);
            if (stan is Stan.Lezy or Stan.Pada) { lezyDo += 1.5f; return false; }
            hp -= ile;
            odrzut = Droga.Plasko(kierunek) * 2.4f;
            przy = null;
            if (hp > 0) { (stan, t) = (Stan.Trafiony, 0); OdNowa(ZTrafien(kierunek), 0.06f); return false; }
            // Najczęściej leci tam, gdzie pchnął go cios; czasem nogi się pod nim łamią i pada na twarz
            naBrzuchu = Random.value < 0.35f || Vector3.Dot(g.transform.forward, kierunek) > 0.3f;
            (stan, t, od, lezyDo) = (Stan.Pada, 0, g.transform.position, Random.Range(17f, 25));
            cc.enabled = false;
            var k = GdziePasc(Droga.Plasko(naBrzuchu ? g.transform.forward : kierunek).normalized);
            g.transform.rotation = Quaternion.LookRotation(naBrzuchu ? k : -k);
            OdNowa(naBrzuchu ? "pada_przod" : "pada", 0.08f);
            sz.dom.dzwiek.Odtworz("wrzask", Piers, 0.7f, 0.9f, 5);
            sz.dom.dzwiek.Odtworz("pada_cialo", Miejsce, 1, 1, 5, 0.75f);
            return true;
        }

        /// <summary>Klip trafienia: z boku, gdy cios szedł w poprzek, inaczej w głowę albo w brzuch</summary>
        string ZTrafien(Vector3 kierunek)
        {
            float bok = Vector3.Dot(g.transform.right, Droga.Plasko(kierunek).normalized);
            if (Mathf.Abs(bok) < 0.35f && Random.value < 0.3f) bok = Random.value < 0.5f ? -1 : 1;
            return bok > 0.35f ? "trafiony_p" : bok < -0.35f ? "trafiony_l" : Random.value < 0.5f ? "trafiony" : "trafiony_brzuch";
        }

        /// <summary>Leżący ma blisko dwa metry: pada tam, gdzie nie przejdzie przez ścianę ani drzwi, najchętniej w stronę ciosu</summary>
        Vector3 GdziePasc(Vector3 k)
        {
            var naj = k; float daleko = 0;
            foreach (float kat in new[] { 0f, 30, -30, 60, -60, 95, -95, 135, -135, 180 })
            {
                var d = Quaternion.Euler(0, kat, 0) * k;
                float ile = Physics.SphereCast(Miejsce + Vector3.up * 0.45f, 0.15f, d, out var h, 2, 1 | 1 << Skrzydla.RUCHOME) ? h.distance : 2;
                if (ile >= 2) return d;
                if (ile > daleko) (naj, daleko) = (d, ile);
            }
            return naj;
        }

        /// <summary>Światło krzyża; cofa, a po chwili zapala</summary>
        public void Swiec(float dt, Vector3 skad)
        {
            if (!Napastnik) return;
            przypieka += dt * (stan is Stan.Lezy or Stan.Pada ? 2.2f : 1);
            if (Random.value < dt * 26) sz.czastki.Iskry(Piers, new(0.25f, 0.6f, 0.25f), Vector3.up * 0.8f, 1);
            if (stan is Stan.Idzie or Stan.Wali or Stan.Atak) { odrzut = Vector3.Lerp(odrzut, Droga.Plasko(Miejsce - skad).normalized * 0.75f, dt * 8); przy = null; stan = Stan.Idzie; }
            if (przypieka > 1.35f) Spal();
        }
        /// <summary>Jak jasno płonie, 0..1</summary>
        public float Plomien => stan == Stan.Plonie ? Mathf.Clamp01(t * 3) * Mathf.Clamp01((2.3f - t) * 1.2f) : 0;
        public bool Przypiekany => przypieka > 0.05f;

        public void Spal()
        {
            if (!Zyje) return;
            (stan, t, przy) = (Stan.Plonie, 0, null);
            cc.enabled = false;
            Graj("plonie", 0.15f);
            sz.dom.dzwiek.Odtworz("krzyz_zapal", Piers, 1, 1, 5);
            sz.dom.dzwiek.Odtworz("wrzask", Piers, 1, Random.Range(0.8f, 1.1f), 7);
            sz.spalonych++;
        }

        void Obroc(Vector3 dokad, float dt, float tempo = 5)
        {
            dokad = Droga.Plasko(dokad);
            if (dokad.sqrMagnitude > 1e-4f) g.transform.rotation = Quaternion.Slerp(g.transform.rotation, Quaternion.LookRotation(dokad), 1 - Mathf.Exp(-dt * tempo));
        }

        /// <summary>Stopy na tym, po czym się chodzi. Szuka od dołu, więc nikt nie wejdzie na dach, auto ani na mebel, przez który akurat przenika</summary>
        void NaZiemi(float jak = 0.3f) { var p = g.transform.position; p.y = Mathf.Lerp(p.y, Swiat.Ziemia(Swiat.Plasko(p)).y, jak); g.transform.position = p; }

        void Przesun(Vector3 v, float dt)
        {
            if (duch || !cc.enabled) { g.transform.position += v * dt; NaZiemi(); return; }
            spadek = cc.isGrounded ? -1 : spadek - 9.8f * dt;
            cc.Move((v + Vector3.up * spadek) * dt);
            if (g.transform.position.y > Swiat.Ziemia(Swiat.Plasko(g.transform.position)).y + 0.3f) { duch = true; stoi = -0.8f; } // wdrapał się na coś: schodzi, przenikając przez to
        }

        static float Klucze(float[] k, float t) { for (int i = 2; i < k.Length; i += 2) if (t <= k[i]) return Mathf.Lerp(k[i - 1], k[i + 1], (t - k[i - 2]) / (k[i] - k[i - 2])); return k[^1]; }
        static readonly float[] WYLAZI = { 0, 0, 0.8f, 0.057f, 1.7f, 0.333f, 2.6f, 0.722f, 3.4f, 0.78f }, OKNO = { 0, 0, 0.5f, 0.189f, 1.1f, 0.752f, 1.7f, 1.13f, 2.2f, 1.2f }, OKNO2 = { 0, 0, 0.35f, 0.06f, 0.75f, 0.20f, 1.15f, 0.44f, 1.55f, 0.72f, 1.95f, 1.05f, 2.25f, 1.22f, 2.6f, 1.25f };

        public void Krok(float dt)
        {
            if (stan == Stan.Nic) return;
            t += dt;
            blysk = Mathf.Max(0, blysk - dt * 5);
            przypieka = Mathf.Max(0, przypieka - dt * 0.35f);
            Ustaw(TRAFIENIE, blysk);
            if (stan != Stan.Plonie) Ustaw(ZAR, 0.16f * Mathf.Clamp01(przypieka / 1.35f));
            odrzut = Vector3.MoveTowards(odrzut, Vector3.zero, dt * 4.5f);
            var gracz = sz.gracz.transform.position;
            float dal = Droga.Plasko(gracz - Miejsce).magnitude;
            Siatka((sz.gracz.transform.position + Vector3.up * 1.5f - Piers).magnitude);
            if ((jek -= dt) < 0 && Napastnik && stan != Stan.Lezy)
            {
                jek = Random.Range(3.5f, 9);
                sz.Jek(this, dal);
            }
            switch (stan)
            {
                case Stan.Wylazi:
                    g.transform.position = od + dokad * Klucze(WYLAZI, t);
                    if (t > Dlugosc("wylazi")) Idz();
                    break;
                case Stan.Okno:
                    // Klip przewiduje parapet 0,55 m przed postacią; reszta drogi to zejście w głąb izby
                    if (naBrzuchu)
                    {
                        // Przewala się przez parapet głową w dół i ląduje na brzuchu
                        g.transform.position = Vector3.Lerp(od, dokad, Klucze(OKNO2, t) / 1.25f) + Vector3.up * ((t < 1.4f ? Mathf.Lerp(od.y, 0.04f, t / 0.7f) : Mathf.Lerp(0.04f, dokad.y, (t - 1.4f) / 0.8f)) - Mathf.Lerp(od.y, dokad.y, Klucze(OKNO2, t) / 1.25f));
                        Obroc(dokad - od, dt, 12);
                        if (!trafil && t > 2.0f) { trafil = true; sz.dom.dzwiek.Odtworz("pada_cialo", Miejsce, 1, 1, 6); sz.czastki.Pyl(Miejsce + Vector3.up * 0.1f, new(0.6f, 0.1f, 0.6f), Vector3.up, 1.5f); }
                        if (t > Dlugosc("przez_okno2")) (stan, t, lezyDo, hp) = (Stan.Lezy, 0, Random.Range(0.1f, 0.6f), hp);
                        break;
                    }
                    float o = Klucze(OKNO, t), k = Mathf.Clamp01(t / 2.2f);
                    var q = Vector3.Lerp(od, dokad, Mathf.Clamp01(o / 1.2f));
                    q.y = t < 1.2f ? Mathf.Lerp(od.y, 0.04f, Mathf.Clamp01(t / 0.45f)) : Mathf.Lerp(0.04f, dokad.y, Mathf.Clamp01((t - 1.2f) / 0.7f)); // parapet jest 0,84 m nad podłogą domu
                    g.transform.position = q;
                    Obroc(dokad - od, dt, 12);
                    if (k >= 1) { Idz(); duch = true; stoi = -1.2f; } // pod oknem stoją meble
                    break;
                case Stan.Trafiony:
                    Przesun(odrzut, dt);
                    if (t > 0.65f) Idz();
                    break;
                case Stan.Pada:
                    g.transform.position = od + g.transform.rotation * new Vector3(0, 0, (naBrzuchu ? 0.977f : -0.887f) * Mathf.SmoothStep(0, 1, (t - (naBrzuchu ? 0.7f : 0.45f)) / 0.8f)); NaZiemi();
                    if (t > Dlugosc(naBrzuchu ? "pada_przod" : "pada")) (stan, t) = (Stan.Lezy, 0);
                    break;
                case Stan.Lezy:
                    if (t > lezyDo) { (stan, t, od, hp) = (Stan.Wstaje, 0, g.transform.position, Mathf.Clamp(hp, 60, 100)); OdNowa(naBrzuchu ? "wstaje_brzuch" : "wstaje", 0.1f); sz.dom.dzwiek.Odtworz("warkot", Miejsce, 0.9f, 0.9f, 4); }
                    break;
                case Stan.Wstaje:
                    g.transform.position = od + g.transform.rotation * new Vector3(0, 0, (naBrzuchu ? -0.267f : 0.659f) * Mathf.SmoothStep(0, 1, (t - 0.7f) / 1.9f)); NaZiemi();
                    if (t > Dlugosc(naBrzuchu ? "wstaje_brzuch" : "wstaje")) { Idz(); naBrzuchu = false; }
                    break;
                case Stan.Plonie:
                    float z = Mathf.Clamp01((t - 0.25f) / 1.9f);
                    Ustaw(ZAR, 0.16f + 0.84f * z);
                    if (Random.value < dt * 60) sz.czastki.Iskry(Miejsce + Vector3.up * 1.0f, new(0.3f, 0.8f, 0.3f), Vector3.up * 1.6f, 2, 1.3f);
                    if (z >= 1) { sz.czastki.Popiol(Miejsce + Vector3.up * 0.8f); Zniknij(); }
                    break;
                case Stan.Atak:
                    Obroc(gracz - Miejsce, dt);
                    if (!trafil && t > 0.48f) { trafil = true; if (dal < ZASIEG + 0.25f && sz.Widzi(Piers)) sz.trafil(this); }
                    if (t > 1.0f) Idz();
                    break;
                case Stan.Wali:
                    if (przy == null) { Idz(); break; }
                    if (!przy.Zamkniete) { if (przy.okno) Idz(); else (stan, t, od) = (Stan.Wpada, 0, g.transform.position); break; }
                    Obroc(cel - Miejsce, dt);
                    if (barkiem)
                    {
                        float f = t / 1.4f; // jedno uderzenie na pętlę, za to całym ciałem
                        if (Mathf.Floor(f - 0.5f) != Mathf.Floor(fazaWalenia - 0.5f)) { sz.Uderza(this, przy); if (przy != null) sz.Uderza(this, przy); }
                        fazaWalenia = f;
                        break;
                    }
                    float faza = t / 1.2f;
                    // uderzenia w 0,08 i 0,58 pętli
                    if (Mathf.Floor(faza - 0.08f) != Mathf.Floor(fazaWalenia - 0.08f) || Mathf.Floor(faza - 0.58f) != Mathf.Floor(fazaWalenia - 0.58f))
                        sz.Uderza(this, przy);
                    fazaWalenia = faza;
                    break;
                case Stan.Wpada:
                    // Skrzydło puściło pod ciężarem: siłą rozpędu leci w głąb, zgięty wpół
                    if (t <= dt) { OdNowa("trafiony_brzuch", 0.1f); }
                    Przesun(g.transform.forward * (2.1f * Mathf.Clamp01(1 - t / 0.62f)), dt);
                    if (t > 0.72f) Idz();
                    break;
                case Stan.Stoi: break;
                case Stan.Wchodzi:
                {
                    var d = Droga.Plasko(cel - Miejsce);
                    if (d.magnitude < 0.25f) { stan = Stan.Stoi; Graj("stoi_spokojnie", 0.6f); break; }
                    Graj(chod, 0.4f, 0.9f); Obroc(d, dt, 3); g.transform.position += d.normalized * (predkosc * dt); NaZiemi();
                    break;
                }
                case Stan.Idzie: Chodz(dt, gracz, dal); break;
            }
        }

        void Chodz(float dt, Vector3 gracz, float dal)
        {
            bool cofa = przypieka > 0.05f && odrzut.sqrMagnitude > 0.05f;
            if (cofa) { Graj("idle", 0.2f); Obroc(gracz - Miejsce, dt); Przesun(odrzut, dt); return; }
            bool widzi = Droga.Strefa(gracz) == Droga.Strefa(Miejsce) && sz.Widzi(Piers);
            if (widzi && dal < ZASIEG && Mathf.Abs(gracz.y - Miejsce.y) < 1.2f && sz.MozeAtakowac(this))
            {
                (stan, t, trafil) = (Stan.Atak, 0, false);
                OdNowa("atak", 0.1f);
                sz.dom.dzwiek.Odtworz("warkot", Piers, 1, Random.Range(0.9f, 1.15f), 4);
                return;
            }
            if ((nowaDroga -= dt) < 0)
            {
                nowaDroga = Random.Range(0.5f, 0.9f);
                if (!sz.droga.Znajdz(Miejsce, gracz, kroki, x => (x.Zamkniete ? 5 + (x.okno ? 0.009f : 0.014f) * (x.hp * x.odpornosc + x.deska * x.deski) : 0) + (x.okno ? 2 : 0) + upodobanie[x] + 2.6f * sz.IluPrzy(x, this))) { Graj("idle"); return; }
            }
            if (kroki.Count == 0) return;
            var krok = kroki[0];
            if (krok.przejscie is { } p)
            {
                if (p.Zamkniete)
                {
                    barkiem = !p.okno && Random.value < 0.4f;
                    (stan, przy, cel, t, fazaWalenia) = (Stan.Wali, p, p.srodek, 0, barkiem ? 0 : 1);
                    OdNowa(barkiem ? "bark" : "wali", 0.25f);
                    return;
                }
                if (p.okno)
                {
                    (stan, t, od) = (Stan.Okno, 0, Droga.Plasko(krok.wchodzi ? p.zewn : p.wewn) + Vector3.up * Miejsce.y);
                    dokad = Droga.Plasko(krok.wchodzi ? p.wewn : p.zewn) + Vector3.up * (krok.wchodzi ? 0.14f : -0.27f);
                    cc.enabled = false; trafil = false;
                    // W kuchni pod oknem stoi blat, tam trzeba przejść nogami
                    naBrzuchu = krok.wchodzi && p.nazwa != "okno_W3" && Random.value < 0.6f;
                    OdNowa(naBrzuchu ? "przez_okno2" : "przez_okno", 0.15f);
                    sz.Wchodzi(p, krok.wchodzi);
                    return;
                }
            }
            bool ostatni = kroki.Count == 1;
            var d = Droga.Plasko(krok.p - Miejsce);
            if (ostatni) d = Droga.Plasko(gracz - Miejsce);
            if (!ostatni && d.magnitude < (kroki.Count > 1 && kroki[1].przejscie != null ? 0.35f : 0.55f)) { kroki.RemoveAt(0); return; }
            bool biegnie = sz.szal > 0.5f && dal < 7 && widzi;
            float v = (biegnie ? 2.6f : predkosc * (1 + 0.35f * sz.szal)) * (1 - 0.6f * sz.swiatla(Piers)); // w reflektorach auta zasłania oczy i zwalnia
            if (ostatni && dal < 0.8f) { Graj("idle"); Obroc(d, dt); return; }
            Graj(biegnie ? "bieg" : chod, 0.3f, biegnie ? 1 : 1 + 0.35f * sz.szal);
            Obroc(d, dt, 4);
            Przesun(Vector3.Lerp(g.transform.forward, d.normalized, 0.6f).normalized * v + sz.Rozsun(this) + odrzut, dt);
            // Zawadził o mebel albo drzewo: po chwili przechodzi
            stoi += dt;
            if (stoi > 0.9f) { duch = Droga.Plasko(Miejsce - byl).magnitude < 0.3f; stoi = duch ? -0.6f : 0; byl = Miejsce; }
        }
    }
}
