using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;
using UnityEngine.UIElements;

namespace Domaniewice
{
    /// <summary>
    /// Scena z bake'u: siatki, materiały, światło i Dom.unity, wszystko do Assets/Domaniewice/Dane (poza repo).
    /// Wejście: build/bake/dom (bake.sh, warianty.sh), a gdy jest, prywatny build/okolica/bake z pełną okolicą (docs/POTOK.md), i build/unity (node narzedzia/unity_dane.mjs).
    /// Reguły materiałów są przeniesione z web/main.js i web/materialy.js.
    /// </summary>
    public static class Import
    {
        public const string DANE = "Assets/Domaniewice/Dane", SCENA = DANE + "/Dom.unity";
        static readonly string REPO = Path.GetFullPath(Path.Combine(Application.dataPath, "../.."));
        static readonly string OKOLICA = Path.Combine(REPO, "build/okolica"), BAKE = Directory.Exists(OKOLICA + "/bake") ? OKOLICA + "/bake" : Path.Combine(REPO, "build/bake/dom"), UNITY = Path.Combine(REPO, "build/unity"), TEKSTURY = Path.Combine(REPO, "build/tekstury");

        [Serializable] class Siatka { public string nazwa; public int material, wierzcholkow, indeksow, irr; public long poz, nor, uv, uv1, indeksy; }
        [Serializable] class Opis { public string nazwa, mapa, mr, normalna; public float[] kolor; public float metal, szorstkosc, sila, prog; public bool maska, dwustronny; }
        [Serializable] class Scena { public int irr; public Siatka[] siatki; public Opis[] materialy; }
        [Serializable] class Ruch { public string nazwa, typ, para, wneka; public float[] os, srodek, przed, ogien, fajerki, szczeliny; public float kat; public int start; }
        [Serializable] class Ruchy { public Ruch[] lista; }
        [Serializable] class Probki { public Dzwiek.Probka[] probki; }
        enum Rodzaj { Lightmapa, Wierzcholki, Sondy }

        public static void Wszystko()
        {
            var j = JsonUtility.FromJson<Scena>(File.ReadAllText(Path.Combine(UNITY, "scena.json")));
            Directory.CreateDirectory(DANE);
            Swiatlo();
            Tekstury_(j);
            Zbuduj(j);
            AssetDatabase.SaveAssets();
        }

        // ---------- światło

        static void Swiatlo()
        {
            string kat = DANE + "/Resources/swiatlo";
            foreach (var w in Directory.GetDirectories(Path.Combine(UNITY, "swiatlo")).Select(Path.GetFileName))
            {
                string z = w == "chmury" ? BAKE : Path.Combine(BAKE, w), u = Path.Combine(UNITY, "swiatlo", w), cel = $"{kat}/{w}";
                Directory.CreateDirectory(cel);
                Kopiuj(Path.Combine(u, "irr.bin"), cel + "/irr.bytes");
                Kopiuj(Path.Combine(u, "odbicia.bin"), cel + "/odbicia.bytes");
                Kopiuj(Path.Combine(u, "probes.bin"), cel + "/probes.bytes");
                Kopiuj(Path.Combine(u, "bake.json"), cel + "/bake.json");
                Obraz_(Path.Combine(z, "lightmap-rgbm.png"), cel + "/lightmapa.asset", GraphicsFormat.E5B9G9R9_UFloatPack32, true);
                Obraz_(Path.Combine(z, "lightmap-dir.png"), cel + "/kierunek.asset", GraphicsFormat.R8G8B8A8_UNorm, false);
            }
            Kopiuj(Path.Combine(UNITY, "swiatlo/rooms.json"), kat + "/rooms.json");
            var dfg = new Texture2D(16, 16, GraphicsFormat.R16G16_SFloat, TextureCreationFlags.None) { filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp };
            dfg.SetPixelData(File.ReadAllBytes(Path.Combine(UNITY, "swiatlo/dfg.bin")), 0);
            dfg.Apply(false, true);
            Zapisz(dfg, DANE + "/Dfg.asset");
            AssetDatabase.Refresh();
        }

        static bool Swieze(string z, string cel) => File.Exists(cel) && File.GetLastWriteTimeUtc(cel) >= File.GetLastWriteTimeUtc(z);
        internal static void Kopiuj(string z, string cel) { if (Swieze(z, cel)) return; Directory.CreateDirectory(Path.GetDirectoryName(cel)); File.Copy(z, cel, true); File.SetLastWriteTimeUtc(cel, DateTime.UtcNow); }
        static void Zapisz(UnityEngine.Object o, string plik) { AssetDatabase.DeleteAsset(plik); AssetDatabase.CreateAsset(o, plik); }

        /// <summary>PNG z bakera do tekstury z wierszem 0 u góry obrazu, tak jak liczy uv1 w glTF; rgbm rozpakowane do RGB9E5</summary>
        static void Obraz_(string z, string cel, GraphicsFormat format, bool rgbm)
        {
            if (Swieze(z, cel)) return;
            var png = new Texture2D(2, 2, TextureFormat.RGBA32, false, true);
            png.LoadImage(File.ReadAllBytes(z));
            var px = png.GetPixels32(); // LoadImage: wiersz 0 = dół, a format sam zmienia na ARGB32
            int w = png.width, h = png.height;
            var t = new Texture2D(w, h, format, TextureCreationFlags.None) { filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp };
            var wy = t.GetPixelData<uint>(0);
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++)
                {
                    var c = px[(h - 1 - y) * w + x];
                    if (rgbm)
                    {
                        float a = c.a / 65025f, r = c.r * a, g = c.g * a, b = c.b * a;
                        wy[y * w + x] = Rgb9e5(16 * r * r, 16 * g * g, 16 * b * b);
                    }
                    else wy[y * w + x] = (uint)(c.r | c.g << 8 | c.b << 16 | c.a << 24);
                }
            t.Apply(false, true);
            Zapisz(t, cel);
            UnityEngine.Object.DestroyImmediate(png);
        }

        static uint Rgb9e5(float r, float g, float b)
        {
            float m = Mathf.Max(r, Mathf.Max(g, b));
            if (m < 1e-5f) return 0;
            int e = Mathf.Max(-16, Mathf.FloorToInt(Mathf.Log(m, 2))) + 16;
            if (Mathf.Round(m * Mathf.Pow(2, 24 - e)) > 511) e++;
            float s = Mathf.Pow(2, 24 - e);
            return (uint)Mathf.RoundToInt(r * s) | (uint)Mathf.RoundToInt(g * s) << 9 | (uint)Mathf.RoundToInt(b * s) << 18 | (uint)e << 27;
        }

        // ---------- tekstury

        static string Tekstura(string rola, string plik) => $"{Tekstury.KAT}{rola}/{plik.Replace('/', '_')}";
        static Texture2D Wez(string rola, string plik) => string.IsNullOrEmpty(plik) ? null : AssetDatabase.LoadAssetAtPath<Texture2D>(Tekstura(rola, plik)) ?? throw new Exception("Brak tekstury " + plik);

        static void Tekstury_(Scena j)
        {
            void K(string rola, string plik) { if (!string.IsNullOrEmpty(plik)) Kopiuj(Path.Combine(TEKSTURY, plik), Tekstura(rola, plik)); }
            foreach (var d in DZWIEKI) Kopiuj(Path.Combine(REPO, $"build/dzwieki/{d}.ogg"), $"{DANE}/Dzwieki/{d}.ogg");
            foreach (var m in j.materialy) { K("kolor", m.mapa); if (Rosliny.IsMatch(m.nazwa)) continue; K("mr", m.mr); K("normalna", m.normalna); }
            foreach (var d in DETAL.Values.Select(d => d.kafel).Distinct()) K("detal", $"detal_{d}.png");
            foreach (var (plik, _, _) in RELIEF.Values) K("wysokosc", plik + "_wysokosc.png");
            foreach (var n in PROGRAMY)
            {
                Kopiuj(Path.Combine(REPO, $"build/wideo/unity/{n}.webm"), $"{DANE}/Wideo/{n}.webm");
                Kopiuj(Path.Combine(REPO, $"build/wideo/unity/{n}.ogg"), $"{DANE}/Wideo/{n}_glos.ogg");
            }
            AssetDatabase.Refresh();
            foreach (var d in DZWIEKI) // pętle rozpakowywane w locie, krótkie próbki od razu gotowe
            {
                var im = (AudioImporter)AssetImporter.GetAtPath($"{DANE}/Dzwieki/{d}.ogg");
                var u = im.defaultSampleSettings;
                var tryb = d is "petla" or "deszcz" or "ogien" ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad;
                if (u.loadType == tryb && u.quality == 0.7f) continue;
                (u.loadType, u.compressionFormat, u.quality, u.preloadAudioData) = (tryb, AudioCompressionFormat.Vorbis, 0.7f, true);
                im.defaultSampleSettings = u;
                im.SaveAndReimport();
            }
        }
        static readonly string[] DZWIEKI = { "petla", "deszcz", "kroki", "zdarzenia", "ogien" };
        static readonly string[] PROGRAMY = { "program1", "program2" };

        // ---------- materiały

        // Pędy, gałązki i źdźbła mają po kilka pikseli: mapy normalnych nie widać
        static readonly Regex Rosliny = new("^(pnacza|galezie|liscie|zdzbla|zboze|kielki|st_liscie|st_kepy|ok_wierzba)$"), Siatki = new("^(siatka|firanka)"), Szyby = new("szyba|glass", RegexOptions.IgnoreCase), Firanki = new("^(firanka|zaslona$)"),
            Mokre = new("^(grunt|ziemia|papa|orto_dach_tyl|beton|slup_beton|schodek|gruz_beton|orto_szczyt|orto_wejscie|orto_front|orto_tyl|cegla|cegla_komin|pustak|blacha|sciolka|kora|stodola|kamien_brama|brama|laka|st_(cegla|cegla_j|beton|papa|asfalt|trelinka|tluczen|podklad|trawa|plyta|tynk|drewno)|ok_(asfalt|polna|kora|tynk_..|silikat|pustak|cegla|deski|eternit|dachowka|dachowka_br|papa|beton))$");
        // Sprzęty bez lightmapy, które mają zatrzymywać (jak SOLID w web/main.js)
        static readonly Regex Bryly = new("^(emalia|skaj|tv_(politura|ramka|panel|maska)|panterka|pole|laka|st_(cegla|cegla_j|beton|asfalt|trelinka|tluczen|podklad|trawa|tynk|plyta|okno|wagon|czarny)|ok_(?!wierzba|drut).*)$");
        // Nakładające się karty z alfą: najpierw sama głębia, potem kolor tylko tam, gdzie głębia jest równa
        static readonly Regex Karty = new("^(liscie|st_liscie|ok_wierzba|las|zboze|kielki|zdzbla)$");
        // materiał → kafel detalu, płaszczyzna, rozmiar u i v w m, siła jasności i normalnej; orto: rozmiar ortofoto w m
        static readonly Dictionary<string, (string kafel, string plaszczyzna, Vector4 detal, Vector2 orto)> DETAL = new()
        {
            ["orto_front"] = ("drewno", "_DETAL_ZACHOD", new(1.1f, 0.28f, 0.6f, 0.5f), new(8.3f, 2.9f)),
            ["orto_szczyt"] = ("drewno", "_DETAL_POLUDNIE", new(1.1f, 0.28f, 0.6f, 0.5f), new(8.15f, 4.8f)),
            ["orto_wejscie"] = ("drewno", "_DETAL_POLUDNIE", new(1.1f, 0.28f, 0.3f, 0.35f), new(5.12f, 2.65f)),
            ["orto_tyl"] = ("drewno", "_DETAL_ZACHOD", new(1.1f, 0.28f, 0.8f, 0.6f), default),
            ["orto_dach_tyl"] = ("ziemia", "_DETAL_POZIOM", new(0.9f, 0.9f, 0.8f, 0.6f), default),
            ["grunt"] = ("ziemia", "_DETAL_POZIOM", new(1.1f, 1.1f, 0.45f, 0.35f), default),
        };
        /// <summary>Mapa wysokości z narzedzia/wysokosci.py, głębokość w metrach i czy leży na kaflu detalu zamiast na teksturze. Tylko to, do czego można podejść z bliska</summary>
        static readonly Dictionary<string, (string plik, float glebokosc, bool detal)> RELIEF = new()
        {
            ["kora"] = ("kora", 0.028f, false), ["deski"] = ("deski", 0.012f, false), ["stodola"] = ("stodola", 0.04f, false), ["cegla"] = ("cegla_pojed", 0.01f, false), ["cegla_komin"] = ("cegla_komin", 0.008f, false),
            ["ziemia"] = ("ziemia", 0.015f, false), ["grunt"] = ("detal_ziemia", 0.012f, true), ["sien_deski"] = ("sien", 0.003f, false), ["klepisko"] = ("klepisko", 0.008f, false), ["kamien_brama"] = ("kamien_brama", 0.04f, false),
            ["orto_front"] = ("orto_front", 0.014f, false), ["orto_wejscie"] = ("orto_wejscie", 0.012f, false),
        };
        static readonly Dictionary<string, string> ODMIANY = new()
        {
            ["meblowe"] = "KURZ", ["orzech"] = "KURZ", ["krem"] = "KURZ", ["stol_okragly"] = "KURZ", ["boazeria"] = "KURZ", ["drzwi_biale"] = "BIALE", ["podl_kuchnia"] = "PODL_KUCHNIA", ["podl_pokoj"] = "PODL_POKOJ",
            ["sufit"] = "SUFIT", ["tap_kuchnia"] = "TAP_KUCHNIA", ["trzon"] = "TRZON", ["tap_pokoj"] = "TAP_POKOJ", ["liscie"] = "LISCIE", ["zboze"] = "ZBOZE", ["las"] = "LAS", ["st_liscie"] = "ST_LISCIE", ["ok_wierzba"] = "ST_LISCIE", ["pnacza"] = "PNACZA",
            ["kora"] = "KORA", ["ok_kora"] = "KORA", ["laka"] = "LAKA", ["st_trawa"] = "LAKA", ["st_kepy"] = "ST_KEPY", ["tuja"] = "TUJA", ["pole"] = "POLE", ["st_cegla"] = "ST_CEGLA", ["st_cegla_j"] = "ST_CEGLA",
        };

        static Material Material_(Opis o, Rodzaj r, string wiatr)
        {
            string n = o.nazwa;
            if (n == "plamy")
            {
                var p = new Material(Shader.Find("Domaniewice/Plamy")) { name = n, renderQueue = 2900 };
                p.SetTexture("_Mapa", Wez("kolor", o.mapa));
                return p;
            }
            if (n == "lustro") return new Material(Shader.Find("Domaniewice/Lustro")) { name = n };
            var m = new Material(Shader.Find("Domaniewice/Powierzchnia")) { name = n };
            bool glebia = false;
            void Slowo(string s, bool wl = true) { if (wl) m.EnableKeyword(s); }
            bool szyba = Szyby.IsMatch(n), banka = n.StartsWith("banka_"), siatka = Siatki.IsMatch(n), rosliny = Rosliny.IsMatch(n), przezroczysty = szyba || banka || siatka, dwustronny = o.dwustronny || szyba || siatka;
            m.SetVector("_Kolor", szyba ? new Vector4(0.14f, 0.15f, 0.155f, 0.15f) : new Vector4(o.kolor[0], o.kolor[1], o.kolor[2], o.kolor[3]));
            m.SetFloat("_Metal", szyba ? 1 : rosliny ? 0 : o.metal);
            m.SetFloat("_Szorstkosc", szyba ? 0.05f : rosliny ? 0.9f : o.szorstkosc);
            m.SetFloat("_Prog", o.prog);
            int lampa = Array.FindIndex(Domaniewice.Swiatlo.LAMPY, l => n == "zarowka_" + l || n == "banka_" + l) + 1;
            if (lampa > 0) m.SetVector("_Swiecenie", (Vector4)(new Vector3(1, 0.62f, 0.28f) * (banka ? 0.7f : 220)) + new Vector4(0, 0, 0, lampa)); // żarnik jest cienki i bardzo jasny, a blask wypełnia bańkę
            m.SetFloat("_SilaNormalnej", o.sila);
            m.SetFloat("_Mokre", Mokre.IsMatch(n) && r != Rodzaj.Sondy ? 1 : 0);
            Slowo("_KINESKOP", n == "tv_ekran");
            Slowo("_WIERZCHOLKI", r == Rodzaj.Wierzcholki);
            Slowo("_SONDY", r == Rodzaj.Sondy);
            if (o.mapa != "") { m.SetTexture("_Mapa", Wez("kolor", o.mapa)); Slowo("_MAPA"); }
            if (!rosliny && o.normalna != "") { m.SetTexture("_MapaNormalna", Wez("normalna", o.normalna)); Slowo("_NORMALNA"); }
            if (!rosliny && o.mr != "") { m.SetTexture("_MapaMR", Wez("mr", o.mr)); Slowo("_MR"); }
            if (DETAL.TryGetValue(n, out var d))
            {
                m.SetTexture("_MapaDetalu", Wez("detal", $"detal_{d.kafel}.png"));
                m.SetVector("_Detal", d.detal);
                m.SetVector("_Orto", d.orto);
                Slowo(d.plaszczyzna);
                Slowo("_BOKI", d.orto.x > 0);
            }
            if (RELIEF.TryGetValue(n, out var relief))
            {
                m.SetTexture("_MapaWysokosci", Wez("wysokosc", relief.plik + "_wysokosc.png"));
                m.SetVector("_Relief", new(relief.glebokosc, relief.detal ? 1 : 0));
                Slowo("_RELIEF");
            }
            if (ODMIANY.TryGetValue(Regex.Replace(n, "_w$", ""), out var odmiana)) Slowo("_ODM_" + odmiana);
            if (Firanki.IsMatch(n)) { Slowo("_FIRANKA"); m.SetFloat("_Krotka", n == "zaslona" ? 3 : 1); }
            Slowo("_DWUSTRONNY", dwustronny);
            m.SetFloat("_Cull", dwustronny ? 0 : 2);
            if (przezroczysty)
            {
                Slowo(siatka ? "_PRZEZROCZYSTY" : "_SZKLO");
                m.SetFloat("_Zapis", 0);
                m.SetFloat("_Zr", (float)(siatka ? BlendMode.SrcAlpha : BlendMode.One));
                m.SetFloat("_Cel", (float)BlendMode.OneMinusSrcAlpha);
                m.renderQueue = 3000;
            }
            else if (o.maska)
            {
                Slowo("_TNIJ");
                m.renderQueue = 2450;
                glebia = Karty.IsMatch(n);
                if (glebia) { Slowo("_PO_GLEBI"); m.SetFloat("_Zapis", 0); m.SetFloat("_Test", (float)CompareFunction.Equal); }
            }
            else m.renderQueue = 2000;
            if (wiatr != null) { Slowo(wiatr); m.renderQueue += Potok.WIATR; } // osobna grupa w Potok.cs: rysuje też wektory ruchu
            m.SetShaderPassEnabled("Glebia", glebia);
            return m;
        }

        // ---------- skrzydła

        /// <summary>Punkt albo kierunek z osi three.js</summary>
        static Vector3 Z(float[] v) => new(v[0], v[1], -v[2]);

        static Skrzydla Skrzydla_(Ruch[] ruchy, Transform dom, Scena j, byte[] bin)
        {
            var k = new GameObject("Skrzydla").AddComponent<Skrzydla>();
            k.lista = ruchy.Select(r =>
            {
                var g = new GameObject(r.nazwa).transform;
                g.SetParent(dom, false);
                g.gameObject.AddComponent<Rigidbody>().isKinematic = true;
                var s = new Skrzydla.Skrzydlo { nazwa = r.nazwa, typ = r.typ, para = r.para, start = r.start == 1, os = Z(r.os), srodek = Z(r.srodek), kat = -r.kat, grupa = g };
                var zamkniete = s.Poza(s.Drzwi ? 1 : 0); // drzwi są wypalone otwarte
                bool pierwszy = true;
                foreach (var x in j.siatki.Where(x => x.nazwa.StartsWith($"ruch_{r.nazwa}_")))
                    foreach (var p in MemoryMarshal.Cast<byte, Vector3>(bin.AsSpan((int)x.poz, x.wierzcholkow * 12)))
                    {
                        var q = zamkniete.MultiplyPoint3x4(new Vector3(p.x, p.y, -p.z));
                        if (pierwszy) { s.pudlo = new Bounds(q, Vector3.zero); pierwszy = false; } else s.pudlo.Encapsulate(q);
                    }
                return s;
            }).ToArray();
            k.wneki = ruchy.Select(r => string.IsNullOrEmpty(r.wneka) ? r.nazwa : r.wneka).Distinct().Where(n => j.siatki.Any(s => s.nazwa.StartsWith($"wneka_{n}_")))
                .Select(n => new Skrzydla.Wneka { nazwa = n, skrzydla = Enumerable.Range(0, ruchy.Length).Where(i => ruchy[i].nazwa == n || ruchy[i].wneka == n).ToArray() }).ToArray();
            return k;
        }

        // ---------- siatki

        [StructLayout(LayoutKind.Sequential)] struct Wierzcholek { public Vector3 poz; public Vector2 uv; public short nx, ny; }

        static (short, short) Oktaedr(Vector3 n)
        {
            n /= Mathf.Abs(n.x) + Mathf.Abs(n.y) + Mathf.Abs(n.z);
            if (n.z < 0) (n.x, n.y) = ((1 - Mathf.Abs(n.y)) * (n.x >= 0 ? 1 : -1), (1 - Mathf.Abs(n.x)) * (n.y >= 0 ? 1 : -1));
            return ((short)Mathf.RoundToInt(n.x * 32767), (short)Mathf.RoundToInt(n.y * 32767));
        }

        const int KAWALEK = 4000; // trójkątów

        /// <summary>Dzieli trójkąty [od, do) na pół wzdłuż najdłuższej osi, aż kawałki będą małe: rozległa siatka (źdźbła, pnącza, mech) byłaby rysowana w całości, gdy widać jej skrawek</summary>
        static void Podziel(int[] t, Vector3[] srodki, int od, int ile, List<(int, int)> wy)
        {
            if (ile <= KAWALEK) { wy.Add((od, ile)); return; }
            var b = new Bounds(srodki[t[od]], Vector3.zero);
            for (int i = od; i < od + ile; i++) b.Encapsulate(srodki[t[i]]);
            int os = b.size.x > b.size.y && b.size.x > b.size.z ? 0 : b.size.y > b.size.z ? 1 : 2;
            Array.Sort(t, od, ile, Comparer<int>.Create((x, y) => srodki[x][os] != srodki[y][os] ? srodki[x][os].CompareTo(srodki[y][os]) : x.CompareTo(y)));
            Podziel(t, srodki, od, ile / 2, wy);
            Podziel(t, srodki, od + ile / 2, ile - ile / 2, wy);
        }

        static ReadOnlySpan<T> Dane<T>(byte[] bin, long od, int ile) where T : struct => MemoryMarshal.Cast<byte, T>(bin.AsSpan((int)od, ile * Marshal.SizeOf<T>()));

        static IEnumerable<Mesh> Zbuduj(Siatka s, byte[] bin, WagiWiatru.Dane[] wiatr)
        {
            ReadOnlySpan<T> D<T>(long od, int ile) where T : struct => Dane<T>(bin, od, ile);
            int n = s.wierzcholkow;
            var poz = D<Vector3>(s.poz, n); var nor = D<Vector3>(s.nor, n); var uv = D<Vector2>(s.uv, n); var ind = D<int>(s.indeksy, s.indeksow);
            var w = new Wierzcholek[n]; var b = new uint[n];
            var uv1 = s.irr < 0 ? D<Vector2>(s.uv1, n) : default;
            for (int i = 0; i < n; i++)
            {
                var (nx, ny) = Oktaedr(new Vector3(nor[i].x, nor[i].y, -nor[i].z));
                w[i] = new Wierzcholek { poz = new Vector3(poz[i].x, poz[i].y, -poz[i].z), uv = uv[i], nx = nx, ny = ny };
                b[i] = s.irr >= 0 ? (uint)(s.irr + i) : Dwa16(uv1[i]);
            }
            int tr = s.indeksow / 3;
            var srodki = new Vector3[tr]; var kolejnosc = Enumerable.Range(0, tr).ToArray(); var kawalki = new List<(int od, int ile)>();
            for (int i = 0; i < tr; i++) srodki[i] = (w[ind[i * 3]].poz + w[ind[i * 3 + 1]].poz + w[ind[i * 3 + 2]].poz) / 3;
            Podziel(kolejnosc, srodki, 0, tr, kawalki);
            var wy = new List<Mesh>();
            foreach (var (od, ile) in kawalki)
            {
                var l = new List<int>(ile * 3);
                foreach (int i in kolejnosc.AsSpan(od, ile)) { l.Add(ind[i * 3]); l.Add(ind[i * 3 + 2]); l.Add(ind[i * 3 + 1]); } // odbita oś z odwraca trójkąty
                wy.Add(Siatka_(s, w, b, wiatr, l));
            }
            return wy;
        }

        static uint Dwa16(Vector2 v) => (uint)Mathf.RoundToInt(Mathf.Clamp01(v.x) * 65535) | (uint)Mathf.RoundToInt(Mathf.Clamp01(v.y) * 65535) << 16;

        static Mesh Siatka_(Siatka s, Wierzcholek[] wszystkie, uint[] swiatlo, WagiWiatru.Dane[] wiatr, List<int> trojkaty)
        {
            var nowy = new Dictionary<int, int>();
            var w = new List<Wierzcholek>(); var b = new List<uint>(); var wi = new List<WagiWiatru.Dane>(); var t = new int[trojkaty.Count];
            for (int i = 0; i < t.Length; i++)
            {
                if (!nowy.TryGetValue(trojkaty[i], out int k)) { nowy[trojkaty[i]] = k = w.Count; w.Add(wszystkie[trojkaty[i]]); b.Add(swiatlo[trojkaty[i]]); if (wiatr != null) wi.Add(wiatr[trojkaty[i]]); }
                t[i] = k;
            }
            int n = w.Count;
            var m = new Mesh { name = s.nazwa };
            var uklad = new List<VertexAttributeDescriptor> { new(VertexAttribute.Position, VertexAttributeFormat.Float32, 3), new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float32, 2),
                s.irr >= 0 ? new VertexAttributeDescriptor(VertexAttribute.TexCoord1, VertexAttributeFormat.UInt32, 1, 1) : new VertexAttributeDescriptor(VertexAttribute.TexCoord1, VertexAttributeFormat.UNorm16, 2, 1),
                new(VertexAttribute.TexCoord2, VertexAttributeFormat.SNorm16, 2) };
            if (wiatr != null) uklad.AddRange(new VertexAttributeDescriptor[] { new(VertexAttribute.TexCoord3, VertexAttributeFormat.UInt16, 2, 2), new(VertexAttribute.TexCoord4, VertexAttributeFormat.UNorm8, 4, 2) });
            m.SetVertexBufferParams(n, uklad.ToArray());
            m.SetVertexBufferData(w, 0, 0, n, 0);
            m.SetVertexBufferData(b, 0, 0, n, 1);
            if (wiatr != null) m.SetVertexBufferData(wi, 0, 0, n, 2);
            m.indexFormat = n > 65535 ? IndexFormat.UInt32 : IndexFormat.UInt16;
            m.SetTriangles(t, 0, false);
            m.RecalculateBounds();
            m.Optimize();
            m.UploadMeshData(true);
            return m;
        }

        // ---------- scena

        static void Zbuduj(Scena j)
        {
            var bin = File.ReadAllBytes(Path.Combine(BAKE, "scene.bin"));
            var scena = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single); // najpierw: zmiana sceny zwalnia nieużywane zasoby
            AssetDatabase.DeleteAsset(DANE + "/Siatki.asset");
            AssetDatabase.DeleteAsset(DANE + "/Materialy.asset");
            Pojemnik siatki = ScriptableObject.CreateInstance<Pojemnik>(), materialy = ScriptableObject.CreateInstance<Pojemnik>();
            AssetDatabase.CreateAsset(siatki, DANE + "/Siatki.asset");
            AssetDatabase.CreateAsset(materialy, DANE + "/Materialy.asset");
            var dom = new GameObject("Dom");
            var gotowe = new Dictionary<(int, Rodzaj, string), Material>();
            var ruchy = JsonUtility.FromJson<Ruchy>(File.ReadAllText(Path.Combine(UNITY, "ruch.json"))).lista;
            var skrzydla = Skrzydla_(ruchy, dom.transform, j, bin);
            var ef = new GameObject("Efekty").AddComponent<Efekty>();
            var siatkiWnek = skrzydla.wneki.ToDictionary(w => w, _ => new List<MeshRenderer>());
            WagiWiatru.Czesc Czesc(Siatka s) => new() { nazwa = s.nazwa, material = j.materialy[s.material].nazwa, poz = Dane<Vector3>(bin, s.poz, s.wierzcholkow).ToArray(), uv = Dane<Vector2>(bin, s.uv, s.wierzcholkow).ToArray(), ind = Dane<int>(bin, s.indeksy, s.indeksow).ToArray() };
            var wagi = new WagiWiatru(j.siatki.Select(Czesc));
            ef.sprezyny = wagi.sprezyny.ToArray();
            foreach (var s in j.siatki)
            {
                var skrzydlo = skrzydla.lista.FirstOrDefault(x => s.nazwa.StartsWith($"ruch_{x.nazwa}_"));
                var wneka = skrzydla.wneki.FirstOrDefault(x => s.nazwa.StartsWith($"wneka_{x.nazwa}_"));
                var o = j.materialy[s.material];
                bool dwustronny = o.dwustronny || Szyby.IsMatch(o.nazwa) || Siatki.IsMatch(o.nazwa);
                var r = s.irr >= 0 ? Rodzaj.Wierzcholki : dwustronny && wneka == null ? Rodzaj.Sondy : Rodzaj.Lightmapa;
                if (r == Rodzaj.Lightmapa && s.uv1 < 0) throw new Exception($"{s.nazwa}: brak uv lightmapy");
                string wiatr = WagiWiatru.Slowo(s.nazwa, o.nazwa);
                // Skrzydła i wnęki mają własne kopie materiałów, bo każde stoi w innej pozie
                var klucz = (s.material, r, skrzydlo != null ? "ruch " + skrzydlo.nazwa : wneka != null ? "wneka " + wneka.nazwa : wiatr ?? "");
                if (!gotowe.TryGetValue(klucz, out var m))
                {
                    gotowe[klucz] = m = Material_(o, r, wiatr);
                    if (skrzydlo != null && r != Rodzaj.Sondy)
                    {
                        m.EnableKeyword("_RUCH");
                        m.SetVector("_Srodek", new Vector4(skrzydlo.srodek.x, skrzydlo.srodek.y, -skrzydlo.srodek.z));
                        m.SetFloat("_Udzial", skrzydlo.typ == "szafka" ? 0.55f : 1);
                        skrzydlo.materialy = (skrzydlo.materialy ?? new Material[0]).Append(m).ToArray();
                    }
                    if (wneka != null)
                    {
                        m.EnableKeyword(r == Rodzaj.Wierzcholki ? "_WNEKA" : "_KOMORA");
                        var przed = ruchy.First(x => x.nazwa == wneka.nazwa || x.wneka == wneka.nazwa).przed;
                        if (przed?.Length == 3) m.SetVector("_Srodek", new Vector4(przed[0], przed[1], przed[2]));
                        wneka.materialy = (wneka.materialy ?? new Material[0]).Append(m).ToArray();
                    }
                    AssetDatabase.AddObjectToAsset(m, materialy);
                }
                // Zasłaniają tylko pełne, nieruchome bryły
                bool ruchome = skrzydlo != null, mebel = ruchome && skrzydlo.typ.StartsWith("szaf"), zaslania = !ruchome && wneka == null && m.renderQueue < 2450 && !dwustronny && !Rosliny.IsMatch(o.nazwa);
                bool zatrzymuje = wneka == null && (r == Rodzaj.Lightmapa || Bryly.IsMatch(o.nazwa));
                foreach (var siatka in Zbuduj(s, bin, wiatr != null ? wagi.Policz(Czesc(s)) : null))
                {
                    if (wiatr != null) { var gr = siatka.bounds; gr.Expand(wiatr == "_WIATR" ? 1.2f : 0.4f); siatka.bounds = gr; }
                    if (Firanki.IsMatch(o.nazwa)) { var gr = siatka.bounds; gr.Expand(new Vector3(1, 0.5f, 0.2f)); siatka.bounds = gr; } // wiatr wydyma je w shaderze
                    AssetDatabase.AddObjectToAsset(siatka, siatki);
                    var g = new GameObject(s.nazwa);
                    GameObjectUtility.SetStaticEditorFlags(g, ruchome ? 0 : StaticEditorFlags.OccludeeStatic | (zaslania ? StaticEditorFlags.OccluderStatic : 0));
                    g.transform.SetParent(ruchome ? skrzydlo.grupa : dom.transform, false);
                    g.AddComponent<MeshFilter>().sharedMesh = siatka;
                    if (zatrzymuje || ruchome) g.AddComponent<MeshCollider>().sharedMesh = siatka;
                    if (ruchome) g.layer = zatrzymuje && !mebel ? Skrzydla.RUCHOME : Skrzydla.DRZWICZKI;
                    if (mebel) // otwarte drzwiczki nie wadzą, a do środka i tak się nie wchodzi: zatrzymuje bryła w pozie zamkniętej
                    {
                        var bryla = new GameObject("bryla_" + s.nazwa) { layer = Skrzydla.BRYLY };
                        bryla.transform.SetParent(dom.transform, false);
                        bryla.AddComponent<MeshCollider>().sharedMesh = siatka;
                    }
                    var mr = g.AddComponent<MeshRenderer>();
                    if (wneka != null) siatkiWnek[wneka].Add(mr);
                    mr.sharedMaterial = m;
                    if (o.nazwa == "banka_lampy") ef.klosz = mr;
                    else if (o.nazwa == "tv_ekran") (ef.ekran, ef.kierunekEkranu) = (mr, Normalna(s, bin));
                    else if (o.nazwa == "lustro") Lustro_(mr, Normalna(s, bin), s, bin);
                    var rozmiar = siatka.bounds.size;
                    if (o.nazwa != "lustro" && siatka.bounds.Intersects(Domaniewice.Lustro.DOM) && rozmiar.x < 12 && rozmiar.y < 6 && rozmiar.z < 12) mr.renderingLayerMask = 1 | Domaniewice.Lustro.WARSTWA;
                    mr.shadowCastingMode = ShadowCastingMode.Off;
                    mr.lightProbeUsage = LightProbeUsage.Off;
                    mr.reflectionProbeUsage = ReflectionProbeUsage.Off;
                    mr.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
                }
            }
            foreach (var (w, l) in siatkiWnek) w.siatki = l.ToArray();
            var kam = new GameObject("Kamera") { tag = "MainCamera" }.AddComponent<Camera>();
            kam.gameObject.AddComponent<AudioListener>();
            kam.nearClipPlane = 0.05f; kam.farClipPlane = 1400; kam.fieldOfView = 65;
            kam.transform.SetPositionAndRotation(new Vector3(-9, 1.65f, -4), Quaternion.Euler(0, 60, 0));
            var sw = new GameObject("Swiatlo").AddComponent<Swiatlo>();
            sw.mieszanie = Shader.Find("Domaniewice/Mieszanie");
            sw.sumowanie = AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/Domaniewice/Shadery/Mieszanie.compute");
            sw.dfg = AssetDatabase.LoadAssetAtPath<Texture2D>(DANE + "/Dfg.asset");
            var we = new GameObject("Wejscie").AddComponent<Wejscie>();
            var sp = new GameObject("Spacer").AddComponent<Spacer>();
            var cc = sp.GetComponent<CharacterController>();
            cc.radius = 0.28f; cc.height = 1.53f; cc.center = Vector3.up * 0.765f; cc.stepOffset = 0.25f; cc.skinWidth = 0.02f; cc.slopeLimit = 50; cc.minMoveDistance = 0;
            sp.transform.SetPositionAndRotation(new Vector3(-9, 0.6f, -4), Quaternion.Euler(0, 60, 0));
            // Te cztery włącza Wejscie, gdy to nie tryb narzędzi
            var zy = dom.AddComponent<Dom>();
            var dz = kam.gameObject.AddComponent<Dzwiek>();
            zy.enabled = dz.enabled = false;
            var me = new GameObject("Menu").AddComponent<Menu>();
            sp.gameObject.SetActive(false); me.gameObject.SetActive(false);
            (zy.swiatlo, zy.skrzydla, zy.dzwiek, zy.kamera) = (sw, skrzydla, dz, kam);
            Zaroweczka(zy, materialy);
            zy.efekty = ef;
            (ef.swiatlo, ef.skrzydla, ef.dzwiek, ef.kamera, ef.shaderOgnia, ef.shaderDrobin) = (sw, skrzydla, dz, kam, Shader.Find("Domaniewice/Ogien"), Shader.Find("Domaniewice/Drobiny"));
            var pal = ruchy.First(x => x.nazwa == "palenisko");
            ef.palenisko = new Ogien.Palenisko
            {
                lo = new Vector3(pal.ogien[0], pal.ogien[1], pal.ogien[2]), hi = new Vector3(pal.ogien[3], pal.ogien[4], pal.ogien[5]), szczeliny = new Vector4(pal.szczeliny[0], pal.szczeliny[1], pal.szczeliny[2], pal.szczeliny[3]),
                fajerki = Enumerable.Range(0, pal.fajerki.Length / 4).Select(i => new Vector4(pal.fajerki[i * 4], pal.fajerki[i * 4 + 1], pal.fajerki[i * 4 + 2], pal.fajerki[i * 4 + 3])).ToArray(),
            };
            ef.programy = PROGRAMY.Select(n => AssetDatabase.LoadAssetAtPath<UnityEngine.Video.VideoClip>($"{DANE}/Wideo/{n}.webm")).ToArray();
            ef.glosy = PROGRAMY.Select(n => AssetDatabase.LoadAssetAtPath<AudioClip>($"{DANE}/Wideo/{n}_glos.ogg")).ToArray();
            if (!ef.klosz || !ef.ekran || ef.programy.Any(x => !x)) throw new Exception("Efekty: brak klosza, ekranu albo filmów");
            (dz.dom, dz.spacer, dz.swiatlo) = (zy, sp, sw);
            AudioClip Klip(string n) => AssetDatabase.LoadAssetAtPath<AudioClip>($"{DANE}/Dzwieki/{n}.ogg");
            (dz.petla, dz.deszcz, dz.kroki, dz.zdarzenia, dz.ogien) = (Klip("petla"), Klip("deszcz"), Klip("kroki"), Klip("zdarzenia"), Klip("ogien"));
            dz.probki = JsonUtility.FromJson<Probki>(File.ReadAllText(Path.Combine(UNITY, "dzwieki.json"))).probki;
            me.dom = zy;
            me.styl = AssetDatabase.LoadAssetAtPath<StyleSheet>("Assets/Domaniewice/Spacer/Menu.uss");
            var ps = ScriptableObject.CreateInstance<PanelSettings>();
            ps.themeStyleSheet = AssetDatabase.LoadAssetAtPath<ThemeStyleSheet>("Assets/Domaniewice/Spacer/Menu.tss");
            ps.scaleMode = PanelScaleMode.ScaleWithScreenSize;
            ps.referenceResolution = new Vector2Int(1920, 1080);
            ps.match = 1; // skala z wysokości ekranu
            Zapisz(ps, DANE + "/Panel.asset");
            me.GetComponent<UIDocument>().panelSettings = ps;
            (sp.kamera, sp.swiatlo, sp.dom, sp.menu) = (kam, sw, zy, me);
            (we.swiatlo, we.kamera, we.spacer, we.dom, we.dzwiek, we.menu) = (sw, kam, sp, zy, dz, me);
            Dodatki.Dodaj();
            EditorSceneManager.SaveScene(scena, SCENA);
            var start = DateTime.Now;
            StaticOcclusionCulling.smallestOccluder = 1f;
            StaticOcclusionCulling.smallestHole = 0.15f;
            StaticOcclusionCulling.backfaceThreshold = 100;
            if (!StaticOcclusionCulling.Compute()) throw new Exception("occlusion culling");
            EditorSceneManager.SaveScene(scena, SCENA);
            Debug.Log($"[dom] zasłanianie: {(DateTime.Now - start).TotalSeconds:F0} s, obiektów {dom.transform.childCount}");
            Debug.Log($"[dom] siatki {j.siatki.Length}, materiały {gotowe.Count}, trójkąty {j.siatki.Sum(s => (long)s.indeksow) / 3}");
        }

        /// <summary>Normalna środkowego wierzchołka, układ Unity</summary>
        static Vector3 Normalna(Siatka s, byte[] bin) { var n = MemoryMarshal.Cast<byte, Vector3>(bin.AsSpan((int)s.nor, s.wierzcholkow * 12))[s.wierzcholkow / 2]; return new Vector3(n.x, n.y, -n.z).normalized; }

        /// <summary>Tafla to prostokąt: środek, osie i połowy boków</summary>
        static void Lustro_(MeshRenderer tafla, Vector3 n, Siatka s, byte[] bin)
        {
            var l = tafla.gameObject.AddComponent<Lustro>();
            var p = MemoryMarshal.Cast<byte, Vector3>(bin.AsSpan((int)s.poz, s.wierzcholkow * 12)).ToArray().Select(v => new Vector3(v.x, v.y, -v.z)).ToArray();
            (l.tafla, l.normalna, l.prawo) = (tafla, n, Vector3.Cross(n, Vector3.up).normalized);
            l.gora = Vector3.Cross(l.prawo, n);
            l.srodek = p.Aggregate(Vector3.zero, (a, b) => a + b) / p.Length;
            foreach (var v in p) l.pol = Vector2.Max(l.pol, new Vector2(Mathf.Abs(Vector3.Dot(v - l.srodek, l.prawo)), Mathf.Abs(Vector3.Dot(v - l.srodek, l.gora))));
        }

        /// <summary>Żaróweczka pod zamrażalnikiem i jej oprawka; świecenie na otoczenie liczy shader (swiatloLodowki)</summary>
        static void Zaroweczka(Dom dom, Pojemnik materialy)
        {
            MeshRenderer Czesc(PrimitiveType t, string n, Vector3 poz, Vector3 skala)
            {
                var g = GameObject.CreatePrimitive(t);
                UnityEngine.Object.DestroyImmediate(g.GetComponent<Collider>());
                (g.name, g.transform.position, g.transform.localScale) = (n, poz, skala);
                var m = new Material(Shader.Find("Domaniewice/Jednolity")) { name = n };
                AssetDatabase.AddObjectToAsset(m, materialy);
                var r = g.GetComponent<MeshRenderer>();
                r.sharedMaterial = m;
                return r;
            }
            var p = new Vector3(0.675f, 1.018f, 2.59f);
            dom.zaroweczka = Czesc(PrimitiveType.Sphere, "lodowka_zarowka", p, new Vector3(0.026f, 0.035f, 0.026f));
            dom.oprawka = Czesc(PrimitiveType.Cylinder, "lodowka_oprawka", p + Vector3.up * 0.024f, new Vector3(0.019f, 0.011f, 0.019f));
        }
    }
}
