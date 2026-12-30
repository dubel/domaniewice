using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Domaniewice
{
    /// <summary>
    /// Czołówka fabuły: auto mija przejazd, kapliczkę, stację i wierzbę, zaczyna stukać i dymić, a pod domem gaśnie. Bohater mówi z offu, po co przyjechał.
    /// Działa tylko z pełną okolicą (Swiat.Jest). Pozycja auta i kamery zależy wyłącznie od czasu ujęcia.
    /// </summary>
    public class Intro
    {
        class Ujecie
        {
            public float czas, od, v0, v1, jedzie; // jedzie: po tylu sekundach prędkość dochodzi do v1 i już się nie zmienia
            public Func<float, (Vector3 oko, Vector3 na, float pole)> kamera;
            public string[] kwestie = new string[0];
            public (float kiedy, string co)[] dzieje = new (float, string)[0];
            public float Droga(float t) { float u = Mathf.Min(t, jedzie); return od + v0 * u + (v1 - v0) * u * u / (2 * jedzie) + v1 * (t - u); }
            public float Predkosc(float t) => Mathf.Lerp(v0, v1, t / jedzie);
        }
        const float ROZSTAW = 1.24f, PARKUJE = 9, ZJAZD = 0.35f;

        readonly Fabula f;
        readonly Auto auto;
        readonly Vector2[] trasa = Swiat.trasa;
        readonly float[] dl;
        readonly Ujecie[] ujecia;
        readonly List<Dzwiek.Tlo> tla = new();
        Dzwiek.Tlo jazda, stuk;
        float t, dym, dymi;
        int nr = -1, dzialo, kwestia;
        public int Numer => nr;
        public static int Ile => 7;
        /// <summary>Ile czerni na wierzchu: cięcia przez krótką czerń i koniec</summary>
        public float Czern { get; private set; }
        public bool Koniec => nr >= ujecia.Length;

        Vector2 Punkt(float s)
        {
            int i = Mathf.Clamp(Array.BinarySearch(dl, s) is var k && k < 0 ? ~k : k, 1, dl.Length - 1);
            return Vector2.LerpUnclamped(trasa[i - 1], trasa[i], Mathf.Clamp((s - dl[i - 1]) / (dl[i] - dl[i - 1]), -1, 2));
        }
        Vector2 Kierunek(float s) => (Punkt(s + 1) - Punkt(s - 1)).normalized;
        float Przy(Vector2 p) => dl[Enumerable.Range(0, trasa.Length).OrderBy(i => (trasa[i] - p).sqrMagnitude).First()];
        static Vector3 N(Vector2 p, float h) => Swiat.Ziemia(p) + Vector3.up * h;

        public Intro(Fabula f)
        {
            (this.f, auto) = (f, f.auto);
            dl = new float[trasa.Length];
            for (int i = 1; i < dl.Length; i++) dl[i] = dl[i - 1] + (trasa[i] - trasa[i - 1]).magnitude;
            Swiat.Miejsce prz = Swiat.Wez("przejazd"), kap = Swiat.Wez("kapliczka"), wie = Swiat.Wez("wierzba"), sta = Swiat.Wez("stacja");
            float P = Przy(prz.na), K = Przy(kap.na), S = Przy(sta.na), W = Przy(wie.na), koniec = dl[^1], brama = dl[Enumerable.Range(0, trasa.Length).First(i => i * 2 > trasa.Length && trasa[i].magnitude < 52)];
            Vector3 A(float x, float y, float z) => auto.transform.position + auto.transform.rotation * new Vector3(x, y, z);
            Vector2 zaKap = (kap.na - kap.nogi).normalized, drogaS = Punkt(S), odStacji = (drogaS - sta.na).normalized;
            Vector3 kapO = N(kap.na - zaKap * 15.5f, 1.3f), kapC = N(kap.na, 1.7f), staO = N(drogaS + odStacji * 5 + Kierunek(S) * 9, 1.8f), staC = N(sta.na, 3.0f), prO = N(prz.nogi, 1.15f), podO = N(new(-15, -2.6f), 1.35f), kon = N(new(17.8f, -3.7f), 1.35f), kon2 = N(new(17.3f, -2.7f), 1.45f);
            ujecia = new[]
            {
                new Ujecie { czas = 7, od = P - 46, v0 = 10, v1 = 11, kamera = u => (prO, A(0, 0.7f, 0) + Vector3.up * 0.5f, 34), kwestie = new[] { "intro1" }, dzieje = new[] { (4.0f, "przejazd_tory") } },
                new Ujecie { czas = 7, od = K - 190, v0 = 11.5f, v1 = 11.5f, kamera = u => (A(1.1f, 2.3f + 0.3f * u, -7.8f - 0.25f * u), A(0, 0.9f, 14), 55), kwestie = new[] { "intro2" } },
                new Ujecie { czas = 6.5f, od = K - 46, v0 = 11.5f, v1 = 11.5f, kamera = u => (kapO, kapC + Vector3.up * 0.05f * u, 36 - 0.9f * u), kwestie = new[] { "intro3" } },
                new Ujecie { czas = 6.5f, od = S - 42, v0 = 11.5f, v1 = 10.5f, kamera = u => (staO, staC + Vector3.up * 0.2f * u, 44), kwestie = new[] { "intro4" } },
                new Ujecie { czas = 8, od = W - 34, v0 = 10, v1 = 6, kamera = u => (A(1.9f - 0.12f * u, 1.35f, 6.6f - 0.2f * u), A(0, 0.85f, 0.4f), 50), kwestie = new[] { "intro5" }, dzieje = new[] { (0.8f, "stukanie"), (2.8f, "dym") } },
                new Ujecie { czas = 8.5f, od = brama, v0 = 5, v1 = 3.6f, kamera = u => (podO, A(0, 0.8f, 0), 44), kwestie = new[] { "intro6" } },
                new Ujecie { czas = 13, od = koniec - 15, v0 = 4.4f, v1 = 0, jedzie = 30 / 4.4f, kamera = u => (Vector3.Lerp(kon, kon2, Mathf.SmoothStep(0, 1, u / 13)), A(0, 0.75f, 0.6f), 50), dzieje = new[] { (5.4f, "gasnie"), (7.2f, "kwestia") } },
            };
            foreach (var u in ujecia) if (u.jedzie == 0) u.jedzie = u.czas;
            auto.Kolizje(false);
            auto.Swiec(Auto.Swiatla.Mijania, true);
            Nastepne();
            Ustaw();
        }

        void Nastepne()
        {
            nr++; t = 0; dzialo = kwestia = 0;
            Obraz.ciecie = true;
            if (Koniec) return;
            if (jazda == null) { tla.Add(jazda = f.dom.dzwiek.Rozpocznij("jazda", 1.0f, 0.8f)); jazda.zasieg = 7; }
        }

        /// <summary>Następna klatka</summary>
        public void Krok(float dt)
        {
            if (Koniec) return;
            t += dt;
            var u = ujecia[nr];
            if (t >= u.czas) { Nastepne(); if (Koniec) { Czern = 1; return; } u = ujecia[nr]; }
            if (kwestia < u.kwestie.Length && t > 0.5f) f.narrator.Powiedz(u.kwestie[kwestia++]);
            if (dzialo < u.dzieje.Length && t > u.dzieje[dzialo].kiedy) Dziej(u.dzieje[dzialo++].co);
            Ustaw();
            Vector3 maska = auto.Silnik;
            foreach (var x in tla) x.skad = maska;
            float v = u.Predkosc(t);
            jazda.wysokosc = Mathf.Lerp(0.42f, 1.05f, v / 11.5f);
            if (stuk != null) stuk.wysokosc = Mathf.Lerp(0.6f, 1.2f, v / 9);
            if (dymi > 0)
            {
                dymi = Mathf.Min(1, dymi + dt * 0.12f);
                for (dym += dt * (8 + 22 * dymi); dym > 1; dym--) f.czastki.Dym(maska + auto.transform.right * UnityEngine.Random.Range(-0.6f, 0.6f) + auto.transform.forward * UnityEngine.Random.Range(-0.35f, 0.3f), auto.transform.forward * (v * 0.55f), dymi);
            }
            Czern = Mathf.Max(1 - t / ZJAZD, nr == ujecia.Length - 1 ? Mathf.InverseLerp(u.czas - 1.6f, u.czas - 0.2f, t) : 1 - (u.czas - t) / ZJAZD);
        }

        void Dziej(string co)
        {
            var dz = f.dom.dzwiek;
            switch (co)
            {
                case "stukanie": tla.Add(stuk = dz.Rozpocznij("stukanie", 1.0f, 2.5f)); stuk.zasieg = 7; break;
                case "dym": dymi = 0.2f; dz.Odtworz("syk_pary", auto.Silnik, 0.5f, 1.1f, 6); break;
                case "gasnie": auto.Swiec(Auto.Swiatla.Zgaszone); (jazda.cel, jazda.czas) = (0, 0.25f); if (stuk != null) (stuk.cel, stuk.czas) = (0, 0.6f); dz.Odtworz("gasnie", auto.Silnik, 1, 1, 7); dz.Odtworz("syk_pary", auto.Silnik, 0.9f, 1, 7, 1.6f); break;
                case "kwestia": f.narrator.Powiedz("intro7"); break;
                default: dz.Odtworz(co, auto.transform.position, 0.9f, 1, 9); break;
            }
        }

        void Ustaw()
        {
            var u = ujecia[nr];
            float s = u.Droga(t), v = u.Predkosc(t);
            Vector2 tyl = Punkt(s - ROZSTAW), przod = Punkt(s + ROZSTAW);
            Vector3 a = Swiat.Ziemia(tyl), b = Swiat.Ziemia(przod);
            auto.Jedz((a + b) / 2, Quaternion.LookRotation(b - a), Mathf.SmoothStep(0, 1, Mathf.InverseLerp(dl[^1] - PARKUJE, dl[^1], s)), s, Vector2.SignedAngle(Kierunek(s + 3), Kierunek(s)) * 1.3f, v, stuk != null ? 1 : 0);
            auto.hamuje = u.v1 < u.v0 && t < u.jedzie && t > 0.35f;
            var (oko, na, pole) = u.kamera(t);
            var k = f.dom.kamera;
            // Statyw, ale trzymany w rękach: drobny dryf
            na += new Vector3(Mathf.Sin(t * 0.9f) * 0.012f, Mathf.Sin(t * 1.3f + 1) * 0.010f, 0) * (na - oko).magnitude * 0.3f;
            k.transform.SetPositionAndRotation(oko, Quaternion.LookRotation(na - oko));
            k.fieldOfView = pole;
            (Obraz.wnetrze, Obraz.noc) = (0, 0);
        }

        /// <summary>Przeskakuje do ujęcia (próby i kadry)</summary>
        public void Przewin(int ujecie, float chwila) { nr = ujecie - 1; Nastepne(); t = chwila; dzialo = ujecia[nr].dzieje.Count(x => x.kiedy < chwila); if (nr >= 4 && stuk == null) { Dziej("stukanie"); Dziej("dym"); } if (nr > 4) dymi = 0.7f; Ustaw(); }

        /// <summary>Auto wraca na postój, dźwięki cichną</summary>
        public void Zakoncz()
        {
            foreach (var x in tla) (x.cel, x.czas) = (0, 0.3f);
            auto.Zaparkuj(); auto.Zeruj();
            Obraz.ciecie = true;
        }
    }
}
