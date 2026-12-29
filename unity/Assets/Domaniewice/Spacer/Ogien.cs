using System;
using System.Linq;
using UnityEngine;

namespace Domaniewice
{
    /// <summary>
    /// Ogień w piecu kuchennym (port web/ogien.js): rozpala się po otwarciu drzwiczek paleniska, gaśnie po zamknięciu.
    /// Żar, płomienie i szczeliny fajerek rysuje Ogien.shader, a blask na izbie liczy swiatloOgnia w Swiatlo.hlsl.
    /// </summary>
    public class Ogien
    {
        /// <summary>Komora paleniska (otwór w płaszczyźnie hi.z), fajerki (miejsce, siła) i promienie szczelin między kręgami; osie three</summary>
        [Serializable] public class Palenisko { public Vector3 lo, hi; public Vector4[] fajerki; public Vector4 szczeliny; }

        const float ROZPALANIE = 3.2f, GASNIECIE = 1.1f; // sekundy
        const int BRYL = 58, PLOMIENI = 9;
        static readonly int KOLOR = Shader.PropertyToID("_OgienKolor"), CZAS = Shader.PropertyToID("_Czas"), MOC = Shader.PropertyToID("_Moc"), JASNOSC = Shader.PropertyToID("_Jasnosc");

        readonly Skrzydla.Skrzydlo skrzydlo;
        readonly MeshRenderer[] czesci;
        float czas, dawne = -1;
        public float moc { get; private set; }
        public Vector3 kolor { get; private set; }
        public bool Widac => czesci[0].enabled;
        public Vector3 Miejsce => skrzydlo.Miejsce;

        public Ogien(Transform rodzic, Shader shader, Skrzydla.Skrzydlo skrzydlo, Palenisko p)
        {
            this.skrzydlo = skrzydlo;
            long ziarno = 7;
            float los(float a, float b) { ziarno = ziarno * 16807 % 2147483647; return a + ziarno / 2147483647f * (b - a); }

            var brylka = Kula();
            var w = new Vector3[BRYL * brylka.Length]; var pion = new Vector4[w.Length];
            for (int i = 0; i < BRYL; i++)
            {
                float r = los(0.008f, 0.017f), x = los(p.lo.x + 0.012f, p.hi.x - 0.012f), y = p.lo.y + 0.030f + r * 0.7f + 0.016f * los(0, 1), z = los(p.lo.z + 0.03f, p.hi.z - 0.045f);
                var o = Quaternion.AngleAxis(los(0, 3) * Mathf.Rad2Deg, Vector3.right) * Quaternion.AngleAxis(los(0, 6) * Mathf.Rad2Deg, Vector3.up) * Quaternion.AngleAxis(los(0, 3) * Mathf.Rad2Deg, Vector3.forward);
                for (int k = 0; k < brylka.Length; k++)
                {
                    var q = brylka[k] * (0.75f + 0.5f * Mathf.PerlinNoise(brylka[k].x * 1.7f + i * 3.1f, brylka[k].y * 1.7f + brylka[k].z * 1.3f + i * 7.7f));
                    w[i * brylka.Length + k] = new Vector3(x, y, z) + o * Vector3.Scale(q, new Vector3(r, r * 0.8f, r * 1.15f));
                    pion[i * brylka.Length + k] = new Vector4((o * brylka[k]).y, 0);
                }
            }
            var komora = new Bounds(Efekty.Three((p.lo + p.hi) / 2), p.hi - p.lo + Vector3.one * 0.1f);
            var zar = new Mesh { name = "zar", vertices = w };
            zar.SetUVs(1, pion);
            zar.SetTriangles(Enumerable.Range(0, w.Length).ToArray(), 0);
            zar.bounds = komora;

            var plomienie = new (Vector3, Vector4)[PLOMIENI];
            for (int i = 0; i < PLOMIENI; i++)
            {
                var dane = new Vector4(los(0, 60), los(0.055f, 0.10f), los(0.10f, 0.185f));
                plomienie[i] = (new Vector3(los(p.lo.x + 0.040f, p.hi.x - 0.040f), p.lo.y + 0.034f, p.lo.z + 0.05f + i / (PLOMIENI - 1f) * (p.hi.z - p.lo.z - 0.12f)), dane);
            }
            // Fajerki: żar prześwituje szczelinami między kręgami. Czworokąt leży tuż nad nimi i rysuje same szczeliny, rowek na pogrzebacz i poświatę na metalu
            float R = p.szczeliny.w + 0.03f;
            var plyta = p.fajerki.Select(f => (new Vector3(f.x, f.y + 0.0006f, f.z), new Vector4(f.w, 0))).ToArray();
            var naPlycie = new Bounds(Efekty.Three(p.fajerki[0]), Vector3.zero);
            foreach (var f in p.fajerki) naPlycie.Encapsulate(new Bounds(Efekty.Three(f), new Vector3(2 * R, 0.02f, 2 * R)));

            czesci = new[]
            {
                Efekty.Obiekt(rodzic, "ogien_zar", zar, shader, "_ZAR", 2000),
                Efekty.Obiekt(rodzic, "ogien_plomien", Efekty.Karty(plomienie, new Rect(-0.5f, 0, 1, 1), komora), shader, "_PLOMIEN", 3005),
                Efekty.Obiekt(rodzic, "ogien_fajerki", Efekty.Karty(plyta, new Rect(-R, -R, 2 * R, 2 * R), naPlycie), shader, "_FAJERKI", 3004),
            };
            var m = czesci[0].sharedMaterial;
            m.SetFloat("_Cel_", 0); m.SetFloat("_CelA_", 0); m.SetFloat("_ZapisGlebi", 1);
            czesci[2].sharedMaterial.SetVector("_Szczeliny", p.szczeliny);
            Shader.SetGlobalVector("_OgienLo", p.lo);
            Shader.SetGlobalVector("_OgienHi", p.hi);
            Shader.SetGlobalVector("_OgienFajerka", (Vector3)p.fajerki[0]);
            Krok(0, false);
        }

        /// <summary>Dwudziestościan z każdą ścianą podzieloną na cztery, jednostkowy promień, bez indeksów</summary>
        static Vector3[] Kula()
        {
            float t = (1 + Mathf.Sqrt(5)) / 2;
            Vector3[] v = { new(-1, t, 0), new(1, t, 0), new(-1, -t, 0), new(1, -t, 0), new(0, -1, t), new(0, 1, t), new(0, -1, -t), new(0, 1, -t), new(t, 0, -1), new(t, 0, 1), new(-t, 0, -1), new(-t, 0, 1) };
            int[] s = { 0, 11, 5, 0, 5, 1, 0, 1, 7, 0, 7, 10, 0, 10, 11, 1, 5, 9, 5, 11, 4, 11, 10, 2, 10, 7, 6, 7, 1, 8, 3, 9, 4, 3, 4, 2, 3, 2, 6, 3, 6, 8, 3, 8, 9, 4, 9, 5, 2, 4, 11, 6, 2, 10, 8, 6, 7, 9, 8, 1 };
            return Enumerable.Range(0, 20).SelectMany(i =>
            {
                Vector3 a = v[s[i * 3]], b = v[s[i * 3 + 1]], c = v[s[i * 3 + 2]], ab = a + b, bc = b + c, ca = c + a;
                return new[] { a, ab, ca, ab, b, bc, ca, bc, c, ab, bc, ca };
            }).Select(x => x.normalized).ToArray();
        }

        /// <summary>ciemno: noc bez żarówki, ekspozycja jest wtedy największa</summary>
        public void Krok(float dt, bool ciemno)
        {
            bool pali = skrzydlo.cel == 1, skok = skrzydlo.t == 1 && dawne == 0; // przestawione od razu (-ruch palenisko)
            dawne = skrzydlo.t;
            moc = Mathf.Clamp01(skok ? 1 : moc + (pali ? skrzydlo.t > 0.35f ? dt / ROZPALANIE : 0 : -dt / GASNIECIE));
            foreach (var c in czesci) c.enabled = moc > 0;
            float t = czas = (czas + dt) % 600, m = Mathf.SmoothStep(0, 1, moc);
            float migot = 0.84f + 0.10f * Mathf.Sin(t * 7.3f + 2 * Mathf.Sin(t * 2.1f)) + 0.06f * Mathf.Sin(t * 17.9f + 1.7f * Mathf.Sin(t * 5.3f));
            // Jasność to luminancja żaru wobec światła w izbie: ma świecić, ale nie wypalać się do bieli
            foreach (var c in czesci) { var x = c.sharedMaterial; x.SetFloat(CZAS, t); x.SetFloat(MOC, m); x.SetFloat(JASNOSC, ciemno ? 0.021f : 0.05f); }
            kolor = new Vector3(1, 0.40f, 0.11f) * (0.3f * m * migot * Efekty.Prog(0.1f, 0.9f, skrzydlo.t)); // blask wychodzi otworem, więc uchylone drzwiczki go przysłaniają
            Shader.SetGlobalVector(KOLOR, kolor);
        }
    }

    /// <summary>
    /// Lampa naftowa na lodówce (port web/lampki.js). Płaski knot leży wzdłuż osi x; klosz: siatka z materiałem banka_lampy.
    /// Blask na kuchni liczy swiatloNafty w Swiatlo.hlsl.
    /// </summary>
    public class LampaNaftowa
    {
        public const float ZAPALKA = 0.95f;
        const float ROZPALANIE = 1.6f, GASNIECIE = 0.35f; // potarcie i przyłożenie zapałki, wzrost płomienia, zdmuchnięcie [s]
        static readonly int KOLOR = Shader.PropertyToID("_NaftaKolor"), SWIECENIE = Shader.PropertyToID("_Swiecenie"), CZAS = Shader.PropertyToID("_Czas"), MOC = Shader.PropertyToID("_Moc"), JASNOSC = Shader.PropertyToID("_Jasnosc"), CHWIANIE = Shader.PropertyToID("_Chwianie");

        readonly Material klosz;
        readonly MeshRenderer plomien;
        float zwloka, czas, podmuch = 9, nastepny = 3, sila = 0.5f;
        public bool wl { get; private set; }
        public float moc { get; private set; }
        public Vector3 kolor { get; private set; }
        public readonly Vector3 miejsce; // płomień, układ Unity
        public readonly Bounds pudlo; // cel dla celownika
        public bool Widac => plomien.enabled;
        public string Opis => wl ? "zgaś lampę naftową" : "zapal lampę naftową";

        public LampaNaftowa(Transform rodzic, Shader shader, MeshRenderer klosz)
        {
            this.klosz = klosz.sharedMaterial;
            var b = klosz.bounds;
            var knot = new Vector3(b.center.x, b.min.y + 0.037f, b.center.z);
            miejsce = knot + Vector3.up * 0.016f;
            pudlo.SetMinMax(new Vector3(b.center.x - 0.075f, b.min.y - 0.12f, b.center.z - 0.075f), new Vector3(b.center.x + 0.075f, b.max.y, b.center.z + 0.075f));
            plomien = Efekty.Obiekt(rodzic, "nafta_plomien", Efekty.Karty(new[] { (Efekty.Three(knot), new Vector4(0, 0.056f, 0.062f)) }, new Rect(-0.5f, 0, 1, 1), new Bounds(miejsce, Vector3.one * 0.15f)), shader, "_NAFTA", 3005);
            Shader.SetGlobalVector("_NaftaMiejsce", Efekty.Three(miejsce));
            Krok(0, false);
        }

        public void Przelacz(bool natychmiast = false)
        {
            wl = !wl;
            if (natychmiast) moc = wl ? 1 : 0; else zwloka = wl ? ZAPALKA : 0.12f;
        }

        public void Krok(float dt, bool ciemno)
        {
            zwloka = Mathf.Max(0, zwloka - dt);
            if (zwloka == 0) moc = Mathf.Clamp01(moc + (wl ? dt / ROZPALANIE : -dt / GASNIECIE));
            plomien.enabled = moc > 0;
            float t = czas = (czas + dt) % 600;
            // Zwykle pali się równo i tylko lekko faluje; co kilka sekund przeciąg albo pęcherzyk nafty nim szarpnie
            podmuch += dt;
            if (podmuch > nastepny) { podmuch = 0; nastepny = 2.5f + 6 * UnityEngine.Random.value; sila = 0.35f + 0.65f * UnityEngine.Random.value; }
            float ch = Mathf.Min(1, sila * Mathf.Exp(-podmuch * 2.2f) * Mathf.Min(1, podmuch * 8) + 0.6f * (wl ? 1 - moc : 0)), m = Mathf.SmoothStep(0, 1, moc);
            float migot = 0.93f + 0.045f * Mathf.Sin(t * 2.3f + 1.6f * Mathf.Sin(t * 0.9f)) + 0.02f * Mathf.Sin(t * 11.7f + 2 * Mathf.Sin(t * 3.1f)) + ch * 0.26f * Mathf.Sin(t * 31 + 3 * Mathf.Sin(t * 13)) - 0.10f * ch;
            var x = plomien.sharedMaterial;
            x.SetFloat(CZAS, t); x.SetFloat(MOC, m); x.SetFloat(CHWIANIE, ch); x.SetFloat(JASNOSC, (ciemno ? 0.018f : 0.040f) * (0.9f + 0.1f * migot));
            kolor = new Vector3(1, 0.50f, 0.17f) * (0.06f * m * migot);
            Shader.SetGlobalVector(KOLOR, kolor);
            Vector4 szklo = new Vector3(1, 0.52f, 0.18f) * (0.006f * m * migot); // szkło łapie poświatę
            szklo.w = -1;
            klosz.SetVector(SWIECENIE, szklo);
        }
    }
}
