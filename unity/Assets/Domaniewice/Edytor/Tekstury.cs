using System.IO;
using UnityEditor;
using UnityEngine;

namespace Domaniewice
{
    /// <summary>Ustawienia importu tekstur sceny zależą od katalogu, do którego skopiował je Import</summary>
    class Tekstury : AssetPostprocessor
    {
        public const string KAT = Import.DANE + "/Tekstury/";

        void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith(KAT)) return;
            string rola = assetPath.Substring(KAT.Length).Split('/')[0];
            var t = (TextureImporter)assetImporter;
            t.textureType = TextureImporterType.Default;
            t.sRGBTexture = rola == "kolor";
            t.alphaSource = rola == "kolor" ? TextureImporterAlphaSource.FromInput : TextureImporterAlphaSource.None;
            t.alphaIsTransparency = false;
            t.npotScale = TextureImporterNPOTScale.None;
            t.mipmapEnabled = true;
            t.streamingMipmaps = false;
            t.wrapMode = TextureWrapMode.Repeat;
            t.filterMode = FilterMode.Trilinear;
            t.anisoLevel = rola == "detal" ? 8 : 1;
            t.maxTextureSize = 8192;
            var p = t.GetPlatformTextureSettings("Standalone");
            p.overridden = true;
            p.maxTextureSize = 8192;
            p.format = rola == "normalna" ? TextureImporterFormat.BC5 : rola == "wysokosc" ? TextureImporterFormat.BC4 : TextureImporterFormat.BC7;
            p.compressionQuality = 50;
            t.SetPlatformTextureSettings(p);
        }
    }
}
