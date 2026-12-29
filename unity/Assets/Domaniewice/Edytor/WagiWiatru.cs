using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using UnityEngine;

namespace Domaniewice
{
    /// <summary>
    /// Jak mocno wiatr rusza każdym wierzchołkiem rośliny (Wiatr.hlsl). Wagi zależą tylko od miejsca, a nie od siatki, więc liść i gałązka, które się stykają, dostają to samo i nic się nie odrywa.
    /// Drzewo: x = kołysanie całości, rośnie z kwadratem odległości od podstawy pnia; y = drżenie cienkich części, rośnie z odległością od grubych konarów (kory).
    /// Pnącza: y rośnie z odległością od ściany i dachu, więc to, co przylega, stoi. Źdźbła: x = wysokość nad własną podstawą w metrach.
    /// </summary>
    class WagiWiatru
    {
        /// <summary>Siatka w osiach three.js</summary>
        public class Czesc { public string nazwa, material; public Vector3[] poz; public int[] ind; }

        static readonly Regex DRZEWO = new(@"^(stacja_)?drzewo\d+_"), LISTOWIE = new("^(kora|galezie|liscie|st_liscie)$"), TRAWA = new("^(zdzbla|zboze|kielki|st_kepy)$");
        const float KRATKA = 0.4f, DO_KONARU = 1.2f, OD_SCIANY = 0.03f, DO_SCIANY = 0.33f, PNACZA = 0.45f /* zdrewniałe pędy są sztywniejsze */, WZORCOWE = 20;

        class Drzewo { public Vector3 pien; public float zasieg; public Punkty kora; }
        readonly Dictionary<string, Drzewo> drzewa;
        readonly Punkty sciany;

        public static string Slowo(string siatka, string material) => TRAWA.IsMatch(material) ? "_WIATR_TRAWA" : material == "pnacza" || LISTOWIE.IsMatch(material) && DRZEWO.IsMatch(siatka) ? "_WIATR" : null;

        public WagiWiatru(IEnumerable<Czesc> czesci)
        {
            var l = czesci.ToArray();
            drzewa = l.Where(c => LISTOWIE.IsMatch(c.material) && DRZEWO.IsMatch(c.nazwa)).GroupBy(c => DRZEWO.Match(c.nazwa).Value).ToDictionary(g => g.Key, g =>
            {
                var kora = g.Where(c => c.material == "kora").ToArray();
                float dol = kora.Min(c => c.poz.Min(p => p.y));
                var podstawa = kora.SelectMany(c => c.poz).Where(p => p.y < dol + 0.6f).ToArray();
                var pien = podstawa.Aggregate(Vector3.zero, (a, p) => a + p) / podstawa.Length;
                return new Drzewo { pien = pien, zasieg = g.Max(c => c.poz.Max(p => Vector3.Distance(p, pien))), kora = new Punkty(kora, 0.06f) };
            });
            sciany = new Punkty(l.Where(c => Regex.IsMatch(c.nazwa, "^(zewnatrz|ruch_okno)_") && !Regex.IsMatch(c.material, "^(pnacza|mech|plamy)$")), 0.04f);
        }

        public Vector2[] Policz(Czesc c)
        {
            var w = new Vector2[c.poz.Length];
            if (TRAWA.IsMatch(c.material))
            {
                // Źdźbło = trójkąty połączone wierzchołkami
                var r = Enumerable.Range(0, w.Length).ToArray();
                int Korzen(int i) { while (r[i] != i) i = r[i] = r[r[i]]; return i; }
                for (int i = 0; i < c.ind.Length; i++) r[Korzen(c.ind[i])] = Korzen(c.ind[i / 3 * 3]);
                var dol = Enumerable.Repeat(float.MaxValue, w.Length).ToArray();
                for (int i = 0; i < w.Length; i++) { int k = Korzen(i); dol[k] = Mathf.Min(dol[k], c.poz[i].y); }
                for (int i = 0; i < w.Length; i++) w[i].x = Mathf.Clamp01(c.poz[i].y - dol[Korzen(i)]);
            }
            else if (c.material == "pnacza") Parallel.For(0, w.Length, i => w[i].y = PNACZA * Mathf.InverseLerp(OD_SCIANY, DO_SCIANY, sciany.Odleglosc(c.poz[i], DO_SCIANY)));
            else
            {
                var d = drzewa[DRZEWO.Match(c.nazwa).Value];
                float sila = Mathf.Min(1, Mathf.Sqrt(d.zasieg / WZORCOWE));
                Parallel.For(0, w.Length, i =>
                {
                    float x = Vector3.Distance(c.poz[i], d.pien) / d.zasieg;
                    w[i] = new Vector2(x * x * sila, c.material == "kora" ? 0 : d.kora.Odleglosc(c.poz[i], DO_KONARU) / DO_KONARU);
                });
            }
            return w;
        }

        /// <summary>Punkty gęsto rozsiane po trójkątach, w kratkach do szukania najbliższego</summary>
        class Punkty
        {
            readonly Dictionary<Vector3Int, List<Vector3>> kratki = new();
            static Vector3Int K(Vector3 p) => Vector3Int.FloorToInt(p / KRATKA);

            public Punkty(IEnumerable<Czesc> czesci, float krok)
            {
                foreach (var c in czesci)
                    for (int i = 0; i < c.ind.Length; i += 3)
                    {
                        Vector3 a = c.poz[c.ind[i]], u = c.poz[c.ind[i + 1]] - a, v = c.poz[c.ind[i + 2]] - a;
                        int n = Mathf.Max(1, Mathf.CeilToInt(Mathf.Max(u.magnitude, v.magnitude, (u - v).magnitude) / krok));
                        for (int j = 0; j <= n; j++) for (int k = 0; k <= n - j; k++)
                        {
                            var p = a + u * j / n + v * k / n;
                            if (!kratki.TryGetValue(K(p), out var l)) kratki[K(p)] = l = new List<Vector3>();
                            l.Add(p);
                        }
                    }
            }

            /// <summary>Odległość do najbliższego punktu, najwyżej granica</summary>
            public float Odleglosc(Vector3 p, float granica)
            {
                float d = granica * granica;
                int r = Mathf.CeilToInt(granica / KRATKA);
                var s = K(p);
                for (int x = -r; x <= r; x++) for (int y = -r; y <= r; y++) for (int z = -r; z <= r; z++)
                    if (kratki.TryGetValue(s + new Vector3Int(x, y, z), out var l)) foreach (var q in l) d = Mathf.Min(d, (q - p).sqrMagnitude);
                return Mathf.Sqrt(d);
            }
        }
    }
}
