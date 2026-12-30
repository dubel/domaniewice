using System;
using System.Runtime.InteropServices;
using UnityEngine;

namespace Domaniewice
{
    /// <summary>
    /// Wiatr w drzewach, pnączach i trawie. Podmuchy to szum niesiony z wiatrem przez podwórko, a pień, konary i gałęzie są tłumionymi sprężynami: podmuch odgina je szybko, a potem wracają i dogasają we własnym tempie, każda w innym.
    /// Fala po położeniu zamiast sprężyn wyglądała jak rośliny pod wodą. Poprzednia klatka zostaje na karcie, bo TAA musi znać ruch roślin.
    /// </summary>
    public sealed class Wiatr : IDisposable
    {
        [Serializable]
        public struct Sprezyna
        {
            public int rodzic; public float naRodzicu; // -1 = w ziemi albo w ścianie; waga rodzica w miejscu, z którego wyrasta
            public Vector3 miejsce, os;                // osie three
            public float hz, tlumienie, ugiecie;       // ugięcie końca w metrach w zwykły dzień
        }

        [StructLayout(LayoutKind.Sequential)] struct Stan { public Vector4 nasada, koniec; }

        static readonly int SPREZYNY = Shader.PropertyToID("_WiatrSprezyny"), BYLY = Shader.PropertyToID("_WiatrSprezynyByly"), FAZA = Shader.PropertyToID("_WiatrFaza"), FAZA_BYLA = Shader.PropertyToID("_WiatrFazaByla"),
            PODMUCH = Shader.PropertyToID("_WiatrPodmuch"), PODMUCH_BYL = Shader.PropertyToID("_WiatrPodmuchByl"), POLE = Shader.PropertyToID("_WiatrPole");
        static readonly Vector4 TEMPO = 2 * Mathf.PI * new Vector4(0.9f, 1.4f, 1.9f, 2.9f); // Hz: gałązki, liście. Szybciej wygląda nerwowo, bo prędkość rośnie razem z częstotliwością
        static readonly Vector2 KIERUNEK = new(0.926f, 0.379f), BOK = new(-0.379f, 0.926f);
        const int N = 128; const float OKRES = 64; // m

        /// <summary>1 = zwykły dzień; bez podmuchów, które zależą od miejsca</summary>
        public float sila { get; private set; }
        /// <summary>Siła razem z podmuchem na podwórku, do dźwięku</summary>
        public float naPodworku { get; private set; }
        /// <summary>Mnożnik z opcji -wiatr; 0 = bezruch, jak w bake'u</summary>
        public float mnoznik = 1;

        readonly Sprezyna[] lista;
        readonly Stan[] stan; readonly Vector3[] predkosc;
        readonly float[] pole = new float[N * N];
        readonly Texture2D obrazPola;
        GraphicsBuffer teraz, byly;
        float pogoda = -1;
        Vector4 faza, podmuch;

        public Wiatr(Sprezyna[] sprezyny)
        {
            lista = sprezyny;
            stan = new Stan[lista.Length]; predkosc = new Vector3[lista.Length];
            var los = new System.Random(4);
            float min = float.MaxValue, max = float.MinValue;
            foreach (var (kratek, waga) in new[] { (4, 1f), (8, 0.6f), (16, 0.35f), (32, 0.15f) })
            {
                var w = new float[kratek * kratek];
                for (int i = 0; i < w.Length; i++) w[i] = (float)los.NextDouble();
                for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) pole[y * N + x] += waga * Probka(w, kratek, (float)x / N, (float)y / N, true);
            }
            foreach (float x in pole) (min, max) = (Mathf.Min(min, x), Mathf.Max(max, x));
            for (int i = 0; i < pole.Length; i++) pole[i] = Mathf.InverseLerp(min, max, pole[i]);
            obrazPola = new Texture2D(N, N, TextureFormat.RFloat, false, true) { name = "podmuchy", wrapMode = TextureWrapMode.Repeat };
            obrazPola.SetPixelData(pole, 0); obrazPola.Apply(false, true);
            GraphicsBuffer Bufor() { var b = new GraphicsBuffer(GraphicsBuffer.Target.Structured, lista.Length, Marshal.SizeOf<Stan>()); b.SetData(stan); return b; }
            (teraz, byly) = (Bufor(), Bufor());
            Wystaw(default, default);
        }

        public void Dispose() { teraz.Dispose(); byly.Dispose(); UnityEngine.Object.Destroy(obrazPola); }

        /// <summary>Okresowy szum: u, v w okresach</summary>
        static float Probka(float[] t, int n, float u, float v, bool gladko)
        {
            u = (u - Mathf.Floor(u)) * n; v = (v - Mathf.Floor(v)) * n;
            int x = (int)u, y = (int)v;
            float a = u - x, b = v - y;
            if (gladko) (a, b) = (a * a * (3 - 2 * a), b * b * (3 - 2 * b));
            x %= n; y %= n;
            int x1 = x + 1 == n ? 0 : x + 1, y1 = y + 1 == n ? 0 : y + 1;
            float d = t[y * n + x], g = t[y1 * n + x];
            d += (t[y * n + x1] - d) * a; g += (t[y1 * n + x1] - g) * a;
            return d + (g - d) * b;
        }

        /// <summary>0,2 w ciszy, 1,8 w grzbiecie podmuchu; tak samo liczy trawa w Wiatr.hlsl</summary>
        float Porywy(Vector3 p)
        {
            float n = Probka(pole, N, (p.x * KIERUNEK.x + p.z * KIERUNEK.y) / OKRES - podmuch.x, (p.x * BOK.x + p.z * BOK.y) / OKRES * 0.6f - podmuch.y, false), t = Mathf.Clamp01((n - 0.3f) / 0.45f);
            return 0.2f + 1.6f * t * t * (3 - 2 * t);
        }

        public void Krok(float dt, string jaka)
        {
            float cel = jaka switch { "mgła" => 0.3f, "deszcz" => 1.4f, "burza" => 2.4f, _ => 1 };
            pogoda = pogoda < 0 ? cel : Mathf.Lerp(pogoda, cel, 1 - Mathf.Exp(-dt * 0.8f));
            var (fazaByla, podmuchByl) = (faza, podmuch);
            sila = mnoznik * pogoda;
            for (int i = 0; i < 4; i++) faza[i] = Mathf.Repeat(faza[i] + dt * TEMPO[i], 2 * Mathf.PI); // drzewo drży we własnym tempie: mocniejszy wiatr daje szerszy ruch, nie szybszy
            podmuch.x = Mathf.Repeat(podmuch.x + dt * (3 + 2.5f * pogoda) / OKRES, 1);
            podmuch.y = Mathf.Repeat(podmuch.y + dt * 0.35f / OKRES, 1);
            podmuch.z = sila;
            naPodworku = sila * Porywy(new Vector3(-7, 0, 0));
            int kroki = Mathf.Clamp(Mathf.CeilToInt(dt / 0.017f), 1, 6);
            float h = Mathf.Min(dt / kroki, 0.02f);
            for (int i = 0; i < lista.Length; i++)
            {
                ref readonly var s = ref lista[i];
                float u = sila * Porywy(s.miejsce), parcie = sila > 0 ? u * u / sila : 0;
                parcie /= 1 + 0.12f * parcie; // liście ustawiają się z wiatrem i opór rośnie wolniej
                // Zawirowania płyną z wiatrem jak podmuchy, tylko dwa razy drobniejsze: sąsiednie gałęzie idą razem, a różni je własne tempo. Osobny szum dla każdej wyglądał jak szarpanie
                float wzdluz = 2 * ((s.miejsce.x * KIERUNEK.x + s.miejsce.z * KIERUNEK.y) / OKRES - podmuch.x), wPoprzek = 2 * ((s.miejsce.x * BOK.x + s.miejsce.z * BOK.y + s.miejsce.y) / OKRES - podmuch.y);
                float bok = Probka(pole, N, wzdluz, wPoprzek + 0.37f, false) - 0.5f, gora = Probka(pole, N, wzdluz, wPoprzek + 0.71f, false) - 0.5f;
                var f = new Vector3(KIERUNEK.x * parcie, 0, KIERUNEK.y * parcie) + 1.6f * u * new Vector3(BOK.x * bok + KIERUNEK.x * gora, gora, BOK.y * bok + KIERUNEK.y * gora);
                f = s.ugiecie * (f - s.os * Vector3.Dot(f, s.os)); // gałąź ugina się w poprzek, nie wydłuża
                float w = 2 * Mathf.PI * s.hz;
                Vector3 x = stan[i].koniec, v = predkosc[i];
                for (int k = 0; k < kroki; k++) { v += h * (w * w * (f - x) - 2 * s.tlumienie * w * v); x += h * v; }
                if (sila == 0) x = v = Vector3.zero;
                predkosc[i] = v;
                Vector4 nasada = s.rodzic < 0 ? Vector4.zero : stan[s.rodzic].nasada + stan[s.rodzic].koniec * s.naRodzicu;
                nasada.w = u;
                stan[i] = new Stan { nasada = nasada, koniec = x };
            }
            (teraz, byly) = (byly, teraz);
            teraz.SetData(stan);
            Wystaw(fazaByla, podmuchByl);
        }

        /// <summary>O ile średnio odgięte są końce pni, gałęzi i pnączy [m], do prób</summary>
        public float Ugiecie() { float s = 0; foreach (var x in stan) s += ((Vector3)x.koniec).magnitude; return s / stan.Length; }

        void Wystaw(Vector4 fazaByla, Vector4 podmuchByl)
        {
            Shader.SetGlobalBuffer(SPREZYNY, teraz); Shader.SetGlobalBuffer(BYLY, byly);
            Shader.SetGlobalVector(FAZA, faza); Shader.SetGlobalVector(FAZA_BYLA, fazaByla);
            Shader.SetGlobalVector(PODMUCH, podmuch); Shader.SetGlobalVector(PODMUCH_BYL, podmuchByl);
            Shader.SetGlobalTexture(POLE, obrazPola);
        }
    }
}
