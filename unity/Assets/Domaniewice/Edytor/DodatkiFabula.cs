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
            _ => throw new Exception("Fabuła: nieznany materiał " + n),
        };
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
            if (im.animationType != ModelImporterAnimationType.Legacy || im.materialImportMode != ModelImporterMaterialImportMode.None || im.generateMeshLods != plik.EndsWith("zombie.fbx"))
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
        static readonly string[] PETLE = { "idle", "stoi_spokojnie", "chod1", "chod2", "bieg", "wali", "pelznie", "plonie" };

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
            var wzor = (GameObject)PrefabUtility.InstantiatePrefab(Model($"{BUILD}/zombie/zombie.fbx"), t);
            wzor.name = "WzorZombie";
            Material cialo = Postac("zombie_cialo", "zombie", false, true, 2048), wlosy = Postac("zombie_wlosy", "zombie", true, true, 2048);
            foreach (var r in wzor.GetComponentsInChildren<SkinnedMeshRenderer>())
            {
                r.sharedMaterials = Enumerable.Range(0, r.sharedMesh.subMeshCount).Select(i => i == 0 ? cialo : wlosy).ToArray();
                (r.shadowCastingMode, r.skinnedMotionVectors, r.motionVectorGenerationMode, r.updateWhenOffscreen) = (ShadowCastingMode.On, true, MotionVectorGenerationMode.Object, false);
                r.localBounds = new Bounds(r.localBounds.center, r.localBounds.size + Vector3.one * 1.2f); // leżący i sięgający też się mieści
            }
            wzor.GetComponentInChildren<Animation>().playAutomatically = false;
            wzor.SetActive(false);
            f.wzorZombie = wzor;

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
