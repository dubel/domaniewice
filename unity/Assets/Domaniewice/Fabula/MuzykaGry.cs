using UnityEngine;

namespace Domaniewice
{
    /// <summary>
    /// Muzyka oblężenia z pięciu nagrań tej samej długości i w tym samym tempie (narzedzia/fabula_dzwieki.py): grają od jednej chwili, a napięcie decyduje, które słychać.
    /// Narasta w sekundę, opada przez kilkanaście. Poza oblężeniem gra jedno zwykłe tło.
    /// </summary>
    public class MuzykaGry
    {
        // Od jakiego napięcia warstwa wchodzi, od jakiego gra w pełni i jak głośno
        static readonly (string nazwa, float od, float pelna, float glosnosc)[] WARSTWY =
        {
            ("muz_gra_dron", 0, 0.12f, 0.55f), ("muz_gra_puls", 0.16f, 0.42f, 0.50f), ("muz_gra_smyki", 0.38f, 0.66f, 0.42f), ("muz_szturm", 0.55f, 0.82f, 0.50f), ("muz_gra_szal", 0.80f, 0.97f, 0.45f),
        };
        const float CICHO = 1e-3f; // tło o głośności zero Dzwiek zwalnia, a warstwy mają iść dalej równo
        readonly Dzwiek dzwiek;
        readonly Dzwiek.Tlo[] warstwy = new Dzwiek.Tlo[WARSTWY.Length];
        Dzwiek.Tlo tlo;
        /// <summary>Które tło gra; null, gdy cisza albo warstwy</summary>
        public string gra { get; private set; }
        public bool Warstwy => warstwy[0] != null;
        public float napiecie { get; private set; }

        public MuzykaGry(Dzwiek dzwiek) => this.dzwiek = dzwiek;

        /// <summary>Jedno nagranie w pętli; null ucisza</summary>
        public void Tlo(string nazwa, float glosnosc = 0.6f, float czas = 3)
        {
            if (nazwa != null) Zgas(czas);
            if (gra == nazwa) return;
            gra = nazwa;
            if (tlo != null) (tlo.cel, tlo.czas) = (0, 2.5f);
            tlo = nazwa == null ? null : dzwiek.Rozpocznij(nazwa, glosnosc, czas, true);
        }

        /// <summary>Oblężenie: warstwy według napięcia 0..1</summary>
        public void Graj(float cel, float dt)
        {
            Tlo(null);
            if (!Warstwy) { napiecie = 0; for (int i = 0; i < WARSTWY.Length; i++) warstwy[i] = dzwiek.Rozpocznij(WARSTWY[i].nazwa, CICHO, 1, true); }
            napiecie = Mathf.MoveTowards(napiecie, cel, dt * (cel > napiecie ? 0.45f : 0.07f));
            for (int i = 0; i < WARSTWY.Length; i++)
            {
                var w = WARSTWY[i];
                (warstwy[i].cel, warstwy[i].czas) = (Mathf.Max(CICHO, w.glosnosc * Mathf.SmoothStep(0, 1, Mathf.InverseLerp(w.od, w.pelna, napiecie))), 1.2f);
            }
        }

        void Zgas(float czas)
        {
            if (!Warstwy) return;
            for (int i = 0; i < warstwy.Length; i++) { (warstwy[i].cel, warstwy[i].czas) = (0, czas); warstwy[i] = null; }
        }

        public void Zeruj() { Zgas(0.4f); Tlo(null); if (tlo != null) tlo.czas = 0.4f; napiecie = 0; }
    }
}
