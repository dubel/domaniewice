using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;

namespace Domaniewice
{
    /// <summary>
    /// Światło spaceru: pora dnia, pogoda i żarówki (port web/swiatlo.js). Każdy wariant to osobny bake tej samej sceny,
    /// światło jest addytywne, więc stan = suma wariantów × wzmocnienie. Sumę liczy GPU i tylko przy zmianie stanu.
    /// Dane wariantów (Resources/swiatlo/…) robi Import.
    /// </summary>
    public class Swiatlo : MonoBehaviour
    {
        public static readonly string[] PORY = { "rano", "dzień", "wieczór", "złota godzina", "noc" }, POGODY = { "pochmurno", "słońce", "deszcz", "burza", "mgła" }, LAMPY = { "kuchnia", "pokoj" };
        static readonly Dictionary<string, string> SLONCE = new() { ["rano"] = "rano", ["dzień"] = "dzien", ["wieczór"] = "wieczor", ["złota godzina"] = "zlota" };
        static readonly Dictionary<string, Vector3> BARWA = new()
        {
            ["rano"] = new(0.62f, 0.60f, 0.62f), ["dzień"] = Vector3.one, ["wieczór"] = new(0.36f, 0.33f, 0.35f), ["złota godzina"] = new(0.34f, 0.27f, 0.25f), ["noc"] = new(0.0050f, 0.0065f, 0.0090f),
        };
        static readonly Dictionary<string, float> OSLABIENIE = new() { ["pochmurno"] = 1, ["słońce"] = 1.5f, ["deszcz"] = 0.62f, ["burza"] = 0.30f, ["mgła"] = 0.85f };
        static readonly Vector3 LAMPA = new(1.0f, 1.02f, 1.12f), ZAROWKA = new(0.30f, 0.18f, 0.08f);

        public Shader mieszanie;
        public ComputeShader sumowanie;
        public Texture2D dfg;
        public string pora = "dzień", pogoda = "pochmurno";
        public List<string> lampy = new();
        [NonSerialized] public bool gotowe;
        /// <summary>Barwa horyzontu i słońce (zero, gdy go nie widać) policzonego stanu</summary>
        public Vector3 horyzont { get; private set; }
        public Vector3 slonce { get; private set; }
        /// <summary>Nowe światło już obowiązuje</summary>
        public event Action poZmianie;

        [Serializable] public class Sondy { public int[] dims; public float[] origin; public float spacing; }
        [Serializable] public class Otoczenie { public float[] position; }
        [Serializable] public class Bake { public float[] sunDirection, sunColor, skyZenith, skyHorizon; public float sunIrradiance; public Sondy probes; public Otoczenie environment; }
        [Serializable] class Izby { public float[] kuchnia, pokoj, sien; }

        class Wariant
        {
            public Bake bake; public Texture2D e, d; public TextAsset irr, odbicia, sondy;
            GraphicsBuffer bIrr, bOdbicia; float[] dane;
            public GraphicsBuffer Irr => bIrr ??= Bufor(irr);
            public GraphicsBuffer Odbicia => bOdbicia ??= Bufor(odbicia);
            public float[] Sondy => dane ??= sondy.GetData<float>().ToArray();
            public void Zwolnij()
            {
                bIrr?.Release(); bOdbicia?.Release();
                foreach (var a in new UnityEngine.Object[] { e, d, irr, odbicia, sondy }) if (a) Resources.UnloadAsset(a);
            }
        }

        /// <summary>Światło fabuły: pochmurne niebo o dowolnej barwie, ile w nim nocy (0..1) i gęstość mgły. Null: pora i pogoda z tablic</summary>
        public class Zmierzch { public Vector3 barwa = Vector3.one; public float noc, mgla, zar; } // zar: ile blasku z rozdarcia; przy nim oko widzi barwy
        public Zmierzch zmierzch;
        readonly Dictionary<string, Wariant> trzymane = new(); // przy płynnym zmierzchu składniki zostają w pamięci

        const int BOK = 256, POZIOMY = 6, MAKS = 3;
        Material mat;
        RenderTexture lightmapa, kierunek, odbicia, tablica;
        GraphicsBuffer irradiancja;
        readonly Texture3D[] sondy = new Texture3D[6];

        static Vector3 V(float[] f) => new(f[0], f[1], f[2]);

        bool zmiana;

        void OnEnable() { gotowe = true; Zmien(); }

        /// <summary>Przelicza światło po zmianie pól pora, pogoda i lampy; zmiany w trakcie liczenia zbierają się w jedną następną</summary>
        public void Zmien() { zmiana = true; if (gotowe) StartCoroutine(Licz()); }

        IEnumerator Licz() { gotowe = false; while (zmiana) { zmiana = false; yield return Ustaw(); } gotowe = true; }

        void OnDisable()
        {
            irradiancja?.Release();
            irradiancja = null;
            foreach (var t in new[] { lightmapa, kierunek, odbicia, tablica }) if (t) t.Release();
            Puszczaj();
        }

        void Puszczaj() { foreach (var x in trzymane.Values) x.Zwolnij(); trzymane.Clear(); }

        static IEnumerator Wczytaj(string n, Wariant w)
        {
            var kat = $"swiatlo/{n}/";
            ResourceRequest e = Resources.LoadAsync<Texture2D>(kat + "lightmapa"), d = Resources.LoadAsync<Texture2D>(kat + "kierunek"), irr = Resources.LoadAsync<TextAsset>(kat + "irr"),
                o = Resources.LoadAsync<TextAsset>(kat + "odbicia"), s = Resources.LoadAsync<TextAsset>(kat + "probes"), b = Resources.LoadAsync<TextAsset>(kat + "bake");
            foreach (var r in new[] { e, d, irr, o, s, b }) yield return r;
            w.e = (Texture2D)e.asset; w.d = (Texture2D)d.asset; w.irr = (TextAsset)irr.asset; w.odbicia = (TextAsset)o.asset; w.sondy = (TextAsset)s.asset;
            if (!w.e) throw new Exception($"Brak wariantu światła {n}");
            w.bake = JsonUtility.FromJson<Bake>(((TextAsset)b.asset).text);
        }

        IEnumerator Ustaw()
        {
            var plynnie = zmierzch;
            string pora = this.pora, pogoda = plynnie != null ? "pochmurno" : this.pogoda; // pola mogą się zmienić, zanim dane się wczytają
            var lampy = this.lampy.ToArray();
            bool pierwsze = irradiancja == null;
            bool slonecznie = pogoda == "słońce" && SLONCE.ContainsKey(pora);
            var skladniki = new List<(string n, Vector3 g)> { slonecznie ? (SLONCE[pora], Vector3.one) : ("chmury", plynnie?.barwa ?? BARWA[pora] * OSLABIENIE[pogoda]) };
            skladniki.AddRange(lampy.Select(l => (l, LAMPA)));
            if (plynnie == null) Puszczaj();
            var w = new Wariant[skladniki.Count];
            for (int i = 0; i < w.Length; i++)
            {
                if (trzymane.TryGetValue(skladniki[i].n, out w[i])) continue;
                yield return Wczytaj(skladniki[i].n, w[i] = new Wariant());
                if (plynnie != null) trzymane[skladniki[i].n] = w[i];
            }
            var g = new Vector4[MAKS];
            for (int i = 0; i < w.Length; i++) g[i] = new Vector4(skladniki[i].g.x, skladniki[i].g.y, skladniki[i].g.z, 1);
            Przygotuj(w[0]);

            mat.SetVectorArray("_G", g);
            sumowanie.SetVectorArray("_G", g);
            for (int i = 0; i < MAKS; i++) { var x = i < w.Length ? w[i] : w[0]; mat.SetTexture("_E" + i, x.e); mat.SetTexture("_D" + i, x.d); }
            Graphics.Blit(null, lightmapa, mat, 0);
            Graphics.Blit(null, kierunek, mat, 1);

            if (plynnie != null) yield return null; // zmiany są tak małe, że mogą się rozłożyć na kilka klatek
            Zrodla(0, w.Select(x => x.Irr).ToArray());
            sumowanie.SetBuffer(0, "_Cel", irradiancja);
            sumowanie.SetInt("_Ile", irradiancja.count);
            int grup = (irradiancja.count + 255) / 256;
            sumowanie.Dispatch(0, Mathf.Min(grup, 1024), (grup + 1023) / 1024, 1);
            if (plynnie != null) yield return null;

            Zrodla(1, w.Select(x => x.Odbicia).ToArray());
            sumowanie.SetInt("_NaMape", w[0].Odbicia.count / 4);
            sumowanie.SetVectorArray("_G", g);
            // Compute nie pisze wprost do tablicy map sześciennych: suma idzie do zwykłej tablicy i jest kopiowana
            for (int l = 0, od = 0; l < POZIOMY; l++)
            {
                int n = BOK >> l;
                sumowanie.SetInt("_Bok", n);
                sumowanie.SetInt("_Od", od);
                sumowanie.SetTexture(1, "_Mapa", tablica, l);
                sumowanie.Dispatch(1, (n + 7) / 8, (n + 7) / 8, 24);
                for (int i = 0; i < 24; i++) Graphics.CopyTexture(tablica, i, l, odbicia, i, l);
                od += 6 * n * n;
            }
            var dane = w.Select(x => x.Sondy).ToArray();
            for (int s = 0; s < 6; s++)
            {
                if (plynnie != null) yield return null;
                var px = sondy[s].GetPixelData<ushort>(0);
                for (int i = 0; i < px.Length / 4; i++)
                {
                    for (int k = 0; k < 3; k++)
                    {
                        float v = 0;
                        for (int j = 0; j < w.Length; j++) v += dane[j][i * 18 + s * 3 + k] * g[j][k];
                        px[i * 4 + k] = Mathf.FloatToHalf(v);
                    }
                    px[i * 4 + 3] = Mathf.FloatToHalf(1);
                }
                sondy[s].Apply(false);
            }

            Bake niebo = w[0].bake;
            Vector3 barwa = skladniki[0].g;
            bool zeSloncem = slonecznie;
            bool noc = pora == "noc", gwiazdy = noc && pogoda == "słońce", pada = pogoda is "deszcz" or "burza";
            slonce = zeSloncem ? V(niebo.sunColor) * niebo.sunIrradiance : Vector3.zero;
            Vector3 zenit = Vector3.Scale(V(niebo.skyZenith), barwa);
            horyzont = Vector3.Scale(V(niebo.skyHorizon), barwa);
            Shader.SetGlobalVector("_Zenit", zenit * (gwiazdy ? 0.25f : 1));
            Shader.SetGlobalVector("_Horyzont", horyzont * (gwiazdy ? 0.6f : 1));
            Shader.SetGlobalVector("_SlonceKierunek", zeSloncem ? V(niebo.sunDirection).normalized : Vector3.up);
            Shader.SetGlobalVector("_Slonce", slonce);
            float mrok = plynnie?.noc ?? (noc ? 1 : 0);
            Shader.SetGlobalFloat("_NiebNoc", mrok);
            Shader.SetGlobalFloat("_Chmury", pogoda == "słońce" ? 0 : 1);
            Shader.SetGlobalFloat("_Gwiazdy", gwiazdy ? 0.05f : 0);
            Shader.SetGlobalFloat("_Burza", pogoda == "burza" ? 1 : 0);
            Shader.SetGlobalFloat("_Mokrosc", pada ? 1 : 0);
            Shader.SetGlobalVectorArray("_ZarowkaMoc", LAMPY.Select(l => lampy.Contains(l) ? (Vector4)Vector3.Scale(ZAROWKA, LAMPA) : Vector4.zero).ToArray());
            Shader.SetGlobalFloat("_DroGamma", 0.2f);
            Shader.SetGlobalFloat("_DroOdbarwienie", lampy.Length > 0 ? 0.08f : zeSloncem ? 0.15f : 0.6f);
            // Ekspozycja jak w web/main.js (swiatlo.poZmianie)
            float Lum(Vector3 c) => Vector3.Dot(c, new Vector3(0.2126f, 0.7152f, 0.0722f));
            Obraz.adapt = noc ? 0.72f : pora == "dzień" ? 1.08f : 0.95f;
            Obraz.adaptJasne = zeSloncem ? 0.6f : Obraz.adapt;
            Obraz.limit = noc ? 64 : 64 * Mathf.Pow(Mathf.Max(1, 1.68f / (Lum(zenit) + Lum(horyzont))), 0.8f); // 64 daje w pochmurny dzień jasność izb z kadrów
            Obraz.mgla = horyzont;
            Obraz.mgla.w = pogoda switch { "mgła" => 0.055f, "deszcz" => 0.007f, "burza" => 0.006f, "słońce" when pora == "złota godzina" => 0.0012f, _ => 0 };
            if (plynnie != null)
            {
                Obraz.adapt = Obraz.adaptJasne = Mathf.Lerp(0.95f, 0.72f, mrok);
                Obraz.limit = Mathf.Lerp(Obraz.limit, 64, mrok);
                Obraz.mgla.w = plynnie.mgla;
            }
            // Na GPU zostaje suma; składniki wracają z dysku przy następnej zmianie
            if (plynnie == null) foreach (var x in w) x.Zwolnij();
            if (pierwsze) Obraz.ciecie = true; else if (plynnie == null) Obraz.odNowa = true; // oko przyzwyczaja się do nowego światła stopniowo
            poZmianie?.Invoke();
        }

        static GraphicsBuffer Bufor(TextAsset t)
        {
            var d = t.GetData<uint>();
            var b = new GraphicsBuffer(GraphicsBuffer.Target.Structured, d.Length, 4);
            b.SetData(d);
            return b;
        }

        void Zrodla(int jadro, GraphicsBuffer[] b)
        {
            for (int i = 0; i < MAKS; i++) sumowanie.SetBuffer(jadro, "_Z" + i, i < b.Length ? b[i] : b[0]);
        }

        void Przygotuj(Wariant w)
        {
            if (irradiancja != null) return;
            mat = new Material(mieszanie);
            RenderTexture T(GraphicsFormat f, string n) => new(new RenderTextureDescriptor(w.e.width, w.e.height, f, GraphicsFormat.None)) { name = n, filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp };
            lightmapa = T(GraphicsFormat.B10G11R11_UFloatPack32, "Lightmapa");
            kierunek = T(GraphicsFormat.R8G8B8A8_UNorm, "Kierunek");
            odbicia = new RenderTexture(new RenderTextureDescriptor(BOK, BOK, GraphicsFormat.B10G11R11_UFloatPack32, GraphicsFormat.None, POZIOMY)
            {
                dimension = TextureDimension.CubeArray, volumeDepth = 24, useMipMap = true, autoGenerateMips = false,
            }) { name = "Odbicia", filterMode = FilterMode.Trilinear };
            odbicia.Create();
            var opis = odbicia.descriptor;
            (opis.dimension, opis.enableRandomWrite) = (TextureDimension.Tex2DArray, true);
            tablica = new RenderTexture(opis);
            tablica.Create();
            irradiancja = new GraphicsBuffer(GraphicsBuffer.Target.Structured, (int)(w.irr.dataSize / 4), 4);
            int[] r = w.bake.probes.dims;
            for (int i = 0; i < 6; i++) sondy[i] = new Texture3D(r[0], r[1], r[2], GraphicsFormat.R16G16B16A16_SFloat, TextureCreationFlags.None) { filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp };

            Vector3 poczatek = V(w.bake.probes.origin), zasieg = new Vector3(r[0] - 1, r[1] - 1, r[2] - 1) * w.bake.probes.spacing;
            Shader.SetGlobalVector("_SondyPoczatek", poczatek);
            Shader.SetGlobalVector("_SondyZasieg", zasieg);
            Shader.SetGlobalVector("_SondyWymiar", new Vector3(r[0], r[1], r[2]));
            Shader.SetGlobalVector("_PudloLo", poczatek);
            Shader.SetGlobalVector("_PudloHi", poczatek + zasieg);
            Shader.SetGlobalVector("_PudloSrodek", V(w.bake.environment.position));
            var izby = JsonUtility.FromJson<Izby>(Resources.Load<TextAsset>("swiatlo/rooms").text);
            Shader.SetGlobalVectorArray("_IzbaSrodek", new Vector4[] { V(izby.kuchnia), V(izby.pokoj), V(izby.sien) });
            Shader.SetGlobalTexture("_Lightmapa", lightmapa);
            Shader.SetGlobalTexture("_LightmapaKierunek", kierunek);
            Shader.SetGlobalTexture("_Odbicia", odbicia);
            Shader.SetGlobalTexture("_Dfg", dfg);
            Shader.SetGlobalBuffer("_Irradiancja", irradiancja);
            string[] n = { "_SondaPX", "_SondaNX", "_SondaPY", "_SondaNY", "_SondaPZ", "_SondaNZ" };
            for (int i = 0; i < 6; i++) Shader.SetGlobalTexture(n[i], sondy[i]);
        }
    }
}
