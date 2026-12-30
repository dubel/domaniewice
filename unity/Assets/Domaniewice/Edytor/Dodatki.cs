using System;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.UIElements;

namespace Domaniewice
{
    /// <summary>
    /// To, co stoi w scenie poza bake'em: ekran tytułowy, auto, fabuła i ich nagrania. Import woła Dodaj na końcu budowania sceny,
    /// a Same podmienia tylko te obiekty w gotowej scenie (narzedzia/unity.sh metoda Domaniewice.Dodatki.Same).
    /// </summary>
    public static partial class Dodatki
    {
        const string KAT = Import.DANE + "/Dodatki";
        static readonly string REPO = Path.GetFullPath(Path.Combine(Application.dataPath, "../..")), BUILD = Path.Combine(REPO, "build");

        public static void Same()
        {
            var scena = EditorSceneManager.OpenScene(Import.SCENA);
            foreach (var g in scena.GetRootGameObjects().Where(g => g.name.StartsWith("Dodatek "))) UnityEngine.Object.DestroyImmediate(g);
            Dodaj();
            EditorSceneManager.MarkSceneDirty(scena);
            EditorSceneManager.SaveScene(scena);
            AssetDatabase.SaveAssets();
        }

        static T Szukaj<T>() where T : Component => Resources.FindObjectsOfTypeAll<T>().First(x => x.gameObject.scene.IsValid());

        public static void Dodaj()
        {
            Directory.CreateDirectory(KAT);
            zasoby = null;
            Wejscie we = Szukaj<Wejscie>(); Spacer sp = Szukaj<Spacer>(); Dom dom = Szukaj<Dom>(); Menu me = Szukaj<Menu>(); Dzwiek dz = Szukaj<Dzwiek>();
            dz.paczki = Paczki();
            foreach (var n in new[] { "swiat.json", "mapa.png" }) // Swiat.cs, Mapa.cs; bez prywatnej okolicy ich nie ma
                if (File.Exists($"{BUILD}/okolica/{n}")) Import.Kopiuj($"{BUILD}/okolica/{n}", $"{Import.DANE}/Resources/{n}"); else AssetDatabase.DeleteAsset($"{Import.DANE}/Resources/{n}");
            AssetDatabase.Refresh();
            var mg = new GameObject("Dodatek MenuGlowne").AddComponent<MenuGlowne>();
            (mg.styl, mg.dzwiek) = (me.styl, dz);
            var ui = mg.GetComponent<UIDocument>();
            (ui.panelSettings, ui.sortingOrder) = (me.GetComponent<UIDocument>().panelSettings, 10);
            var ma = new GameObject("Dodatek Mapa").AddComponent<Mapa>();
            ma.styl = me.styl;
            ui = ma.GetComponent<UIDocument>();
            (ui.panelSettings, ui.sortingOrder) = (me.GetComponent<UIDocument>().panelSettings, 7); // nad fabułą, pod zasłoną
            var tr = new GameObject("Dodatek Tryby").AddComponent<Tryby>();
            (tr.mapa, ma.tryby) = (ma, tr);
            (tr.dom, tr.spacer, tr.menu, tr.glowne, we.tryby) = (dom, sp, me, mg, tr);
            tr.gameObject.SetActive(false); // włącza Wejscie, gdy to nie tryb narzędzi
            Fabula_(dom, sp, me, Auto_(dom, sp), tr);
            foreach (var x in new UnityEngine.Object[] { dz, we }) EditorUtility.SetDirty(x);
        }

        /// <summary>build/fabula/{sfx,glos}/nazwa_1.ogg, nazwa_2.ogg… to jedna paczka „nazwa”; kwestie narratora mają przedrostek glos_</summary>
        static Dzwiek.Paczka[] Paczki()
        {
            string cel = KAT + "/Dzwieki";
            var pliki = new[] { "sfx", "glos" }.Where(k => Directory.Exists($"{BUILD}/fabula/{k}")).SelectMany(k => Directory.GetFiles($"{BUILD}/fabula/{k}", "*.ogg").Select(p => (p, n: (k == "glos" ? "glos_" : "") + Path.GetFileName(p)))).OrderBy(x => x.n).ToArray();
            foreach (var (p, n) in pliki) Import.Kopiuj(p, $"{cel}/{n}");
            AssetDatabase.Refresh();
            foreach (var (p, n) in pliki)
            {
                var im = (AudioImporter)AssetImporter.GetAtPath($"{cel}/{n}");
                var u = im.defaultSampleSettings;
                bool dlugi = new FileInfo(p).Length > 200_000;
                var tryb = dlugi ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad;
                if (u.loadType == tryb && u.quality == 0.7f) continue;
                (u.loadType, u.compressionFormat, u.quality, u.preloadAudioData) = (tryb, AudioCompressionFormat.Vorbis, 0.7f, true);
                im.defaultSampleSettings = u;
                im.SaveAndReimport();
            }
            return pliki.GroupBy(x => x.n.StartsWith("glos_") ? Path.GetFileNameWithoutExtension(x.n) : Regex.Replace(Path.GetFileNameWithoutExtension(x.n), @"_\d+$", ""))
                .Select(g => new Dzwiek.Paczka { nazwa = g.Key, klipy = g.Select(x => AssetDatabase.LoadAssetAtPath<AudioClip>($"{cel}/{x.n}")).ToArray() }).ToArray();
        }
    }
}
