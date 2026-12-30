using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Domaniewice
{
    /// <summary>Thalia z build/thalia (narzedzia/thalia.py): siatki, materiały i miejsce na betonie za domem</summary>
    public static partial class Dodatki
    {
        [Serializable] class Czesc { public string czesc, material; public float[] os; public int wierzcholkow, indeksow, od; }
        [Serializable] class Spis { public Czesc[] czesci; }

        /// <summary>Punkt na betonie, o który opiera się środek auta, i kurs: wjechało od drogi, więc stoi przodem ku stodole. Beton leży tu 46 cm poniżej progu domu</summary>
        static readonly Vector3 POSTOJ = new(12.1f, -0.461f, -1.55f);
        const float KURS = 82;
        /// <summary>Siatka z narzedzia/thalia.py ma 4,26 m, a Thalia pierwszej generacji 4,17</summary>
        const float SKALA = 4.17f / 4.26f;

        /// <summary>Materiał Ruchome; alfa barwy poniżej 1 robi z niego szybę</summary>
        internal static Material Ruchomy(string nazwa, Color barwa, float szorstkosc, float metal = 0, float brud = 0, float lakier = 0, Texture mapa = null, Texture normalna = null, Texture orm = null, bool skora = false, bool dwustronny = true, Color swieci = default)
        {
            var m = new Material(AssetDatabase.LoadAssetAtPath<Shader>("Assets/Domaniewice/Shadery/Ruchome.shader")) { name = nazwa, renderQueue = 2000 + Potok.WIATR };
            m.SetVector("_Kolor", (Vector4)(Vector3)(Vector4)barwa.linear + new Vector4(0, 0, 0, barwa.a));
            m.SetFloat("_Szorstkosc", szorstkosc); m.SetFloat("_Metal", metal); m.SetFloat("_Brud", brud); m.SetFloat("_Lakier", lakier);
            m.SetVector("_Swiecenie", swieci);
            m.SetFloat("_Cull", (float)(dwustronny ? CullMode.Off : CullMode.Back));
            void Daj(string pole, string slowo, Texture t) { if (t) { m.SetTexture(pole, t); m.EnableKeyword(slowo); } }
            Daj("_Mapa", "_MAPA", mapa); Daj("_MapaNormalna", "_NORMALNA", normalna); Daj("_MapaORM", "_ORM", orm);
            if (skora) m.EnableKeyword("_SKORA");
            if (barwa.a < 1)
            {
                m.EnableKeyword("_SZKLO");
                m.renderQueue = 3010;
                (float zr, float cel) = ((float)BlendMode.One, (float)BlendMode.OneMinusSrcAlpha);
                m.SetFloat("_Zr", zr); m.SetFloat("_Cel", cel); m.SetFloat("_Zapis", 0);
            }
            return m;
        }

        internal static Texture2D Obrazek(string plik, bool barwa = true, bool normalna = false, int maks = 2048, bool powtarzaj = true)
        {
            string cel = $"{KAT}/{Path.GetFileName(Path.GetDirectoryName(plik))}_{Path.GetFileName(plik)}";
            Import.Kopiuj(plik, cel);
            AssetDatabase.ImportAsset(cel);
            var im = (TextureImporter)AssetImporter.GetAtPath(cel);
            var (typ, zawijanie) = (normalna ? TextureImporterType.NormalMap : TextureImporterType.Default, powtarzaj ? TextureWrapMode.Repeat : TextureWrapMode.Clamp);
            if (im.textureType != typ || im.sRGBTexture != (barwa && !normalna) || im.maxTextureSize != maks || im.wrapMode != zawijanie || im.anisoLevel != 8 || normalna && im.GetPlatformTextureSettings("Standalone").format != TextureImporterFormat.BC5)
            {
                (im.textureType, im.sRGBTexture, im.maxTextureSize, im.wrapMode, im.anisoLevel) = (typ, barwa && !normalna, maks, zawijanie, 8);
                im.textureCompression = TextureImporterCompression.CompressedHQ;
                if (normalna) // domyślny DXT5nm trzyma x w alfie, a shadery czytają rg
                {
                    var p = im.GetPlatformTextureSettings("Standalone");
                    (p.overridden, p.maxTextureSize, p.format, p.compressionQuality) = (true, maks, TextureImporterFormat.BC5, 50);
                    im.SetPlatformTextureSettings(p);
                }
                im.SaveAndReimport();
            }
            return AssetDatabase.LoadAssetAtPath<Texture2D>(cel);
        }

        static Pojemnik zasoby;
        internal static T Zachowaj<T>(T o) where T : UnityEngine.Object
        {
            if (!zasoby) { string p = KAT + "/Zasoby.asset"; AssetDatabase.DeleteAsset(p); AssetDatabase.CreateAsset(zasoby = ScriptableObject.CreateInstance<Pojemnik>(), p); }
            AssetDatabase.AddObjectToAsset(o, zasoby);
            return o;
        }

        /// <summary>Części z narzedzia/siatka.py jako obiekty: grupa ruchoma → jej siatki z materiałami</summary>
        internal static Dictionary<string, Transform> Czesci(string sciezka, Transform rodzic, Func<string, Material> material)
        {
            var bin = File.ReadAllBytes(sciezka + ".bin");
            var grupy = new Dictionary<string, Transform>();
            var materialy = new Dictionary<string, Material>();
            foreach (var c in JsonUtility.FromJson<Spis>(File.ReadAllText(sciezka + ".json")).czesci)
            {
                if (!grupy.TryGetValue(c.czesc, out var g))
                {
                    grupy[c.czesc] = g = new GameObject(c.czesc).transform;
                    g.SetParent(rodzic, false);
                    g.localPosition = new Vector3(c.os[0], c.os[1], c.os[2]);
                }
                int n = c.wierzcholkow, od = c.od;
                T[] D<T>(int ile) where T : struct { var w = new T[ile]; int b = ile * System.Runtime.InteropServices.Marshal.SizeOf<T>(); System.Runtime.InteropServices.MemoryMarshal.Cast<byte, T>(bin.AsSpan(od, b)).CopyTo(w); od += b; return w; }
                var m = new Mesh { name = $"{Path.GetFileName(sciezka)}_{c.czesc}_{c.material}", indexFormat = n > 65535 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
                m.vertices = D<Vector3>(n); m.normals = D<Vector3>(n); m.uv = D<Vector2>(n);
                m.colors32 = D<float>(n).Select(a => new Color32(255, 255, 255, (byte)Mathf.RoundToInt(255 * Mathf.Clamp01(a)))).ToArray();
                m.triangles = D<int>(c.indeksow);
                m.RecalculateBounds(); m.Optimize(); m.UploadMeshData(true);
                if (!materialy.TryGetValue(c.material, out var mat)) materialy[c.material] = mat = Zachowaj(material(c.material));
                var o = new GameObject(c.material);
                o.transform.SetParent(g, false);
                o.AddComponent<MeshFilter>().sharedMesh = Zachowaj(m);
                o.AddComponent<MeshRenderer>().sharedMaterial = mat;
            }
            return grupy;
        }

        static Color S(float r, float g, float b, float a = 1) => new(r, g, b, a);

        static Material Czesc_(string n, string kat)
        {
            Texture2D T(string p) => Obrazek($"{kat}/{p}.png");
            // Barwy w sRGB; szorstkość i brud dobrane do auta, które stoi tydzień na podwórku
            return n switch
            {
                "Carro_Pintura" => Ruchomy(n, S(0.70f, 0.72f, 0.745f), 0.30f, 0.88f, 0.42f, 1),
                "Carro_Vidro_R" => Ruchomy(n, S(0.02f, 0.03f, 0.03f, 0.22f), 0.05f, 0, 0.45f),
                "PLACK_GLASS" => Ruchomy(n, S(0.015f, 0.015f, 0.017f), 0.12f, 0, 0.4f),
                "Carro_Cromado" or "CHROME" => Ruchomy(n, S(0.78f, 0.78f, 0.79f), 0.14f, 1, 0.5f),
                "Carro_Metal_Farol" => Ruchomy(n, S(0.72f, 0.73f, 0.75f), 0.22f, 0.9f),
                "Carro_Refletor_Lanterna" => Ruchomy(n, S(0.8f, 0.8f, 0.8f), 0.18f, 0, 0.3f, 1, T("Image_1")),
                "lampa_tyl" or "lampa_stop" => Ruchomy(n, S(0.42f, 0.015f, 0.015f), 0.12f, 0, 0.3f, 1),
                "lampa_przod" => Ruchomy(n, S(0.85f, 0.85f, 0.83f), 0.3f, 0.5f),
                "wykladzina" => Ruchomy(n, S(0.40f, 0.40f, 0.41f), 0.97f, 0, 0.35f),
                "linka" => Ruchomy(n, S(0.70f, 0.44f, 0.08f), 0.8f, 0, 0.3f),
                "kanister" => Ruchomy(n, S(0.20f, 0.24f, 0.13f), 0.45f, 0.2f, 0.5f),
                "karton" => Ruchomy(n, S(0.55f, 0.41f, 0.26f), 0.9f, 0, 0.2f),
                "Carro_Metal_Vermelho_1" => Ruchomy(n, S(0.75f, 0.28f, 0.03f), 0.12f, 0, 0.4f, 1),
                "klosz" => Ruchomy(n, S(0.62f, 0.64f, 0.66f), 0.10f, 0.4f, 0.2f, 1),
                "Carro_Plastico" or "plastik" => Ruchomy(n, S(0.095f, 0.095f, 0.10f), 0.62f, 0, 0.75f),
                "Carro_Interno" => Ruchomy(n, S(0.17f, 0.17f, 0.175f), 0.78f, 0, 0.12f),
                "INTERIOR_TELA" => Ruchomy(n, S(0.20f, 0.205f, 0.225f), 0.95f),
                "Carro_Pneu" => Ruchomy(n, S(0.62f, 0.62f, 0.62f), 0.88f, 0, 0.45f, 0, T("Image_0")),
                "Carro_Roda_1" => Ruchomy(n, S(0.60f, 0.61f, 0.63f), 0.38f, 0.65f, 0.95f, 0.5f),
                "Carro_Roda" => Ruchomy(n, S(0.13f, 0.12f, 0.115f), 0.7f, 0.5f, 0.9f),
                "FrontColor" => Ruchomy(n, S(0.9f, 0.9f, 0.9f), 0.8f),
                "tablica" => Ruchomy(n, S(1, 1, 1), 0.32f, 0, 0.5f, 0.6f, Tablica()),
                "alu" => Ruchomy(n, S(0.62f, 0.62f, 0.61f), 0.48f, 0.85f, 0.4f),
                "alu_ciemne" => Ruchomy(n, S(0.16f, 0.16f, 0.165f), 0.6f, 0.7f, 0.6f),
                "zeliwo" => Ruchomy(n, S(0.24f, 0.20f, 0.175f), 0.8f, 0.6f, 0.5f),
                "guma" or "czarny" => Ruchomy(n, S(0.055f, 0.055f, 0.058f), 0.72f, 0, 0.3f),
                "plastik_szary" => Ruchomy(n, S(0.30f, 0.30f, 0.31f), 0.6f, 0, 0.3f),
                "komora" or "mata" => Ruchomy(n, S(0.11f, 0.115f, 0.12f), 0.75f, 0.1f, 0.5f),
                "zbiorniczek" => Ruchomy(n, S(0.80f, 0.79f, 0.70f, 0.72f), 0.35f, 0, 0.2f),
                "plyn" => Ruchomy(n, S(0.75f, 0.22f, 0.10f), 0.3f),
                "czerwony" => Ruchomy(n, S(0.62f, 0.05f, 0.04f), 0.5f, 0, 0.2f),
                "zolty" => Ruchomy(n, S(0.82f, 0.62f, 0.08f), 0.5f, 0, 0.2f),
                "niebieski" => Ruchomy(n, S(0.10f, 0.28f, 0.62f), 0.5f, 0, 0.2f),
                "etykieta" => Ruchomy(n, S(0.78f, 0.77f, 0.72f), 0.7f, 0, 0.4f),
                "CHASSIS" => Ruchomy(n, S(0.05f, 0.05f, 0.05f), 0.9f, 0, 0.8f),
                _ => throw new Exception("Auto: nieznany materiał " + n),
            };
        }

        /// <summary>Numer rejestracyjny jest prawdziwy, więc obrazek leży tylko lokalnie (build/thalia/tablica.png); bez niego blacha jest czysta</summary>
        static Texture2D Tablica()
        {
            string p = $"{BUILD}/thalia/tablica.png";
            if (!File.Exists(p)) Debug.LogWarning("[dodatki] brak build/thalia/tablica.png, auto bez numeru");
            return File.Exists(p) ? Obrazek(p, powtarzaj: false) : null;
        }

        static Auto Auto_(Dom dom, Spacer spacer)
        {
            string kat = $"{BUILD}/thalia";
            if (!File.Exists(kat + "/thalia.json")) { Debug.LogWarning("[dodatki] brak build/thalia (narzedzia/thalia.py), scena bez auta"); return null; }
            var a = new GameObject("Dodatek Auto").AddComponent<Auto>();
            (a.dom, a.spacer) = (dom, spacer);
            a.transform.SetPositionAndRotation(POSTOJ, Quaternion.Euler(0, KURS, 0));
            a.transform.localScale = Vector3.one * SKALA;
            var g = Czesci(kat + "/thalia", a.transform, n => Czesc_(n, kat));
            (a.maska, a.klapa, a.podporka) = (g["maska"], g["klapa"], g["podporka"].gameObject);
            (a.linka, a.kanister, a.karton) = (g["linka"].gameObject, g["kanister"].gameObject, g["karton"].gameObject);
            a.kola = new[] { g["kolo_pl"], g["kolo_pp"], g["kolo_tl"], g["kolo_tp"] };
            a.nadwozie = new GameObject("nadwozie").transform;
            a.nadwozie.SetParent(a.transform, false);
            foreach (var n in new[] { "kadlub", "maska", "klapa", "podporka", "linka", "kanister", "karton" }) g[n].SetParent(a.nadwozie, false);
            a.cewka = Czesci(kat + "/cewka", a.nadwozie, n => Czesc_(n, kat))["cewka"].gameObject;
            a.cewka.transform.localPosition = Auto.GNIAZDO;
            a.cewka.SetActive(false); a.podporka.SetActive(false);

            foreach (var czesc in new[] { a.maska, a.klapa })
                foreach (var r in czesc.GetComponentsInChildren<MeshRenderer>()) { var m = new Material(r.sharedMaterial); m.SetVector("_Os", czesc.localPosition); r.sharedMaterial = Zachowaj(m); }
            foreach (var r in a.GetComponentsInChildren<MeshRenderer>(true))
            {
                r.renderingLayerMask = Reflektory.WARSTWA;
                if (r.sharedMaterial.name is "Carro_Pintura" or "Carro_Vidro_R" or "PLACK_GLASS" or "Carro_Cromado" or "CHROME" or "klosz" or "Carro_Metal_Vermelho_1" or "lampa_tyl" or "lampa_stop") r.sharedMaterial.SetFloat("_Odbija", 1);
            }

            var cien = GameObject.CreatePrimitive(PrimitiveType.Quad);
            UnityEngine.Object.DestroyImmediate(cien.GetComponent<Collider>());
            cien.name = "cien";
            cien.transform.SetParent(a.transform, false);
            cien.transform.SetLocalPositionAndRotation(new Vector3(0, 0.012f, 0), Quaternion.Euler(90, 0, 0));
            cien.transform.localScale = new Vector3(3.2f, 6, 1);
            var mc = new Material(AssetDatabase.LoadAssetAtPath<Shader>("Assets/Domaniewice/Shadery/CienPod.shader")) { name = "cien_auta", renderQueue = 2990 };
            mc.SetTexture("_Mapa", Obrazek(kat + "/cien.png", false, powtarzaj: false));
            cien.GetComponent<MeshRenderer>().sharedMaterial = Zachowaj(mc);

            void Bryla(Vector3 srodek, Vector3 wym) { var b = a.gameObject.AddComponent<BoxCollider>(); (b.center, b.size) = (srodek, wym); }
            Bryla(new(0, 0.52f, 0), new(1.72f, 0.72f, 4.22f)); Bryla(new(0, 1.12f, -0.35f), new(1.35f, 0.56f, 2.3f));
            return a;
        }
    }
}
