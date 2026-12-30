using System;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;
using UnityEngine.Rendering.RendererUtils;
using Object = UnityEngine.Object;

namespace Domaniewice
{
    /// <summary>
    /// Światło i odbicia auta. Dwie lampy z przodu świecą analityczną wiązką przez jedną mapę cieni (Shadery/Latarka.hlsl, reflektory), z tyłu jest słaba czerwona poświata bez cienia.
    /// Lakier i szyby odbijają to, co naprawdę stoi dookoła: otoczenie zdejmuje się ze środka auta w sześć stron, jedna strona na raz.
    /// </summary>
    public class Reflektory : IDisposable
    {
        const float SWIATLOSC = 26, ZASIEG = 45, Z_BLISKA = 14; // latarka ma 6; dalej niż Z_BLISKA odbić się nie odświeża
        const int SZER = 1024, WYS = 512, ODBICIE = 256, MIPY = 7, CO_ILE = 8;
        static readonly Vector3 BARWA = new(1, 0.86f, 0.66f); // żarówki H4 są żółtsze od diody latarki
        static readonly ShaderTagId CIEN = new("Cien"), GLEBIA = new("Glebia");
        static int N(string n) => Shader.PropertyToID(n);
        static readonly int VP = N("_AutoVP"), LAMPY = N("_AutoLampy"), OSIE = N("_AutoOsie"), KOLOR = N("_AutoKolor"), TYL = N("_AutoTyl"), TYL_M = N("_AutoTylMiejsce"), DLUGIE = N("_AutoDlugie"), GESTOSC = N("_AutoGestosc"),
            SRODEK = N("_AutoSrodek"), JEST = N("_AutoOdbicieWl"), OKO = N("_WorldSpaceCameraPos"), BIAS = N("_MipBias");
        static readonly (Vector3 f, Vector3 g)[] STRONY = { (Vector3.right, Vector3.up), (Vector3.left, Vector3.up), (Vector3.up, Vector3.forward), (Vector3.down, Vector3.forward), (Vector3.forward, Vector3.up), (Vector3.back, Vector3.up) };
        /// <summary>Bit renderingLayerMask samego auta: we własnym odbiciu go nie ma</summary>
        public const uint WARSTWA = 1 << 6;

        public static Reflektory w { get; private set; }
        /// <summary>Moc świateł 0..1: przednich, drogowych, tylnych i hamowania</summary>
        public float przod, dlugie, tyl, stop;
        public bool swieci => przod > 0.001f;

        readonly Transform auto;
        readonly Vector3[] lampy; readonly Vector3 zderzak, tylne;
        readonly Camera kamera, oko;
        readonly RenderTexture cien, kolor, glebia, odbicie;
        readonly Vector4[] miejsca = new Vector4[2], osie = new Vector4[3];
        int strona, gotowych, odlicz;

        /// <summary>Miejsca lamp, przodu zderzaka i tylnych lamp w układzie auta</summary>
        public Reflektory(Transform auto, Vector3 lewa, Vector3 prawa, Vector3 zderzak, Vector3 tylne)
        {
            (w, this.auto, lampy, this.zderzak, this.tylne) = (this, auto, new[] { lewa, prawa }, zderzak, tylne);
            Camera K(string n) { var k = new GameObject(n) { hideFlags = HideFlags.HideAndDontSave }.AddComponent<Camera>(); (k.enabled, k.useOcclusionCulling) = (false, false); return k; }
            kamera = K("Reflektory"); oko = K("Odbicie auta");
            (kamera.nearClipPlane, kamera.farClipPlane) = (0.05f, ZASIEG);
            kamera.projectionMatrix = Matrix4x4.Perspective(58, 2.2f, 0.05f, ZASIEG);
            (oko.fieldOfView, oko.aspect, oko.nearClipPlane, oko.farClipPlane) = (2 * Mathf.Atan(1.02f) * Mathf.Rad2Deg, 1, 0.3f, 1500);
            cien = new RenderTexture(new RenderTextureDescriptor(SZER, WYS, GraphicsFormat.None, GraphicsFormat.D32_SFloat) { shadowSamplingMode = ShadowSamplingMode.CompareDepths }) { name = "cień reflektorów", hideFlags = HideFlags.HideAndDontSave };
            kolor = new RenderTexture(new RenderTextureDescriptor(ODBICIE, ODBICIE, GraphicsFormat.B10G11R11_UFloatPack32, GraphicsFormat.None)) { hideFlags = HideFlags.HideAndDontSave };
            glebia = new RenderTexture(new RenderTextureDescriptor(ODBICIE, ODBICIE, GraphicsFormat.None, GraphicsFormat.D32_SFloat)) { hideFlags = HideFlags.HideAndDontSave };
            odbicie = new RenderTexture(new RenderTextureDescriptor(ODBICIE, ODBICIE, GraphicsFormat.B10G11R11_UFloatPack32, GraphicsFormat.None) { dimension = TextureDimension.Tex2DArray, volumeDepth = 6, useMipMap = true, autoGenerateMips = false, mipCount = MIPY })
                { name = "odbicie auta", filterMode = FilterMode.Trilinear, wrapMode = TextureWrapMode.Clamp, hideFlags = HideFlags.HideAndDontSave };
            foreach (var t in new[] { cien, kolor, glebia, odbicie }) t.Create();
            Shader.SetGlobalTexture("_AutoCien", cien);
            Shader.SetGlobalTexture("_AutoOdbicie", odbicie);
            Shader.SetGlobalFloat(JEST, 0);
        }

        public void Dispose()
        {
            if (w == this) w = null;
            foreach (var id in new[] { KOLOR, TYL }) Shader.SetGlobalVector(id, Vector4.zero);
            Shader.SetGlobalFloat(JEST, 0);
            foreach (var t in new[] { cien, kolor, glebia, odbicie }) { t.Release(); Object.Destroy(t); }
            foreach (var k in new[] { kamera, oko }) if (k) Object.Destroy(k.gameObject);
        }

        public void Krok(string pogoda)
        {
            for (int i = 0; i < 2; i++) miejsca[i] = auto.TransformPoint(lampy[i]);
            (osie[0], osie[1], osie[2]) = (auto.right, auto.up, auto.forward);
            Shader.SetGlobalVectorArray(LAMPY, miejsca);
            Shader.SetGlobalVectorArray(OSIE, osie);
            Shader.SetGlobalVector(KOLOR, SWIATLOSC * przod * BARWA);
            Shader.SetGlobalFloat(DLUGIE, dlugie);
            Shader.SetGlobalVector(TYL, new Vector3(1, 0.035f, 0.02f) * (0.05f * tyl + 0.32f * stop));
            Shader.SetGlobalVector(TYL_M, auto.TransformPoint(tylne));
            Shader.SetGlobalFloat(GESTOSC, 0.0022f + pogoda switch { "mgła" => 0.022f, "deszcz" => 0.005f, "burza" => 0.007f, _ => 0 });
            if (!swieci) return;
            kamera.transform.SetPositionAndRotation(auto.TransformPoint(zderzak), auto.rotation);
            Shader.SetGlobalMatrix(VP, GL.GetGPUProjectionMatrix(kamera.projectionMatrix, false) * kamera.worldToCameraMatrix);
        }

        /// <summary>Ile światła przednich lamp dochodzi do punktu, bez cienia: zombie mrużą w nim oczy</summary>
        public float Oswietla(Vector3 p)
        {
            if (przod < 0.3f) return 0;
            var d = auto.InverseTransformPoint(p) - zderzak;
            if (d.z < 0.5f || d.z > 30) return 0;
            return przod * Mathf.Clamp01(1.6f - Mathf.Abs(d.x / d.z) * 2.4f) * Mathf.Clamp01(2 - d.z / 15);
        }

        /// <summary>Otoczenie zmieniło się od razu (cięcie, inna pora): wszystkie strony w następnych klatkach</summary>
        public void OdNowa() => gotowych = 0;

        /// <summary>Mapa cieni, a przy aucie jedna ze stron odbicia</summary>
        public void Rysuj(ScriptableRenderContext ctx, CommandBuffer cmd, Camera kam, ShaderTagId tag, Action<CommandBuffer, Matrix4x4, Matrix4x4> niebo)
        {
            if (swieci && kamera.TryGetCullingParameters(out var cp))
            {
                var widoczne = ctx.Cull(ref cp);
                cmd.BeginSample("Reflektory");
                cmd.SetRenderTarget(cien, RenderBufferLoadAction.DontCare, RenderBufferStoreAction.Store);
                cmd.ClearRenderTarget(true, false, Color.clear, 1);
                cmd.SetViewProjectionMatrices(kamera.worldToCameraMatrix, kamera.projectionMatrix);
                cmd.SetGlobalDepthBias(1, 1.5f);
                cmd.DrawRendererList(ctx.CreateRendererList(new RendererListDesc(CIEN, widoczne, kamera) { renderQueueRange = RenderQueueRange.opaque, sortingCriteria = SortingCriteria.CommonOpaque }));
                cmd.SetGlobalDepthBias(0, 0);
                cmd.EndSample("Reflektory");
            }

            var srodek = auto.TransformPoint(new Vector3(0, 0.95f, 0));
            if ((kam.transform.position - srodek).sqrMagnitude > Z_BLISKA * Z_BLISKA && gotowych >= 6) return;
            if (gotowych >= 6 && ++odlicz % CO_ILE != 0) return;
            var (f, g) = STRONY[strona];
            oko.transform.SetPositionAndRotation(srodek, Quaternion.LookRotation(f, g));
            if (!oko.TryGetCullingParameters(out cp)) return;
            var wokol = ctx.Cull(ref cp);
            RendererList Lista(ShaderTagId t, int od, int doo) => ctx.CreateRendererList(new RendererListDesc(t, wokol, oko) { renderQueueRange = new RenderQueueRange(od, doo), sortingCriteria = SortingCriteria.CommonOpaque, renderingLayerMask = ~WARSTWA });
            cmd.BeginSample("Odbicie auta");
            cmd.SetGlobalVector(SRODEK, new Vector4(srodek.x, srodek.y, srodek.z, 0.95f));
            cmd.SetRenderTarget(kolor, RenderBufferLoadAction.DontCare, RenderBufferStoreAction.Store, glebia, RenderBufferLoadAction.DontCare, RenderBufferStoreAction.DontCare);
            cmd.ClearRenderTarget(true, true, Color.clear, 1);
            cmd.SetViewProjectionMatrices(oko.worldToCameraMatrix, oko.projectionMatrix);
            cmd.SetGlobalVector(OKO, srodek);
            cmd.SetGlobalFloat(BIAS, 1); // odbicie i tak jest małe: lżejsze mipmapy
            cmd.DrawRendererList(Lista(tag, 0, 2449));
            cmd.DrawRendererList(Lista(GLEBIA, 2450, 2500));
            cmd.DrawRendererList(Lista(tag, 2450, 2500));
            niebo(cmd, oko.worldToCameraMatrix, oko.projectionMatrix);
            cmd.CopyTexture(kolor, 0, 0, odbicie, strona, 0);
            cmd.GenerateMips(odbicie);
            cmd.EndSample("Odbicie auta");
            strona = (strona + 1) % 6;
            if (gotowych < 6 && ++gotowych == 6) Shader.SetGlobalFloat(JEST, 1);
        }
    }
}
