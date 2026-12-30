using System.Collections;
using UnityEngine;

namespace Domaniewice
{
    /// <summary>Co akurat trwa: ekran tytułowy z ujęciami domu po zmroku, spacer albo fabuła. Przełącza świat pod czarną zasłoną</summary>
    public class Tryby : MonoBehaviour
    {
        public enum Tryb { Spacer, Tytul, Fabula }
        public Dom dom;
        public Spacer spacer;
        public Menu menu;
        public MenuGlowne glowne;
        public Fabula fabula;
        public Mapa mapa;
        public Tryb tryb { get; private set; } = Tryb.Spacer;
        /// <summary>Rozgrywka stoi za zasłoną albo w pauzie</summary>
        public bool przelacza { get; private set; }

        /// <summary>Ujęcie tytułowe: skąd dokąd jedzie kamera i na co patrzy (x wschód, y góra, z północ)</summary>
        readonly struct Ujecie { public readonly Vector3 a, b, na, nb; public readonly float pole; public Ujecie(Vector3 a, Vector3 b, Vector3 na, Vector3 nb, float pole) => (this.a, this.b, this.na, this.nb, this.pole) = (a, b, na, nb, pole); }
        static readonly Ujecie[] UJECIA =
        {
            new(new(-9.5f, 0.9f, -1.5f), new(-7.6f, 1.1f, 3.2f), new(0, 1.5f, 3.4f), new(0, 1.5f, 3.9f), 50),
            new(new(3.7f, 1.35f, 3.6f), new(2.9f, 1.3f, 4.6f), new(0.6f, 1.2f, 6.8f), new(0.5f, 1.22f, 6.8f), 50),
            new(new(-12, 5.2f, -9), new(-6, 3.4f, -11), new(3, 1.6f, 2), new(3.4f, 1.4f, 2), 48),
            new(new(1.0f, 1.45f, 0.7f), new(1.5f, 1.4f, 0.9f), new(3.3f, 0.95f, 2.4f), new(3.3f, 0.95f, 2.4f), 52),
            new(new(8.2f, 1.1f, -4.6f), new(6.4f, 1.2f, -5.2f), new(5.0f, 1.0f, 0), new(4.9f, 1.1f, 0), 50),
        };
        public static readonly (string pora, string pogoda, System.Collections.Generic.List<string> lampy) TYTUL = ("noc", "mgła", new() { "kuchnia", "pokoj" });
        const float UJECIE = 13, CIECIE = 0.9f;
        int numer;
        float t;

        void Awake() => glowne.wybrano += co =>
        {
            if (przelacza) return;
            if (co == "spacer") StartCoroutine(Spaceruj());
            else if (co == "tytul") StartCoroutine(Tytul());
            else if (co == "fabula") StartCoroutine(Opowiadaj());
            else if (co == "dalej") StartCoroutine(Opowiadaj(false, true));
            else if (co == "wroc") Pauza(false);
        };

        void Start()
        {
            menu.doTytulu += () => { if (!przelacza) StartCoroutine(Tytul()); };
            spacer.pauza += () => { if (tryb == Tryb.Fabula && !przelacza) Pauza(true); };
            spacer.granica += () => { if (tryb == Tryb.Fabula) fabula.Zawroc(); else menu.Komunikat("Dalej już tylko pola"); };
            fabula.koniec += () => { if (!przelacza) StartCoroutine(Tytul()); };
        }

        /// <summary>Pauza fabuły: czas i dźwięk stoją, na wierzchu menu</summary>
        public void Pauza(bool wl)
        {
            fabula.Pauza(wl);
            spacer.enabled = !wl;
            glowne.Pokaz(wl ? MenuGlowne.Strona.Pauza : MenuGlowne.Strona.Brak);
            Mysz(wl);
        }

        // ---------- mapa i szybka podróż (Mapa.cs)

        public bool MoznaMape => !przelacza && tryb != Tryb.Tytul && spacer.enabled && !spacer.stoi && !menu.Otwarte && !(tryb == Tryb.Fabula && fabula.WObcym);
        /// <summary>Nad mapą świat czeka</summary>
        public void CzytaMape(bool wl)
        {
            spacer.enabled = !wl;
            menu.Podpowiedz(null);
            if (tryb == Tryb.Fabula) Time.timeScale = wl ? 0 : 1;
            Mysz(wl);
        }
        float Metry(Swiat.Miejsce m) => (Swiat.Plasko(spacer.transform.position) - m.nogi).magnitude;
        bool Stoi(Swiat.Miejsce m) => Metry(m) < 12;
        public string OpisDrogi(Swiat.Miejsce m) => Stoi(m) ? "tu jesteś" : tryb == Tryb.Fabula ? fabula.OpisDrogi(m, Metry(m)) : $"{Mathf.RoundToInt(Metry(m) / 10) * 10} m stąd";
        public void Podroz(Swiat.Miejsce m)
        {
            if (przelacza || Stoi(m) || tryb == Tryb.Fabula && !fabula.Dojdzie(m, Metry(m))) return;
            StartCoroutine(Idz(m));
        }
        IEnumerator Idz(Swiat.Miejsce m)
        {
            yield return Zaslon();
            float ile = Metry(m);
            mapa.Pokaz(false);
            spacer.Postaw(Swiat.Ziemia(m.nogi) + Vector3.up * 0.3f, Swiat.Ziemia(m.na) + Vector3.up * 1.5f);
            if (tryb == Tryb.Fabula) fabula.Doszedl(ile);
            yield return Odslon();
        }

        Dzwiek.Tlo muzyka;
        void Muzyka(bool wl)
        {
            if (muzyka != null) (muzyka.cel, muzyka.czas) = (0, 1.2f);
            muzyka = wl ? dom.dzwiek.Rozpocznij("muz_menu", 0.6f, 3, true) : null;
        }

        static void Mysz(bool wolna) { Cursor.lockState = wolna ? CursorLockMode.None : CursorLockMode.Locked; Cursor.visible = wolna; }

        IEnumerator Zaslon() { przelacza = true; yield return glowne.Zaslona(1, 0.6f); }
        IEnumerator Odslon()
        {
            while (!dom.swiatlo.gotowe) yield return null;
            for (int i = 0; i < 6; i++) { Obraz.ciecie = true; yield return null; } // oko i TAA zaczynają od nowego świata
            przelacza = false;
            yield return glowne.Zaslona(0, 0.9f);
        }

        public IEnumerator Tytul()
        {
            yield return Zaslon();
            fabula.Pauza(false); fabula.Sprzataj();
            if (tryb != Tryb.Tytul || muzyka == null) Muzyka(true);
            tryb = Tryb.Tytul;
            spacer.enabled = false;
            menu.Otwarte = false; menu.Podpowiedz(null);
            dom.Ustaw(TYTUL.pora, TYTUL.pogoda, TYTUL.lampy.ToArray(), new[] { "palenisko" }, true, 1);
            (numer, t) = (0, 0);
            glowne.Pokaz(MenuGlowne.Strona.Tytul);
            Mysz(true);
            Kadr();
            yield return Odslon();
        }

        public IEnumerator Spaceruj()
        {
            yield return Zaslon();
            fabula.Sprzataj(); Muzyka(false);
            tryb = Tryb.Spacer;
            glowne.Pokaz(MenuGlowne.Strona.Brak); glowne.Tlo(0);
            dom.Ustaw("dzień", "pochmurno", new string[0], new string[0], false, 0);
            spacer.Postaw(new Vector3(-9, 0.6f, -4), new Vector3(0, 1.4f, 1.2f));
            spacer.enabled = true;
            Mysz(false);
            yield return Odslon();
            menu.Komunikat("Esc: menu, pora dnia i pogoda" + (Swiat.Jest ? "   ·   Tab: mapa okolicy" : ""));
        }

        public IEnumerator Opowiadaj(bool intro = true, bool dalej = false)
        {
            yield return Zaslon();
            Muzyka(false);
            tryb = Tryb.Fabula;
            glowne.Pokaz(MenuGlowne.Strona.Brak); glowne.Tlo(0);
            menu.Otwarte = false;
            spacer.enabled = true;
            fabula.Zacznij(intro, dalej);
            Mysz(false);
            yield return Odslon();
            fabula.Otworz();
        }

        void Kadr()
        {
            var u = UJECIA[numer];
            float s = Mathf.SmoothStep(0, 1, t / UJECIE);
            var k = dom.kamera;
            k.transform.position = Vector3.Lerp(u.a, u.b, s);
            k.transform.LookAt(Vector3.Lerp(u.na, u.nb, s));
            k.fieldOfView = u.pole;
            (Obraz.wnetrze, Obraz.noc) = Wejscie.Miejsce(k.transform.position, dom.efekty);
        }

        /// <summary>Następne ujęcie od razu (próby)</summary>
        public void Dalej() => t = UJECIE + 1;

        void LateUpdate()
        {
            if (tryb != Tryb.Tytul) return;
            t += Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            if (t > UJECIE) { (numer, t) = ((numer + 1) % UJECIA.Length, 0); Obraz.ciecie = true; }
            glowne.Tlo(1 - Mathf.Clamp01(Mathf.Min(t, UJECIE - t) / CIECIE * 2 - 0.15f)); // przez czerń
            Kadr();
        }
    }
}
