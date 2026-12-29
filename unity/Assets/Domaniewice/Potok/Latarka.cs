using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;
using UnityEngine.Rendering.RendererUtils;
using Object = UnityEngine.Object;

namespace Domaniewice
{
    /// <summary>
    /// Latarka w prawej ręce. Snop idzie za wzrokiem z opóźnieniem, rzuca cień (mapa 1024²) i odbija się od miejsca, w które świeci:
    /// promienie fizyki trafiają w powierzchnię, a ta świeci dalej własną barwą (Shadery/Latarka.hlsl, odbicieLatarki).
    /// </summary>
    public class Latarka : IDisposable
    {
        const float KAT = 55, ZASIEG = 30, NADAZANIE = 14, SWIATLOSC = 6; // żarówka w izbie ma 0,3
        const int CIEN = 1024, MASKA = 256;
        static readonly Vector3 REKA = new(0.18f, -0.22f, 0.15f), BARWA = new(1, 0.93f, 0.84f); // biała dioda, trochę cieplejsza niż dzień
        static readonly ShaderTagId TAG = new("Cien");
        static readonly int VP = N("_LatarkaVP"), MIEJSCE = N("_LatarkaMiejsce"), KOLOR = N("_LatarkaKolor"), GESTOSC = N("_SnopGestosc"),
            ODBICIE = N("_OdbicieMiejsce"), NORMALNA = N("_OdbicieNormalna"), ODBITY = N("_OdbicieKolor"), PROMIEN2 = N("_OdbiciePromien2"), IZBA = N("_OdbicieIzba");
        static int N(string n) => Shader.PropertyToID(n);

        public static Latarka w { get; private set; }
        public bool wl;
        /// <summary>Ręka od razu patrzy tam, gdzie oko (cięcie, nie obrót)</summary>
        public bool skok = true;
        public bool swieci => moc > 0;
        /// <summary>Barwa światła odbitego od plamy, do prób</summary>
        public Vector3 odbity { get; private set; }

        readonly Camera kamera;
        readonly RenderTexture cien;
        readonly Texture2D maska;
        readonly float strumien; // całego snopa przy światłości 1 w środku
        readonly Dictionary<Material, Vector3> barwy = new();
        float moc, czas, promien2;
        Vector3 plama, normalna;

        public Latarka(Transform rodzic)
        {
            w = this;
            var g = new GameObject("Latarka");
            g.transform.SetParent(rodzic, false);
            kamera = g.AddComponent<Camera>();
            kamera.enabled = false;
            (kamera.fieldOfView, kamera.aspect, kamera.nearClipPlane, kamera.farClipPlane) = (KAT, 1, 0.06f, ZASIEG);
            cien = new RenderTexture(new RenderTextureDescriptor(CIEN, CIEN, GraphicsFormat.None, GraphicsFormat.D32_SFloat) { shadowSamplingMode = ShadowSamplingMode.CompareDepths }) { name = "cień latarki", hideFlags = HideFlags.HideAndDontSave };
            cien.Create();
            (maska, strumien) = Maska();
            Shader.SetGlobalTexture("_LatarkaCien", cien);
            Shader.SetGlobalTexture("_LatarkaMaska", maska);
        }

        public void Dispose()
        {
            if (w == this) w = null;
            Shader.SetGlobalVector(KOLOR, Vector4.zero);
            Shader.SetGlobalVector(ODBITY, Vector4.zero);
            cien.Release();
            Object.Destroy(cien);
            Object.Destroy(maska);
        }

        /// <summary>Plama odbłyśnika: jasny środek, pierścień, szeroka poświata i lekkie smugi od nierówności lustra</summary>
        static (Texture2D, float) Maska()
        {
            var t = new Texture2D(MASKA, MASKA, GraphicsFormat.R16_SFloat, TextureCreationFlags.None) { name = "snop latarki", wrapMode = TextureWrapMode.Clamp, hideFlags = HideFlags.HideAndDontSave };
            var px = new ushort[MASKA * MASKA];
            float tg = Mathf.Tan(KAT / 2 * Mathf.Deg2Rad), suma = 0;
            for (int i = 0; i < px.Length; i++)
            {
                float x = (i % MASKA + 0.5f) / MASKA * 2 - 1, y = (i / MASKA + 0.5f) / MASKA * 2 - 1, r = Mathf.Sqrt(x * x + y * y), a = Mathf.Atan2(y, x);
                float v = Mathf.Exp(-r * r / 0.12f) + 0.18f * Mathf.Exp(-Mathf.Pow((r - 0.5f) / 0.06f, 2)) + 0.45f * (1 - Efekty.Prog(0.45f, 1, r));
                v *= (1 + 0.06f * Mathf.Sin(9 * a + 14 * r) * Efekty.Prog(0.2f, 0.7f, r)) * (1 - Efekty.Prog(0.75f, 1, r)) / 1.45f;
                px[i] = Mathf.FloatToHalf(v);
                suma += v * tg * tg * 4 / px.Length / Mathf.Pow(1 + r * r * tg * tg, 1.5f); // kąt bryłowy piksela
            }
            t.SetPixelData(px, 0);
            t.Apply(false, true);
            return (t, suma);
        }

        public void Krok(float dt, Transform oko, string pogoda)
        {
            moc = Mathf.MoveTowards(moc, wl ? 1 : 0, skok ? 1 : dt / 0.05f);
            var kolor = SWIATLOSC * moc * BARWA;
            Shader.SetGlobalVector(KOLOR, kolor);
            if (moc == 0) { Shader.SetGlobalVector(ODBITY, odbity = Vector3.zero); skok = true; return; }

            // Ręka nadąża za głową z opóźnieniem, a wyciągnięta przed siebie trochę drży
            var t = kamera.transform;
            czas += dt;
            var drzenie = Quaternion.Euler((Mathf.PerlinNoise(czas * 1.1f, 0) - 0.5f) * 0.7f, (Mathf.PerlinNoise(czas * 0.9f, 7) - 0.5f) * 0.7f, 0);
            bool nowy = skok || Quaternion.Angle(t.rotation, oko.rotation) > 60;
            t.rotation = nowy ? oko.rotation : Quaternion.Slerp(t.rotation, oko.rotation * drzenie, 1 - Mathf.Exp(-NADAZANIE * dt));
            // Przy ścianie ręka się cofa, żeby latarka nie weszła w deski
            Vector3 dokad = oko.rotation * REKA, stad = oko.position;
            float dal = dokad.magnitude;
            if (Physics.SphereCast(stad, 0.05f, dokad / dal, out var h, dal, Skrzydla.CHODZENIE)) dal = h.distance;
            t.position = stad + dokad.normalized * dal;
            Shader.SetGlobalVector(MIEJSCE, t.position);
            Shader.SetGlobalMatrix(VP, GL.GetGPUProjectionMatrix(kamera.projectionMatrix, false) * kamera.worldToCameraMatrix);
            Shader.SetGlobalFloat(GESTOSC, 0.0012f + pogoda switch { "mgła" => 0.022f, "deszcz" => 0.004f, "burza" => 0.006f, _ => 0 } * (Wejscie.Wewnatrz(t.position) ? 0.1f : 1)); // w izbie tylko kurz

            Odbij(nowy ? 1 : 1 - Mathf.Exp(-12 * dt));
            skok = false;
        }

        /// <summary>Pięć promieni przez jasną część snopa: gdzie jest plama, w którą stronę patrzy i jakiej jest barwy</summary>
        void Odbij(float ile)
        {
            var t = kamera.transform;
            Vector3 p = Vector3.zero, n = Vector3.zero, k = Vector3.zero; float waga = 0, dal = 0;
            for (int i = 0; i < 5; i++)
            {
                float a = i * Mathf.PI / 2, r = i == 0 ? 0 : 0.21f, u = i == 0 ? 0.36f : 0.16f;
                var d = t.rotation * new Vector3(r * Mathf.Cos(a), r * Mathf.Sin(a), 1).normalized;
                if (!Physics.Raycast(t.position, d, out var h, ZASIEG, ~(1 << Skrzydla.GRACZ | 1 << Skrzydla.BRYLY))) continue;
                p += u * h.point; n += u * h.normal; dal += u * h.distance; waga += u;
                k += u * (h.collider.TryGetComponent<MeshRenderer>(out var mr) ? Barwa(mr.sharedMaterial) : 0.3f * Vector3.one);
            }
            var cel = SWIATLOSC * moc * strumien / Mathf.PI * Vector3.Scale(k, BARWA);
            odbity = Vector3.Lerp(odbity, cel, ile);
            if (waga > 0)
            {
                n.Normalize();
                plama = Vector3.Lerp(plama, p / waga, ile);
                normalna = Vector3.Lerp(normalna, n, ile);
                promien2 = Mathf.Lerp(promien2, Mathf.Pow(0.08f + 0.28f * dal / waga, 2), ile);
                var q = p / waga + 0.15f * n;
                Shader.SetGlobalInteger(IZBA, !Wejscie.Wewnatrz(q) ? 3 : q.x > 4.6f ? 2 : q.z < 3 ? 0 : 1);
            }
            Shader.SetGlobalVector(ODBICIE, plama);
            Shader.SetGlobalVector(NORMALNA, normalna.normalized);
            Shader.SetGlobalFloat(PROMIEN2, promien2);
            Shader.SetGlobalVector(ODBITY, odbity);
        }

        /// <summary>Średnia barwa materiału: najmniejsza mipmapa jego tekstury. Karta oddaje ją po paru klatkach, do tego czasu szara</summary>
        Vector3 Barwa(Material m)
        {
            if (barwy.TryGetValue(m, out var b)) return b;
            Vector3 k = m.HasProperty("_Kolor") ? m.GetVector("_Kolor") : Vector3.one;
            var mapa = m.HasProperty("_Mapa") ? m.GetTexture("_Mapa") : null;
            if (!mapa) return barwy[m] = k;
            var rt = RenderTexture.GetTemporary(1, 1, 0, GraphicsFormat.R32G32B32A32_SFloat);
            Graphics.Blit(mapa, rt);
            AsyncGPUReadback.Request(rt, 0, r => { if (!r.hasError) { var c = r.GetData<Vector4>()[0]; barwy[m] = Vector3.Scale(k, c); } RenderTexture.ReleaseTemporary(rt); });
            return barwy[m] = 0.3f * Vector3.one;
        }

        /// <summary>Dokłada mapę cieni przed klatką</summary>
        public void Oswietl(ScriptableRenderContext ctx, CommandBuffer cmd)
        {
            if (!swieci || !kamera.TryGetCullingParameters(out var cp)) return;
            var widoczne = ctx.Cull(ref cp);
            cmd.BeginSample("Latarka");
            cmd.SetRenderTarget(cien, RenderBufferLoadAction.DontCare, RenderBufferStoreAction.Store);
            cmd.ClearRenderTarget(true, false, Color.clear, 1);
            cmd.SetViewProjectionMatrices(kamera.worldToCameraMatrix, kamera.projectionMatrix);
            cmd.SetGlobalDepthBias(1, 1.5f);
            cmd.DrawRendererList(ctx.CreateRendererList(new RendererListDesc(TAG, widoczne, kamera) { renderQueueRange = RenderQueueRange.opaque, sortingCriteria = SortingCriteria.CommonOpaque }));
            cmd.SetGlobalDepthBias(0, 0);
            cmd.EndSample("Latarka");
        }
    }
}
