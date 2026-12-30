using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using Random = UnityEngine.Random;

namespace Domaniewice
{
    /// <summary>
    /// Dźwięki spaceru (port web/dzwiek.js): nagrania CC0 z build/dzwieki i cichy wiatr z szumu. Wszystko 2D, strona i tłumienie liczone tutaj.
    /// Leży na obiekcie z AudioListener: OnAudioFilterRead dostaje cały miks, pilnuje szczytów i mierzy poziom dla prób.
    /// </summary>
    public class Dzwiek : MonoBehaviour
    {
        [Serializable] public class Probka { public string nazwa, plik; public float od, ile; }
        public AudioClip petla, deszcz, kroki, zdarzenia, ogien;
        public Probka[] probki;
        /// <summary>Osobne nagrania: fabuła, menu, głos (narzedzia/fabula_dzwieki.py, fabula_glos.py)</summary>
        [Serializable] public class Paczka { public string nazwa; public AudioClip[] klipy; }
        public Paczka[] paczki;
        public Dom dom;
        public Spacer spacer;
        public Swiatlo swiatlo;

        // AudioSource nie gra głośniej niż 1, a ulewa i grzmot mają 1,75: źródła grają ciszej, wyjście to wyrównuje
        const float ZAPAS = 0.4f;
        // głośność kroku, dolnoprzepust, rozrzut wysokości
        static readonly Dictionary<string, (float glosnosc, float pasmo, float rozrzut)> KROK = new() { ["drewno"] = (0.50f, 6000, 0.07f), ["beton"] = (0.34f, 9000, 0.06f), ["klepisko"] = (0.42f, 2600, 0.08f), ["trawa"] = (0.26f, 7000, 0.12f) };
        // Podjazd z wylewki (maska z narzedzia/grunt.py), reszta gruntu to trawa i ziemia
        static readonly Vector2[] PODJAZD = { new(-3.1f, -0.55f), new(-1.2f, -0.8f), new(3, -0.72f), new(6.5f, -0.62f), new(8.8f, -0.4f), new(9.3f, 4.6f), new(13.5f, 3.8f), new(17, 1), new(15.5f, -3), new(13, -2.95f), new(-3, -3), new(-5.6f, -3.3f), new(-14, -4.4f), new(-14, -2.7f), new(-5, -1.5f) };

        internal class Zrodlo
        {
            public AudioSource a; public AudioLowPassFilter f;
            public float glosnosc, pasmo; public double cisza, koniec; // od kiedy wyciszać i kiedy wolne [s zegara dźwięku]
            public bool dwor;
        }
        readonly List<Zrodlo> jednorazowe = new();
        Zrodlo ptaki, ulewa, wiatrNiski, wiatrWysoki, palenisko;
        AudioSource telewizor; Glosnik glosnik;
        Dictionary<string, Probka[]> spis;
        Dictionary<string, AudioClip[]> paczka;
        Probka ostatnia;
        AudioClip ostatniKlip;
        float tlumikF = 16000, tlumikG = 1;
        double czasSkrzypu, czasPowiewu, czasPsa, czasKota, czasPociagu;
        int krokow;
        bool wlaczony;

        /// <summary>Nazwy zagranych próbek (próby)</summary>
        public readonly List<string> dziennik = new();
        /// <summary>Podłoże ostatniego kroku</summary>
        public string podloze { get; private set; }

        public bool Wlaczony { get => wlaczony; set { wlaczony = value; PlayerPrefs.SetInt("dzwiek", value ? 1 : 0); } }

        static double Teraz => AudioSettings.dspTime;
        static float Wykladniczo(float srednio) => -Mathf.Log(1 - Random.value * 0.9999f) * srednio;

        void Awake()
        {
            wlaczony = PlayerPrefs.GetInt("dzwiek", 1) == 1;
            cicho = Flagi.Jest("cicho");
            paczka = paczki.ToDictionary(p => p.nazwa, p => p.klipy);
            spis = probki.GroupBy(p => p.nazwa).ToDictionary(g => g.Key, g => g.ToArray());
        }

        void Start()
        {
            ptaki = Petla(petla); ulewa = Petla(deszcz);
            (wiatrNiski, wiatrWysoki) = (Petla(Wiatr(false)), Petla(Wiatr(true)));
            palenisko = Petla(ogien);
            palenisko.dwor = false;
            double t = Teraz; // pies po chwili, pociąg najwcześniej po paru minutach
            (czasPsa, czasKota, czasPociagu, czasPowiewu) = (t + Random.Range(40f, 120), t + Random.Range(90f, 240), t + Random.Range(180f, 600), t + Random.Range(8f, 20));
        }

        Zrodlo Nowe(string nazwa)
        {
            var g = new GameObject(nazwa);
            g.transform.SetParent(transform.parent, false); // nie pod kamerą z filtrem wyjścia
            var z = new Zrodlo { a = g.AddComponent<AudioSource>(), f = g.AddComponent<AudioLowPassFilter>() };
            z.a.playOnAwake = false; z.a.spatialBlend = 0;
            z.f.lowpassResonanceQ = 1;
            return z;
        }

        /// <summary>Źródło na jeden dźwięk; przy pełnej puli przejmuje to, które skończy się najwcześniej</summary>
        Zrodlo Wolne()
        {
            var z = jednorazowe.Find(x => x.koniec < Teraz);
            if (z == null && jednorazowe.Count < NARAZ) jednorazowe.Add(z = Nowe("Dzwiek"));
            return z ?? jednorazowe.Aggregate((a, b) => b.koniec < a.koniec ? b : a);
        }
        public const int NARAZ = 48;

        Zrodlo Petla(AudioClip k)
        {
            var z = Nowe("Dzwiek " + k.name);
            z.a.clip = k; z.a.loop = true; z.a.volume = 0; z.dwor = true;
            z.a.time = Random.Range(0, k.length * 0.99f);
            z.a.Play();
            return z;
        }

        /// <summary>Wiatr: szum brązowy w jednym z dwóch pasm, pętla 8 s</summary>
        static AudioClip Wiatr(bool wysoki)
        {
            int hz = AudioSettings.outputSampleRate, n = hz * 8;
            var wy = new float[n * 2];
            var los = new System.Random(wysoki ? 7 : 3);
            // Filtry jak BiquadFilterNode: dolnoprzepust 260 Hz, Q 0,4 dB; pasmo 1500 Hz, Q 0,5
            double w = 2 * Math.PI * (wysoki ? 1500 : 260) / hz, c = Math.Cos(w), al = Math.Sin(w) / (2 * (wysoki ? 0.5 : Math.Pow(10, 0.4 / 20)));
            double b0 = wysoki ? al : (1 - c) / 2, b1 = wysoki ? 0 : 1 - c, b2 = wysoki ? -al : b0, a0 = 1 + al, a1 = -2 * c, a2 = 1 - al;
            for (int k = 0; k < 2; k++)
            {
                var d = new double[n];
                double v = 0;
                for (int i = 0; i < n; i++) d[i] = v = v * 0.985 + (los.NextDouble() * 2 - 1) * 0.09;
                for (int i = 0; i < 4000; i++) d[n - 4000 + i] = d[n - 4000 + i] * (1 - i / 4000.0) + d[i] * (i / 4000.0); // styk pętli
                double x1 = 0, x2 = 0, y1 = 0, y2 = 0;
                for (int i = -hz; i < n; i++) // sekunda rozbiegu, żeby filtr na początku pętli miał stan z jej końca
                {
                    double x = d[(i + n) % n], y = (b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2) / a0;
                    (x2, x1, y2, y1) = (x1, x, y1, y);
                    if (i >= 0) wy[i * 2 + k] = (float)y * 0.5f;
                }
            }
            var klip = AudioClip.Create(wysoki ? "wiatr wysoki" : "wiatr niski", n, 2, hz, false);
            klip.SetData(wy, 0);
            return klip;
        }

        /// <summary>Jedna próbka; pasmo = dolnoprzepust [Hz], naDworze = przez tłumienie ścian, za = opóźnienie [s], dlugosc = po ilu sekundach wyciszyć</summary>
        public void Graj(string nazwa, float glosnosc = 1, float wysokosc = 1, float pasmo = 0, float pan = 0, bool naDworze = false, float za = 0, float dlugosc = 0)
        {
            if (!isActiveAndEnabled) return; // tryby narzędzi
            var l = spis[nazwa];
            int i = Random.Range(0, l.Length);
            if (l.Length > 1 && l[i] == ostatnia) i = (i + 1) % l.Length; // bez dwóch takich samych pod rząd
            var p = ostatnia = l[i];
            double t = Teraz + za;
            var z = Wolne();
            z.a.Stop();
            z.a.clip = p.plik == "kroki" ? kroki : zdarzenia;
            z.a.timeSamples = (int)(p.od * z.a.clip.frequency);
            z.a.pitch = wysokosc; z.a.panStereo = pan;
            (z.glosnosc, z.pasmo, z.dwor, z.cisza, z.koniec) = (glosnosc, pasmo, naDworze, dlugosc > 0 ? t + dlugosc : double.MaxValue, t + p.ile / wysokosc);
            Nastaw(z, glosnosc);
            z.a.PlayScheduled(t);
            z.a.SetScheduledEndTime(z.koniec);
            dziennik.Add(nazwa);
        }

        AudioClip Klip(string nazwa)
        {
            var l = paczka[nazwa];
            int i = Random.Range(0, l.Length);
            if (l.Length > 1 && l[i] == ostatniKlip) i = (i + 1) % l.Length;
            return ostatniKlip = l[i];
        }
        public bool Ma(string nazwa) => paczka.ContainsKey(nazwa);

        /// <summary>Jedno nagranie z paczki; skad = miejsce w świecie (cichnie z odległością, zza ścian głucho), bez niego dźwięk w głowie. Zwraca czas trwania [s]</summary>
        public float Odtworz(string nazwa, Vector3? skad = null, float glosnosc = 1, float wysokosc = 1, float zasieg = 3, float za = 0)
        {
            if (!isActiveAndEnabled || !paczka.ContainsKey(nazwa)) return 0;
            var k = Klip(nazwa);
            double t = Teraz + za;
            var z = Wolne();
            z.a.Stop();
            (z.a.clip, z.a.timeSamples, z.a.pitch) = (k, 0, wysokosc);
            float pan = 0, pasmo = 0;
            if (skad is Vector3 p) (glosnosc, pasmo, pan) = Zdala(p, glosnosc, zasieg);
            z.a.panStereo = pan;
            (z.glosnosc, z.pasmo, z.dwor, z.cisza, z.koniec) = (glosnosc, pasmo, false, double.MaxValue, t + k.length / wysokosc);
            Nastaw(z, glosnosc);
            z.a.PlayScheduled(t);
            z.a.SetScheduledEndTime(z.koniec);
            dziennik.Add(nazwa);
            return k.length / wysokosc;
        }

        /// <summary>Głośność, pasmo i strona dźwięku z miejsca w świecie; ściana między nim a słuchaczem zabiera górę</summary>
        (float glosnosc, float pasmo, float pan) Zdala(Vector3 p, float glosnosc, float zasieg)
        {
            var o = spacer.kamera.transform.position;
            float dal = Vector3.Distance(o, p);
            bool sciana = Wejscie.Izba(o) != Wejscie.Izba(p) || Wejscie.Wewnatrz(o) != Wejscie.Wewnatrz(p);
            float otw = sciana ? dom.Otwarcie(o) : 1;
            return (glosnosc / (1 + Mathf.Pow(dal / zasieg, 1.6f)) * Mathf.Lerp(0.55f, 1, otw), Mathf.Min(20000, Mathf.Lerp(1100, 20000, otw) / (1 + dal / 40)), dom.Pan(p));
        }

        /// <summary>Urywa nagrania z paczki o nazwie zaczynającej się tak (pominięte intro)</summary>
        public void Urwij(string poczatek)
        {
            foreach (var z in jednorazowe) if (z.a.clip && z.koniec > Teraz && z.a.clip.name.StartsWith(poczatek)) z.cisza = Teraz;
        }

        /// <summary>Stałe tło z paczki (muzyka, dudnienie, silnik); głośność dochodzi do celu w zadanym czasie, przy zerze milknie i się zwalnia</summary>
        public class Tlo { internal Zrodlo z; internal bool muzyka; public float cel, czas = 1, wysokosc = 1; public Vector3? skad; public float zasieg = 3; internal float g; }
        readonly List<Tlo> tla = new();
        public Tlo Rozpocznij(string nazwa, float glosnosc, float czas = 1, bool muzyka = false, Vector3? skad = null)
        {
            if (!isActiveAndEnabled || !paczka.ContainsKey(nazwa)) return new Tlo();
            var t = new Tlo { z = Petla(Klip(nazwa)), muzyka = muzyka, cel = glosnosc, czas = czas, skad = skad };
            t.z.dwor = false;
            if (muzyka) t.z.a.time = 0;
            tla.Add(t);
            return t;
        }
        /// <summary>Wycisza i zwalnia wszystkie tła (koniec trybu)</summary>
        public void Ucisz(float czas = 0.5f) { foreach (var t in tla) (t.cel, t.czas) = (0, czas); }
        public int IleTel => tla.Count;
        public int IleZrodel => jednorazowe.Count;

        void Tla(float dt)
        {
            for (int i = tla.Count - 1; i >= 0; i--)
            {
                var t = tla[i];
                t.g = Mathf.MoveTowards(t.g, t.cel, dt * Mathf.Max(0.05f, Mathf.Max(t.cel, t.g)) / Mathf.Max(0.02f, t.czas));
                if (t.g == 0 && t.cel == 0) { Destroy(t.z.a.gameObject); tla.RemoveAt(i); continue; }
                float g = t.g * (t.muzyka ? Opcje.Muzyka : 1); t.z.pasmo = 0;
                if (t.skad is Vector3 p) (g, t.z.pasmo, t.z.a.panStereo) = Zdala(p, g, t.zasieg);
                t.z.a.pitch = t.wysokosc;
                Nastaw(t.z, g);
            }
        }

        void Nastaw(Zrodlo z, float glosnosc)
        {
            z.a.volume = ZAPAS * glosnosc * (z.dwor ? tlumikG : 1);
            float f = Mathf.Min(z.pasmo > 0 ? z.pasmo : 22000, z.dwor ? tlumikF : 22000);
            z.f.enabled = f < 15900;
            z.f.cutoffFrequency = f;
        }

        /// <summary>Skrzypienie zawiasów przez cały ruch skrzydła, na koniec zamykania stuk o futrynę; naczynia: za szybką brzęknie porcelana</summary>
        public void Skrzydlo(string typ, bool zamyka, float czas, float pan, bool naczynia)
        {
            static float L(float a, float b) => Random.Range(a, b);
            switch (typ)
            {
                case "lodowka": // uszczelka puszcza od razu, domyka się na końcu ruchu
                    Graj(zamyka ? "lodowka_zam" : "lodowka_otw", L(0.75f, 0.95f), L(0.9f, 1), pan: pan, za: zamyka ? Mathf.Max(0, czas * 0.95f - 0.3f) : 0);
                    break;
                case "piec": // żeliwne drzwiczki: krótki, wysoki zgrzyt i stuk
                    Graj("zawias", 0.30f, L(1.5f, 1.8f), pan: pan, dlugosc: czas * 0.8f);
                    Graj("drewno", 0.24f, L(2.3f, 2.7f), pan: pan, za: zamyka ? czas * 0.93f : 0);
                    break;
                case "szafka": // zatrzask puszcza, małe zawiasy piszczą krótko, drzwiczki stukają o ramę
                    if (!zamyka) Graj("pstryk", 0.20f, L(0.70f, 0.80f), pan: pan);
                    Graj("zawias", L(0.12f, 0.18f), L(1.7f, 2.1f), pan: pan, dlugosc: czas * 0.75f);
                    if (zamyka) Graj("drewno", 0.32f, L(1.6f, 1.9f), pan: pan, za: czas * 0.93f);
                    if (naczynia) Graj("brzek", zamyka ? 0.20f : 0.10f, L(0.92f, 1.1f), pan: pan, za: zamyka ? czas * 0.94f : 0.12f);
                    break;
                case "szafa": // duże, lekkie skrzydło ze sklejki: niski jęk i pudło rezonansowe
                    if (!zamyka) Graj("pstryk", 0.28f, L(0.55f, 0.62f), pan: pan);
                    Graj("zawias", L(0.26f, 0.34f), L(0.80f, 0.92f), pan: pan, dlugosc: czas * 0.85f);
                    if (zamyka) Graj("drewno", 0.50f, L(0.95f, 1.05f), pan: pan, za: czas * 0.93f);
                    break;
                default:
                    bool okno = typ == "okno";
                    Graj(okno ? "zawias" : "drzwi", okno ? L(0.26f, 0.34f) : L(0.34f, 0.44f), okno ? L(1.12f, 1.35f) : L(0.9f, 1.08f), pan: pan, dlugosc: czas + 0.1f);
                    if (zamyka) Graj("drewno", okno ? 0.22f : 0.5f, okno ? 1.9f : 0.75f, pan: pan, za: czas * 0.93f);
                    break;
            }
        }

        /// <summary>Trzask ognia; dal w metrach, zza ściany większa</summary>
        public void Ogien(float moc, float dal, float pan)
        {
            if (palenisko == null) return; // tryby narzędzi
            palenisko.glosnosc = Mathf.Lerp(palenisko.glosnosc, 2.2f * moc / (1 + Mathf.Pow(dal / 1.3f, 2)), 1 - Mathf.Exp(-Time.deltaTime / 0.12f));
            palenisko.a.panStereo = pan;
            Nastaw(palenisko, palenisko.glosnosc);
        }

        /// <summary>Potarcie zapałki po zdjęciu klosza i klosz z powrotem albo zdmuchnięcie</summary>
        public void LampaNaftowa(bool zapala, float pan)
        {
            const float Z = Domaniewice.LampaNaftowa.ZAPALKA;
            if (!zapala) { Graj("dmuch", 0.5f, Random.Range(0.92f, 1.08f), pan: pan); return; }
            Graj("szklo", 0.16f, Random.Range(0.95f, 1.05f), pan: pan);
            Graj("zapalka", 0.55f, Random.Range(0.94f, 1.06f), pan: pan, za: Z - 0.5f);
            Graj("szklo", 0.24f, Random.Range(0.88f, 0.96f), pan: pan, za: Z + 0.75f);
        }

        /// <summary>Im dalej uderzył piorun, tym później, ciszej i niżej słychać</summary>
        public void Grzmot(float km, float pan) => Graj("grzmot", 1.7f / (1 + Mathf.Pow(km / 2.6f, 1.5f)), Random.Range(0.88f, 1.04f), 9000 / (1 + km * km * 0.9f) + 220, pan, true, km / 0.343f);

        /// <summary>film i szum: 0–1, czas: miejsce w filmie [s]; klip == null cichnie, a przy zerach milknie całkiem</summary>
        public void Telewizor(AudioClip klip, float czas, float film, float szum, float dal, float pan)
        {
            if (!isActiveAndEnabled) return;
            if (!telewizor)
            {
                var g = new GameObject("Dzwiek telewizora");
                g.transform.SetParent(transform.parent, false);
                telewizor = g.AddComponent<AudioSource>();
                (telewizor.playOnAwake, telewizor.loop, telewizor.spatialBlend) = (false, true, 0);
                glosnik = g.AddComponent<Glosnik>();
            }
            if (film == 0 && szum == 0) { glosnik.Ustaw(0, 0, 0, pan); if (telewizor.isPlaying && !klip) telewizor.Stop(); return; }
            if (klip && telewizor.clip != klip) { telewizor.clip = klip; telewizor.time = Mathf.Min(czas, klip.length - 0.05f); }
            else if (klip && Mathf.Abs(Mathf.DeltaAngle(telewizor.time / klip.length * 360, czas / klip.length * 360)) / 360 * klip.length > 0.12f) telewizor.time = Mathf.Min(czas, klip.length - 0.05f); // rozjechał się z obrazem
            if (!telewizor.isPlaying && telewizor.clip) telewizor.Play();
            glosnik.Ustaw(film, szum, ZAPAS / (1 + Mathf.Pow(dal / 1.6f, 2)), pan);
        }

        static bool NaPodjezdzie(Vector3 p)
        {
            bool w = false;
            for (int i = 0, j = PODJAZD.Length - 1; i < PODJAZD.Length; j = i++)
            {
                Vector2 a = PODJAZD[i], b = PODJAZD[j];
                if (a.y > p.z != b.y > p.z && p.x < (b.x - a.x) * (p.z - a.y) / (b.y - a.y) + a.x) w = !w;
            }
            return w;
        }

        /// <summary>Podłoże pod stopami z materiału, na którym się stoi</summary>
        static (string podloze, string material) Podloze(Vector3 stopy)
        {
            if (!Physics.Raycast(stopy + Vector3.up * 0.25f, Vector3.down, out var h, 1, Skrzydla.CHODZENIE)) return ("trawa", "");
            string m = h.collider.TryGetComponent<MeshRenderer>(out var r) ? r.sharedMaterial.name : h.collider.name; // podłogi obcych domów to same bryły
            if (m is "klepisko" or "st_tluczen" or "st_podklad") return ("klepisko", m);
            if (new[] { "podl_", "chodnik", "deski", "drzwi_biale", "orzech" }.Any(m.StartsWith)) return ("drewno", m);
            if (new[] { "beton", "schodek", "plyt", "asfalt", "trelinka" }.Any(m.Contains) || m == "grunt" && NaPodjezdzie(h.point)) return ("beton", m);
            return ("trawa", m);
        }

        void Update()
        {
            double t = Teraz;
            float dt = Mathf.Min(Time.deltaTime, 0.1f);
            var p = spacer.kamera.transform.position;
            float K(float tau) => 1 - Mathf.Exp(-dt / tau);

            bool w = Wejscie.Wewnatrz(p);
            float otw = w ? dom.Otwarcie(p) : 1;
            tlumikF = Mathf.Lerp(tlumikF, w ? 900 + 5000 * otw : 16000, K(0.35f));
            tlumikG = Mathf.Lerp(tlumikG, w ? 0.30f + 0.45f * otw : 1, K(0.35f));

            // Pora i pogoda: ptaki śpiewają najgłośniej rano, milkną nocą i w deszczu
            float glosPtakow = swiatlo.pora switch { "rano" => 1.25f, "dzień" => 1, "wieczór" => 0.7f, "złota godzina" => 0.85f, _ => 0 } * swiatlo.pogoda switch { "deszcz" => 0.25f, "burza" => 0, "mgła" => 0.6f, _ => 1 };
            ptaki.glosnosc = Mathf.Lerp(ptaki.glosnosc, glosPtakow, K(1.5f));
            ulewa.glosnosc = Mathf.Lerp(ulewa.glosnosc, swiatlo.pogoda switch { "deszcz" => 1.6f, "burza" => 1.75f, _ => 0 }, K(1.2f));
            // Powolne podmuchy: dwie fale na pasmo; nagranie szumu jest o połowę ciszej
            float Fala(float okres) => 1 + 0.35f * (float)Math.Sin(2 * Math.PI * t / okres) + 0.2f * (float)Math.Sin(2 * Math.PI * 2.7 * t / okres);
            float dmie = Mathf.Lerp(0.8f, 1.3f, dom.efekty.wiatr.naPodworku / 2.5f); // słychać te same podmuchy, które kładą trawę; w zwykły dzień 1
            wiatrNiski.glosnosc = 2 * 0.22f * Fala(11) * dmie;
            wiatrWysoki.glosnosc = 2 * 0.07f * Fala(7) * dmie;
            Nastaw(ptaki, ptaki.glosnosc); Nastaw(ulewa, ulewa.glosnosc); Nastaw(wiatrNiski, wiatrNiski.glosnosc); Nastaw(wiatrWysoki, wiatrWysoki.glosnosc);
            foreach (var z in jednorazowe) if (z.koniec > t && (z.dwor || z.cisza < t)) Nastaw(z, z.glosnosc * (z.cisza < t ? Mathf.Exp((float)(z.cisza - t) / 0.09f) : 1));
            glosnoscCel = wlaczony ? 0.8f / ZAPAS : 0;

            Tla(dt);
            Kroki(t);
            if (t > czasPowiewu) // wiatr porusza otwartym oknem: skrzypnięcie i lekki ruch skrzydła
            {
                czasPowiewu = t + 9 + Wykladniczo(16);
                if (dom.Powiew() is var (sila, blisko, pan)) Graj("zawias", 0.16f * sila * blisko, Random.Range(0.95f, 1.3f), 3500 + 5000 * blisko, pan, dlugosc: 2.2f);
            }
            // Rzadkie odgłosy okolicy, z losowego kierunku i z daleka
            if (t > czasPsa)
            {
                Graj("pies", Random.Range(0.05f, 0.13f), Random.Range(0.92f, 1.05f), Random.Range(1300f, 2600), Random.Range(-0.8f, 0.8f), true);
                czasPsa = t + (Random.value < 0.35f ? Random.Range(3f, 7) : 100 + Wykladniczo(200)); // czasem odszczeka drugi raz
            }
            if (t > czasKota)
            {
                Graj("kot", Random.Range(0.05f, 0.12f), Random.Range(0.93f, 1.07f), 4000, Random.Range(-0.7f, 0.7f), true);
                czasKota = t + 240 + Wykladniczo(300);
            }
            if (t > czasPociagu)
            {
                Graj("pociag", Random.Range(0.14f, 0.22f), Random.Range(0.94f, 1.02f), 700, Random.Range(-0.5f, 0.5f), true);
                czasPociagu = t + 900 + Wykladniczo(900); // słabo uczęszczana linia: średnio co pół godziny
            }
        }

        public void Kroki(double t)
        {
            int k = Mathf.FloorToInt(spacer.faza / Mathf.PI);
            if (k == krokow) return;
            krokow = k;
            var (pod, material) = Podloze(spacer.transform.position);
            podloze = pod;
            var (glosnosc, pasmo, rozrzut) = KROK[pod];
            bool dywan = material == "chodnik"; // chodnik na deskach tłumi górę
            Graj(pod, glosnosc * Random.Range(0.75f, 1) * (dywan ? 0.55f : 1) * spacer.chod switch { Spacer.Chod.Bieg => 1.3f, Spacer.Chod.Kucanie => 0.45f, _ => 1 }, Random.Range(1 - rozrzut, 1 + rozrzut), dywan ? 1100 : pasmo, (k & 1) == 1 ? 0.07f : -0.07f);
            if (pod == "drewno" && t > czasSkrzypu && Random.value < 0.12f)
            {
                Graj("skrzyp", Random.Range(0.05f, 0.14f), Random.Range(0.8f, 1.15f), pan: Random.Range(-0.2f, 0.2f));
                czasSkrzypu = t + 4;
            }
        }

        /// <summary>Wszystkie rzadkie odgłosy i powiew od razu (próby)</summary>
        public void Przyspiesz() => czasPsa = czasKota = czasPociagu = czasPowiewu = 0;
        /// <summary>Ile sekund do następnego pociągu</summary>
        public double DoPociagu => czasPociagu - Teraz;

        // ---------- wyjście, wątek dźwięku

        volatile float glosnoscCel;
        float glosnoscW;
        bool cicho;
        readonly object blokada = new();
        double suma; long ileProbek; float szczytPrzed, szczyt;

        void OnAudioFilterRead(float[] d, int kanaly)
        {
            float krok = (float)(kanaly / (0.25 * 48000)), s = 0, mp = 0, mz = 0; // wyciszanie w ćwierć sekundy
            for (int i = 0; i < d.Length; i += kanaly)
            {
                glosnoscW += (glosnoscCel - glosnoscW) * krok;
                for (int k = 0; k < kanaly; k++)
                {
                    // Miękki sufit: do 0,8 bez zmian, dalej łagodnie do 0,98
                    float x = d[i + k] * glosnoscW, a = Math.Abs(x), y = a <= 0.8f ? a : 0.8f + 0.18f * (float)Math.Tanh((a - 0.8f) / 0.18f);
                    d[i + k] = cicho ? 0 : Math.Sign(x) * y;
                    s += y * y; mp = Math.Max(mp, a); mz = Math.Max(mz, y);
                }
            }
            lock (blokada) { suma += s; ileProbek += d.Length; szczytPrzed = Math.Max(szczytPrzed, mp); szczyt = Math.Max(szczyt, mz); }
        }

        /// <summary>Poziom od ostatniego odczytu: dB, szczyt przed sufitem i za nim</summary>
        public (float dB, float przed, float szczyt) Poziom()
        {
            lock (blokada)
            {
                var wy = ((float)(10 * Math.Log10(suma / Math.Max(1, ileProbek) + 1e-12)), szczytPrzed, szczyt);
                (suma, ileProbek, szczytPrzed, szczyt) = (0, 0, 0, 0);
                return wy;
            }
        }
    }
}
