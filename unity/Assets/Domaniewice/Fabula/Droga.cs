using System.Collections.Generic;
using UnityEngine;

namespace Domaniewice
{
    /// <summary>Którędy iść: ręcznie rozstawione punkty wokół domu i w izbach, przejścia przez drzwi i okna. Najkrótszą drogę liczy Dijkstra po kilkunastu punktach</summary>
    public class Droga
    {
        public struct Krok { public Vector3 p; public Przejscie przejscie; public bool wchodzi; }

        static readonly (string strefa, float x, float z)[] PUNKTY =
        {
            ("dwor", -1.3f, -1.4f), ("dwor", 5.32f, -1.4f), ("dwor", 8.7f, -1.4f), ("dwor", 8.7f, 4.6f), ("dwor", 8.7f, 8.5f), ("dwor", -1.3f, 8.5f),
            ("dwor", 9.2f, -3.3f), ("dwor", 15, -3.3f), ("dwor", 15, 0.4f), ("dwor", 9.2f, 0.4f), // wokół auta
            ("sien", 5.45f, 1.15f), ("kuchnia", 3.3f, 1.4f), ("kuchnia", 1.86f, 1.75f), ("pokoj", 1.75f, 4.6f), ("pokoj", 1.5f, 6.0f), ("pokoj", 3.1f, 5.5f),
        };
        // Ściany z zapasem na ciało; dwa ostatnie to auto
        static readonly Rect[] SCIANY = { Rect.MinMaxRect(-0.35f, -0.35f, 4.9f, 7.9f), Rect.MinMaxRect(4.4f, -0.35f, 8.1f, 4.2f), Rect.MinMaxRect(9.8f, -2.75f, 14.4f, -0.35f) };

        readonly List<Przejscie> przejscia;
        readonly int n, ile;
        readonly Vector3[] p; readonly string[] strefa;
        readonly float[] koszt; readonly int[] skad; readonly Przejscie[] czym; readonly bool[] gotowe;

        public Droga(List<Przejscie> przejscia)
        {
            this.przejscia = przejscia;
            n = PUNKTY.Length + 2 * przejscia.Count; ile = n + 2;
            (p, strefa, koszt, skad, czym, gotowe) = (new Vector3[ile], new string[ile], new float[ile], new int[ile], new Przejscie[ile], new bool[ile]);
            for (int i = 0; i < PUNKTY.Length; i++) (p[i], strefa[i]) = (new Vector3(PUNKTY[i].x, 0, PUNKTY[i].z), PUNKTY[i].strefa);
            for (int i = 0; i < przejscia.Count; i++)
            {
                int a = PUNKTY.Length + 2 * i;
                (p[a], strefa[a], p[a + 1], strefa[a + 1]) = (Plasko(przejscia[i].zewn), Strefa(przejscia[i].zewn), Plasko(przejscia[i].wewn), Strefa(przejscia[i].wewn));
            }
        }

        public static Vector3 Plasko(Vector3 v) => new(v.x, 0, v.z);
        public static string Strefa(Vector3 v) => !Wejscie.Wewnatrz(v) ? "dwor" : Wejscie.Izba(v) ?? "sien";

        static bool Przecina(Vector3 a, Vector3 b)
        {
            foreach (var r in SCIANY)
            {
                float t0 = 0, t1 = 1; bool pusto = false;
                for (int o = 0; o < 2; o++)
                {
                    float s = o == 0 ? a.x : a.z, d = (o == 0 ? b.x : b.z) - s, lo = o == 0 ? r.xMin : r.yMin, hi = o == 0 ? r.xMax : r.yMax;
                    if (Mathf.Abs(d) < 1e-5f) { if (s <= lo || s >= hi) pusto = true; continue; }
                    float u = (lo - s) / d, w = (hi - s) / d; if (u > w) (u, w) = (w, u);
                    t0 = Mathf.Max(t0, u); t1 = Mathf.Min(t1, w);
                }
                if (!pusto && t0 < t1 - 1e-3f) return true;
            }
            return false;
        }

        /// <summary>Kroki z a do b; false, gdy nie ma drogi. Zamknięte przejście kosztuje tyle, ile potrwa jego wyłamanie; dodatek pozwala rozdzielić napastników</summary>
        public bool Znajdz(Vector3 a, Vector3 b, List<Krok> kroki, System.Func<Przejscie, float> dodatek)
        {
            kroki.Clear();
            int A = n, B = n + 1;
            (p[A], strefa[A], p[B], strefa[B]) = (Plasko(a), Strefa(a), Plasko(b), Strefa(b));
            for (int i = 0; i < ile; i++) (koszt[i], skad[i], czym[i], gotowe[i]) = (float.PositiveInfinity, -1, null, false);
            koszt[A] = 0;
            while (true)
            {
                int u = -1;
                for (int i = 0; i < ile; i++) if (!gotowe[i] && koszt[i] < float.PositiveInfinity && (u < 0 || koszt[i] < koszt[u])) u = i;
                if (u < 0) return false;
                if (u == B) break;
                gotowe[u] = true;
                for (int v = 0; v < ile; v++)
                {
                    if (gotowe[v] || v == u) continue;
                    float k; Przejscie x = null;
                    if (strefa[u] == strefa[v]) { if (strefa[u] == "dwor" && Przecina(p[u], p[v])) continue; k = (p[u] - p[v]).magnitude; }
                    else
                    {
                        int q = u - PUNKTY.Length;
                        if (q < 0 || q >= 2 * przejscia.Count || (q ^ 1) != v - PUNKTY.Length) continue;
                        x = przejscia[q / 2]; k = (p[u] - p[v]).magnitude + dodatek(x);
                    }
                    if (koszt[u] + k >= koszt[v]) continue;
                    (koszt[v], skad[v], czym[v]) = (koszt[u] + k, u, x);
                }
            }
            for (int i = B; i != A; i = skad[i]) kroki.Add(new Krok { p = p[i], przejscie = czym[i], wchodzi = czym[i] != null && ((i - PUNKTY.Length) & 1) == 1 });
            kroki.Reverse();
            return true;
        }
    }
}
