using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using Random = UnityEngine.Random;

namespace Domaniewice
{
    /// <summary>
    /// Tryb fabularny „16:10” (docs/FABULA.md): zegar, zmierzch, szukanie części, zjawiska po zmroku, oblężenie po północy i trzy zakończenia.
    /// Włącza go i wyłącza Tryby. Wszystko, co zmienia w domu, cofa Sprzataj.
    /// </summary>
    public partial class Fabula : MonoBehaviour
    {
        // Minuty od północy dnia, w którym zgasło auto; po północy liczy dalej
        public const float START = 16 * 60 + 10, ZAPIS = 23 * 60 + 55, POLNOC = 24 * 60, SWIT = 28 * 60 + 40, KONIEC = 29 * 60 + 45;
        /// <summary>Minut gry na sekundę</summary>
        const float TEMPO = 0.6f, W_DRODZE = 0.25f; // poza podwórkiem wolniej, żeby spacer na stację trwał tyle, co w opisie
        public const int NIESIE_DESEK = 6;

        public Dom dom;
        public Spacer spacer;
        public Menu menu;
        public EkranFabuly ekran;
        public Auto auto;
        public TextAsset kwestie;
        public GameObject wzorZombie, lezyKlucz, lezySwiece, lezyMlotek, lezyKrzyz, lezyCewka;
        public GameObject[] deski, kartki;
        public Transform lopata, krzyz; // w dłoniach
        public GameObject lopataWSieni;
        public Material klab, drobina, iskra, czelusc, wal, plomien;

        public Narrator narrator { get; private set; }
        public Czastki czastki { get; private set; }
        public Rozdarcie rozdarcie { get; private set; }
        public Szturm szturm { get; private set; }
        public Bohater bohater { get; private set; }

        /// <summary>Zegar gry</summary>
        [NonSerialized] public float minuta = START;
        public bool Trwa { get; private set; }
        /// <summary>Zegar stoi: czytanie, przejazdy, zakończenia</summary>
        public bool stop => wstrzymany > 0 || ekran.Czyta || !Trwa;
        /// <summary>Które zakończenie padło: odjazd, zostajesz, wpusc</summary>
        public string zakonczenie { get; private set; }
        /// <summary>Koniec nocy: Tryby wracają do ekranu tytułowego</summary>
        public event Action koniec;

        int wstrzymany;
        static int noc = -1; // próby liczą noce tylko w pamięci
        public static int Noc { get => noc >= 0 ? noc : PlayerPrefs.GetInt("noc", 0); private set { if (Flagi.Jest("proby")) noc = value; else PlayerPrefs.SetInt("noc", value); } }

        // ---------- co się już stało; kopia tego jest zapisem o 23:55

        [Serializable] public class Stan
        {
            public bool latarka, klucz, swiece, cewka, mlotek, krzyz, lopata, maskaOgladana, swieceWymienione, cewkaWkrecona, twarz;
            public int deski, zapiski, stos = 12;
            public bool[] kartki = new bool[Kartki.ILE];
            public int[] zabite;
            public float zar;
            public bool ogien, nafta;
            public Stan Kopia() { var k = (Stan)MemberwiseClone(); k.kartki = (bool[])kartki.Clone(); return k; }
            public bool Naprawione => swieceWymienione && cewkaWkrecona;
        }
        public Stan st { get; private set; } = new();
        Stan zapis;

        // ---------- życie trybu

        bool gotowa;
        void Przygotuj()
        {
            if (gotowa) return;
            gotowa = true;
            Physics.SyncTransforms();
            narrator = new Narrator(kwestie, dom.dzwiek);
            czastki = new Czastki(transform, klab, drobina, iskra);
            rozdarcie = new Rozdarcie(transform, czelusc, wal, plomien, czastki);
            szturm = new Szturm(transform, dom, spacer, czastki, rozdarcie, wzorZombie, deski);
            szturm.trafil = Oberwal;
            szturm.zdarzenie += WSzturmie;
            bohater = new Bohater(dom, spacer, czastki, lopata, krzyz);
            foreach (var g in new[] { lezyKlucz, lezySwiece, lezyMlotek, lezyKrzyz, lezyCewka }.Concat(deski).Concat(kartki)) g.SetActive(false);
            stacja = FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include).Where(r => System.Text.RegularExpressions.Regex.IsMatch(r.name, "^stacja_(?!grunt|las)") && !r.enabled).ToArray();
            Rozstaw();
        }

        void OnDestroy() { if (!gotowa) return; szturm.Zwolnij(); rozdarcie.Zwolnij(); bohater.Zwolnij(); }

        Intro intro;
        /// <summary>Trwa czołówka (próby)</summary>
        public Intro Czolowka => intro;

        /// <summary>Nowa noc od 16:10; woła Tryby pod czarną zasłoną</summary>
        public void Zacznij(bool zIntrem = false)
        {
            Przygotuj();
            Sprzataj();
            st = new Stan(); zapis = null; zakonczenie = null;
            minuta = START;
            WejdzDoSwiata();
            dom.Ustaw("dzień", "pochmurno", new string[0], new string[0], false, 0);
            PrzyAucie();
            Trwa = true;
            Odswiez();
            ZdarzeniaOd(minuta);
            if (!zIntrem || !Swiat.Jest) return;
            intro = new Intro(this);
            spacer.enabled = false;
            ekran.Pokaz(false); ekran.Film(true);
        }
        void PrzyAucie() => spacer.Postaw(auto.Kierowca + auto.transform.right * -0.75f, new Vector3(5.3f, 1.3f, 0));

        static bool Pomija()
        {
            Keyboard k = Keyboard.current; Gamepad p = Gamepad.current;
            return k != null && (k.spaceKey.wasPressedThisFrame || k.enterKey.wasPressedThisFrame || k.escapeKey.wasPressedThisFrame || k.eKey.wasPressedThisFrame) || p != null && (p.buttonSouth.wasPressedThisFrame || p.buttonEast.wasPressedThisFrame || p.startButton.wasPressedThisFrame);
        }

        /// <summary>Kończy czołówkę, także przed czasem: godzina na czarnym tle i świt przy aucie</summary>
        public IEnumerator PoIntrze(bool pominiete)
        {
            wstrzymany++;
            ekran.Film(false);
            narrator.Pilnie(); narrator.Cisza();
            if (pominiete) dom.dzwiek.Urwij("glos_");
            intro.Zakoncz(); intro = null;
            ekran.Klatka(null, 1);
            ekran.Tekst("16:10");
            PrzyAucie();
            Obraz.ciecie = true;
            yield return new WaitForSeconds(pominiete ? 0.9f : 1.8f);
            ekran.Pokaz(true);
            spacer.enabled = true;
            Obraz.ciecie = true;
            yield return ekran.Napis_(null, 0.9f);
            wstrzymany--;
            yield return Poczatek(!pominiete);
        }

        /// <summary>Po odsłonięciu ekranu, gdy nie ma czołówki: auto gaśnie</summary>
        public void Otworz() { if (intro == null) StartCoroutine(Poczatek(false)); }
        IEnumerator Poczatek(bool poIntrze)
        {
            wstrzymany++;
            dom.dzwiek.Odtworz("rozrusznik_nie", auto.Silnik, 1, 1, 6);
            yield return new WaitForSeconds(1.2f);
            narrator.Powiedz("start1");
            yield return new WaitForSeconds(2.2f);
            dom.dzwiek.Odtworz("rozrusznik_nie", auto.Silnik, 1, 0.94f, 6);
            narrator.Powiedz("start2");
            if (!poIntrze) narrator.Powiedz("start3"); // czołówka mówi to samo dokładniej
            wstrzymany--;
        }

        void WejdzDoSwiata()
        {
            (spacer.fabula, spacer.maLatarke, spacer.stoi, spacer.tempo) = (true, st.latarka, false, 1);
            dom.przechwyc = Skrzydlo; dom.praca = ZacznijPrace;
            foreach (var r in rzeczy) if (!dom.celownik.rzeczy.Contains(r)) dom.celownik.rzeczy.Add(r);
            ekran.Pokaz(true);
            swiatloNa = -1;
            dom.swiatlo.zmierzch = new Swiatlo.Zmierzch();
            UstawSwiatlo(true);
        }

        /// <summary>Świat jak przed fabułą</summary>
        public void Sprzataj()
        {
            if (!gotowa) return;
            StopAllCoroutines();
            intro?.Zakoncz(); intro = null; ekran.Film(false);
            (Trwa, umiera, petlaBrak, wstrzymany, praca, spacer.oko) = (false, false, false, 0, null, Spacer.OKO);
            (przerwaKwestii, ogienGasnie) = (0, 100);
            Time.timeScale = 1;
            szturm.Zeruj(); rozdarcie.Zeruj(); bohater.Zeruj(); czastki.Zeruj(); narrator.Zapomnij(); Wstrzas.Zeruj();
            Tla(null); foreach (var t in new[] { pieklo, muzyka }) if (t != null) (t.cel, t.czas) = (0, 0.4f);
            pieklo = muzyka = null; graMuzyka = null;
            dom.przechwyc = null; dom.praca = null; dom.prad = true;
            foreach (var r in rzeczy) dom.celownik.rzeczy.Remove(r);
            (spacer.fabula, spacer.maLatarke, spacer.stoi, spacer.tempo) = (false, false, false, 1);
            dom.swiatlo.zmierzch = null;
            Obraz.jaskrawosc = 1;
            dom.efekty.latarka.wl = false;
            Stacja(false);
            postac?.Zniknij(); postac = null;
            foreach (var g in new[] { lezyKlucz, lezySwiece, lezyMlotek, lezyKrzyz, lezyCewka }.Concat(kartki)) g.SetActive(false);
            foreach (var g in stos) if (g) Destroy(g);
            stos.Clear();
            lopataWSieni.SetActive(true);
            auto.Maska(false, true); auto.cewka.SetActive(false);
            foreach (var s in dom.skrzydla.lista) s.drga = 0;
            dom.skrzydla.Krok(0, true);
            ekran.Pokaz(false); ekran.Kartka(null); ekran.Praca(null);
        }

        /// <summary>Co leży w świecie i co jest w rękach, według stanu</summary>
        void Odswiez()
        {
            lezyKlucz.SetActive(!st.klucz); lezySwiece.SetActive(!st.swiece); lezyMlotek.SetActive(!st.mlotek); lezyKrzyz.SetActive(!st.krzyz); lezyCewka.SetActive(!st.cewka);
            for (int i = 0; i < kartki.Length; i++) kartki[i].SetActive(!st.kartki[i] && (i != 4 || minuta >= KARTKA_AUTO));
            lopataWSieni.SetActive(!st.lopata);
            auto.cewka.SetActive(st.cewkaWkrecona);
            spacer.maLatarke = st.latarka;
            (bohater.maLopate, bohater.maKrzyz) = (st.lopata, st.krzyz);
            while (stos.Count > st.stos) { Destroy(stos[^1]); stos.RemoveAt(stos.Count - 1); }
            for (int i = stos.Count; i < st.stos; i++)
            {
                var o = Instantiate(deski[i % deski.Length], transform); o.name = "deska";
                o.transform.SetPositionAndRotation(STOS + new Vector3((i % 4 - 1.5f) * 0.165f, 0.02f + i / 4 * 0.031f, (i * 37 % 10 - 5) * 0.012f), Quaternion.Euler(0, 90 + (i * 53 % 9 - 4), 0) * Quaternion.Euler(90, 0, 0));
                o.SetActive(true); stos.Add(o);
            }
        }
        readonly List<GameObject> stos = new();

        /// <summary>Przeskakuje na wskazaną godzinę, bez zdarzeń po drodze (próby i kadry)</summary>
        public void Przestaw(float m) { minuta = m; ZdarzeniaOd(m); Odswiez(); UstawSwiatlo(true); }

        // ---------- światło

        static readonly (float m, float r, float g, float b, float noc)[] NIEBO =
        {
            (970, 1, 1, 1, 0), (1040, 0.80f, 0.78f, 0.78f, 0), (1110, 0.30f, 0.26f, 0.27f, 0.12f), (1165, 0.070f, 0.064f, 0.080f, 0.55f), (1225, 0.016f, 0.018f, 0.025f, 0.92f), (1275, 0.0052f, 0.0066f, 0.0090f, 1),
            (1440, 0.0050f, 0.0065f, 0.0090f, 1), (1446, 0.0085f, 0.0048f, 0.0052f, 1), (1670, 0.0085f, 0.0050f, 0.0056f, 1), (1720, 0.034f, 0.030f, 0.036f, 0.70f), (1755, 0.21f, 0.19f, 0.21f, 0.1f), (1790, 0.5f, 0.47f, 0.48f, 0),
        };
        float swiatloNa = -1, odSwiatla; Vector3 barwaNa;

        void UstawSwiatlo(bool odRazu = false)
        {
            int i = 1; while (i < NIEBO.Length - 1 && NIEBO[i].m < minuta) i++;
            var (a, b) = (NIEBO[i - 1], NIEBO[i]);
            float t = Mathf.InverseLerp(a.m, b.m, minuta); float L(float x, float y) => Mathf.Exp(Mathf.Lerp(Mathf.Log(x), Mathf.Log(y), t));
            var barwa = new Vector3(L(a.r, b.r), L(a.g, b.g), L(a.b, b.b)); float noc = Mathf.Lerp(a.noc, b.noc, t);
            float mgla = 0.045f * Mathf.SmoothStep(0, 1, Mathf.InverseLerp(1395, 1425, minuta)) * (1 - 0.7f * Mathf.InverseLerp(SWIT, KONIEC, minuta));
            Obraz.jaskrawosc = Mathf.Exp(Mathf.Lerp(0, Mathf.Log(0.02f), noc));
            odSwiatla += Time.unscaledDeltaTime;
            float zmiana = swiatloNa < 0 ? 9 : Mathf.Abs(Mathf.Log(barwa.y / barwaNa.y)) + Mathf.Abs(Mathf.Log(barwa.x / barwaNa.x)) + 14 * Mathf.Abs(mgla - swiatloNa);
            if (!odRazu && (zmiana < 0.022f || odSwiatla < 0.7f || !dom.swiatlo.gotowe)) return;
            (swiatloNa, barwaNa, odSwiatla) = (mgla, barwa, 0);
            var z = dom.swiatlo.zmierzch; (z.barwa, z.noc, z.mgla) = (barwa, noc, mgla);
            (dom.swiatlo.pora, dom.swiatlo.pogoda) = (noc > 0.5f ? "noc" : minuta < 1080 ? "dzień" : "wieczór", mgla > 0.01f ? "mgła" : "pochmurno");
            dom.swiatlo.Zmien();
        }

        // ---------- praca, którą trzeba przytrzymać

        class Praca { public string opis; public float trwa, t, dzwiekCo = 0.55f, dzwiek; public Func<bool> wciaz; public Action zrob; public string odglos; }
        Praca praca;
        /// <summary>Próby: trzymanie klawiszy bez klawiatury</summary>
        [NonSerialized] public Func<(bool e, bool q)> trzyma;
        (bool e, bool q) Klawisze()
        {
            if (trzyma != null) return trzyma();
            Keyboard k = Keyboard.current; Gamepad p = Gamepad.current;
            return ((k?.eKey.isPressed ?? false) || (p?.buttonSouth.isPressed ?? false), (k?.qKey.isPressed ?? false) || (p?.buttonNorth.isPressed ?? false));
        }

        void ZacznijPrace(Celownik.Rzecz r) => praca = new Praca { opis = r.opis(), trwa = r.trzymaj, zrob = r.uzyj, odglos = r == rSilnik ? "klucz_metal" : null, wciaz = () => Klawisze().e && dom.Cel()?.rzecz == r };

        void Pracuj(float dt)
        {
            if (praca == null)
            {
                string opis = null; var p = ekran.Czyta || spacer.stoi ? null : DoZabicia(out opis);
                ekran.Praca(p == null ? null : (spacer.pad ? "Y  " : "Q  ") + opis);
                if (p != null && Klawisze().q) praca = new Praca { opis = opis, trwa = minuta < POLNOC ? 1.8f : 2.4f, odglos = "mlotek", dzwiekCo = 0.5f, zrob = () => Zabij(p), wciaz = () => Klawisze().q && DoZabicia(out _) == p };
                return;
            }
            if (!praca.wciaz()) { praca = null; ekran.Praca(null); return; }
            praca.t += dt;
            if (praca.odglos != null && (praca.dzwiek -= dt) < 0) { praca.dzwiek = praca.dzwiekCo; dom.dzwiek.Odtworz(praca.odglos, null, 0.8f, Random.Range(0.94f, 1.06f)); if (praca.odglos == "mlotek") Wstrzas.Dodaj(0.13f); }
            ekran.Praca(praca.opis, praca.t / praca.trwa);
            if (praca.t < praca.trwa) return;
            var z = praca.zrob; praca = null; ekran.Praca(null); z();
        }

        /// <summary>Drzwi albo okno, przy którym stoi z młotkiem i na które patrzy</summary>
        public Przejscie DoZabicia(out string opis)
        {
            opis = null;
            if (!st.mlotek) return null;
            Vector3 o = spacer.kamera.transform.position, k = Droga.Plasko(spacer.kamera.transform.forward);
            Przejscie naj = null; float ocena = 42; string strefa = Droga.Strefa(o);
            foreach (var p in szturm.przejscia)
            {
                if (strefa != Droga.Strefa(p.wewn) && !(p.nazwa == "drzwi_pokoj" && strefa == "kuchnia")) continue;
                var d = Droga.Plasko(p.srodek - o); float kat = Vector3.Angle(d, k);
                if (d.magnitude > 2.1f || kat > ocena) continue;
                (naj, ocena) = (p, kat);
            }
            if (naj == null || !naj.wylamane && naj.s[0].Otwarte) return null;
            string co = naj.okno ? "okno" : "drzwi";
            if (naj.deski < Przejscie.MAKS_DESEK && st.deski > 0) { opis = $"zabij {co} deską  (przytrzymaj, zostało {st.deski})"; return naj; }
            return null;
        }

        void Zabij(Przejscie p)
        {
            p.Zabij(); st.deski--;
            dom.dzwiek.Odtworz("mlotek", p.srodek, 1);
            Wstrzas.Dodaj(0.25f);
            czastki.Pyl(p.srodek, new(0.3f, 0.5f, 0.3f), -p.Na, 0.4f);
            if (minuta < POLNOC - 10) minuta += 4;
        }

        // ---------- klatka

        void LateUpdate()
        {
            if (!Trwa) return;
            float dt = Mathf.Min(Time.deltaTime, 0.1f);
            if (intro != null)
            {
                intro.Krok(dt); narrator.Krok(dt);
                ekran.Klatka(narrator.napis, intro.Czern);
                bool pomija = Pomija();
                if (pomija || intro.Koniec) StartCoroutine(PoIntrze(pomija));
                return;
            }
            if (ekran.Czyta && Odlozyl()) Odloz();
            if (!stop) { minuta += dt * (Swiat.Jest && !Swiat.NaDzialce(spacer.transform.position) ? W_DRODZE : TEMPO); Zdarzenia(); }
            WOkolicy();
            if (naStacji && !stop && minuta > NAJPOZNIEJ_NA_STACJI) StartCoroutine(IdzNaStacje(false)); // północ zastaje go w domu
            UstawSwiatlo();
            narrator.Krok(dt);
            rozdarcie.Krok(dt); dom.swiatlo.zmierzch.zar = rozdarcie.t;
            szturm.Krok(ekran.Czyta ? 0 : dt);
            postac?.Krok(dt);
            bohater.Krok(dt, szturm, !ekran.Czyta && !spacer.stoi && praca == null);
            Pracuj(dt);
            Muzyka();
            if (bohater.Zatrzymaj > 0) { float z = bohater.Zatrzymaj; bohater.Zatrzymaj = 0; StartCoroutine(Zatrzymaj(z)); }
            if (!bohater.Zyje && zakonczenie == null && !umiera) StartCoroutine(Smierc());
            int g = (int)minuta / 60 % 24, m = (int)minuta % 60;
            ekran.Stan(narrator.napis, $"{g:00}:{m:00}", Cel(), Rzeczy(), st.krzyz ? bohater.zar : -1, bohater.grzejeSie, bohater.bol, bohater.hp, minuta >= POLNOC && minuta < SWIT);
        }

        static IEnumerator Zatrzymaj(float ile) { float bylo = Time.timeScale; Time.timeScale = 0.06f; yield return new WaitForSecondsRealtime(ile); if (Time.timeScale > 0) Time.timeScale = bylo; }

        string Cel()
        {
            if (zakonczenie != null) return null;
            if (minuta >= SWIT) return st.Naprawione ? "Do auta. Póki jest droga." : "Świta. Dokończ naprawę, zanim zrobi się dzień.";
            if (minuta >= POLNOC) return "Przetrwaj do świtu.";
            var l = new List<string>();
            if (!st.maskaOgladana) l.Add(st.latarka ? "Zajrzyj pod maskę" : "Zajrzyj pod maskę i do schowka");
            else if (!st.Naprawione)
            {
                if (!st.swieceWymienione) { if (!st.klucz) l.Add("klucz do świec: sień"); if (!st.swiece) l.Add("świece: kredens w kuchni"); if (st.klucz && st.swiece) l.Add("wymień świece w aucie"); }
                if (!st.cewkaWkrecona) l.Add(st.cewka ? "wkręć cewkę" : Swiat.Jest ? "cewka: stacja kolejowa  (Tab: mapa)" : "cewka: stacja kolejowa, za bramą");
            }
            else if (!petlaBrak) l.Add("Spróbuj odpalić");
            if (st.zapiski >= 2 && !st.mlotek) l.Add("deski i młotek: koło stodoły");
            if (st.zapiski >= 3 && !st.krzyz) l.Add("krzyż: szafa w pokoju");
            if (st.zapiski >= 2 && minuta > 1290) l.Add("napal w piecu, zanim siądzie prąd");
            return string.Join("\n", l);
        }

        string Rzeczy()
        {
            if (zakonczenie != null) return null;
            var l = new List<string>();
            if (st.lopata) l.Add("łopata"); if (st.krzyz) l.Add("krzyż"); if (st.mlotek) l.Add($"młotek, deski: {st.deski}");
            if (st.klucz && !st.swieceWymienione) l.Add("klucz do świec"); if (st.swiece && !st.swieceWymienione) l.Add("świece"); if (st.cewka && !st.cewkaWkrecona) l.Add("cewka");
            if (st.zapiski > 0) l.Add($"zapiski: {st.zapiski}/{Kartki.ILE}");
            return string.Join("   ·   ", l);
        }

        /// <summary>Pauza zatrzymuje czas i dźwięk</summary>
        public void Pauza(bool wl) { Time.timeScale = wl ? 0 : 1; AudioListener.pause = wl; }
    }
}
