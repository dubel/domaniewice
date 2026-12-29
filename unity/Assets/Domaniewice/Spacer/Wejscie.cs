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
    /// Wejście do sceny. Bez opcji: spacer (-start x,y,z stóp w układzie Blendera). Tryby narzędzi (narzedzia/unity.sh), poza ekranem w stałym rozmiarze -rozmiar WxH:
    ///   -kamery plik.json -zrzuty katalog     PNG z każdej kamery (format jak w narzedzia/shot.mjs)
    ///   -kamery plik.json -pomiar wynik.json  czas GPU i CPU każdej kamery: mediana i p95
    ///   -proby katalog [-cicho]               próby zachowania (Proby.cs), kod wyjścia 1, gdy któraś zawiedzie
    /// -ruch okno_W1_l,lodowka przestawia skrzydła (bez tego kadry narzędzi mają pozę z bake'u). Światło: -pora, -pogoda, -lampy kuchnia,pokoj. Przełączniki: -zaslanianie 0, -skala 0.62, -ukryj regexp, -full, -fps 60 (limit klatek w pomiarze).
    /// </summary>
    public class Wejscie : MonoBehaviour
    {
        [Serializable] class Kamera { public string nazwa; public float[] pos, target; public float fov = 65; }
        [Serializable] class Kamery { public string osie; public Kamera[] kamery; }
        public Swiatlo swiatlo;
        public Camera kamera;
        public Spacer spacer;
        public Dom dom;
        public Dzwiek dzwiek;
        public Menu menu;

        // Dom i przybudówka w układzie three
        public static bool Wewnatrz(Vector3 u) { float z = -u.z; return z < 0 && z > -7.45f && u.x > 0 && u.x < (z > -2.75f ? 7.3f : 4.6f); }

        /// <summary>Ile izby i ile nocnego widzenia (prawie bez barw) ma obraz w tym miejscu; przy żarówce oko widzi barwy</summary>
        public static (float wnetrze, float noc) Miejsce(Vector3 u, Swiatlo s) => (Wewnatrz(u) ? 1 : 0, s.pora == "noc" && !s.lampy.Contains(Izba(u)) ? 1 : 0);
        public static string Izba(Vector3 u) => !Wewnatrz(u) || u.x > 4.6f ? null : u.z < 3 ? "kuchnia" : "pokoj";

        void Awake()
        {
            swiatlo.pora = Flagi.Tekst("pora", swiatlo.pora);
            swiatlo.pogoda = Flagi.Tekst("pogoda", swiatlo.pogoda);
            if (Flagi.Jest("lampy")) swiatlo.lampy = Flagi.Tekst("lampy").Split(',').ToList();
            Obraz.skala = Flagi.Liczba("skala", 0);
            kamera.useOcclusionCulling = Flagi.Liczba("zaslanianie", 1) > 0;
            Obraz.film = Flagi.Liczba("film", 1);
            var ukryj = Flagi.Jest("ukryj") ? new System.Text.RegularExpressions.Regex(Flagi.Tekst("ukryj")) : null;
            foreach (var r in FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include))
                if (!Flagi.Jest("full") && System.Text.RegularExpressions.Regex.IsMatch(r.name, "^stacja_(?!grunt|las)") || ukryj != null && ukryj.IsMatch(r.sharedMaterial.name))
                {
                    r.enabled = false;
                    if (r.TryGetComponent<Collider>(out var c)) c.enabled = false;
                }
        }

        IEnumerator Start()
        {
            bool narzedzie = Flagi.Jest("kamery");
            Shader.SetGlobalVector("_FirankiWiatr", new Vector3(0.008f, 0.008f, 0.008f));
            foreach (var n in Flagi.Tekst("ruch", "").Split(',')) if (n != "") dom.skrzydla.Przelacz(dom.skrzydla.Wez(n), true);
            dom.Stan();
            if (!narzedzie)
            {
                foreach (var s in dom.skrzydla.lista) if (s.start && s.cel == 0) dom.skrzydla.Przelacz(s, true); // jak na nagraniu
                menu.gameObject.SetActive(true);
                if (Flagi.Jest("start")) { var f = Flagi.Liczby(Flagi.Tekst("start")); spacer.transform.position = new Vector3(f[0], f[2], f[1]); } // jak w Blenderze: x, y, z
                Physics.SyncTransforms();
                dom.enabled = dzwiek.enabled = true;
                spacer.gameObject.SetActive(true);
                menu.Komunikat("wczytywanie…");
                if (Flagi.Jest("proby")) gameObject.AddComponent<Proby>();
                else menu.Otwarte = true;
                yield break;
            }
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = (int)Flagi.Liczba("fps", -1);
            while (!swiatlo.gotowe) yield return null;
            var r = Flagi.Tekst("rozmiar", "1600x900").Split('x').Select(int.Parse).ToArray();
            kamera.targetTexture = new RenderTexture(r[0], r[1], GraphicsFormat.R8G8B8A8_SRGB, GraphicsFormat.None);
            var k = JsonUtility.FromJson<Kamery>(File.ReadAllText(Flagi.Tekst("kamery")));
            Vector3 U(float[] v) => k.osie == "blender" ? new Vector3(v[0], v[2], v[1]) : new Vector3(v[0], v[1], -v[2]);
            string zrzuty = Flagi.Tekst("zrzuty"), pomiar = Flagi.Tekst("pomiar");
            var wynik = new List<string>();
            foreach (var x in k.kamery)
            {
                kamera.transform.position = U(x.pos);
                kamera.transform.LookAt(U(x.target));
                kamera.fieldOfView = x.fov > 0 ? x.fov : 65;
                (Obraz.wnetrze, Obraz.noc) = Miejsce(kamera.transform.position, swiatlo);
                Obraz.ciecie = true;
                if (zrzuty != null)
                {
                    for (int i = 0; i < 60; i++) yield return new WaitForEndOfFrame();
                    Zapisz(kamera.targetTexture, Path.Combine(zrzuty, x.nazwa + ".png"));
                    Debug.Log($"[dom] {x.nazwa} jasność {Potok.Jasnosc(kamera)}");
                }
                if (pomiar != null)
                {
                    List<double> gpu = new(), cpu = new();
                    var t = new FrameTiming[1];
                    // 1,2 s na ustalenie, 1,8 s pomiaru, jak w narzedzia/shot.mjs --gpu-kamery
                    float od = Time.realtimeSinceStartup;
                    while (Time.realtimeSinceStartup - od < 3)
                    {
                        yield return null;
                        FrameTimingManager.CaptureFrameTimings();
                        if (Time.realtimeSinceStartup - od < 1.2f || FrameTimingManager.GetLatestTimings(1, t) == 0) continue;
                        if (t[0].gpuFrameTime > 0) gpu.Add(t[0].gpuFrameTime);
                        cpu.Add(System.Math.Max(t[0].cpuMainThreadFrameTime - t[0].cpuMainThreadPresentWaitTime, t[0].cpuRenderThreadFrameTime));
                    }
                    wynik.Add(FormattableString.Invariant($"\"{x.nazwa}\": {{\"gpu\": {Kwantyl(gpu, 0.5):F2}, \"gpuP95\": {Kwantyl(gpu, 0.95):F2}, \"cpu\": {Kwantyl(cpu, 0.5):F2}, \"n\": {gpu.Count}}}"));
                }
            }
            if (pomiar != null) File.WriteAllText(pomiar, "{" + string.Join(",\n ", wynik) + "}\n");
            Application.Quit();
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
