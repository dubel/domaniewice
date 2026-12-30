using UnityEngine;

namespace Domaniewice
{
    /// <summary>Ustawienia gracza, wspólne dla spaceru i fabuły; pamięta je PlayerPrefs. Zmienia je MenuGlowne</summary>
    public static class Opcje
    {
        public static readonly int[] SKALE = { 0, 100, 75, 50 }; // procent; 0 = dobiera Plynnosc
        static float Wez(string n, float domyslnie) => PlayerPrefs.GetFloat("opcja_" + n, domyslnie);
        static float Zapisz(string n, float v) { PlayerPrefs.SetFloat("opcja_" + n, v); return v; }

        static float glosnosc = Wez("glosnosc", 1), muzyka = Wez("muzyka", 0.8f), mysz = Wez("mysz", 1), pole = Wez("pole", 65), wstrzasy = Wez("wstrzasy", 1), jasnosc = Wez("jasnosc", 0), skala = Wez("skala", 0), napisy = Wez("napisy", 1), fps = Wez("fps", 0);

        public static float Glosnosc { get => glosnosc; set { glosnosc = Zapisz("glosnosc", Mathf.Clamp01(value)); Zastosuj(); } }
        public static float Muzyka { get => muzyka; set => muzyka = Zapisz("muzyka", Mathf.Clamp01(value)); }
        /// <summary>Mnożnik czułości myszy i gałki</summary>
        public static float Mysz { get => mysz; set => mysz = Zapisz("mysz", Mathf.Clamp(value, 0.3f, 2.5f)); }
        /// <summary>Pionowe pole widzenia [°]</summary>
        public static float Pole { get => pole; set => pole = Zapisz("pole", Mathf.Clamp(value, 50, 85)); }
        /// <summary>Siła wstrząsów ekranu, 0 wyłącza</summary>
        public static float Wstrzasy { get => wstrzasy; set => wstrzasy = Zapisz("wstrzasy", Mathf.Clamp01(value)); }
        /// <summary>Korekta ekspozycji [EV]</summary>
        public static float Jasnosc { get => jasnosc; set { jasnosc = Zapisz("jasnosc", Mathf.Clamp(value, -1, 1)); Zastosuj(); } }
        public static int Skala { get => (int)skala; set => skala = Zapisz("skala", value); }
        public static bool Napisy { get => napisy > 0; set => napisy = Zapisz("napisy", value ? 1 : 0); }
        public static bool Fps { get => fps > 0; set => fps = Zapisz("fps", value ? 1 : 0); }

        public static void Zastosuj() { AudioListener.volume = glosnosc; Obraz.jasnosc = jasnosc; }
    }
}
