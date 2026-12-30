using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using Random = UnityEngine.Random;

namespace Domaniewice
{
    /// <summary>To, czego się w fabule używa: części, broń, zapiski, auto, droga na stację, odpoczynek</summary>
    public partial class Fabula
    {
        // Gdzie co leży; używa też Edytor/DodatkiFabula.cs. Piąta kartka jest w układzie auta, za wycieraczką
        public static readonly (Vector3 p, Quaternion q) KLUCZ = (new(7.10f, 0.829f, 2.24f), Quaternion.Euler(0, 97, 0)), SWIECE = (new(2.80f, 1.766f, 0.415f), Quaternion.Euler(0, 190, 0)),
            KRZYZ = (new(3.70f, 0.78f, 5.45f), Quaternion.Euler(8, 90, 0)), MLOTEK = (new(18.9f, -0.35f, -2.5f), Quaternion.Euler(0, 40, 0));
        // Na stacji, więc zależą od tego, czy jest prawdziwa okolica; właściwości, bo pól komponentu Unity nie pozwala liczyć z zasobów
        public static (Vector3 p, Quaternion q) CEWKA => Swiat.NaStacji(new(-253.8f, 0.24f, 137.2f), Quaternion.Euler(0, 30, 90));
        public static Vector3 PERON => Swiat.NaStacji(new(-250.2f, 0, 137.5f), Quaternion.identity).p;
        public static (Vector3 p, Quaternion q)[] KARTKI => new[] { (new(0.42f, 0.45f, 5.27f), Quaternion.identity), (new(0.62f, 0.775f, 2.62f), Quaternion.Euler(0, 100, 0)), (new(3.66f, 0.385f, 5.98f), Quaternion.Euler(4, 80, 3)), Swiat.NaStacji(new(-253.8f, 0.195f, 136.8f), Quaternion.Euler(0, 65, 0)), (new(-0.36f, 1.135f, 0.86f), Quaternion.Euler(33, 8, 0)) };
        static readonly Vector3 STOS = new(18.9f, -0.455f, -2.5f);
        const float KARTKA_AUTO = 22 * 60 + 15, NA_STACJE = 35, NAJPOZNIEJ_NA_STACJI = 23 * 60 + 10;

        readonly List<Celownik.Rzecz> rzeczy = new();
        Celownik.Rzecz rSilnik, rTwarz;
        MeshRenderer[] stacja;
        bool naStacji, petlaBrak;
        /// <summary>Stacja jest w zasięgu nóg: po zaciemnieniu albo, w prawdziwej okolicy, zawsze</summary>
        public bool NaStacji => naStacji || Swiat.Jest;
        bool PozaDomem => naStacji || Swiat.Jest && !Swiat.NaDzialce(spacer.transform.position);

        static Bounds Pudlo(GameObject g, float zapas = 0.03f)
        {
            bool bylo = g.activeSelf; g.SetActive(true);
            var r = g.GetComponentsInChildren<Renderer>(); var b = r[0].bounds; foreach (var x in r) b.Encapsulate(x.bounds);
            g.SetActive(bylo); b.Expand(zapas * 2); return b;
        }

        Celownik.Rzecz R(Bounds pudlo, Func<string> opis, Action uzyj, float trzymaj = 0)
        {
            var r = new Celownik.Rzecz { pudlo = pudlo, opis = opis, uzyj = uzyj, trzymaj = trzymaj };
            rzeczy.Add(r);
            return r;
        }

        /// <summary>Bierze rzecz: dźwięk, kwestia, świat się odświeża</summary>
        void Wez(Action co, string odglos, params string[] kwestia)
        {
            co(); dom.dzwiek.Odtworz(odglos, null, 0.9f, Random.Range(0.95f, 1.05f));
            if (kwestia.Length > 0) narrator.Raz(kwestia);
            Odswiez();
        }

        void Rozstaw()
        {
            bool O(string n) => dom.skrzydla.Wez(n).Otwarte;
            string Gdy(bool b, string t) => b ? t : null;
            R(Pudlo(lezyKlucz), () => Gdy(!st.klucz, "weź klucz do świec"), () => Wez(() => st.klucz = true, "klucz_metal", "klucz"));
            R(Pudlo(lezySwiece), () => Gdy(!st.swiece && O("kredens_gora0"), "weź świece zapłonowe"), () => Wez(() => st.swiece = true, "podnies", "swiece"));
            R(Pudlo(lezyKrzyz), () => Gdy(!st.krzyz && (O("szafa_srodek") || O("szafa_prawe")), "weź krzyż"), () => Wez(() => st.krzyz = true, "podnies", "krzyz"));
            R(Pudlo(lezyCewka), () => Gdy(NaStacji && !st.cewka, "weź cewkę"), () => Wez(() => st.cewka = true, "klucz_metal", "cewka", "cewka2"));
            var lop = lopataWSieni.GetComponent<Renderer>().bounds;
            R(lop, () => Gdy(!st.lopata, "weź łopatę"), () => Wez(() => st.lopata = true, "podnies", "lopata"));
            R(new Bounds(STOS + Vector3.up * 0.12f, new Vector3(0.9f, 0.4f, 1.5f)), () => !st.mlotek ? "weź młotek i deski" : Gdy(st.stos > 0 && st.deski < NIESIE_DESEK, $"weź deski ({st.stos})"), () => Wez(() =>
            {
                st.mlotek = true;
                int n = Mathf.Min(NIESIE_DESEK - st.deski, st.stos); st.deski += n; st.stos -= n;
            }, "podnies", "deski"), 0.5f);

            // Zapiski liczą się w kolejności znajdowania
            R(new Bounds(new Vector3(0.44f, 0.42f, 5.27f), new Vector3(0.45f, 0.42f, 0.42f)), () => Gdy(!st.kartki[0], "przeszukaj szufladę"), () => Czytaj(0), 1.1f);
            R(Pudlo(kartki[1]), () => Gdy(!st.kartki[1] && O("lodowka"), "przeczytaj kartkę"), () => Czytaj(1));
            R(Pudlo(kartki[2]), () => Gdy(!st.kartki[2] && (O("szafa_srodek") || O("szafa_prawe")), "przeczytaj kartkę"), () => Czytaj(2));
            R(Pudlo(kartki[3]), () => Gdy(!st.kartki[3] && NaStacji, "przeczytaj kartkę"), () => Czytaj(3));
            R(Pudlo(kartki[4]), () => Gdy(!st.kartki[4] && minuta >= KARTKA_AUTO, "przeczytaj kartkę zza wycieraczki"), () => Czytaj(4));

            // Auto
            R(new Bounds(auto.Kierowca, new Vector3(1.0f, 1.0f, 0.5f)), OpisStacyjki, Stacyjka, 0.7f);
            rSilnik = R(new Bounds(auto.Silnik, new Vector3(0.9f, 0.6f, 1.3f)), () => OpisMaski().opis, () => { }, 0);
            rSilnik.uzyj = () => OpisMaski().co();

            // Droga i odpoczynek
            if (!Swiat.Jest)
            {
                R(new Bounds(new Vector3(26.4f, 0.5f, -4.85f), new Vector3(0.6f, 2, 3.2f)), () => Gdy(!naStacji && !st.cewka, minuta < 22 * 60 ? "idź na stację (35 minut drogi)" : "za ciemno, żeby iść na stację"), () => { if (minuta < 22 * 60) StartCoroutine(IdzNaStacje(true)); });
                R(new Bounds(new Vector3(PERON.x + 1.4f, 0.4f, PERON.z - 4.5f), new Vector3(3.2f, 2.4f, 1)), () => Gdy(naStacji, "wróć do domu (35 minut drogi)"), () => StartCoroutine(IdzNaStacje(false)));
            }
            R(new Bounds(new Vector3(1.5f, 0.5f, 0.52f), new Vector3(1.8f, 0.4f, 0.66f)), () => Gdy(minuta > 990 && minuta < ZAPIS - 65, "odpocznij godzinę"), () => StartCoroutine(Odpocznij()), 0.8f);
            rTwarz = R(new Bounds(Vector3.down * 99, Vector3.one), () => Gdy(!st.twarz && DoObejrzenia() != null, "obejrzyj twarz"), () => { st.twarz = true; dom.dzwiek.Odtworz("stinger", null, 0.8f); narrator.Powiedz("twarz1", "twarz2", "twarz3"); }, 1.0f);
        }

        Zombie DoObejrzenia() => szturm.pula.FirstOrDefault(z => z.stan == Zombie.Stan.Lezy);

        // ---------- zapiski

        void Czytaj(int i)
        {
            st.kartki[i] = true;
            dom.dzwiek.Odtworz("kartka", null, 0.9f);
            ekran.Kartka(Kartki.Tresc(st.zapiski, Noc));
            st.zapiski++; czyta = "zapis" + st.zapiski;
            spacer.stoi = true; odCzytania = Time.unscaledTime;
            Odswiez();
        }
        float odCzytania; string czyta;
        bool Odlozyl()
        {
            if (Time.unscaledTime < odCzytania + 0.5f) return false;
            Keyboard k = Keyboard.current; Gamepad p = Gamepad.current;
            return (k?.eKey.wasPressedThisFrame ?? false) || (k?.spaceKey.wasPressedThisFrame ?? false) || (p?.buttonSouth.wasPressedThisFrame ?? false) || (p?.buttonEast.wasPressedThisFrame ?? false);
        }
        public void Odloz()
        {
            if (!ekran.Czyta) return;
            ekran.Kartka(null); spacer.stoi = false;
            dom.dzwiek.Odtworz("kartka", null, 0.6f, 0.9f);
            narrator.Raz(czyta);
        }

        // ---------- auto

        (string opis, Action co) OpisMaski()
        {
            if (!auto.Otwarta) return ("otwórz maskę", () =>
            {
                auto.Maska(true); dom.dzwiek.Odtworz("maska_otwarcie", auto.Silnik, 1);
                if (!st.maskaOgladana) { st.maskaOgladana = true; narrator.Raz("maska1", "maska2"); }
                rSilnik.trzymaj = Ile();
            });
            if (st.klucz && st.swiece && !st.swieceWymienione) return ("wymień świece  (przytrzymaj)", () => { st.swieceWymienione = true; minuta += 12; Naprawiono(); });
            if (st.cewka && !st.cewkaWkrecona) return ("wkręć cewkę  (przytrzymaj)", () => { st.cewkaWkrecona = true; minuta += 6; Naprawiono(); });
            if (st.maAkumulator) return ("wymień akumulator  (przytrzymaj)", () => { st.maAkumulator = false; auto.prad = 1; minuta += 8; Naprawiono(); });
            return ("zamknij maskę", () => { auto.Maska(false); dom.dzwiek.Odtworz("maska_zamkniecie", auto.Silnik, 1); rSilnik.trzymaj = 0; });
        }
        // Wymiana trwa, zamykanie nie
        float Ile() => st.klucz && st.swiece && !st.swieceWymienione ? 4 : st.cewka && !st.cewkaWkrecona || st.maAkumulator ? 3 : 0;
        void Naprawiono() { dom.dzwiek.Odtworz("klucz_metal", auto.Silnik, 1, 0.9f); Odswiez(); }

        string OpisStacyjki() => naStacji ? null : !st.latarka ? "zajrzyj do schowka" : auto.Otwarta && st.Naprawione ? "zamknij najpierw maskę" : "przekręć kluczyk";

        void Stacyjka()
        {
            if (!st.latarka) { Wez(() => st.latarka = true, "drzwi_auta_otwarcie", "latarka"); return; }
            if (auto.Otwarta && st.Naprawione) return;
            if (!st.Naprawione) { dom.dzwiek.Odtworz("rozrusznik_nie", auto.Silnik, 1, Random.Range(0.94f, 1.02f), 6); if (!narrator.Mowi) narrator.Powiedz("brak"); return; }
            if (auto.prad < ROZRUCH) { dom.dzwiek.Odtworz("rozrusznik_nie", auto.Silnik, 0.5f, 0.7f, 6); if (!narrator.Mowi) narrator.Powiedz("aku2"); return; }
            StartCoroutine(minuta >= SWIT ? Odjazd() : Petla());
        }

        IEnumerator Czern(float cel, float czas) { yield return ekran.Napis_(cel > 0 ? "" : null, czas); }

        /// <summary>Przed świtem droga prowadzi na to samo podwórko</summary>
        IEnumerator Petla()
        {
            wstrzymany++; spacer.stoi = true; petlaBrak = true;
            dom.dzwiek.Odtworz("rozrusznik_tak", null, 1);
            narrator.Pilnie("auto1", "auto2");
            var silnik = dom.dzwiek.Rozpocznij("silnik", 0.8f, 1.2f);
            yield return new WaitForSeconds(2.4f);
            yield return Czern(1, 1.6f);
            narrator.Powiedz("petla1");
            yield return new WaitForSeconds(5);
            minuta = minuta < ZAPIS ? Mathf.Min(minuta + 25, ZAPIS - 1) : minuta + 12;
            auto.prad = Mathf.Min(1, auto.prad + 0.4f); // w drodze się podładował
            spacer.Postaw(auto.Kierowca + auto.transform.right * -0.75f, new Vector3(5.3f, 1.3f, 0));
            UstawSwiatlo(true);
            (silnik.cel, silnik.czas) = (0, 0.5f);
            dom.dzwiek.Odtworz("drzwi_auta_zamkniecie", null, 0.9f);
            yield return Czern(0, 1.4f);
            narrator.Powiedz("petla2", "petla3");
            spacer.stoi = false; wstrzymany--;
        }

        // ---------- stacja i odpoczynek

        void Stacja(bool wl)
        {
            naStacji = wl;
            if (stacja == null) return;
            foreach (var r in stacja) { r.enabled = wl; if (r.TryGetComponent<Collider>(out var c)) c.enabled = wl; }
            Physics.SyncTransforms();
        }

        public void PokazStacje() => Stacja(true);

        public IEnumerator IdzNaStacje(bool tam)
        {
            if (wstrzymany > 0) yield break;
            wstrzymany++; spacer.stoi = true;
            yield return Czern(1, 0.9f);
            minuta += NA_STACJE;
            Stacja(tam);
            if (tam) spacer.Postaw(PERON, PERON + new Vector3(-4, 1.4f, 2)); else spacer.Postaw(new Vector3(24.8f, 0.5f, -4.6f), new Vector3(8, 1.4f, -1.5f));
            UstawSwiatlo(true);
            yield return new WaitForSeconds(1.2f);
            while (!dom.swiatlo.gotowe) yield return null;
            Obraz.ciecie = true;
            yield return Czern(0, 1.1f);
            spacer.stoi = false; wstrzymany--;
            if (tam) narrator.Raz("stacja1"); else if (st.cewka) narrator.Raz("stacja2");
        }

        // ---------- prawdziwa okolica: pieszo albo z mapą

        const float MINUT_NA_METR = 0.15f;
        static int Trwa_(float metry) => Mathf.Max(2, Mathf.RoundToInt(metry * MINUT_NA_METR));
        /// <summary>Do domu da się iść aż do wieczora, gdzie indziej tylko tak, żeby zdążyć przed ostatnią godziną</summary>
        public bool Dojdzie(Swiat.Miejsce m, float metry) => minuta < NAJPOZNIEJ_NA_STACJI && (m.nazwa == "dom" || minuta + Trwa_(metry) < NAJPOZNIEJ_NA_STACJI - 30);
        public string OpisDrogi(Swiat.Miejsce m, float metry) => Dojdzie(m, metry) ? $"{Trwa_(metry)} min drogi" : "za ciemno, żeby tam iść";
        public void Doszedl(float metry) { minuta += Trwa_(metry); UstawSwiatlo(true); }

        int klatkaOkolicy;
        void WOkolicy()
        {
            if (!Swiat.Jest || ++klatkaOkolicy % 20 != 0) return;
            var p = spacer.transform.position; bool nadDomem = Swiat.NaDzialce(p);
            if (!nadDomem && minuta > NAJPOZNIEJ_NA_STACJI) { Zawroc(); return; }
            if (WObcym) return;
            string gdzie = Swiat.Przy(p);
            if (gdzie == "stacja") narrator.Raz("stacja1");
            else if (gdzie is "kapliczka" or "wierzba") narrator.Raz(gdzie);
            else if (st.cewka && !nadDomem) narrator.Raz("stacja2");
        }

        /// <summary>Na skraju świata i późnym wieczorem każda droga kończy się na podwórku</summary>
        public void Zawroc() { if (wstrzymany == 0 && zakonczenie == null) StartCoroutine(ZnowuTutaj()); }
        IEnumerator ZnowuTutaj()
        {
            wstrzymany++; spacer.stoi = true;
            yield return Czern(1, 0.9f);
            spacer.Postaw(new Vector3(-9, 0.6f, -4), new Vector3(0, 1.4f, 1.2f));
            Opusc();
            Obraz.ciecie = true;
            yield return new WaitForSeconds(0.7f);
            yield return Czern(0, 1.1f);
            spacer.stoi = false; wstrzymany--;
            narrator.Raz("granica1");
        }

        IEnumerator Odpocznij()
        {
            wstrzymany++; spacer.stoi = true;
            yield return Czern(1, 0.9f);
            for (float t = 0; t < 2.2f; t += Time.deltaTime) { if ((int)(t * 1.5f) != (int)((t - Time.deltaTime) * 1.5f)) dom.dzwiek.Odtworz("zegar_tik", null, 0.7f); yield return null; }
            minuta = Mathf.Min(minuta + 60, ZAPIS - 2);
            UstawSwiatlo(true);
            yield return Czern(0, 1.4f);
            spacer.stoi = false; wstrzymany--;
        }
    }
}
