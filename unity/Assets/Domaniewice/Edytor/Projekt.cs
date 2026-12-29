using System;
using System.IO;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.Rendering;

namespace Domaniewice
{
    /// <summary>Ustawienia projektu i budowanie, wołane z narzedzia/unity.sh</summary>
    public static class Projekt
    {
        const string POTOK = Import.DANE + "/Potok.asset";

        public static void Przygotuj()
        {
            PlayerSettings.companyName = "Domaniewice";
            PlayerSettings.productName = "Domaniewice";
            PlayerSettings.colorSpace = ColorSpace.Linear;
            PlayerSettings.fullScreenMode = FullScreenMode.FullScreenWindow;
            PlayerSettings.runInBackground = true;
            PlayerSettings.resizableWindow = true;
            PlayerSettings.enableFrameTimingStats = true;
            PlayerSettings.bakeCollisionMeshes = true;
            PlayerSettings.SplashScreen.show = false;
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.StandaloneLinux64, false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.StandaloneLinux64, new[] { GraphicsDeviceType.Vulkan });
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.StandaloneWindows64, false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.StandaloneWindows64, new[] { GraphicsDeviceType.Direct3D12, GraphicsDeviceType.Vulkan });
            var ps = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/ProjectSettings.asset")[0]);
            ps.FindProperty("activeInputHandler").intValue = 1; // Input System
            ps.ApplyModifiedPropertiesWithoutUndo();
            EditorSettings.serializationMode = SerializationMode.ForceText;

            Directory.CreateDirectory(Import.DANE);
            var p = AssetDatabase.LoadAssetAtPath<PotokAsset>(POTOK);
            if (!p) { p = ScriptableObject.CreateInstance<PotokAsset>(); AssetDatabase.CreateAsset(p, POTOK); }
            p.obraz = Shader.Find("Domaniewice/Obraz");
            p.niebo = Shader.Find("Domaniewice/Niebo");
            EditorUtility.SetDirty(p);
            GraphicsSettings.defaultRenderPipeline = p;
            QualitySettings.renderPipeline = null;
            QualitySettings.anisotropicFiltering = AnisotropicFiltering.Enable;
            QualitySettings.globalTextureMipmapLimit = 0;
            QualitySettings.vSyncCount = 1;
            QualitySettings.shadows = UnityEngine.ShadowQuality.Disable;
            AssetDatabase.SaveAssets();
            Import.Wszystko();
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(Import.SCENA, true) };
            AssetDatabase.SaveAssets();
        }

        public static void Linux() => Buduj(BuildTarget.StandaloneLinux64, "Build/domaniewice.x86_64");
        public static void Windows() => Buduj(BuildTarget.StandaloneWindows64, "Build-win/Domaniewice.exe");

        static void Buduj(BuildTarget cel, string plik)
        {
            var r = BuildPipeline.BuildPlayer(new[] { Import.SCENA }, plik, cel, BuildOptions.CompressWithLz4);
            Debug.Log($"[dom] build {r.summary.result}, {r.summary.totalSize / 1048576} MB, {r.summary.totalTime.TotalSeconds:F0} s");
            if (r.summary.result != BuildResult.Succeeded) throw new Exception("build");
        }
    }
}
