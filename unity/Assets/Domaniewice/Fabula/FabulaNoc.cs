using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using Random = UnityEngine.Random;

namespace Domaniewice
{
    /// <summary>Zjawiska po zmroku, północ, oblężenie, śmierć i zakończenia</summary>
    public partial class Fabula
    {
        class Zdarzenie { public string nazwa; public float od, najpozniej; public Func<bool> gdy; public Action co; }
        Zdarzenie[] zdarzenia;
        int nastepne;
        /// <summary>Co się już wydarzyło (próby)</summary>
        public readonly List<string> wydarzylo = new();
        Zombie postac;
        float postacSwiatlo, przerwaKwestii;
        bool umiera;
        Dzwiek.Tlo pieklo;

        bool WDomu => !WObcym && Wejscie.Wewnatrz(spacer.transform.position);
        string Izba => Droga.Strefa(spacer.transform.position);

        void ZdarzeniaOd(float m)
        {
            zdarzenia ??= new[]
            {
                Z("strych", 18, 30, 40, () => WDomu, () => { dom.dzwiek.Odtworz("kroki_strych", new(2.4f, 2.9f, 3.2f), 1.1f, 1, 5); narrator.Raz("dziwne6"); }),
                Z("ciemno", 18, 55, 60, () => WDomu, () => narrator.Raz("ciemno")),
                Z("kredens", 19, 40, 45, () => WDomu, () => { Samo("kredens_gora1", true); Samo("kredens_dol1", true); narrator.Raz("dziwne1", "dziwne3"); }),
                Z("telewizor", 20, 15, 45, () => WDomu && Izba != "pokoj", () => { if (!dom.efekty.tv.wl) dom.efekty.tv.Ustaw(1); narrator.Raz("dziwne4"); }),
                Z("drzwi", 20, 55, 40, () => WDomu, () => StartCoroutine(Groza(0.7f, () => { Samo("drzwi_pokoj", !dom.skrzydla.Wez("drzwi_pokoj").Otwarte); Wstrzas.Dodaj(0.25f); narrator.Raz("dziwne5"); }))),
                Z("prad", 21, 30, 0, null, () => { StartCoroutine(Migoce(5)); narrator.Raz("dziwne8"); }),
                Z("strych2", 21, 50, 30, () => WDomu, () => { dom.dzwiek.Odtworz("kroki_strych", new(2.4f, 2.9f, 5.2f), 1.2f, 0.9f, 5); dom.dzwiek.Odtworz("szept", new(2.4f, 2.4f, 5), 0.5f, 1, 3, 2.2f); narrator.Raz("dziwne7"); }),
                Z("postac", 22, 10, 0, null, StawPostac),
                Z("szafki", 22, 50, 45, () => WDomu, () => StartCoroutine(Groza(1, WszystkieSzafki))),
                Z("cisza", 23, 30, 0, null, () => { dom.dzwiek.Odtworz("cisza_pisk", null, 0.07f); narrator.Raz("dziwne12"); }),
                Z("zapis", 23, 55, 0, null, () => { narrator.Raz("polnoc0"); Zapisz(); }),
                Z("polnoc", 24, 0, 0, null, () => StartCoroutine(Polnoc())),
                Z("swit", 28, 40, 0, null, () => StartCoroutine(Swit())),
                Z("koniec", 29, 45, 0, null, () => StartCoroutine(NastepnyDzien())),
            };
            static Zdarzenie Z(string n, int g, int min, float spoznienie, Func<bool> gdy, Action co) => new() { nazwa = n, od = g * 60 + min, najpozniej = g * 60 + min + spoznienie, gdy = gdy, co = co };
            nastepne = 0; wydarzylo.Clear();
            while (nastepne < zdarzenia.Length && zdarzenia[nastepne].od < m) nastepne++;
        }

        void Zdarzenia()
        {
            // Zjawisko czeka, aż bohater będzie mógł je zobaczyć, ale nie dłużej niż do swojej ostatniej chwili; następne po kolei
            while (nastepne < zdarzenia.Length && minuta >= zdarzenia[nastepne].od)
            {
                var z = zdarzenia[nastepne];
                bool widac = z.gdy == null || z.gdy() && !PozaDomem;
                if (!widac && minuta < z.najpozniej) break;
                nastepne++;
                if (!widac) continue;
                wydarzylo.Add(z.nazwa);
                z.co();
            }
            if (postac != null) PilnujPostaci(Time.deltaTime);
            if (rTwarz != null) { var z = DoObejrzenia(); rTwarz.pudlo = new Bounds(z != null ? z.Glowa : Vector3.down * 99, Vector3.one * 0.5f); }
            przerwaKwestii -= Time.deltaTime;
            if (szturm.trwa)
            {
                float t = Mathf.InverseLerp(POLNOC, SWIT, minuta);
                (szturm.szal, szturm.naraz) = (t, Mathf.Min(Szturm.MAKS, 1 + st.dzien + (int)(5.4f * t)));
                if (bohater.swieci && szturm.wrogowie.Exists(z => z.Przypiekany)) narrator.Raz("krzyz1");
                if (st.krzyz && bohater.zar <= 0 && st.zar > 0) narrator.Raz("krzyz2");
                st.zar = bohater.zar;
                // Ogień trzeba podsycać
                if ((ogienGasnie -= Time.deltaTime) < 0) { ogienGasnie = Random.Range(75f, 110); var s = dom.skrzydla.Wez("palenisko"); if (s.Otwarte) dom.Przelacz(s); }
            }
        }
        float ogienGasnie = 100;

        /// <summary>Skrzydło rusza się samo, z dźwiękiem</summary>
        void Samo(string nazwa, bool otworz) { var s = dom.skrzydla.Wez(nazwa); if (!s.wyrwane && !szturm.przejscia.Exists(p => p.deski > 0 && p.s.Contains(s)) && s.Otwarte != otworz) dom.Przelacz(s); }

        void WszystkieSzafki()
        {
            var l = dom.skrzydla.lista.Where(s => s.typ is "szafka" or "szafa" or "lodowka" && !s.Otwarte).ToArray();
            foreach (var s in l) dom.skrzydla.Przelacz(s);
            dom.dzwiek.Skrzydlo("szafa", false, 1, 0, true); dom.dzwiek.Skrzydlo("szafka", false, 1, 0.2f, true);
            Wstrzas.Dodaj(0.55f);
            StartCoroutine(Migoce(3));
            narrator.Raz("dziwne11");
        }

        /// <summary>Żarówki przygasają; bez zapalonych sam dźwięk</summary>
        IEnumerator Migoce(int ile)
        {
            var bylo = dom.swiatlo.lampy.ToList();
            for (int i = 0; i < ile; i++)
            {
                dom.dzwiek.Odtworz("prad", null, 0.6f, Random.Range(0.9f, 1.1f));
                if (bylo.Count > 0) { dom.swiatlo.lampy.Clear(); dom.swiatlo.Zmien(); }
                yield return new WaitForSeconds(Random.Range(0.12f, 0.45f));
                if (bylo.Count > 0 && dom.prad) { dom.swiatlo.lampy = bylo.ToList(); dom.swiatlo.Zmien(); }
                yield return new WaitForSeconds(Random.Range(0.10f, 0.6f));
            }
        }

        // ---------- ktoś za płotem

        static readonly Vector3 POSTAC = new(-13.6f, 0, 5.4f);
        void StawPostac()
        {
            postac = szturm.Wolny;
            if (postac == null) return;
            postac.Postaw(POSTAC, spacer.transform.position); postacSwiatlo = 0;
        }

        void PilnujPostaci(float dt)
        {
            var k = spacer.kamera.transform; var d = postac.Glowa - k.position; float dal = d.magnitude, kat = Vector3.Angle(d, k.forward);
            bool widac = !Physics.Raycast(k.position, d / dal, dal - 0.5f, 1);
            if (widac && kat < 24 && dal < 40) narrator.Raz("dziwne9");
            if (widac && kat < 9 && dom.efekty.latarka.wl) postacSwiatlo += dt;
            if (postacSwiatlo < 0.4f && dal > 6 && minuta < ZAPIS - 5) return;
            bool wprost = postacSwiatlo >= 0.4f || dal <= 6;
            postac.Zniknij(); postac = null;
            if (!wprost) return;
            StartCoroutine(MigoceLatarka());
            dom.dzwiek.Odtworz("stinger", null, 0.9f);
            narrator.Raz("dziwne10");
        }
        IEnumerator MigoceLatarka() { var l = dom.efekty.latarka; bool bylo = l.wl; for (int i = 0; i < 4; i++) { l.wl = false; yield return new WaitForSeconds(Random.Range(0.05f, 0.16f)); l.wl = bylo; yield return new WaitForSeconds(Random.Range(0.04f, 0.12f)); } }

        // ---------- północ

        IEnumerator Polnoc()
        {
            StartCoroutine(Dzwony());
            yield return new WaitForSeconds(2.5f);
            dom.dzwiek.Odtworz("rozdarcie", rozdarcie.Srodek, 1.6f, 1, 30);
            dom.dzwiek.Odtworz("dudnienie", null, 1);
            StartCoroutine(Migoce(4));
            (rozdarcie.tempo, rozdarcie.cel) = (0.10f, 0.32f);
            for (float t = 0; t < 2.6f; t += Time.deltaTime) { Wstrzas.Dodaj(Time.deltaTime * 1.7f); if (Random.value < Time.deltaTime * 7) SypieZSufitu(); yield return null; }
            narrator.Pilnie("polnoc1");
            BezPradu();
            (rozdarcie.tempo, rozdarcie.cel) = (0.26f, 1);
            pieklo = dom.dzwiek.Rozpocznij("pieklo", 1.1f, 3, false, rozdarcie.Srodek); pieklo.zasieg = 11;
            for (int i = 0; i < 6; i++) czastki.Ziemia(rozdarcie.Brzeg(-0.7f + i * 0.28f, true).p, 1.5f);
            for (float t = 0; t < 2.4f; t += Time.deltaTime) { Wstrzas.Dodaj(Time.deltaTime * 2.2f); if (Random.value < Time.deltaTime * 9) SypieZSufitu(); yield return null; }
            narrator.Powiedz("polnoc2");
            yield return new WaitForSeconds(3.5f);
            szturm.trwa = true;
            narrator.Powiedz("polnoc3");
            StartCoroutine(Ogary());
        }

        /// <summary>Dwanaście uderzeń, zachodzących na siebie</summary>
        IEnumerator Dzwony() { for (int i = 0; i < 12; i++) { dom.dzwiek.Odtworz("dzwon", new(-60, 12, 60), 1, 1, 90); yield return new WaitForSeconds(2.2f); } }

        /// <summary>Narasta i uderza; to, co ma przestraszyć, dzieje się dokładnie w uderzeniu</summary>
        IEnumerator Groza(float glosnosc, Action co)
        {
            float dl = dom.dzwiek.Odtworz("stinger", null, glosnosc);
            yield return new WaitForSeconds(dl > 3.8f ? 1.5f : dl > 3.45f ? 1.2f : 0.9f); // narastanie zależy od nagrania
            co();
        }

        void BezPradu()
        {
            dom.dzwiek.Odtworz("prad", null, 1, 0.8f);
            dom.prad = false; dom.swiatlo.lampy.Clear(); dom.swiatlo.Zmien();
            if (dom.efekty.tv.wl) dom.efekty.tv.Ustaw(null);
        }

        void SypieZSufitu()
        {
            if (!WDomu) return;
            var p = spacer.transform.position + new Vector3(Random.Range(-1.6f, 1.6f), 0, Random.Range(-1.6f, 1.6f)); p.y = 2.3f;
            if (Wejscie.Wewnatrz(p)) czastki.Pyl(p, new(0.35f, 0.02f, 0.35f), Vector3.down, 0.8f);
        }

        // ---------- oblężenie

        void Oberwal(Zombie z)
        {
            if (umiera || zakonczenie != null) return;
            Rana(Random.Range(12f, 17) * (1 + 0.25f * szturm.szal), z.Miejsce);
        }

        /// <summary>Apteczka ratuje raz, wtedy, gdy byłoby już po wszystkim</summary>
        void Rana(float ile, Vector3 skad)
        {
            bohater.Obrazenia(ile, skad);
            if (!bohater.Zyje && st.maApteczke) { st.maApteczke = false; bohater.Opatrz(55); narrator.Pilnie("bandaz"); przerwaKwestii = 16; return; }
            if (przerwaKwestii < 0) { przerwaKwestii = 16; narrator.Pilnie(Random.value < 0.5f ? "trafiony1" : "trafiony2"); }
        }

        void WSzturmie(string co, Przejscie p)
        {
            if (co == "wylamano") { narrator.Pilnie(p.okno ? "okno1" : "drzwi2"); przerwaKwestii = 8; }
            else if (co == "uderzono" && p.deski > 0) narrator.Raz("okno2");
            else if (co == "uderzono" && !p.okno && p.hp < 0.5f * p.maks) narrator.Raz("drzwi1");
        }

        /// <summary>Drzwi zabite deskami najpierw trzeba odbić; otwarcie drzwi na dwór, gdy wszystko już wiadomo, kończy noc inaczej</summary>
        bool Skrzydlo(Skrzydla.Skrzydlo s)
        {
            var p = szturm.przejscia.Find(x => x.s.Contains(s));
            if (p == null) return false;
            if (p == szturm.Dwor && st.linka == 2 && WDomu) { st.linka = 1; dom.dzwiek.Odtworz("klucz_metal", p.srodek, 0.8f); Odswiez(); return true; }
            if (p.deski > 0)
            {
                p.Odbij(); st.deski++;
                dom.dzwiek.Odtworz("pekniecie", p.srodek, 0.6f, 1.2f);
                return true;
            }
            if (p == szturm.Dwor && szturm.trwa && !s.Otwarte && st.zapiski == Kartki.ILE && st.twarz && WDomu) { StartCoroutine(Wpusc()); return true; }
            return false;
        }

        // ---------- zapis i śmierć

        void Zapisz()
        {
            zapis = st.Kopia();
            (zapis.zabite, zapis.zar, zapis.prad) = (szturm.przejscia.Select(p => p.deski).ToArray(), bohater.zar, auto.prad);
            (zapis.ogien, zapis.nafta) = (dom.skrzydla.Wez("palenisko").Otwarte, dom.efekty.nafta.wl);
        }

        IEnumerator Smierc()
        {
            umiera = true; wstrzymany++; spacer.stoi = true;
            Wstrzas.Dodaj(1);
            dom.dzwiek.Odtworz("pada_cialo", null, 1, 0.8f);
            for (float t = 0; t < 1; t += Time.deltaTime / 0.7f) { spacer.oko = Mathf.Lerp(spacer.oko, 0.35f, Time.deltaTime * 6); yield return null; }
            narrator.Pilnie();
            yield return ekran.Napis_("16:10", 0.7f);
            muzyka.Zeruj();
            yield return new WaitForSeconds(2.6f);
            umiera = false;
            yield return Cofnij();
        }

        /// <summary>Wraca do 23:55</summary>
        public IEnumerator Cofnij()
        {
            var z = zapis?.Kopia() ?? st.Kopia();
            bool polnoc = zapis != null;
            szturm.Zeruj(); rozdarcie.Zeruj(); bohater.Zeruj(); czastki.Zeruj(); Wstrzas.Zeruj();
            if (pieklo != null) (pieklo.cel, pieklo.czas) = (0, 0.3f);
            pieklo = null;
            foreach (var s in dom.skrzydla.lista) if (s.Drzwi && s.Otwarte || !s.Drzwi && s.typ == "okno" && s.Otwarte) dom.skrzydla.Przelacz(s, true);
            dom.skrzydla.Krok(0, true);
            if (polnoc) minuta = ZAPIS;
            st = z;
            for (int i = 0; z.zabite != null && i < z.zabite.Length; i++) szturm.przejscia[i].Przywroc(z.zabite[i]);
            Odswiez(); RozstawPsy(); (plonieProg, auto.prad, szturm.sila) = (0, polnoc ? z.prad : auto.prad, 1 + 0.2f * (st.dzien - 1));
            bohater.zar = z.zar; spacer.oko = Spacer.OKO; spacer.kucanie = false;
            dom.prad = true;
            var pal = dom.skrzydla.Wez("palenisko"); if (pal.Otwarte != z.ogien) dom.skrzydla.Przelacz(pal, true);
            if (dom.efekty.nafta.wl != z.nafta) dom.efekty.nafta.Przelacz(true);
            Stacja(false);
            spacer.Postaw(new Vector3(2.4f, 0.3f, 1.4f), new Vector3(0.4f, 1.3f, 1.75f));
            UstawSwiatlo(true);
            ZdarzeniaOd(polnoc ? ZAPIS + 1 : minuta);
            yield return new WaitForSeconds(0.6f);
            while (!dom.swiatlo.gotowe) yield return null;
            Obraz.ciecie = true;
            spacer.stoi = false; wstrzymany--;
            yield return ekran.Napis_(null, 1.2f);
        }

        // ---------- świt i zakończenia

        IEnumerator Swit()
        {
            szturm.trwa = false;
            foreach (var z in szturm.wrogowie.Where(z => z.Napastnik).ToArray()) { z.Spal(); yield return new WaitForSeconds(0.35f); }
            (rozdarcie.tempo, rozdarcie.cel) = (0.05f, 0);
            if (pieklo != null) (pieklo.cel, pieklo.czas) = (0, 9);
            pieklo = null;
            narrator.Powiedz("swit1");
            if (st.Naprawione) narrator.Powiedz("swit2");
        }

        IEnumerator Odjazd()
        {
            zakonczenie = "odjazd"; wstrzymany++; spacer.stoi = true;
            dom.dzwiek.Odtworz("rozrusznik_tak", null, 1);
            narrator.Pilnie("auto1", "auto2");
            yield return new WaitForSeconds(3.2f);
            dom.dzwiek.Odtworz("odjazd", null, 1);
            yield return Koniec("odjazd", "ODJAZD", "koniec_odjazd1", "koniec_odjazd2");
        }

        IEnumerator Wpusc()
        {
            zakonczenie = "wpusc"; wstrzymany++; spacer.stoi = true; szturm.trwa = false;
            foreach (var z in szturm.pula) z.Uspokoj();
            foreach (var p in szturm.psy) if (!p.przyjaciel) p.Zniknij();
            muzyka.Tlo("muz_koniec");
            narrator.Pilnie("wpusc1", "wpusc2");
            yield return new WaitForSeconds(3.7f);
            yield return Czern(1, 0.8f);
            // Prąd wraca, za progiem szarzeje: w domu znowu jest jasno
            dom.prad = true; dom.swiatlo.lampy = new() { "kuchnia", "pokoj" }; minuta = SWIT + 22; UstawSwiatlo(true);
            dom.efekty.latarka.wl = false; (bohater.maLopate, bohater.maKrzyz) = (false, false);
            yield return null; while (!dom.swiatlo.gotowe) yield return null;
            foreach (var d in new[] { "drzwi_kuchnia" }) { var s = dom.skrzydla.Wez(d); if (!s.wyrwane && !s.Otwarte) dom.skrzydla.Przelacz(s); }
            // Bohater staje w głębi kuchni, oni mijają go jeden za drugim i idą do pokoju
            spacer.Postaw(new Vector3(1.45f, 0.1f, 1.05f), new Vector3(4.5f, 1.45f, 1.55f));
            int n = 0;
            foreach (var z in szturm.pula)
            {
                var p = new Vector3(5.32f + (n % 2 * 2 - 1) * 0.22f, 0, -1.6f - n * 1.05f);
                z.Postaw(p, new Vector3(5.32f, 0, 1)); n++;
            }
            Obraz.ciecie = true;
            yield return Czern(0, 1.4f);
            dom.Przelacz(szturm.Dwor.s[0]);
            yield return new WaitForSeconds(1.8f);
            foreach (var z in szturm.pula) StartCoroutine(Wejdzie(z));
            for (float t = 0; t < 17; t += Time.deltaTime) { rozdarcie.cel = 0; rozdarcie.tempo = 0.07f; yield return null; }
            yield return Koniec("wpusc", "WPUŚĆ ICH", "koniec_wpusc1", "koniec_wpusc2");
        }

        IEnumerator Wejdzie(Zombie z)
        {
            foreach (var p in new[] { new Vector3(5.32f, 0, 0.5f), new Vector3(5.2f, 0, 1.55f), new Vector3(3.4f, 0, 1.45f), new Vector3(1.86f, 0, 2.2f), new Vector3(1.86f, 0, 4.4f) })
            {
                z.Wejdz(p);
                do yield return null; while (z.stan == Zombie.Stan.Wchodzi);
            }
            z.Zniknij();
        }

        IEnumerator Koniec(string ktore, string tytul, params string[] kwestia)
        {
            zakonczenie = ktore; wstrzymany++; spacer.stoi = true;
            Noc++; Zapisane = "";
            muzyka.Tlo("muz_koniec");
            yield return ekran.Napis_("", 2.2f);
            yield return new WaitForSeconds(0.8f);
            narrator.Pilnie(kwestia);
            yield return null;
            while (narrator.Mowi) yield return null;
            ekran.Tekst($"{tytul}\n\nnoc {Noc}");
            yield return new WaitForSeconds(5);
            muzyka.Tlo(null);
            koniec?.Invoke();
        }

        // ---------- muzyka

        /// <summary>W dzień i wieczorem jedno nagranie, przed północą cisza, a w oblężeniu warstwy według tego, jak jest źle</summary>
        void Muzyka(float dt)
        {
            if (umiera || zakonczenie != null || stop) return;
            if (szturm.trwa) { muzyka.Graj(Napiecie(), dt); return; }
            if (minuta >= SWIT) muzyka.Tlo("muz_swit", 0.45f);
            else if (minuta is > START + 6 and < 1130) muzyka.Tlo("muz_dzien", 0.32f);
            else if (minuta is > 1165 and < 1410) muzyka.Tlo("muz_wieczor", 0.45f);
            else muzyka.Tlo(null);
        }

        float Napiecie()
        {
            float n = 0.12f + 0.22f * szturm.szal, blisko = 99; int ilu = 0; bool wSrodku = false; var g = spacer.transform.position;
            foreach (var z in szturm.wrogowie)
            {
                if (!z.Napastnik) continue;
                ilu++; blisko = Mathf.Min(blisko, Droga.Plasko(z.Miejsce - g).magnitude);
                wSrodku |= Droga.Strefa(z.Miejsce) != "dwor";
            }
            return Mathf.Clamp01(n + 0.05f * ilu + 0.26f * Mathf.InverseLerp(11, 2.5f, blisko) + (wSrodku ? 0.22f : 0) + 0.25f * Mathf.InverseLerp(55, 15, bohater.hp));
        }
    }
}
