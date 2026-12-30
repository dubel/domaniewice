using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Domaniewice
{
    /// <summary>
    /// Co się w domu dzieje: używanie drzwi, mebli i włączników, zmiana pory i pogody, wiatr w oknach i firankach, żaróweczka w lodówce.
    /// Sterowanie (Spacer) i menu wołają to samo. Tryby narzędzi wyłączają ten składnik, żeby kadry były powtarzalne.
    /// </summary>
    public class Dom : MonoBehaviour
    {
        public Swiatlo swiatlo;
        public Skrzydla skrzydla;
        public Dzwiek dzwiek;
        public Efekty efekty;
        public Camera kamera;
        public MeshRenderer zaroweczka, oprawka; // w lodówce
        public Celownik celownik { get; private set; }
        /// <summary>Bez prądu włączniki tylko pstrykają, a telewizor milczy</summary>
        [NonSerialized] public bool prad = true;
        /// <summary>Fabuła może sama obsłużyć skrzydło (zabite deskami, wpuszczenie); true: dom już nic nie robi</summary>
        [NonSerialized] public Func<Skrzydla.Skrzydlo, bool> przechwyc;
        /// <summary>Użycie rzeczy, którą trzeba przytrzymać</summary>
        [NonSerialized] public Action<Celownik.Rzecz> praca;
        /// <summary>Thalia na podwórku, jeśli jest w scenie</summary>
        [NonSerialized] public Auto auto;
        /// <summary>Krótki napis dla gracza</summary>
        public event Action<string> komunikat;

        public static readonly string[] OKNA = { "okno_W1_l", "okno_W2_l", "okno_W3_l" };
        static readonly int SIEN = Shader.PropertyToID("_ZamknietaSien"), WIATR = Shader.PropertyToID("_FirankiWiatr"), CZAS = Shader.PropertyToID("_FirankiCzas"), KOLOR = Shader.PropertyToID("_Kolor"),
            LODOWKA = Shader.PropertyToID("_LodowkaKolor"), UCHYL = Shader.PropertyToID("_LodowkaUchyl");
        Skrzydla.Skrzydlo dwor, lodowka;
        Skrzydla.Skrzydlo[] okna;
        Vector3 wiatr = Vector3.one * 0.008f;
        float czas, faza;
        bool swieci;
        string pogodaPrzed;

        void Awake()
        {
            celownik = new Celownik(skrzydla, swiatlo,
                new Celownik.Rzecz { pudlo = efekty.tv.pudlo, opis = () => efekty.tv.Opis, uzyj = () => { if (prad) efekty.tv.Przelacz(); else dzwiek.Graj("pstryk", 0.4f, 0.9f); } },
                new Celownik.Rzecz { pudlo = efekty.nafta.pudlo, opis = () => efekty.nafta.Opis, uzyj = efekty.PrzelaczNafte });
            dwor = skrzydla.Wez("drzwi_dwor");
            lodowka = skrzydla.Wez("lodowka");
            okna = OKNA.Select(skrzydla.Wez).ToArray();
            Stan();
        }

        void Update()
        {
            float dt = Mathf.Min(Time.deltaTime, 0.1f);
            skrzydla.Krok(dt);
            Stan();
            Firanki(dt);
            efekty.Krok(dt);
        }

        /// <summary>To, co zależy od położenia skrzydeł: ciemna sień i światło w lodówce</summary>
        public void Stan()
        {
            Shader.SetGlobalFloat(SIEN, dwor.t);
            bool wl = lodowka.t > 0.04f; // wyłącznik krańcowy
            if (wl != swieci && isActiveAndEnabled) dzwiek.Graj("pstryk", 0.12f, 1.5f, pan: Pan(lodowka.Miejsce));
            swieci = wl;
            bool ciemno = swiatlo.pora == "noc" && !swiatlo.lampy.Contains("kuchnia");
            zaroweczka.enabled = oprawka.enabled = lodowka.t > 0;
            zaroweczka.sharedMaterial.SetVector(KOLOR, new Vector3(1, 0.80f, 0.52f) * (wl ? ciemno ? 0.35f : 1.3f : 0.004f));
            oprawka.sharedMaterial.SetVector(KOLOR, new Vector3(0.10f, 0.08f, 0.055f) * (wl ? ciemno ? 0.35f : 1 : 0.1f));
            Shader.SetGlobalVector(LODOWKA, wl ? new Vector3(1, 0.80f, 0.54f) * 0.042f : Vector3.zero);
            Shader.SetGlobalFloat(UCHYL, Mathf.SmoothStep(0, 1, (lodowka.t - 0.1f) / 0.7f));
        }

        /// <summary>Port web/firanki.js. Siła = wychylenie dołu w metrach: szczelina w zamkniętym oknie, przeciąg w otwartym, do tego podmuch, który rusza skrzydłem</summary>
        public Vector3 Firanki(float dt)
        {
            czas += dt;
            float sila = swiatlo.pogoda switch { "mgła" => 0.55f, "deszcz" => 1.35f, "burza" => 1.8f, _ => 1 };
            for (int i = 0; i < 3; i++)
            {
                var s = okna[i];
                float t = czas + i * 17.3f, zryw = 0.5f + 0.3f * Mathf.Sin(t * 0.43f) + 0.2f * Mathf.Sin(t * 1.07f + 2), otw = s.t * s.t;
                float cel = 0.008f + otw * (i == 2 ? 0.6f : 1) * // w kuchni pod oknem stoi zastawiony stół
                    (0.15f * zryw * sila + 0.16f * s.sila * Mathf.Pow(Mathf.Sin(Mathf.PI * s.podmuch), 2));
                wiatr[i] = Mathf.Lerp(wiatr[i], cel, 1 - Mathf.Exp(-dt * 1.8f));
            }
            faza += dt * (0.7f + 3 * Mathf.Max(wiatr.x, wiatr.y, wiatr.z)); // silniejszy wiatr, szybsza fala
            Shader.SetGlobalVector(WIATR, wiatr);
            Shader.SetGlobalFloat(CZAS, faza);
            return wiatr;
        }

        /// <summary>Wiatr szarpie najbliższym otwartym oknem, w deszczu mocniej; woła Dzwiek</summary>
        public (float sila, float blisko, float pan)? Powiew()
        {
            float Dal(Skrzydla.Skrzydlo s) => Vector3.Distance(s.Miejsce, kamera.transform.position);
            var o = skrzydla.lista.Where(x => x.typ == "okno" && x.t == 1 && x.podmuch == 1).OrderBy(Dal).FirstOrDefault();
            if (o == null || Dal(o) > 9) return null;
            float sila = swiatlo.pogoda switch { "deszcz" => 1.3f, "burza" => 1.6f, _ => 0.85f } * UnityEngine.Random.Range(0.7f, 1.2f);
            skrzydla.Powiew(o, sila);
            return (sila, 1 / (1 + Mathf.Pow(Dal(o) / 2.5f, 2)), Pan(o.Miejsce));
        }

        public float Pan(Vector3 p) => Mathf.Clamp(0.8f * Vector3.Dot((p - kamera.transform.position).normalized, kamera.transform.right), -0.8f, 0.8f);

        /// <summary>Jak bardzo słychać dwór: otwarte okna izby, a w sieni drzwi</summary>
        public float Otwarcie(Vector3 p)
        {
            float O(string n, float ile) => skrzydla.Wez(n).Otwarte ? ile : 0;
            return Mathf.Min(1, Wejscie.Izba(p) switch { "kuchnia" => O("okno_W3_l", 0.6f) + O("drzwi_kuchnia", 0.25f), "pokoj" => O("okno_W1_l", 0.6f) + O("okno_W2_l", 0.6f), _ => O("drzwi_dwor", 0.6f) });
        }

        /// <summary>Cały stan domu naraz i bez ruchu: skrzydła jak na nagraniu poza wymienionymi, tv: 0 wyłączony albo numer programu</summary>
        public void Ustaw(string pora, string pogoda, string[] lampy, string[] ruch, bool nafta, int tv)
        {
            if (!Swiatlo.PORY.Contains(pora) || !Swiatlo.POGODY.Contains(pogoda)) throw new ArgumentException($"Nie ma takiej pory albo pogody: {pora}, {pogoda}");
            (swiatlo.pora, swiatlo.pogoda, swiatlo.lampy, pogodaPrzed) = (pora, pogoda, lampy.ToList(), null);
            foreach (var s in skrzydla.lista) if (s.cel == 1 != (s.start ^ ruch.Contains(s.nazwa)) && (string.IsNullOrEmpty(s.para) || s.nazwa.EndsWith("_l"))) skrzydla.Przelacz(s, true);
            Stan();
            if (efekty.nafta.wl != nafta) efekty.nafta.Przelacz(true);
            if ((efekty.tv.wl ? efekty.tv.program + 1 : 0) != tv) efekty.tv.Ustaw(tv > 0 ? tv - 1 : null, true);
            swiatlo.Zmien();
        }

        // ---------- czynności

        public Celownik.Cel Cel() => celownik.Sprawdz(kamera.transform.position, kamera.transform.forward);

        public void Uzyj()
        {
            var c = Cel();
            if (c?.izba != null) PrzelaczLampe(c.izba);
            else if (c?.rzecz != null) { if (c.rzecz.trzymaj > 0 && praca != null) praca(c.rzecz); else c.rzecz.uzyj(); }
            else if (c != null && przechwyc?.Invoke(c.skrzydlo) != true) Przelacz(c.skrzydlo);
        }

        /// <summary>Światła auta, gdy stoi się przy nim</summary>
        public void PrzelaczAuto() { if (auto && auto.Obok(kamera.transform.position)) auto.Przelacz(); }

        public void Przelacz(Skrzydla.Skrzydlo s)
        {
            skrzydla.Przelacz(s);
            dzwiek.Skrzydlo(s.typ, !s.Otwarte, Skrzydla.Czas(s.typ), Pan(s.Miejsce), s.nazwa.StartsWith("kredens_gora"));
        }

        public void PrzelaczLampe(string izba)
        {
            if (!prad) { dzwiek.Graj("pstryk", 0.5f, 0.93f); return; }
            bool wl = !swiatlo.lampy.Remove(izba);
            if (wl) swiatlo.lampy.Add(izba);
            dzwiek.Graj("pstryk", 0.5f, wl ? 1 : 0.93f); // gaszenie odrobinę niżej
            swiatlo.Zmien();
        }

        /// <summary>Żarówka izby, w której się stoi</summary>
        public void PrzelaczLampe() { if (Wejscie.Izba(kamera.transform.position) is string izba) PrzelaczLampe(izba); }

        /// <summary>Złota godzina to przede wszystkim słońce: zdejmuje chmury na swój czas, chyba że wybrano inną pogodę</summary>
        public void Pora(string pora)
        {
            swiatlo.pora = pora;
            if (pora == "złota godzina") { if (swiatlo.pogoda == "pochmurno") (pogodaPrzed, swiatlo.pogoda) = (swiatlo.pogoda, "słońce"); }
            else if (pogodaPrzed != null) (swiatlo.pogoda, pogodaPrzed) = (pogodaPrzed, null);
            Zmiana();
        }

        public void Pogoda(string pogoda) { pogodaPrzed = null; swiatlo.pogoda = pogoda; Zmiana(); }
        public void NastepnaPora() => Pora(Nastepna(Swiatlo.PORY, swiatlo.pora));
        public void NastepnaPogoda() => Pogoda(Nastepna(Swiatlo.POGODY, swiatlo.pogoda));
        static string Nastepna(string[] l, string x) => l[(Array.IndexOf(l, x) + 1) % l.Length];

        void Zmiana() { swiatlo.Zmien(); komunikat?.Invoke($"{swiatlo.pora}, {swiatlo.pogoda}"); }

        public void PrzelaczFilm()
        {
            efekty.Film(Obraz.film == 0);
            komunikat?.Invoke(Obraz.film > 0 ? "obraz filmowy" : "obraz surowy");
        }

        public void PrzelaczAparat()
        {
            efekty.aparat.Przelacz(!Obraz.aparat);
            komunikat?.Invoke(Obraz.aparat ? "kamera z 2013" : "obraz filmowy");
        }

        public void PrzelaczDzwiek()
        {
            dzwiek.Wlaczony = !dzwiek.Wlaczony;
            komunikat?.Invoke(dzwiek.Wlaczony ? "dźwięk włączony" : "dźwięk wyłączony");
        }
    }
}
