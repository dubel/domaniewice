using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Domaniewice
{
    /// <summary>Pęknięcie podwórka, z którego wychodzą. Kształt liczy Rozdarcie.hlsl, tutaj są siatki, otwieranie i blask, który pada na dom</summary>
    public class Rozdarcie
    {
        public static readonly Vector3 SRODEK = new(-7.6f, 0, 2.6f);
        const float DLUGOSC = 4.6f, SZEROKOSC = 1.15f, KURS = 74; // długa oś prawie równolegle do ściany
        static readonly int KSZTALT = Shader.PropertyToID("_RozdarcieWymiar"), GDZIE = Shader.PropertyToID("_RozdarcieSrodek"), KOLOR = Shader.PropertyToID("_PiekloKolor"), MIEJSCE = Shader.PropertyToID("_PiekloMiejsce");

        readonly GameObject g;
        readonly List<Mesh> siatki = new();
        readonly Czastki czastki;
        readonly Vector3 os, bok;
        readonly float grunt;
        float czas, iskry;
        /// <summary>Otwarcie teraz i dokąd zmierza</summary>
        public float t { get; private set; }
        public float cel, tempo = 0.16f;
        public Vector3 Srodek => new(SRODEK.x, grunt, SRODEK.z);

        public Rozdarcie(Transform rodzic, Material czelusc, Material wal, Material plomien, Czastki czastki)
        {
            this.czastki = czastki;
            os = Quaternion.Euler(0, KURS - 90, 0) * Vector3.forward * -1;
            os = new Vector3(Mathf.Cos(KURS * Mathf.Deg2Rad), 0, Mathf.Sin(KURS * Mathf.Deg2Rad));
            bok = new Vector3(os.z, 0, -os.x); // w układzie three to (−kz, kx)
            grunt = Grunt(SRODEK);
            g = new GameObject("Rozdarcie");
            g.transform.SetParent(rodzic, false);
            Siatka("czeluść", czelusc, 60, 12, (u, k) => (new Vector3(u, Grunt(Punkt(u, (k * 2 - 1) * SZEROKOSC)), k * 2 - 1), k));
            foreach (int s in new[] { -1, 1 }) Siatka("wał", wal, 150, 14, (u, k) => (new Vector3(u, Grunt(Punkt(u, s * (SZEROKOSC * 0.8f + k * 0.7f))), s), k * k));
            foreach (float v in new[] { -0.45f, 0.1f, 0.5f }) Siatka("płomienie", plomien, 60, 8, (u, k) => (new Vector3(u, Grunt(Punkt(u, 0)) - 0.25f, v), k));
            Zeruj();

            void Siatka(string nazwa, Material m, int nu, int nk, System.Func<float, float, (Vector3 p, float k)> f)
            {
                var pp = new List<Vector3>(); var uv = new List<Vector2>(); var ii = new List<int>();
                for (int i = 0; i <= nu; i++) for (int j = 0; j <= nk; j++)
                {
                    var (p, k) = f(Mathf.Lerp(-DLUGOSC, DLUGOSC, i / (float)nu), j / (float)nk);
                    pp.Add(p); uv.Add(nazwa == "wał" ? new(k, 0) : new(0, k));
                    if (i < nu && j < nk) { int a = i * (nk + 1) + j, b = a + nk + 1; ii.AddRange(new[] { a, b, a + 1, a + 1, b, b + 1 }); }
                }
                var me = new Mesh { name = nazwa }; me.SetVertices(pp); me.SetUVs(0, uv); me.SetTriangles(ii, 0);
                me.bounds = new Bounds(new Vector3(SRODEK.x, grunt + 1, SRODEK.z), new Vector3(2 * DLUGOSC + 2, 5, 2 * DLUGOSC + 2));
                siatki.Add(me);
                var o = new GameObject(nazwa); o.transform.SetParent(g.transform, false);
                o.AddComponent<MeshFilter>().sharedMesh = me;
                var r = o.AddComponent<MeshRenderer>();
                (r.sharedMaterial, r.shadowCastingMode) = (m, UnityEngine.Rendering.ShadowCastingMode.Off);
            }
        }

        static float Grunt(Vector3 p) => Physics.Raycast(new Vector3(p.x, 3, p.z), Vector3.down, out var h, 8, Skrzydla.PRZESZKODY) ? h.point.y : 0;
        Vector3 Punkt(float u, float v) => SRODEK + os * u + bok * v;

        /// <summary>Miejsce na brzegu, z którego ktoś wychodzi, i kierunek na zewnątrz</summary>
        public (Vector3 p, Vector3 dokad) Brzeg(float u, bool doDomu)
        {
            var k = bok * (Vector3.Dot(bok, Vector3.right) > 0 == doDomu ? 1 : -1);
            var p = Punkt(u * DLUGOSC, 0) + k * 0.25f;
            p.y = Grunt(p);
            return (p, k);
        }

        public void Zeruj() { t = cel = 0; Ustaw(); }

        public void Krok(float dt)
        {
            czas += dt;
            t = Mathf.MoveTowards(t, cel, dt * tempo);
            Ustaw();
            if (t <= 0) return;
            for (iskry += dt * 46 * t; iskry > 1; iskry--)
                czastki.Iskry(Punkt(Random.Range(-0.8f, 0.8f) * DLUGOSC * t, 0) + Vector3.up * (grunt - 0.1f), new(0.4f, 0.05f, 0.4f), Vector3.up * Random.Range(1.2f, 3.6f), 1, 1.4f);
        }

        void Ustaw()
        {
            g.SetActive(t > 0);
            Shader.SetGlobalVector(GDZIE, new Vector4(SRODEK.x, -SRODEK.z, os.x, -os.z));
            Shader.SetGlobalVector(KSZTALT, new Vector4(DLUGOSC, SZEROKOSC, t, czas));
            // Migotanie: powolne falowanie i szybki trzepot
            float drzy = 0.82f + 0.24f * (Mathf.PerlinNoise(czas * 1.7f, 0.3f) - 0.5f) + 0.22f * (Mathf.PerlinNoise(czas * 7.3f, 4.1f) - 0.5f);
            Shader.SetGlobalVector(KOLOR, new Vector3(1, 0.17f, 0.035f) * (t * t * drzy * 0.95f));
            Shader.SetGlobalVector(MIEJSCE, new Vector4(SRODEK.x, grunt + 0.85f, -SRODEK.z, 4.5f));
        }

        public void Zwolnij() { Zeruj(); foreach (var m in siatki) Object.Destroy(m); Object.Destroy(g); }
    }
}
