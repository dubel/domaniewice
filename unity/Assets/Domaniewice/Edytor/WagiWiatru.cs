using System;
using System.Collections.Generic;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using UnityEngine;

namespace Domaniewice
{
    /// <summary>
    /// Co wiatr robi z każdym wierzchołkiem rośliny (Wiatr.hlsl). Siatki nie mówią, co z czego wyrasta, ale da się to odtworzyć: każda gałąź to osobna rurka z uv wzdłuż długości i zaczyna się na osi gałęzi, z której wyrasta.
    /// Pień, konary i grubsze gałęzie są sprężynami w Spacer/Wiatr.cs; wierzchołek zna numer swojej i to, jak daleko od nasady leży. Drobne gałązki i karty z liśćmi jadą na sprężynie rodzica i drżą po swojemu, każda z własną fazą.
    /// Pnącza: jedna sprężyna na kawałek ściany, wychylenie rośnie z odległością od ściany, więc to, co przylega, stoi. Pędy są zaschłe, więc sztywne: uginają się o milimetry. Źdźbła: waga = wysokość nad własną podstawą w metrach.
    /// </summary>
    class WagiWiatru
    {
        /// <summary>Siatka w osiach three.js</summary>
        public class Czesc { public string nazwa, material; public Vector3[] poz; public Vector2[] uv; public int[] ind; }

        [StructLayout(LayoutKind.Sequential)]
        public struct Dane
        {
            public ushort sprezyna, waga;             // wychylenie końca sprężyny · waga
            public byte galazka, fazaGalazki, lisc, fazaLiscia; // siła drżenia i faza
        }

        static readonly Regex DRZEWO = new(@"^(stacja_|okolica_)?drzewo\d+_"), LISTOWIE = new("^(kora|ok_kora|galezie|liscie|st_liscie|ok_wierzba)$"), LISCIE = new("^(liscie|st_liscie|ok_wierzba)$"), KORA = new("^(ok_)?kora$"), TRAWA = new("^(zdzbla|zboze|kielki|st_kepy)$");
        const float KRATKA = 0.4f, OD_SCIANY = 0.03f, DO_SCIANY = 0.33f, KAWALEK_SCIANY = 0.35f;

        /// <summary>Rodzice stoją przed dziećmi</summary>
        public readonly List<Wiatr.Sprezyna> sprezyny = new() { new Wiatr.Sprezyna { rodzic = -1, hz = 1 } };
        readonly Dictionary<string, Dane[]> wynik = new();

        public static string Slowo(string siatka, string material) => TRAWA.IsMatch(material) ? "_WIATR_TRAWA" : material == "pnacza" || LISTOWIE.IsMatch(material) && DRZEWO.IsMatch(siatka) ? "_WIATR" : null;

        static ushort Szesnascie(float x) => (ushort)Mathf.RoundToInt(Mathf.Clamp01(x) * 65535);
        static byte Osiem(float x) => (byte)Mathf.RoundToInt(Mathf.Clamp01(x) * 255);
        /// <summary>Stała liczba losowa 0–1 dla miejsca</summary>
        static float Los(Vector3 p) { float x = Mathf.Sin(p.x * 127.1f + p.y * 311.7f + p.z * 74.7f) * 43758.5453f; return x - Mathf.Floor(x); }

        public Dane[] Policz(Czesc c) => wynik[c.nazwa];

        public WagiWiatru(IEnumerable<Czesc> czesci)
        {
            var l = czesci.ToArray();
            foreach (var g in l.Where(c => LISTOWIE.IsMatch(c.material) && DRZEWO.IsMatch(c.nazwa)).GroupBy(c => DRZEWO.Match(c.nazwa).Value)) Drzewo(g.ToArray());
            var sciany = new Punkty();
            foreach (var c in l.Where(c => Regex.IsMatch(c.nazwa, "^(zewnatrz|ruch_okno)_") && !Regex.IsMatch(c.material, "^(pnacza|mech|plamy)$"))) sciany.Trojkaty(c, 0.04f);
            var kawalki = new Dictionary<Vector3Int, int>();
            foreach (var c in l.Where(c => c.material == "pnacza")) Pnacza(c, sciany, kawalki);
            foreach (var c in l.Where(c => TRAWA.IsMatch(c.material))) Zdzbla(c);
            Debug.Log($"[dom] wiatr: sprężyn {sprezyny.Count}, gałęzi bez rodzica {sieroty} z {galezi}");
        }
        int sieroty, galezi;

        // ---------- drzewa

        /// <summary>Rurka albo karta: połączone wierzchołki; t = 0 u nasady, 1 na końcu</summary>
        class Galaz
        {
            public Czesc c; public int[] w; public float[] t;
            public Vector3 nasada, koniec; public float dlugosc, promien;
            public List<(float t, Vector3 p)> os;
            public Galaz rodzic; public float naRodzicu;
            // Co dostają wierzchołki: sprężyna i waga u nasady, dalej własne
            public int sprezyna; public float wagaNasady, drzenieNasady, faza; public bool wlasna;
            public int Stopien => rodzic == null ? 0 : rodzic.Stopien + 1;
            public float Waga(float t) => wlasna ? Ugiecie(t) : wagaNasady;
            /// <summary>Drżenie gałązki cieńszej niż sprężyny; długa trzepocze szerzej</summary>
            public float Drzenie(float t) => wlasna || lisc ? drzenieNasady : drzenieNasady + Ugiecie(t) * Mathf.Min(1, dlugosc / 1.5f);
            public bool lisc;
        }

        /// <summary>Belka zamocowana jednym końcem</summary>
        static float Ugiecie(float t) => t * t * (3 - t) / 2;

        static int[] Skladowe(Czesc c, bool zszyj)
        {
            var r = Enumerable.Range(0, c.poz.Length).ToArray();
            int Korzen(int i) { while (r[i] != i) i = r[i] = r[r[i]]; return i; }
            for (int i = 0; i < c.ind.Length; i++) r[Korzen(c.ind[i])] = Korzen(c.ind[i / 3 * 3]);
            if (zszyj) // lightmapa pocięła korę na płaty
            {
                var gdzie = new Dictionary<Vector3Int, int>();
                for (int i = 0; i < r.Length; i++) { var k = Vector3Int.RoundToInt(c.poz[i] * 2000); if (gdzie.TryGetValue(k, out int j)) r[Korzen(i)] = Korzen(j); else gdzie[k] = i; }
            }
            for (int i = 0; i < r.Length; i++) r[i] = Korzen(i);
            return r;
        }

        static IEnumerable<Galaz> Galezie(Czesc c)
        {
            bool lisc = LISCIE.IsMatch(c.material);
            var s = Skladowe(c, KORA.IsMatch(c.material));
            foreach (var g in Enumerable.Range(0, s.Length).GroupBy(i => s[i]))
            {
                var w = g.ToArray();
                // Rurka: v maleje od nasady; karta: rośnie
                float a = w.Min(i => c.uv[i].y), b = w.Max(i => c.uv[i].y);
                var t = w.Select(i => b - a < 1e-5f ? 0 : lisc ? (c.uv[i].y - a) / (b - a) : (b - c.uv[i].y) / (b - a)).ToArray();
                var os = Enumerable.Range(0, w.Length).GroupBy(k => Mathf.RoundToInt(t[k] * 400)).OrderBy(x => x.Key)
                    .Select(x => (x.Average(k => t[k]), x.Aggregate(Vector3.zero, (q, k) => q + c.poz[w[k]]) / x.Count(), x.ToArray())).ToArray();
                var nasada = os[0].Item2;
                yield return new Galaz
                {
                    c = c, w = w, t = t, lisc = lisc, nasada = nasada, koniec = os[^1].Item2, dlugosc = Vector3.Distance(nasada, os[^1].Item2), promien = os[0].Item3.Max(k => Vector3.Distance(c.poz[w[k]], nasada)),
                    os = os.Select(x => (x.Item1, x.Item2)).ToList(), faza = Los(nasada),
                };
            }
        }

        void Drzewo(Czesc[] czesci)
        {
            var l = czesci.SelectMany(Galezie).ToArray();
            float dol = l.Where(g => KORA.IsMatch(g.c.material)).Min(g => g.nasada.y);
            bool Pien(Galaz g) => KORA.IsMatch(g.c.material) && g.nasada.y < dol + 0.6f;
            // Punkty osi co ok. 4 cm
            var kratki = new Dictionary<Vector3Int, List<(Vector3 p, Galaz g, float t)>>();
            foreach (var g in l.Where(g => !g.lisc))
                for (int i = 1; i < g.os.Count; i++)
                {
                    var (a, b) = (g.os[i - 1], g.os[i]);
                    int n = Mathf.Max(1, Mathf.CeilToInt(Vector3.Distance(a.p, b.p) / 0.04f));
                    for (int k = i == 1 ? 0 : 1; k <= n; k++)
                    {
                        var p = Vector3.Lerp(a.p, b.p, (float)k / n);
                        var q = Vector3Int.FloorToInt(p / KRATKA);
                        if (!kratki.TryGetValue(q, out var x)) kratki[q] = x = new();
                        x.Add((p, g, Mathf.Lerp(a.t, b.t, (float)k / n)));
                    }
                }
            foreach (var g in l.Where(g => !Pien(g)))
            {
                float d = KRATKA;
                var s = Vector3Int.FloorToInt(g.nasada / KRATKA);
                for (int x = -1; x <= 1; x++) for (int y = -1; y <= 1; y++) for (int z = -1; z <= 1; z++)
                    if (kratki.TryGetValue(s + new Vector3Int(x, y, z), out var m)) foreach (var q in m)
                    {
                        // Rodzic jest grubszy, a konar wyrasta tylko z kory; stąd też brak pętli
                        if (q.g == g || !g.lisc && q.g.promien <= g.promien || KORA.IsMatch(g.c.material) && !KORA.IsMatch(q.g.c.material)) continue;
                        float o = Vector3.Distance(q.p, g.nasada);
                        if (o < d) (d, g.rodzic, g.naRodzicu) = (o, q.g, q.t);
                    }
                galezi++;
                if (g.rodzic == null) sieroty++;
            }
            foreach (var c in czesci) wynik[c.nazwa] = new Dane[c.poz.Length];
            foreach (var g in l.OrderBy(g => g.Stopien))
            {
                int stopien = g.Stopien;
                g.wlasna = !g.lisc && stopien <= 2;
                float wagaRodzica = 0;
                if (g.rodzic != null) (g.sprezyna, wagaRodzica, g.drzenieNasady) = (g.rodzic.sprezyna, g.rodzic.Waga(g.naRodzicu), g.rodzic.Drzenie(g.naRodzicu));
                g.wagaNasady = wagaRodzica;
                if (g.wlasna)
                {
                    float L = Mathf.Max(0.3f, g.dlugosc), chwiejnosc = 0.85f + 0.3f * g.faza; // dwie takie same gałęzie nie kołyszą się równo
                    sprezyny.Add(new Wiatr.Sprezyna
                    {
                        rodzic = g.rodzic == null ? -1 : g.sprezyna, naRodzicu = wagaRodzica, miejsce = Vector3.Lerp(g.nasada, g.koniec, 0.6f), os = (g.koniec - g.nasada).normalized,
                        // Im dłuższa, tym wolniejsza i tym szerzej się wychyla
                        hz = chwiejnosc * (stopien == 0 ? 1.9f / Mathf.Pow(L, 0.55f) : stopien == 1 ? 2.3f / Mathf.Pow(L, 0.7f) : Mathf.Min(2.2f, 2.4f / Mathf.Pow(L, 0.7f))),
                        tlumienie = stopien == 0 ? 0.15f : stopien == 1 ? 0.22f : 0.3f, // z liśćmi: hamuje je powietrze
                        ugiecie = stopien == 0 ? 0.001f * L : stopien == 1 ? 0.003f * Mathf.Pow(L, 1.3f) : 0.007f * L,
                    });
                    g.sprezyna = sprezyny.Count - 1;
                }
                // Gałązka drży z fazą rodzica do nasady, więc karta musi znać jego fazę, a nie swoją
                float fazaGalazki = g.lisc ? g.rodzic?.faza ?? 0 : g.faza;
                var prawo = g.lisc ? Vector3.Cross(g.koniec - g.nasada, Vector3.one) : default;
                var d = wynik[g.c.nazwa];
                for (int i = 0; i < g.w.Length; i++)
                {
                    float u = g.t[i];
                    d[g.w[i]] = new Dane
                    {
                        sprezyna = (ushort)g.sprezyna, waga = Szesnascie(g.Waga(u)), galazka = Osiem(g.Drzenie(u)), fazaGalazki = Osiem(fazaGalazki),
                        // Boki karty z przesuniętą fazą: karta się skręca, a nie tylko kiwa
                        lisc = Osiem(g.lisc ? u * u : 0), fazaLiscia = (byte)((int)(255 * g.faza + (g.lisc && Vector3.Dot(g.c.poz[g.w[i]] - g.nasada, prawo) > 0 ? 70 : 0)) & 255),
                    };
                }
            }
        }

        // ---------- pnącza

        void Pnacza(Czesc c, Punkty sciany, Dictionary<Vector3Int, int> kawalki)
        {
            var s = Skladowe(c, false);
            var pedy = Enumerable.Range(0, s.Length).GroupBy(i => s[i]).Select(g => g.ToArray()).ToArray();
            // Pęd i jego odnogi: odnoga zaczyna się na osi pędu, więc dzielą sprężynę i fazę; u jest wzdłuż pędu
            var kratki = new Dictionary<Vector3Int, int>();
            var grupa = Enumerable.Range(0, pedy.Length).ToArray();
            int Korzen(int i) { while (grupa[i] != i) i = grupa[i] = grupa[grupa[i]]; return i; }
            Vector3Int K(Vector3 p) => Vector3Int.FloorToInt(p / 0.02f);
            var osie = pedy.Select(w => w.GroupBy(i => Mathf.RoundToInt(c.uv[i].x * 2000)).OrderBy(x => x.Key).Select(x => x.Aggregate(Vector3.zero, (q, i) => q + c.poz[i]) / x.Count()).ToArray()).ToArray();
            for (int i = 0; i < osie.Length; i++) foreach (var p in osie[i].Skip(1)) kratki.TryAdd(K(p), i);
            for (int i = 0; i < osie.Length; i++)
            {
                int j = -1;
                for (int x = -1; x <= 1 && j < 0; x++) for (int y = -1; y <= 1 && j < 0; y++) for (int z = -1; z <= 1 && j < 0; z++)
                    if (kratki.TryGetValue(K(osie[i][0]) + new Vector3Int(x, y, z), out int k) && k != i && osie[k].Any(p => Vector3.Distance(p, osie[i][0]) < 0.004f)) j = k;
                if (j >= 0) grupa[Korzen(i)] = Korzen(j);
            }
            var gora = Enumerable.Repeat(Vector3.down * 1e6f, pedy.Length).ToArray();
            for (int i = 0; i < osie.Length; i++) { int k = Korzen(i); if (osie[i][0].y > gora[k].y) gora[k] = osie[i][0]; }
            var d = wynik[c.nazwa] = new Dane[c.poz.Length];
            var numer = new int[pedy.Length];
            for (int i = 0; i < pedy.Length; i++)
            {
                if (Korzen(i) != i) continue;
                var q = Vector3Int.FloorToInt(gora[i] / KAWALEK_SCIANY);
                if (!kawalki.TryGetValue(q, out numer[i]))
                {
                    float los = Los(q);
                    sprezyny.Add(new Wiatr.Sprezyna { rodzic = -1, miejsce = gora[i], os = Vector3.down, hz = 3 + los, tlumienie = 0.35f, ugiecie = 0.002f + 0.0015f * los });
                    kawalki[q] = numer[i] = sprezyny.Count - 1;
                }
            }
            Parallel.For(0, pedy.Length, i =>
            {
                int k = i; while (grupa[k] != k) k = grupa[k];
                foreach (int v in pedy[i])
                {
                    float luz = Mathf.InverseLerp(OD_SCIANY, DO_SCIANY, sciany.Odleglosc(c.poz[v], DO_SCIANY)) * Mathf.Clamp01(Vector3.Distance(c.poz[v], gora[k]) / 0.6f);
                    d[v] = new Dane { sprezyna = (ushort)numer[k], waga = Szesnascie(luz), galazka = Osiem(0.08f * luz), fazaGalazki = Osiem(Los(gora[k])) };
                }
            });
        }

        // ---------- źdźbła

        void Zdzbla(Czesc c)
        {
            var s = Skladowe(c, false); // źdźbło = trójkąty połączone wierzchołkami
            var dol = Enumerable.Repeat(float.MaxValue, s.Length).ToArray();
            for (int i = 0; i < s.Length; i++) dol[s[i]] = Mathf.Min(dol[s[i]], c.poz[i].y);
            wynik[c.nazwa] = s.Select((k, i) => new Dane { waga = Szesnascie(c.poz[i].y - dol[k]), fazaGalazki = Osiem(Los(new Vector3(k, dol[k], 0))) }).ToArray();
        }

        /// <summary>Punkty gęsto rozsiane po trójkątach, w kratkach do szukania najbliższego</summary>
        class Punkty
        {
            readonly Dictionary<Vector3Int, List<Vector3>> kratki = new();
            static Vector3Int K(Vector3 p) => Vector3Int.FloorToInt(p / KRATKA);

            public void Trojkaty(Czesc c, float krok)
            {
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
