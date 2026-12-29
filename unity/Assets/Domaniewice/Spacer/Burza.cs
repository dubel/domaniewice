using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using Random = UnityEngine.Random;

namespace Domaniewice
{
    /// <summary>
    /// Burza (port web/burza.js): co kilkanaście sekund wyładowanie na horyzoncie. Piorun to wstęga z łamaną i odnogami narysowana za wszystkim innym,
    /// rozjaśnienie chmur liczy Niebo.shader, a błysk na scenie to mnożnik po ekspozycji (Obraz.blysk): światło w burzy pochodzi z nieba,
    /// więc jego krótkie rozjaśnienie nie wymaga przeliczania wariantów. Grzmot przychodzi z opóźnieniem, 1 km ≈ 3 s. Azymut w osiach three.
    /// </summary>
    public class Burza
    {
        static readonly Vector3 BARWA = new(0.86f, 0.93f, 1.15f);
        const int MAKS_ODCINKOW = 420;
        static readonly int BLYSK = Shader.PropertyToID("_Blysk"), KIERUNEK = Shader.PropertyToID("_BlyskKierunek"), KOLOR = Shader.PropertyToID("_Barwa");

        readonly MeshRenderer piorun;
        readonly Mesh siatka = new() { name = "piorun" };
        readonly Dzwiek dzwiek;
        readonly Transform kamera;
        readonly List<Vector3> poz = new(); readonly List<Vector2> rog = new(); readonly List<Vector4> jasno = new(); readonly List<int> trojkaty = new();
        readonly List<(float t, float s)> uderzenia = new();
        float jasnosc = 1, przezMgle = 1, wiek = 9, sila;
        public bool trwa { get; private set; }
        public float doNastepnej;
        public int odcinki { get; private set; }
        public int licznik { get; private set; }
        public bool WidacPiorun => piorun.enabled;
        /// <summary>Jasność błysku na niebie</summary>
        public float niebo { get; private set; }

        public Burza(Transform rodzic, Shader shader, Dzwiek dzwiek, Transform kamera)
        {
            (this.dzwiek, this.kamera) = (dzwiek, kamera);
            siatka.MarkDynamic();
            piorun = Efekty.Obiekt(rodzic, "piorun", siatka, shader, "_PIORUN", 2600); // zaraz po kopule
            Zgas();
        }

        /// <summary>jasnosc: luminancja horyzontu; mgla: gęstość (niebo za nią blednie, piorun ma zostać widoczny)</summary>
        public void Ustaw(bool trwa, float jasnosc, float mgla)
        {
            if (trwa && !this.trwa) doNastepnej = 2.5f;
            (this.trwa, this.jasnosc, przezMgle) = (trwa, jasnosc, Mathf.Exp(mgla * 296));
            if (!trwa) { wiek = 9; Zgas(); }
        }

        void Zgas()
        {
            piorun.enabled = false;
            Obraz.blysk = Vector3.zero;
            Shader.SetGlobalVector(BLYSK, Vector3.zero);
            niebo = 0;
        }

        /// <summary>Nowe wyładowanie; widoczne: z piorunem albo sam błysk za chmurami</summary>
        public void Uderz(float azymut, float km, bool widoczny = true)
        {
            wiek = 0;
            licznik++;
            sila = Mathf.Clamp(1.25f - km / 7, 0.4f, 1.1f);
            // Główne i najwyżej dwa słabsze powtórzenia: krótka seria, bez stroboskopu
            uderzenia.Clear();
            uderzenia.Add((0, 1));
            float t = 0;
            for (int i = Random.Range(0, 3); i > 0; i--) uderzenia.Add((t += Random.Range(0.14f, 0.3f), Random.Range(0.35f, 0.65f)));
            var kier = new Vector3(Mathf.Cos(azymut), 0.25f, Mathf.Sin(azymut)).normalized;
            Shader.SetGlobalVector(KIERUNEK, kier);
            piorun.enabled = widoczny;
            if (widoczny) Rysuj(azymut, km);
            float pan = Mathf.Clamp(0.8f * Vector3.Dot(Efekty.Three(new Vector3(kier.x, 0, kier.z)).normalized, kamera.right), -0.8f, 0.8f);
            dzwiek.Grzmot(km, pan);
        }

        /// <summary>Łamana od a do b (kąty: azymut, wysokość) z przesunięciami środka odcinków</summary>
        static List<Vector2> Lamana(Vector2 a, Vector2 b, int glebokosc, float rozrzut)
        {
            var p = new List<Vector2> { a, b };
            for (int i = 0; i < glebokosc; i++, rozrzut *= 0.54f)
            {
                var n = new List<Vector2> { p[0] };
                for (int k = 1; k < p.Count; k++) { n.Add((p[k - 1] + p[k]) / 2 + new Vector2(Random.Range(-rozrzut, rozrzut), Random.Range(-rozrzut, rozrzut) * 0.45f)); n.Add(p[k]); }
                p = n;
            }
            return p;
        }

        void Wstega(List<Vector2> pkt, float szer, float sw, float zanik)
        {
            var d = pkt.Select(p => new Vector3(Mathf.Cos(p.x) * Mathf.Cos(p.y), Mathf.Sin(p.y), Mathf.Sin(p.x) * Mathf.Cos(p.y))).ToArray();
            for (int i = 0; i + 1 < d.Length && odcinki < MAKS_ODCINKOW; i++, odcinki++)
            {
                var bok = Vector3.Cross(d[i + 1] - d[i], d[i]).normalized;
                int o = poz.Count;
                for (int j = 0; j < 4; j++)
                {
                    int k = i + j / 2, s = j % 2 * 2 - 1; float u = k / (d.Length - 1f);
                    poz.Add(d[k] + bok * (s * szer * (1 - 0.6f * zanik * u)));
                    rog.Add(new Vector2(s, 0));
                    jasno.Add(new Vector4(sw * (1 - zanik * u), 0));
                }
                trojkaty.AddRange(new[] { o, o + 1, o + 2, o + 2, o + 1, o + 3 });
            }
        }

        void Rysuj(float azymut, float km)
        {
            static float L(float a, float b) => Random.Range(a, b);
            poz.Clear(); rog.Clear(); jasno.Clear(); trojkaty.Clear(); odcinki = 0;
            float gora = Mathf.Clamp(0.62f - km * 0.055f, 0.26f, 0.6f) * L(0.85f, 1.15f), szer = 0.0145f * Mathf.Clamp(1.25f - km / 9, 0.55f, 1.1f);
            var pien = Lamana(new(azymut + L(-0.14f, 0.14f), gora), new(azymut, -0.02f), 6, 0.052f * gora / 0.4f);
            Wstega(pien, szer, 1, 0);
            for (int i = Random.Range(3, 7); i > 0; i--)
            {
                var p = pien[(int)L(4, pien.Count * 0.72f)]; float dl = L(0.10f, 0.45f) * p.y, bok = Random.value < 0.5f ? -1 : 1;
                var galaz = Lamana(p, p + new Vector2(bok * dl * L(0.4f, 1), -dl), 4, 0.016f);
                Wstega(galaz, szer * 0.6f, 0.5f, 0.9f);
                if (Random.value < 0.5f) Wstega(Lamana(galaz[6], galaz[6] + new Vector2(bok * dl * 0.35f, -dl * 0.3f), 3, 0.010f), szer * 0.42f, 0.28f, 0.9f);
            }
            siatka.Clear();
            siatka.SetVertices(poz); siatka.SetUVs(0, rog); siatka.SetUVs(1, jasno); siatka.SetTriangles(trojkaty, 0, false);
            siatka.bounds = Efekty.WSZEDZIE;
        }

        /// <summary>jasnaIzba: izba, w której stoi kamera, świeci własnym światłem, więc błysk z okna niewiele w niej zmienia</summary>
        public void Krok(float dt, bool jasnaIzba)
        {
            if (!trwa) return;
            doNastepnej -= dt;
            if (doNastepnej <= 0)
            {
                var d = Efekty.Three(kamera.forward); // częściej tam, gdzie się patrzy
                Uderz(Mathf.Atan2(d.z, d.x) + (Random.value < 0.65f ? Random.Range(-0.6f, 0.6f) : Random.Range(-Mathf.PI, Mathf.PI)), Random.Range(0.8f, 6), Random.value < 0.75f);
                doNastepnej = 7 - Mathf.Log(1 - Random.value * 0.9999f) * 8;
            }
            if (wiek > 2) return;
            wiek += dt;
            float j = 0;
            foreach (var (t, s) in uderzenia) if (wiek >= t) j = Mathf.Max(j, s * Mathf.Exp(-(wiek - t) / 0.085f));
            if (wiek > 1.2f) { wiek = 9; Zgas(); return; }
            // Błysk ma stałą moc, więc im ciemniej, tym więcej razy przebija zastane światło
            float zysk = Mathf.Clamp(0.20f / jasnosc, 0.5f, 9) * sila * j;
            Obraz.blysk = BARWA * (zysk * (jasnaIzba ? 0.12f : 1));
            niebo = jasnosc * przezMgle * sila * j * 1.6f;
            Shader.SetGlobalVector(BLYSK, BARWA * niebo);
            piorun.sharedMaterial.SetVector(KOLOR, BARWA * (jasnosc * przezMgle * 40 * Mathf.Min(1, j * 1.6f) / (1 + zysk * 0.5f)));
            if (j < 0.03f) piorun.enabled = false;
        }
    }
}
