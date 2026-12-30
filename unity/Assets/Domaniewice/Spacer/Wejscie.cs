using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEngine;
using UnityEngine.Experimental.Rendering;

namespace Domaniewice
{
    /// <summary>
    /// Wejście do sceny. Bez opcji: ekran tytułowy (Tryby.cs), z -tryb spacer albo opcjami stanu od razu spacer (-start x,y,z stóp w układzie Blendera). Tryby narzędzi (narzedzia/unity.sh), poza ekranem w stałym rozmiarze -rozmiar WxH:
    ///   -kamery plik.json -zrzuty katalog     PNG z każdej kamery (format jak w narzedzia/shot.mjs)
    ///   -kamery plik.json -pomiar wynik.json  czas GPU i CPU każdej kamery: mediana i p95
    ///   -proby katalog [-cicho]               próby zachowania (Proby.cs), kod wyjścia 1, gdy któraś zawiedzie
    ///   … -zrzuty katalog -klatki 120         zamiast jednego PNG kolejne klatki filmu 60 kl./s: katalog/nazwa_0000.png…
    /// -ruch okno_W1_l,lodowka przestawia skrzydła (bez tego kadry narzędzi mają pozę z bake'u). Światło: -pora, -pogoda, -lampy kuchnia,pokoj. Ogień: -ruch palenisko, -nafta, -tv 1 albo 2. -latarka. Obraz: -film 0, -kamera 2013. Relief: -relief 0. Wiatr w roślinach: -wiatr 2 (mnożnik; zrzuty mają 0, żeby kadry były powtarzalne). Przełączniki: -zaslanianie 0, -lustro 0, -skala 0.7 (stała, bez dobierania), -fps 120 (tempo spaceru zamiast 60), -plynnosc (pomiar tempa w dzienniku), -efekty 0, -skala 0.62, -ukryj regexp, -full, -fps 60 (limit klatek w pomiarze).
    /// </summary>
    public class Wejscie : MonoBehaviour
    {
        [Serializable] class Kamera
        {
            public string nazwa; public float[] pos, target; public float fov = 65;
            public string pora, pogoda; public string[] lampy, ruch; public bool nafta, aparat, latarka; public int tv; public float piorun; // stan sceny, gdy podano porę: z narzedzia/stany.mjs, piorun = azymut
        }
        [Serializable] class Kamery { public string osie; public Kamera[] kamery; }
        public Swiatlo swiatlo;
        public Camera kamera;
        public Spacer spacer;
        public Dom dom;
        public Dzwiek dzwiek;
        public Menu menu;
        public Tryby tryby;

        // Dom i przybudówka w układzie three
        public static bool Wewnatrz(Vector3 u) { float z = -u.z; return z < 0 && z > -7.45f && u.x > 0 && u.x < (z > -2.75f ? 7.3f : 4.6f); }

        /// <summary>Ile izby i ile nocnego widzenia (prawie bez barw) ma obraz w tym miejscu; przy żarówce, ogniu i telewizorze oko widzi barwy</summary>
        public static (float wnetrze, float noc) Miejsce(Vector3 u, Efekty e) => (Wewnatrz(u) ? 1 : 0, e.swiatlo.pora == "noc" && !e.Jasna(Izba(u)) ? 1 - 0.7f * (e.swiatlo.zmierzch?.zar ?? 0) : 0);
        public static string Izba(Vector3 u) => !Wewnatrz(u) || u.x > 4.6f ? null : u.z < 3 ? "kuchnia" : "pokoj";

        void Awake()
        {
            tytul = !new[] { "kamery", "proby", "start", "pora", "pogoda", "lampy" }.Any(Flagi.Jest) && Flagi.Tekst("tryb") != "spacer";
            if (tytul) (swiatlo.pora, swiatlo.pogoda, swiatlo.lampy) = Tryby.TYTUL; // od razu światło ekranu tytułowego
            swiatlo.pora = Flagi.Tekst("pora", swiatlo.pora);
            swiatlo.pogoda = Flagi.Tekst("pogoda", swiatlo.pogoda);
            if (Flagi.Jest("lampy")) swiatlo.lampy = Flagi.Tekst("lampy").Split(',').ToList();
            Obraz.skala = Flagi.Liczba("skala", 0);
            kamera.useOcclusionCulling = Flagi.Liczba("zaslanianie", 1) > 0;
            Obraz.film = Flagi.Liczba("film", 1);
            Shader.SetGlobalFloat("_ReliefWl", Flagi.Liczba("relief", 1));
            var ukryj = Flagi.Jest("ukryj") ? new System.Text.RegularExpressions.Regex(Flagi.Tekst("ukryj")) : null;
            foreach (var r in FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include))
                if (!Flagi.Jest("full") && !Swiat.Jest && System.Text.RegularExpressions.Regex.IsMatch(r.name, "^stacja_(?!grunt|las)") || ukryj != null && ukryj.IsMatch(r.sharedMaterial.name))
                {
                    r.enabled = false;
                    if (r.TryGetComponent<Collider>(out var c)) c.enabled = false;
                }
        }

        bool narzedzia, tytul;

        IEnumerator Stan(Kamera x)
        {
            var e = dom.efekty;
            dom.Ustaw(x.pora, string.IsNullOrEmpty(x.pogoda) ? "pochmurno" : x.pogoda, x.lampy ?? new string[0], x.ruch ?? new string[0], x.nafta, x.tv);
            e.aparat.Przelacz(x.aparat);
            e.latarka.wl = x.latarka;
            float od = Time.realtimeSinceStartup;
            do yield return null; while (!swiatlo.gotowe || x.tv > 0 && e.tv.Odbiornik(x.tv - 1).frame < 10 || Time.realtimeSinceStartup - od < 1.5f); // ogień i lampa rozpalają się przez chwilę
        }

        void Update()
        {
            if (!narzedzia) return;
            dom.efekty.burza.doNastepnej = 99; // piorun bije losowo, a kadry mają być powtarzalne
            dom.efekty.Krok(Mathf.Min(Time.deltaTime, 0.1f));
        }

        IEnumerator Start()
        {
            bool narzedzie = Flagi.Jest("kamery");
            Shader.SetGlobalVector("_FirankiWiatr", new Vector3(0.008f, 0.008f, 0.008f));
            foreach (var n in Flagi.Tekst("ruch", "").Split(',')) if (n != "") dom.skrzydla.Przelacz(dom.skrzydla.Wez(n), true);
            dom.Stan();
            var e = dom.efekty;
            e.wiatr.mnoznik = Flagi.Liczba("wiatr", Flagi.Jest("zrzuty") && !Flagi.Jest("klatki") ? 0 : 1);
            if (Flagi.Jest("nafta")) e.nafta.Przelacz(true);
            e.latarka.wl = Flagi.Jest("latarka");
            if (Flagi.Jest("tv")) e.tv.Ustaw((int)Flagi.Liczba("tv", 1) - 1, true);
            if (Flagi.Tekst("kamera") == "2013") e.aparat.Przelacz(true);
            if (Flagi.Liczba("lustro", 1) == 0) Lustro.w.enabled = false;
            if (Flagi.Liczba("efekty", 1) == 0) e.gameObject.SetActive(false);
            narzedzia = narzedzie && e.gameObject.activeSelf;
            if (!narzedzie)
            {
                foreach (var s in dom.skrzydla.lista) if (s.start && s.cel == 0) dom.skrzydla.Przelacz(s, true); // jak na nagraniu
                menu.gameObject.SetActive(true);
                if (Flagi.Jest("start")) { var f = Flagi.Liczby(Flagi.Tekst("start")); spacer.transform.position = new Vector3(f[0], f[2], f[1]); } // jak w Blenderze: x, y, z
                Physics.SyncTransforms();
                dom.enabled = dzwiek.enabled = true;
                spacer.gameObject.SetActive(true);
                tryby.gameObject.SetActive(true);
                if (!tytul) menu.Komunikat("wczytywanie…");
                if (Flagi.Jest("proby")) gameObject.AddComponent<Proby>();
                else
                {
                    // Player pamięta ostatni tryb okna, a narzędzia zostawiają mu małe okno
                    if (Flagi.Liczba("screen-fullscreen", 1) > 0) Screen.SetResolution(Display.main.systemWidth, Display.main.systemHeight, FullScreenMode.FullScreenWindow);
                    if (Obraz.skala == 0) gameObject.AddComponent<Plynnosc>();
                    if (Flagi.Tekst("tryb") == "spacer") tryby.StartCoroutine(tryby.Spaceruj());
                    else if (tytul) tryby.StartCoroutine(tryby.Tytul());
                    else menu.Otwarte = true;
                }
                yield break;
            }
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = (int)Flagi.Liczba("fps", -1);
            while (!swiatlo.gotowe || narzedzia && e.tv.wl && e.tv.Odbiornik(e.tv.program).frame < 10) yield return null;
            var r = Flagi.Tekst("rozmiar", "1600x900").Split('x').Select(int.Parse).ToArray();
            kamera.targetTexture = new RenderTexture(r[0], r[1], GraphicsFormat.R8G8B8A8_SRGB, GraphicsFormat.None);
            var k = JsonUtility.FromJson<Kamery>(File.ReadAllText(Flagi.Tekst("kamery")));
            Vector3 U(float[] v) => k.osie == "blender" ? new Vector3(v[0], v[2], v[1]) : new Vector3(v[0], v[1], -v[2]);
            if (Flagi.Jest("klatki")) Time.captureFramerate = 60;
            string zrzuty = Flagi.Tekst("zrzuty"), pomiar = Flagi.Tekst("pomiar");
            var wynik = new List<string>();
            foreach (var x in k.kamery)
            {
                kamera.transform.position = U(x.pos);
                kamera.transform.LookAt(U(x.target));
                kamera.fieldOfView = x.fov > 0 ? x.fov : 65;
                if (!string.IsNullOrEmpty(x.pora)) yield return Stan(x);
                (Obraz.wnetrze, Obraz.noc) = Miejsce(kamera.transform.position, dom.efekty);
                Obraz.ciecie = dom.efekty.latarka.skok = true;
                if (zrzuty != null)
                {
                    float tempo = Obraz.tempo; // ekspozycja dochodzi od razu: inaczej jasność kadru zależy od poprzedniej kamery i szybkości karty
                    for (int i = 0; i < 60; i++) { Obraz.tempo = i < 55 ? 1000 : tempo; if (i == 57 && x.piorun != 0) dom.efekty.burza.Uderz(x.piorun, 1.5f); yield return new WaitForEndOfFrame(); }
                    int klatki = (int)Flagi.Liczba("klatki", 0);
                    if (klatki == 0) Zapisz(kamera.targetTexture, Path.Combine(zrzuty, x.nazwa + ".png"));
                    for (int i = 0; i < klatki; i++) { Zapisz(kamera.targetTexture, Path.Combine(zrzuty, $"{x.nazwa}_{i:D4}.png")); yield return new WaitForEndOfFrame(); }
                    Debug.Log($"[dom] {x.nazwa} jasność {Potok.Jasnosc(kamera)} wnętrze {Obraz.wnetrze} noc {Obraz.noc}");
                }
                if (pomiar != null) yield return Mierz(x.nazwa, wynik);
            }
            if (pomiar != null) File.WriteAllText(pomiar, "{" + string.Join(",\n ", wynik) + "}\n");
            Application.Quit();
        }

        /// <summary>Czas karty i procesora w bieżącym widoku: 1,2 s na ustalenie, 1,8 s pomiaru, jak w narzedzia/shot.mjs --gpu-kamery</summary>
        internal static IEnumerator Mierz(string nazwa, List<string> wynik)
        {
            List<double> gpu = new(), cpu = new(), klatka = new(); // cała klatka: D3D12 nie mierzy karty, gdy obraz nie trafia na ekran, a bez limitu klatek to prawie to samo
            var t = new FrameTiming[1];
            float od = Time.realtimeSinceStartup;
            while (Time.realtimeSinceStartup - od < 3)
            {
                yield return null;
                FrameTimingManager.CaptureFrameTimings();
                if (Time.realtimeSinceStartup - od < 1.2f || FrameTimingManager.GetLatestTimings(1, t) == 0) continue;
                klatka.Add(Time.unscaledDeltaTime * 1000);
                if (t[0].gpuFrameTime > 0) gpu.Add(t[0].gpuFrameTime);
                cpu.Add(System.Math.Max(t[0].cpuMainThreadFrameTime - t[0].cpuMainThreadPresentWaitTime, t[0].cpuRenderThreadFrameTime));
            }
            wynik.Add(FormattableString.Invariant($"\"{nazwa}\": {{\"gpu\": {Kwantyl(gpu, 0.5):F2}, \"gpuP95\": {Kwantyl(gpu, 0.95):F2}, \"cpu\": {Kwantyl(cpu, 0.5):F2}, \"klatka\": {Kwantyl(klatka, 0.5):F2}, \"n\": {gpu.Count}}}"));
        }

        static double Kwantyl(List<double> l, double q) { if (l.Count == 0) return 0; l.Sort(); return l[Mathf.Min(l.Count - 1, (int)(l.Count * q))]; }

        static void Zapisz(RenderTexture rt, string plik)
        {
            var t = new Texture2D(rt.width, rt.height, GraphicsFormat.R8G8B8A8_SRGB, TextureCreationFlags.None);
            RenderTexture.active = rt;
            t.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0);
            RenderTexture.active = null;
            Directory.CreateDirectory(Path.GetDirectoryName(plik));
            File.WriteAllBytes(plik, t.EncodeToPNG());
            Destroy(t);
        }
    }
}
