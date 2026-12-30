using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.UIElements;

namespace Domaniewice
{
    /// <summary>Zasoby trybu fabularnego: postać i ręce (build/zombie), przedmioty (build/fabula), materiały czeluści i cząstek</summary>
    public static partial class Dodatki
    {
        static Shader Sh(string n) => AssetDatabase.LoadAssetAtPath<Shader>($"Assets/Domaniewice/Shadery/{n}.shader");

        static Material Rzecz_(string n) => n switch
        {
            "dab" => Ruchomy(n, S(0.24f, 0.155f, 0.10f), 0.55f, 0, 0, 0.25f),
            "mosiadz" => Ruchomy(n, S(0.72f, 0.56f, 0.29f), 0.36f, 0.95f),
            "stal" => Ruchomy(n, S(0.52f, 0.51f, 0.50f), 0.42f, 0.9f),
            "pudelko" => Ruchomy(n, S(0.72f, 0.56f, 0.12f), 0.62f),
            "porcelana" => Ruchomy(n, S(0.90f, 0.90f, 0.88f), 0.22f, 0, 0, 0.4f),
            "trzonek" => Ruchomy(n, S(0.55f, 0.40f, 0.26f), 0.62f),
            "ostrze" => Ruchomy(n, S(0.34f, 0.29f, 0.255f), 0.55f, 0.75f),
            "deska" => Ruchomy(n, S(1, 0.96f, 0.90f), 0.92f, 0, 0, 0, Deska()),
            "kartka" => Ruchomy(n, S(1, 1, 1), 0.9f, 0, 0, 0, Obrazek($"{BUILD}/fabula/kartka.png", powtarzaj: false)),
            "czarny" => Ruchomy(n, S(0.05f, 0.05f, 0.052f), 0.5f),
            "szklo" => Ruchomy(n, S(0.6f, 0.62f, 0.62f), 0.1f, 0.3f),
            "czerwony" => Ruchomy(n, S(0.50f, 0.055f, 0.045f), 0.42f),
            "paczka" => Ruchomy(n, S(0.62f, 0.07f, 0.06f), 0.45f, 0, 0, 0.3f),
            "bialy" or "biala" => Ruchomy(n, S(0.84f, 0.83f, 0.79f), 0.5f),
            "zapalniczka" => Ruchomy(n, S(0.08f, 0.24f, 0.55f), 0.18f, 0, 0, 0.5f),
            "papier" => Ruchomy(n, S(0.72f, 0.69f, 0.60f), 0.92f),
            "gazeta" => Ruchomy(n, S(1, 1, 1), 0.92f, 0, 0, 0, Obrazek($"{BUILD}/fabula/gazeta.png", powtarzaj: false)),
            "kielbasa" => Ruchomy(n, S(0.36f, 0.115f, 0.065f), 0.34f, 0, 0, 0.3f),
            "krata" => Ruchomy(n, S(0.10f, 0.20f, 0.16f), 0.5f, 0, 0, 0.2f),
            "alu" => Ruchomy(n, S(0.72f, 0.72f, 0.72f), 0.35f, 0.95f),
            "etykieta" => Ruchomy(n, S(0.76f, 0.62f, 0.10f), 0.5f),
            "beton" => Tekstura(n, "beton"),
            "oprawa" => Ruchomy(n, S(0.30f, 0.32f, 0.32f), 0.6f, 0.4f),
            "zarnik" => Ruchomy(n, S(0.9f, 0.85f, 0.7f), 0.3f),
            // Obce wnętrza
            "tapeta" => Tekstura(n, "wzor_nieb", 0.85f), "podloga" => Tekstura(n, "linoleum"), "sufit" => Tekstura(n, "sufit"),
            "orzech" or "orzech_drzwi" => Tekstura(n, "orzech"), "drzwi" => Tekstura(n, "orzech"), "kilim" => Tekstura(n, "kilim"), "cerata" => Tekstura(n, "cerata"),
            "narzuta" => Tekstura(n, "narzuta"), "poduszka" => Tekstura(n, "plotno"), "radio" => Tekstura(n, "tv_politura"), "glosnik" => Tekstura(n, "glosnik"),
            "silikat" => Tekstura(n, "silikat"), "deski" => Tekstura(n, "deski"), "rdza" => Tekstura(n, "blacha_ciemna"), "blat" => Tekstura(n, "drewno_jasne", 0.6f), "guma" => Tekstura(n, "opona"),
            "szyba" => Ruchomy(n, S(0.05f, 0.05f, 0.05f), 0.15f, swieci: new Color(0.17f, 0.17f, 0.17f, 1)),
            "zaslona" => Ruchomy(n, S(0.80f, 0.78f, 0.70f), 0.95f, swieci: new Color(0.045f, 0.043f, 0.036f, 1)), // tkanina prześwieca
            "zupa" => Ruchomy(n, S(0.55f, 0.13f, 0.04f), 0.12f, 0, 0, 0.6f), "chleb" => Ruchomy(n, S(0.48f, 0.28f, 0.13f), 0.9f), "herbata" => Ruchomy(n, S(0.30f, 0.10f, 0.02f), 0.08f, 0, 0, 0.5f),
            "szklo_" => Ruchomy(n, S(0.7f, 0.75f, 0.75f, 0.25f), 0.06f), "tyl" => Ruchomy(n, S(0.20f, 0.13f, 0.08f), 0.8f),
            "ksiazka_a" => Ruchomy(n, S(0.30f, 0.06f, 0.05f), 0.7f), "ksiazka_b" => Ruchomy(n, S(0.07f, 0.13f, 0.20f), 0.7f), "ksiazka_c" => Ruchomy(n, S(0.40f, 0.33f, 0.17f), 0.7f),
            "wazon" => Ruchomy(n, S(0.10f, 0.25f, 0.33f), 0.1f, 0, 0, 0.8f), "klosz" => Ruchomy(n, S(0.82f, 0.80f, 0.72f), 0.3f),
            "kalendarz" => Ruchomy(n, S(1, 1, 1), 0.8f, 0, 0, 0, Obrazek($"{BUILD}/fabula/kalendarz.png", powtarzaj: false)),
            "imadlo" => Ruchomy(n, S(0.07f, 0.13f, 0.17f), 0.5f, 0.5f), "rama_roweru" => Ruchomy(n, S(0.10f, 0.19f, 0.12f), 0.35f, 0.2f),
            "puszka_a" => Ruchomy(n, S(0.52f, 0.50f, 0.46f), 0.4f, 0.7f), "puszka_b" => Ruchomy(n, S(0.10f, 0.22f, 0.36f), 0.4f), "puszka_c" => Ruchomy(n, S(0.42f, 0.28f, 0.07f), 0.45f),
            _ => throw new Exception("Fabuła: nieznany materiał " + n),
        };
        /// <summary>Tekstury domu; UV wnętrz jest w metrach, więc jedno powtórzenie to metr</summary>
        static Material Tekstura(string n, string plik, float szorstkosc = 0.9f)
        {
            string k = $"{BUILD}/tekstury/{plik}", nm = k + "_normal.jpg";
            return Ruchomy(n, S(1, 1, 1), szorstkosc, 0, 0, 0, Obrazek(k + "_kolor.jpg", maks: 1024), File.Exists(nm) ? Obrazek(nm, false, true, 1024) : null);
        }
        static Texture2D Deska() => Obrazek($"{BUILD}/tekstury/deski_kolor.jpg");

        static GameObject Przedmiot(string nazwa, Transform rodzic, Vector3 p = default, Quaternion? q = null)
        {
            var g = Czesci($"{BUILD}/fabula/rzeczy_{nazwa}", rodzic, Rzecz_)[nazwa].gameObject;
            g.name = nazwa;
            g.transform.localPosition = p; g.transform.localRotation = q ?? Quaternion.identity;
            return g;
        }

        /// <summary>FBX z build do zasobów, ze starą animacją (klipy po nazwach), bez jego materiałów</summary>
        static GameObject Model(string plik)
        {
            string cel = $"{KAT}/{Path.GetFileName(plik)}";
            Import.Kopiuj(plik, cel);
            AssetDatabase.ImportAsset(cel);
            var im = (ModelImporter)AssetImporter.GetAtPath(cel);
            if (im.animationType != ModelImporterAnimationType.Legacy || im.materialImportMode != ModelImporterMaterialImportMode.None || im.generateMeshLods != plik.EndsWith("zombie.fbx") || im.clipAnimations.Length != im.defaultClipAnimations.Length)
            {
                (im.animationType, im.materialImportMode, im.importNormals, im.importTangents, im.isReadable, im.meshOptimizationFlags) = (ModelImporterAnimationType.Legacy, ModelImporterMaterialImportMode.None, ModelImporterNormals.Import, ModelImporterTangents.None, false, MeshOptimizationFlags.Everything);
                im.animationCompression = ModelImporterAnimationCompression.Optimal;
                im.generateMeshLods = plik.EndsWith("zombie.fbx"); // w szturmie jest ich osiem naraz, w kolorze i w mapie cieni latarki
                im.SaveAndReimport();
                var klipy = im.defaultClipAnimations;
                foreach (var k in klipy)
                {
                    k.name = k.name[(k.name.LastIndexOf('|') + 1)..];
                    bool petla = PETLE.Contains(k.name);
                    (k.loop, k.wrapMode) = (petla, petla ? WrapMode.Loop : WrapMode.ClampForever);
                }
                im.clipAnimations = klipy;
                im.SaveAndReimport();
            }
            return AssetDatabase.LoadAssetAtPath<GameObject>(cel);
        }
        static readonly string[] PETLE = { "idle", "stoi_spokojnie", "chod1", "chod2", "bieg", "wali", "pelznie", "plonie", "bark", "Survey", "Walk", "Run" };

        /// <summary>Wzór postaci ze szkieletem: materiały według części siatki, ruch zapisywany dla TAA, granice z zapasem na leżące i sięgające</summary>
        static GameObject Wzor(string plik, string nazwa, Transform rodzic, params Material[] materialy)
        {
            var wzor = (GameObject)PrefabUtility.InstantiatePrefab(Model(plik), rodzic);
            wzor.name = nazwa;
            foreach (var r in wzor.GetComponentsInChildren<SkinnedMeshRenderer>())
            {
                r.sharedMaterials = Enumerable.Range(0, r.sharedMesh.subMeshCount).Select(i => materialy[Mathf.Min(i, materialy.Length - 1)]).ToArray();
                (r.shadowCastingMode, r.skinnedMotionVectors, r.motionVectorGenerationMode, r.updateWhenOffscreen) = (ShadowCastingMode.On, true, MotionVectorGenerationMode.Object, false);
                r.localBounds = new Bounds(r.localBounds.center, r.localBounds.size + Vector3.one * 1.2f);
            }
            wzor.GetComponentInChildren<Animation>().playAutomatically = false;
            wzor.SetActive(false);
            return wzor;
        }

        static GameObject Pies_(Transform t)
        {
            string k = $"{BUILD}/pies/pies";
            Material M(string n, string plik, bool wlosy = false)
            {
                var m = Ruchomy(n, Color.white, 0.82f, mapa: Obrazek(k + plik, maks: 1024, powtarzaj: false), skora: true, dwustronny: wlosy);
                if (wlosy) m.EnableKeyword("_WYCINANA");
                return Zachowaj(m);
            }
            return Wzor(k + ".fbx", "WzorPsa", t, M("pies_cialo", "_kolor.png"), M("pies_glowa", "_glowa.png"), M("pies_siersc", "_siersc.png", true), Zachowaj(Ruchomy("pies_oko", S(0.030f, 0.018f, 0.012f), 0.08f, 0, 0, 0.6f, skora: true)));
        }

        /// <summary>Obcy pokój pod ziemią: siatka i ręcznie ustawione bryły; podłoga nazywa się tak, żeby kroki brzmiały jak trzeba</summary>
        static GameObject Wnetrze(string nazwa, Transform t, Vector3 p, string podloga, params (Vector3 s, Vector3 w)[] meble)
        {
            var g = Czesci($"{BUILD}/fabula/wnetrze_{nazwa}", t, Rzecz_)[nazwa].gameObject;
            g.name = "wnetrze_" + nazwa; g.transform.localPosition = p;
            void B(string n, Vector3 s, Vector3 w) { var o = new GameObject(n); o.transform.SetParent(g.transform, false); var b = o.AddComponent<BoxCollider>(); (b.center, b.size) = (s, w); }
            B(podloga, new(0, -0.1f, 0), new(5, 0.2f, 5)); B("sufit", new(0, 2.52f, 0), new(5, 0.2f, 5));
            foreach (int s in new[] { -1, 1 }) { B("sciana", new(s * 2.3f, 1.2f, 0), new(0.2f, 2.6f, 5)); B("sciana", new(0, 1.2f, s * 2.2f), new(5, 2.6f, 0.2f)); }
            foreach (var (s, w) in meble) B("mebel", s, w);
            g.SetActive(false);
            return g;
        }

        static Material Postac(string nazwa, string tekstury, bool wlosy, bool skora, int maks)
        {
            string k = $"{BUILD}/zombie/{tekstury}";
            var m = Ruchomy(nazwa, Color.white, 1, 1, 0, 0, Obrazek(k + "_kolor.png", maks: maks, powtarzaj: false), Obrazek(k + "_normalna.png", false, true, maks, false), Obrazek(k + "_orm.png", false, maks: maks, powtarzaj: false), skora, wlosy);
            if (wlosy) m.EnableKeyword("_WYCINANA");
            return Zachowaj(m);
        }

        static void WDloni(GameObject g)
        {
            foreach (var r in g.GetComponentsInChildren<MeshRenderer>(true))
            {
                r.shadowCastingMode = ShadowCastingMode.Off;
                r.sharedMaterials = r.sharedMaterials.Select(m => { var n = new Material(m); n.SetFloat("_WDloni", 1); n.SetShaderPassEnabled("Cien", false); return Zachowaj(n); }).ToArray();
            }
        }

        static void Fabula_(Dom dom, Spacer sp, Menu me, Auto auto, Tryby tr)
        {
            var f = new GameObject("Dodatek Fabula").AddComponent<Fabula>();
            tr.fabula = f;
            (f.dom, f.spacer, f.menu, f.auto) = (dom, sp, me, auto);
            f.kwestie = AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/Domaniewice/Fabula/Kwestie.json");
            var t = f.transform;

            // Postać
            f.wzorZombie = Wzor($"{BUILD}/zombie/zombie.fbx", "WzorZombie", t, Postac("zombie_cialo", "zombie", false, true, 2048), Postac("zombie_wlosy", "zombie", true, true, 2048));
            f.wzorPsa = Pies_(t);

            // Broń w dłoniach: dłonie są częścią przedmiotu, chwyt w osi trzonka
            var rece = Model($"{BUILD}/zombie/rece.fbx");
            var skoraRak = Postac("rece", "rece", false, false, 2048);
            Transform Reka(string nazwa, Transform rodzic, Vector3 p, Quaternion q)
            {
                var wz = rece.GetComponentsInChildren<MeshFilter>(true).First(x => x.name == nazwa);
                var o = new GameObject(nazwa); o.transform.SetParent(rodzic, false); o.transform.SetLocalPositionAndRotation(p, q);
                o.AddComponent<MeshFilter>().sharedMesh = wz.sharedMesh; o.AddComponent<MeshRenderer>().sharedMaterial = skoraRak;
                return o.transform;
            }
            var lop = new GameObject("Lopata").transform; lop.SetParent(t, false);
            Przedmiot("lopata", lop, new(0, 0.10f, 0), Quaternion.Euler(0, 180, 0));
            Reka("reka_prawa", lop, new(0, -0.24f, 0), Quaternion.Euler(0, -14, 0));
            Reka("reka_lewa", lop, new(0, 0.16f, 0), Quaternion.Euler(0, 38, 0));
            var krz = new GameObject("Krzyz").transform; krz.SetParent(t, false);
            Przedmiot("krzyz", krz, new(0, 0.07f, 0), Quaternion.Euler(0, 180, 0));
            Reka("reka_lewa", krz, new(0, -0.02f, 0), Quaternion.Euler(0, 24, 0));
            WDloni(lop.gameObject); WDloni(krz.gameObject);
            (f.lopata, f.krzyz) = (lop, krz);

            // To, co leży
            f.lezyKlucz = Przedmiot("klucz", t, Fabula.KLUCZ.p, Fabula.KLUCZ.q);
            f.lezySwiece = Przedmiot("swiece", t, Fabula.SWIECE.p, Fabula.SWIECE.q);
            f.lezyKrzyz = Przedmiot("krzyz", t, Fabula.KRZYZ.p, Fabula.KRZYZ.q);
            f.lezyMlotek = Przedmiot("mlotek", t, Fabula.MLOTEK.p, Fabula.MLOTEK.q);
            f.lezyCewka = UnityEngine.Object.Instantiate(auto.cewka, t); f.lezyCewka.name = "cewka";
            f.lezyCewka.transform.SetPositionAndRotation(Fabula.CEWKA.p, Fabula.CEWKA.q);
            f.kartki = Fabula.KARTKI.Select((k, i) =>
            {
                var g = Przedmiot("kartka", t);
                if (i == 4) g.transform.SetPositionAndRotation(auto.transform.TransformPoint(k.p), auto.transform.rotation * k.q); else g.transform.SetPositionAndRotation(k.p, k.q);
                return g;
            }).ToArray();
            f.deski = new[] { 1, 2, 3 }.Select(i => Przedmiot("deska" + i, t)).ToArray();
            foreach (var g in new[] { f.lezyKlucz, f.lezySwiece, f.lezyKrzyz, f.lezyMlotek, f.lezyCewka }.Concat(f.kartki).Concat(f.deski)) g.SetActive(false); // w zwykłym spacerze ich nie ma
            f.lopataWSieni = UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include).First(r => r.name == "sien_lopata").gameObject;

            // Znaleziska, obce wnętrza i latarnia
            f.lezace = Fabula.ZNALEZISKA.Select(z => Przedmiot(z.nazwa, t, z.p, z.q)).ToArray();
            f.gazeta = Obrazek($"{BUILD}/fabula/gazeta.png", powtarzaj: false);
            f.izba = Wnetrze("izba", t, Fabula.IZBA, "podl_izba", (new(-0.1f, 0.38f, 0.55f), new(1.16f, 0.76f, 0.76f)), (new(1.76f, 0.4f, 0.46f), new(0.8f, 0.8f, 1.95f)), (new(1.62f, 0.4f, -1.86f), new(0.8f, 0.8f, 0.45f)));
            f.garaz = Wnetrze("garaz", t, Fabula.GARAZ, "beton", (new(-1.82f, 0.43f, 0.35f), new(0.72f, 0.86f, 2.6f)), (new(0.62f, 0.34f, 1.82f), new(0.6f, 0.68f, 0.5f)), (new(1.75f, 0.3f, -1.72f), new(0.8f, 0.6f, 0.6f)));
            f.latarnia = Przedmiot("latarnia", t, Swiat.Ziemia(Swiat.Plasko(Fabula.LATARNIA)), Quaternion.Euler(0, -45, 0));
            var slup = f.latarnia.AddComponent<BoxCollider>(); (slup.center, slup.size) = (new Vector3(0, 3.5f, 0), new Vector3(0.28f, 7, 0.28f));
            foreach (var g in f.lezace.Append(f.latarnia)) g.SetActive(false);

            // Cząstki i czeluść: materiały powstają tutaj, żeby ich odmiany shaderów trafiły do playera
            Material Cz(string n, float ostrosc, bool swieci)
            {
                var m = new Material(Sh("Czastki")) { name = n, renderQueue = 3020 };
                m.SetFloat("_Ostrosc", ostrosc); m.SetFloat("_Cel", (float)(swieci ? BlendMode.One : BlendMode.OneMinusSrcAlpha));
                if (swieci) m.EnableKeyword("_SWIECI");
                return Zachowaj(m);
            }
            (f.klab, f.drobina, f.iskra) = (Cz("klab", 0, false), Cz("drobina", 1, false), Cz("iskra", 1, true));
            var ziemia = dom.gameObject.scene.GetRootGameObjects().SelectMany(g => g.GetComponentsInChildren<MeshRenderer>(true)).First(r => r.name == "otoczenie_grunt").sharedMaterial.GetTexture("_Mapa");
            Material Ro(string n, string slowo, int kolejka)
            {
                var m = new Material(Sh("Rozdarcie")) { name = n, renderQueue = kolejka };
                m.SetTexture("_Mapa", ziemia);
                if (slowo != null) m.EnableKeyword(slowo);
                if (slowo == "_PLOMIEN") { m.SetFloat("_Zapis", 0); m.SetFloat("_Cel", (float)BlendMode.One); }
                return Zachowaj(m);
            }
            (f.czelusc, f.wal, f.plomien) = (Ro("czelusc", null, 2440), Ro("wal", "_WAL", 2441), Ro("plomien", "_PLOMIEN", 3005));

            var e = new GameObject("Dodatek EkranFabuly").AddComponent<EkranFabuly>();
            f.ekran = e;
            e.styl = AssetDatabase.LoadAssetAtPath<StyleSheet>("Assets/Domaniewice/Fabula/Fabula.uss");
            Import.Kopiuj($"{BUILD}/fabula/font/Caveat.ttf", $"{KAT}/Caveat.ttf"); AssetDatabase.ImportAsset($"{KAT}/Caveat.ttf");
            e.pismo = AssetDatabase.LoadAssetAtPath<Font>($"{KAT}/Caveat.ttf");
            e.papier = Obrazek($"{BUILD}/fabula/papier.png", powtarzaj: false);
            var ui = e.GetComponent<UIDocument>();
            (ui.panelSettings, ui.sortingOrder) = (me.GetComponent<UIDocument>().panelSettings, 5);
        }
    }
}
