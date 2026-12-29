using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;
using UnityEngine.Rendering.RendererUtils;

namespace Domaniewice
{
    /// <summary>
    /// Lustro w pokoju (port web/lustro.js): odbicie płaskie w małym buforze. Kamera stoi w odbiciu oka za taflą, a jej ostrosłup przechodzi dokładnie przez brzegi tafli,
    /// więc rysuje się tylko to, co w lustrze widać: siatki z wnętrza domu (WARSTWA, ustawia Import), gdy tafla jest w kadrze od strony izby. Rozdzielczość idzie za rozmiarem lustra na ekranie.
    /// </summary>
    public class Lustro : MonoBehaviour
    {
        /// <summary>Bit renderingLayerMask siatek, które lustro może pokazać; okna są na tej samej ścianie co lustro, więc dworu w nim nie widać</summary>
        public const uint WARSTWA = 2;
        public static readonly Bounds DOM = Pudlo(new(0.1f, 0, 0.1f), new(4.5f, 2.6f, 7.4f));
        const int SZER = 448, WYS = 1216; // rozmiar bufora przy lustrze na całą wysokość ekranu

        public Vector3 srodek, normalna, prawo, gora; // prawo: patrząc na lustro z izby
        public Vector2 pol;
        public MeshRenderer tafla;
        public static Lustro w { get; private set; }
        /// <summary>Czy w ostatniej klatce odświeżono odbicie</summary>
        public bool narysowane { get; private set; }

        RenderTexture kolor, glebia;
        Camera kamera;
        readonly Plane[] kadr = new Plane[6];
        static readonly int ODBICIE = Shader.PropertyToID("_Odbicie"), SKALA = Shader.PropertyToID("_LustroSkala"), OKO = Shader.PropertyToID("_WorldSpaceCameraPos"), BIAS = Shader.PropertyToID("_MipBias");

        static Bounds Pudlo(Vector3 a, Vector3 b) { var x = new Bounds(); x.SetMinMax(a, b); return x; }

        void OnEnable()
        {
            w = this;
            RenderTexture T(GraphicsFormat f, GraphicsFormat g) { var t = new RenderTexture(new RenderTextureDescriptor(SZER, WYS, f, g) { msaaSamples = 2 }) { hideFlags = HideFlags.HideAndDontSave }; t.Create(); return t; }
            kolor = T(GraphicsFormat.B10G11R11_UFloatPack32, GraphicsFormat.None);
            glebia = T(GraphicsFormat.None, GraphicsFormat.D32_SFloat);
            var g = new GameObject("Kamera lustra") { hideFlags = HideFlags.HideAndDontSave };
            kamera = g.AddComponent<Camera>();
            kamera.enabled = false;
            kamera.useOcclusionCulling = false;
            Shader.SetGlobalTexture(ODBICIE, kolor);
            Shader.SetGlobalVector("_LustroSrodek", srodek);
            Shader.SetGlobalVector("_LustroPrawo", prawo);
            Shader.SetGlobalVector("_LustroGora", gora);
            Shader.SetGlobalVector("_LustroPol", pol);
        }

        void OnDisable()
        {
            if (w == this) w = null;
            kolor.Release(); glebia.Release();
            Destroy(kolor); Destroy(glebia);
            if (kamera) Destroy(kamera.gameObject);
        }

        /// <summary>Dokłada rysowanie odbicia przed klatką kamery kam o wysokości kh</summary>
        public void Odbij(ScriptableRenderContext ctx, CommandBuffer cmd, Camera kam, int kh, ShaderTagId tag)
        {
            narysowane = false;
            var oko = kam.transform.position;
            float dal = Vector3.Dot(oko - srodek, normalna);
            if (dal < 0.02f || dal > 4.6f || !DOM.Contains(oko)) return;
            GeometryUtility.CalculateFrustumPlanes(kam, kadr);
            if (!GeometryUtility.TestPlanesAABB(kadr, tafla.bounds)) return;

            Vector3 e = oko - 2 * dal * normalna, d = srodek - e, wPrawo = Vector3.Cross(gora, normalna);
            float x = Vector3.Dot(d, wPrawo), y = Vector3.Dot(d, gora);
            kamera.transform.SetPositionAndRotation(e, Quaternion.LookRotation(normalna, gora));
            kamera.nearClipPlane = dal; kamera.farClipPlane = dal + 8;
            kamera.projectionMatrix = Matrix4x4.Frustum(x - pol.x, x + pol.x, y - pol.y, y + pol.y, dal, dal + 8);
            if (!kamera.TryGetCullingParameters(out var cp)) return;
            var widoczne = ctx.Cull(ref cp);

            // Ile pikseli wysokości ma lustro na ekranie: tyle samo wystarczy w odbiciu
            float ekran = kh * pol.y / (Mathf.Tan(kam.fieldOfView * Mathf.Deg2Rad / 2) * Mathf.Max(dal, 0.3f)), s = Mathf.Clamp(Mathf.Ceil(ekran / WYS * 16) / 16, 0.25f, 1);
            cmd.BeginSample("Lustro");
            cmd.SetRenderTarget(kolor, RenderBufferLoadAction.DontCare, RenderBufferStoreAction.Resolve, glebia, RenderBufferLoadAction.DontCare, RenderBufferStoreAction.DontCare);
            cmd.SetViewport(new Rect(0, 0, SZER * s, WYS * s));
            cmd.ClearRenderTarget(true, true, Color.clear);
            cmd.SetViewProjectionMatrices(kamera.worldToCameraMatrix, kamera.projectionMatrix);
            cmd.SetGlobalVector(OKO, e);
            cmd.SetGlobalFloat(BIAS, 0);
            cmd.SetGlobalVector(SKALA, Vector2.one * s);
            RendererList Lista(RenderQueueRange zakres, SortingCriteria kolejnosc) => ctx.CreateRendererList(new RendererListDesc(tag, widoczne, kamera) { renderQueueRange = zakres, sortingCriteria = kolejnosc, renderingLayerMask = WARSTWA });
            cmd.DrawRendererList(Lista(RenderQueueRange.opaque, SortingCriteria.CommonOpaque));
            cmd.DrawRendererList(Lista(RenderQueueRange.transparent, SortingCriteria.CommonTransparent));
            cmd.EndSample("Lustro");
            narysowane = true;
        }
    }
}
