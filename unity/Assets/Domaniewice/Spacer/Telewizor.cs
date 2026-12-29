using System;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;
using UnityEngine.Video;

namespace Domaniewice
{
    /// <summary>
    /// Telewizor „Lazuryt 102” w pokoju (port web/telewizor.js): włączanie, dwa programy, obraz czarno-białego kineskopu (Kineskop.hlsl) i jego poświata (swiatloTelewizora w Swiatlo.hlsl).
    /// Dźwięk filmu to osobny klip, bo VideoPlayer z dźwiękiem zachowuje się na każdym systemie inaczej; Glosnik pilnuje, żeby szły razem.
    /// </summary>
    public class Telewizor
    {
        const float NAGRZEWANIE = 4.2f, GASNIECIE = 2.4f, STROJENIE = 0.9f; // sekundy; prawdziwe lampy potrzebowały kilkunastu
        static readonly int OBRAZ = Shader.PropertyToID("_TvObraz"), STAN = Shader.PropertyToID("_TvStan"), OBRAZ_ = Shader.PropertyToID("_TvObraz_"), KOLOR = Shader.PropertyToID("_TvKolor");

        readonly VideoPlayer[] odbiorniki;
        readonly AudioClip[] glosy;
        readonly Dzwiek dzwiek;
        readonly RenderTexture maly = new(16, 12, 0, GraphicsFormat.R8G8B8A8_UNorm);
        float wygaszanie = 1, strojenie, czas, nowa = 0.3f, srednia = 0.3f, pomiar;
        bool swiecil, pyta;

        public bool wl { get; private set; }
        public int program { get; private set; }
        public float cieplo { get; private set; }
        public Vector3 kolor { get; private set; }
        public readonly Vector3 miejsce, kierunek; // środek ekranu i dokąd świeci, układ Unity
        public readonly Bounds pudlo; // cel dla celownika
        /// <summary>Średnia jasność obrazu z filmu, 0–1</summary>
        public float Srednia => srednia;
        public VideoPlayer Odbiornik(int i) => odbiorniki[i];
        public string Opis => !wl ? "włącz telewizor" : program == 0 ? "przełącz na program II" : "wyłącz telewizor";

        public Telewizor(Transform rodzic, MeshRenderer ekran, Vector3 kierunek, VideoClip[] programy, AudioClip[] glosy, Dzwiek dzwiek)
        {
            (this.glosy, this.dzwiek, this.kierunek) = (glosy, dzwiek, kierunek);
            miejsce = ekran.bounds.center;
            pudlo = new Bounds(miejsce, new Vector3(0.66f, 0.43f, 0.2f));
            odbiorniki = Array.ConvertAll(programy, k =>
            {
                var g = new GameObject("tv_" + k.name);
                g.transform.SetParent(rodzic, false);
                var v = g.AddComponent<VideoPlayer>();
                v.playOnAwake = false; v.clip = k; v.isLooping = true; v.skipOnDrop = true;
                v.renderMode = VideoRenderMode.APIOnly; v.audioOutputMode = VideoAudioOutputMode.None;
                v.prepareCompleted += Graj;
                return v;
            });
            Shader.SetGlobalTexture(OBRAZ, Texture2D.blackTexture);
            Shader.SetGlobalVector("_TvMiejsce", Efekty.Three(miejsce));
            Shader.SetGlobalVector("_TvKierunek", Efekty.Three(kierunek));
            Zgas();
        }

        void Zgas()
        {
            Shader.SetGlobalVector(STAN, Vector4.zero);
            Shader.SetGlobalVector(OBRAZ_, Vector4.zero);
            Shader.SetGlobalVector(KOLOR, kolor = Vector3.zero);
            swiecil = false;
        }

        /// <summary>Po kolei: program I, program II, wyłączony</summary>
        public void Przelacz() => Ustaw(!wl ? 0 : program == 0 ? 1 : null);

        /// <summary>program: 0, 1 albo null = wyłączony; odRazu: bez nagrzewania (zrzuty, próby)</summary>
        public void Ustaw(int? nowy, bool odRazu = false)
        {
            bool byl = wl;
            wl = nowy != null;
            for (int i = 0; i < odbiorniki.Length; i++) if (i != nowy) odbiorniki[i].Stop();
            if (nowy is int p)
            {
                program = p;
                wygaszanie = 0;
                if (byl) strojenie = STROJENIE;
                odbiorniki[p].Prepare(); // film wczytuje się dopiero teraz, wyłączony telewizor nic nie kosztuje
                if (odRazu) (cieplo, strojenie) = (1, 0);
            }
            // Klawisz sieciowy; przełącznik kanałów to bęben, przeskakuje po kilka pozycji
            float pan = dzwiek.dom.Pan(miejsce);
            if (byl && wl) for (int i = 0; i < 4; i++) dzwiek.Graj("pstryk", 0.55f, 0.55f + 0.04f * (i % 2), pan: pan, za: i * 0.085f);
            else if (byl != wl) dzwiek.Graj("pstryk", 0.6f, wl ? 0.72f : 0.64f, pan: pan);
        }

        // Program leci niezależnie od telewizora: po powrocie film jest dalej, niż był
        void Graj(VideoPlayer v)
        {
            if (!wl || v != odbiorniki[program]) { v.Stop(); return; }
            v.time = Time.realtimeSinceStartupAsDouble % v.length;
            v.Play();
        }

        /// <summary>ciemno: noc bez żarówki, ekspozycja jest wtedy największa; dal [m] i pan: skąd słychać</summary>
        public void Krok(float dt, bool ciemno, float dal, float pan)
        {
            cieplo = wl ? Mathf.Min(1, cieplo + dt / NAGRZEWANIE) : 0;
            wygaszanie = wl ? 0 : Mathf.Min(1, wygaszanie + dt / GASNIECIE);
            if (!wl && wygaszanie == 1)
            {
                if (swiecil) { Zgas(); dzwiek.Telewizor(null, 0, 0, 0, 0, 0); }
                return;
            }
            swiecil = true;
            czas = (czas + dt) % 600;
            strojenie = Mathf.Max(0, strojenie - dt);
            var o = odbiorniki[program];
            bool jest = o.isPlaying && o.frame > 0 && o.texture;
            float s = wygaszanie * GASNIECIE, strojony = Efekty.Prog(0, 0.35f, strojenie), obraz = wl ? Efekty.Prog(0.45f, 1, cieplo) : 1; // katoda musi się rozgrzać
            if (jest) Shader.SetGlobalTexture(OBRAZ, o.texture);
            float pion = wl ? 0.86f + 0.14f * obraz : Mathf.Max(0.006f, 1 - Efekty.Prog(0, 0.13f, s)); // po wyłączeniu pas, potem gasnąca plamka
            float poziom = wl ? 1 : Mathf.Max(0.01f, 1 - Efekty.Prog(0.10f, 0.30f, s)), moc = wl ? obraz * (1 - 0.35f * strojony) : 1 - Efekty.Prog(0.18f, 0.32f, s);
            float plama = wl ? 0 : 7 * Efekty.Prog(0.12f, 0.28f, s) * Mathf.Exp(-3.2f * Mathf.Max(0, s - 0.28f)) * (1 - Efekty.Prog(1.6f, GASNIECIE, s));
            float snieg = jest || !wl ? 0.9f * strojony : 1, zryw = 0.8f * strojony + (wl ? 0.5f * (1 - Efekty.Prog(0.5f, 0.8f, cieplo)) : 0), jasnosc = ciemno ? 0.026f : 0.10f; // luminancja bieli wobec światła w izbie
            Shader.SetGlobalVector(STAN, new Vector4(czas, moc, pion, poziom));
            Shader.SetGlobalVector(OBRAZ_, new Vector4(snieg, zryw, plama, jasnosc));

            pomiar += dt; // średnia jasność obrazu steruje blaskiem w pokoju
            if (jest && wl && pomiar > 0.08f && !pyta)
            {
                (pomiar, pyta) = (0, true);
                Graphics.Blit(o.texture, maly);
                AsyncGPUReadback.Request(maly, 0, r =>
                {
                    pyta = false;
                    if (r.hasError) return;
                    float suma = 0; var d = r.GetData<Color32>();
                    foreach (var c in d) suma += c.r / 255f; // próbka jest już liniowa
                    nowa = suma / d.Length;
                });
            }
            srednia = Mathf.Lerp(srednia, snieg > 0.5f ? 0.33f : nowa, 1 - Mathf.Exp(-dt * 25));
            // W ciemności mocniej, niż wynika z powierzchni ekranu: oko przyzwyczaja się do mroku, ekspozycja stoi na jasnym ekranie
            kolor = new Vector3(0.84f, 0.97f, 1.16f) * (jasnosc * moc * (ciemno ? 13 : 1.5f) * srednia * (wl ? 1 : pion));
            Shader.SetGlobalVector(KOLOR, kolor);

            float cichy = wl ? Efekty.Prog(0.3f, 0.6f, cieplo) : 0;
            dzwiek.Telewizor(jest ? glosy[program] : null, jest ? (float)o.time : 0, cichy * (1 - strojony), cichy * (jest ? strojony : 1), dal, pan);
        }
    }

    /// <summary>Głośniczek telewizora na wątku dźwięku: film, szum między stacjami i przydźwięk sieci przez filtry małego głośnika (jak w web/dzwiek.js)</summary>
    public class Glosnik : MonoBehaviour
    {
        class Biquad
        {
            readonly double b0, b1, b2, a1, a2; double x1, x2, y1, y2;
            Biquad(double b0, double b1, double b2, double a0, double a1, double a2) => (this.b0, this.b1, this.b2, this.a1, this.a2) = (b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0);
            static (double c, double al) W(double hz, double q) { double w = 2 * Math.PI * hz / AudioSettings.outputSampleRate; return (Math.Cos(w), Math.Sin(w) / (2 * q)); }
            // Q dolno- i górnoprzepustu jest w WebAudio w decybelach
            public static Biquad Gorno(double hz, double qdB) { var (c, a) = W(hz, Math.Pow(10, qdB / 20)); return new((1 + c) / 2, -(1 + c), (1 + c) / 2, 1 + a, -2 * c, 1 - a); }
            public static Biquad Dolno(double hz, double qdB) { var (c, a) = W(hz, Math.Pow(10, qdB / 20)); return new((1 - c) / 2, 1 - c, (1 - c) / 2, 1 + a, -2 * c, 1 - a); }
            public static Biquad Pasmo(double hz, double q, double dB) { var (c, a) = W(hz, q); double A = Math.Pow(10, dB / 40); return new(1 + a * A, -2 * c, 1 - a * A, 1 + a / A, -2 * c, 1 - a / A); }
            public double Licz(double x) { double y = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; (x2, x1, y2, y1) = (x1, x, y1, y); return y; }
        }

        readonly System.Random los = new(11);
        Biquad[] filtry;
        volatile float film, szum, brum, lewy, prawy;
        double f, s, b, l, p, faza;
        int hz;
        volatile float poziom;
        /// <summary>Średnia moc ostatniego bufora [dB], sam telewizor</summary>
        public float Poziom => 10 * Mathf.Log10(poziom + 1e-10f);

        void Awake() { hz = AudioSettings.outputSampleRate; filtry = new[] { Biquad.Gorno(170, 0.6), Biquad.Pasmo(900, 0.7, 5), Biquad.Dolno(4300, 0.5) }; }

        public void Ustaw(float film, float szum, float glosnosc, float pan)
        {
            (this.film, this.szum, brum) = (0.9f * film, 0.06f * szum, 0.012f * Mathf.Max(film, szum));
            float x = (pan + 1) * Mathf.PI / 4;
            (lewy, prawy) = (glosnosc * Mathf.Cos(x), glosnosc * Mathf.Sin(x));
        }

        void OnAudioFilterRead(float[] d, int kanaly)
        {
            double k = 1 - Math.Exp(-1 / (0.05 * hz)), suma = 0;
            for (int i = 0; i < d.Length; i += kanaly)
            {
                f += (film - f) * k; s += (szum - s) * k; b += (brum - b) * k; l += (lewy - l) * k; p += (prawy - p) * k;
                double x = d[i] * f + (los.NextDouble() * 2 - 1) * s;
                foreach (var q in filtry) x = q.Licz(x);
                faza = (faza + 100.0 / hz) % 1;
                x += (4 * Math.Abs(faza - 0.5) - 1) * b;
                d[i] = (float)(x * l);
                suma += x * x * (l * l + p * p) / 2;
                if (kanaly > 1) d[i + 1] = (float)(x * p);
                for (int j = 2; j < kanaly; j++) d[i + j] = 0;
            }
            poziom = (float)(suma * kanaly / d.Length);
        }
    }
}
