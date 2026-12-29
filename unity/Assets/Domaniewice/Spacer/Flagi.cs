using System;
using System.Globalization;
using System.Linq;

namespace Domaniewice
{
    /// <summary>Opcje wiersza poleceń playera: -nazwa wartość</summary>
    public static class Flagi
    {
        static readonly string[] argi = Environment.GetCommandLineArgs();
        public static bool Jest(string n) => Array.IndexOf(argi, "-" + n) >= 0;
        public static string Tekst(string n, string brak = null) { int i = Array.IndexOf(argi, "-" + n); return i >= 0 && i + 1 < argi.Length ? argi[i + 1] : brak; }
        public static float Liczba(string n, float brak) => float.TryParse(Tekst(n), NumberStyles.Float, CultureInfo.InvariantCulture, out var v) ? v : brak;
        public static float[] Liczby(string s) => s.Split(',').Select(x => float.Parse(x, CultureInfo.InvariantCulture)).ToArray();
    }
}
