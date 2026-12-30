// Kontrola importu FBX w pustym projekcie Unity (kopiowane do build/zombie/unity_test/Assets/Editor przez sprawdz_unity.sh).
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

public static class SprawdzImport
{
    public static void Start()
    {
        var sb = new StringBuilder();
        foreach (var plik in new[] { "Assets/zombie.fbx", "Assets/rece.fbx" })
        {
            var imp = (ModelImporter)AssetImporter.GetAtPath(plik);
            if (imp == null) continue;
            imp.animationType = plik.Contains("zombie") ? ModelImporterAnimationType.Generic : ModelImporterAnimationType.None;
            imp.SaveAndReimport();
            var go = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(plik));
            sb.AppendLine($"== {plik} useFileScale={imp.useFileScale} fileScale={imp.fileScale}");
            foreach (var t in go.GetComponentsInChildren<Transform>(true).Where(t => !t.name.Contains("Hand") || t.name.EndsWith("Hand")))
                sb.AppendLine($"  {t.name} poz {t.position:F3} obrót {t.eulerAngles:F1} skala {t.localScale:F3}");
            foreach (var r in go.GetComponentsInChildren<Renderer>(true))
            {
                var m = r is SkinnedMeshRenderer s ? s.sharedMesh : r.GetComponent<MeshFilter>().sharedMesh;
                sb.AppendLine($"  SIATKA {r.name}: granice {r.bounds.min:F3} … {r.bounds.max:F3}, lokalne {m.bounds.min:F3} … {m.bounds.max:F3}, trójkątów {m.triangles.Length / 3}, wierzchołków {m.vertexCount}, podsiatek {m.subMeshCount}, materiały {string.Join(",", r.sharedMaterials.Select(x => x ? x.name : "-"))}");
            }
            foreach (var c in AssetDatabase.LoadAllAssetsAtPath(plik).OfType<AnimationClip>().Where(c => !c.name.StartsWith("__")))
            {
                c.SampleAnimation(go, 0);
                var b = go.GetComponentsInChildren<Transform>().First(t => t.name.EndsWith("Hips"));
                var g = go.GetComponentsInChildren<Transform>().First(t => t.name.EndsWith("Head"));
                var a = b.position;
                c.SampleAnimation(go, c.length);
                sb.AppendLine($"  KLIP {c.name} {c.length:F3} s, {c.frameRate} kl/s; biodra {a:F3} → {b.position:F3}, głowa {g.position:F3}");
            }
        }
        var hum = (ModelImporter)AssetImporter.GetAtPath("Assets/zombie.fbx");
        hum.animationType = ModelImporterAnimationType.Human;
        hum.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
        hum.SaveAndReimport();
        var av = AssetDatabase.LoadAllAssetsAtPath("Assets/zombie.fbx").OfType<Avatar>().FirstOrDefault();
        sb.AppendLine($"HUMANOID: poprawny={av && av.isValid}, człowiek={av && av.isHuman}, zmapowanych kości={(av ? av.humanDescription.human.Length : 0)}");
        System.IO.File.WriteAllText("wynik.txt", sb.ToString());
    }
}
