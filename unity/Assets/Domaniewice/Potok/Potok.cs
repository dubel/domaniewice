using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;
using UnityEngine.Rendering.RendererUtils;

namespace Domaniewice
{
    public class Potok : RenderPipeline
    {
        static readonly ShaderTagId KOLOR = new("Domaniewice"), GLEBIA = new("Glebia");
        static class Id
        {
            static int N(string n) => Shader.PropertyToID(n);
            public static readonly int zrodlo = N("_Zrodlo"), adaptacja = N("_Adaptacja"), jaskrawosc = N("_Jaskrawosc"), rozmiar = N("_Rozmiar"), rozmiarK = N("_RozmiarK"), klucz = N("_Klucz"), naEkran = N("_NaEkran"),
                glebia = N("_Glebia"), odwrotna = N("_Odwrotna"), mgla = N("_Mgla"), oko = N("_Oko"), historia = N("_Historia"), powrot = N("_Powrot"), srednia = N("_Srednia"), sigma = N("_Sigma"), wagi = N("_Wagi"), chmury = N("_SzumChmur"), drganie = N("_Drganie"), odNowa = N("_OdNowa"),
                tempo = N("_Tempo"), limit = N("_Limit"), kompensacja = N("_Kompensacja"), adapt0 = N("_Adapt0"), adaptJasne = N("_AdaptJasne"), odniesienie = N("_Odniesienie"),
                wnetrze = N("_Wnetrze"), noc = N("_Noc"), blysk = N("_BlyskE"), kierunek = N("_Kierunek"), srodek = N("_Srodek"), par = N("_Par"), pary = N("_Pary"),
                poswiata = N("_Poswiata"), stopnie = N("_Stopnie"), film = N("_Film"), klatka = N("_Klatka"), mipBias = N("_MipBias"), kierunekNieba = N("_KierunekNieba"), kamera = N("_WorldSpaceCameraPos"),
                aparat = N("_Aparat"), ruch = N("_Ruch"), poprzedniVP = N("_PoprzedniVP"), ruchRoslin = N("_RuchRoslin"), ruchBliski = N("_RuchBliski");
            public static readonly int[] p = { N("_P0"), N("_P1"), N("_P2"), N("_P3"), N("_P4") };
        }
        enum P { Mgla, Sasiedztwo, TAA, Pomiar, Adaptacja, DoPoswiaty, Rozmycie, Wynik, Skladanie, Naswietlenie, Optyka, Kodek, Snop, SnopAuta }

        /// <summary>Tyle do kolejki materiału dodaje roślina na wietrze (Import): bryły 2010, karty z alfą 2460</summary>
        public const int WIATR = 10;
        const int STOPNI = 5, POMIAR = 256;
        static readonly int[] JADRA = { 6, 10, 14, 18, 22 };
        // Zieleń i błękit kolejnych, coraz szerszych stopni poświaty: im dalej od okna, tym cieplej (halacja)
        static readonly Vector2[] POSWIATA = { new(1, 1), new(0.98f, 0.94f), new(0.94f, 0.85f), new(0.90f, 0.77f), new(0.87f, 0.71f) };
        static readonly float[] WAGI_POSWIATY = { 1.0f, 0.8f, 0.6f, 0.4f, 0.2f };
        const float PROMIEN_POSWIATY = 0.2f;

        readonly Material obraz, niebo;
        readonly RenderTexture szumChmur;
        readonly Vector4[][] pary = new Vector4[STOPNI][];
        readonly float[] srodki = new float[STOPNI];
        readonly Dictionary<Camera, Stan> stany = new();

        /// <summary>Tekstury i historia jednej kamery</summary>
        class Stan
        {
            public int w, h, kw, kh, klatka;
            public RenderTexture kolor, glebia, mgla, pomiar, srednia, sigma, kadr, ruch, ruchBliski;
            public readonly RenderTexture[] historia = new RenderTexture[2], wagi = new RenderTexture[2], adaptacja = new RenderTexture[2], a = new RenderTexture[STOPNI], b = new RenderTexture[STOPNI];
            public Matrix4x4 poprzedni;
            public bool nowy = true;

            static RenderTexture T(int w, int h, GraphicsFormat f, FilterMode filtr = FilterMode.Bilinear, bool mip = false)
            {
                var t = new RenderTexture(new RenderTextureDescriptor(Mathf.Max(1, w), Mathf.Max(1, h), f, GraphicsFormat.None, mip ? Texture.GenerateAllMips : 1) { useMipMap = mip, autoGenerateMips = false }) { filterMode = filtr, wrapMode = TextureWrapMode.Clamp, hideFlags = HideFlags.HideAndDontSave };
                t.Create();
                return t;
            }

            public void Rozmiar(int w, int h, float skala)
            {
                int kw = Mathf.Max(1, Mathf.RoundToInt(w * skala)), kh = Mathf.Max(1, Mathf.RoundToInt(h * skala));
                if (this.w == w && this.h == h && this.kw == kw && this.kh == kh && kolor) return;
                // Historia TAA i ekspozycja są w rozmiarze wyniku: zmiana samej skali (Plynnosc.cs) ich nie rusza, więc nie widać jej na ekranie
                bool wynik = this.w != w || this.h != h || !kolor;
                if (wynik) Zwolnij(); else ZwolnijScene();
                (this.w, this.h, this.kw, this.kh) = (w, h, kw, kh);
                const GraphicsFormat F = GraphicsFormat.R16G16B16A16_SFloat, M = GraphicsFormat.B10G11R11_UFloatPack32;
                kolor = T(kw, kh, F, FilterMode.Point);
                mgla = T(kw, kh, F, FilterMode.Point);
                srednia = T(kw, kh, F, FilterMode.Point);
                sigma = T(kw, kh, M, FilterMode.Point);
                ruch = T(kw, kh, GraphicsFormat.R16G16_SFloat, FilterMode.Point);
                ruchBliski = T(kw, kh, GraphicsFormat.R16G16_SFloat, FilterMode.Point);
                glebia = new RenderTexture(new RenderTextureDescriptor(kw, kh, GraphicsFormat.None, GraphicsFormat.D32_SFloat)) { hideFlags = HideFlags.HideAndDontSave };
                glebia.Create();
                for (int i = 0, x = Mathf.RoundToInt(kw / 2f), y = Mathf.RoundToInt(kh / 2f); i < STOPNI; i++, x = Mathf.RoundToInt(x / 2f), y = Mathf.RoundToInt(y / 2f)) { a[i] = T(x, y, M); b[i] = T(x, y, M); }
                if (!wynik) return;
                pomiar = T(POMIAR, POMIAR, GraphicsFormat.R16G16_SFloat, FilterMode.Bilinear, true);
                for (int i = 0; i < 2; i++) { historia[i] = T(w, h, M); wagi[i] = T(w, h, GraphicsFormat.R8_UNorm); adaptacja[i] = T(1, 1, GraphicsFormat.R32_SFloat, FilterMode.Point); }
                nowy = true;
            }

            /// <summary>Kadr aparatu z 2013 roku, w gamma sRGB; mipmapa 3 to średnie bloków 8×8</summary>
            public RenderTexture Kadr() => kadr ? kadr : kadr = T(kw, kh, GraphicsFormat.R8G8B8A8_UNorm, FilterMode.Trilinear, true);

            public void Zwolnij()
            {
                ZwolnijScene();
                Usun(pomiar);
                foreach (var l in new[] { historia, wagi, adaptacja }) foreach (var t in l) Usun(t);
            }

            void ZwolnijScene()
            {
                foreach (var t in new[] { kolor, glebia, mgla, srednia, sigma, kadr, ruch, ruchBliski }) Usun(t);
                foreach (var l in new[] { a, b }) foreach (var t in l) Usun(t);
            }
            static void Usun(RenderTexture t) { if (t) { t.Release(); CoreDestroy(t); } }
        }
        static void CoreDestroy(Object o) { if (Application.isPlaying) Object.Destroy(o); else Object.DestroyImmediate(o); }

        public Potok(PotokAsset asset)
        {
            GraphicsSettings.useScriptableRenderPipelineBatching = true;
            obraz = new Material(asset.obraz) { hideFlags = HideFlags.HideAndDontSave };
            niebo = new Material(asset.niebo) { hideFlags = HideFlags.HideAndDontSave };
            // Szum chmur nie zależy od stanu nieba, a w każdej klatce kosztował 0,6 ms w 2880×1920
            szumChmur = new RenderTexture(new RenderTextureDescriptor(2048, 2048, GraphicsFormat.R16_UNorm, GraphicsFormat.None)) { wrapMode = TextureWrapMode.Clamp, hideFlags = HideFlags.HideAndDontSave };
            for (int s = 0; s < STOPNI; s++)
            {
                // Pary sąsiednich próbek Gaussa łączone filtrem dwuliniowym, wagi jak w UnrealBloomPass
                int n = JADRA[s]; float sigma = n / 3f;
                float G(int i) => i < n ? 0.39894f * Mathf.Exp(-0.5f * i * i / (sigma * sigma)) / sigma : 0;
                srodki[s] = G(0);
                pary[s] = new Vector4[11];
                for (int i = 1, k = 0; i < n; i += 2, k++) { float w = G(i) + G(i + 1); pary[s][k] = new Vector4((i * G(i) + (i + 1) * G(i + 1)) / w, w); }
            }
        }

        protected override void Dispose(bool disposing)
        {
            foreach (var s in stany.Values) s.Zwolnij();
            stany.Clear();
            CoreDestroy(obraz);
            CoreDestroy(niebo);
            szumChmur.Release();
            CoreDestroy(szumChmur);
            base.Dispose(disposing);
        }

        protected override void Render(ScriptableRenderContext ctx, List<Camera> kamery)
        {
            foreach (var k in kamery)
            {
                BeginCameraRendering(ctx, k);
                Rysuj(ctx, k);
                EndCameraRendering(ctx, k);
            }
        }

        /// <summary>Zmierzona jasność sceny (adaptacja), do diagnostyki</summary>
        public static float Jasnosc(Camera k)
        {
            var r = AsyncGPUReadback.Request(((Potok)RenderPipelineManager.currentPipeline).stany[k].adaptacja[0]);
            r.WaitForCompletion();
            return r.GetData<float>()[0];
        }

        static float Halton(int i, int b) { float f = 1, r = 0; for (; i > 0; i /= b) { f /= b; r += f * (i % b); } return r; }

        void Rysuj(ScriptableRenderContext ctx, Camera kam)
        {
#if UNITY_EDITOR
            if (kam.cameraType == CameraType.SceneView) ScriptableRenderContext.EmitWorldGeometryForSceneView(kam);
#endif
            if (!kam.TryGetCullingParameters(out var cp)) return;
            var widoczne = ctx.Cull(ref cp);
            if (!stany.TryGetValue(kam, out var s)) stany[kam] = s = new Stan();
            int w = kam.pixelWidth, h = kam.pixelHeight;
            s.Rozmiar(w, h, Obraz.Skala(w, h));
            bool ciecie = s.nowy || Obraz.ciecie, odNowa = ciecie || Obraz.odNowa;
            Obraz.ciecie = Obraz.odNowa = false;

            // Drganie kadru: im mniejsza klatka, tym więcej różnych przesunięć potrzeba, żeby trafić w każdy piksel wyniku
            Matrix4x4 widok = kam.worldToCameraMatrix, rzut = kam.projectionMatrix, drgajacy = rzut;
            int ile = Mathf.Min(64, Mathf.CeilToInt(16 * Mathf.Pow((float)w / s.kw, 2)));
            var drganie = new Vector2(Halton(s.klatka % ile + 1, 2) - 0.5f, Halton(s.klatka % ile + 1, 3) - 0.5f);
            drgajacy.m02 += 2 * drganie.x / s.kw;
            drgajacy.m12 += 2 * drganie.y / s.kh;
            Matrix4x4 vp = GL.GetGPUProjectionMatrix(rzut, false) * widok, odwrotna = vp.inverse;

            ctx.SetupCameraProperties(kam);
            var cmd = CommandBufferPool.Get("Domaniewice");
            if (s.nowy) foreach (var a in s.adaptacja) { cmd.SetRenderTarget(a); cmd.ClearRenderTarget(false, true, new Color(0.15f, 0, 0)); } // TAA skaluje jasność adaptacją już w pierwszej klatce
            s.nowy = false;
            cmd.SetGlobalVector(Id.rozmiar, new Vector2(w, h));
            cmd.SetGlobalVector(Id.rozmiarK, new Vector2(s.kw, s.kh));
            Latarka.w?.Oswietl(ctx, cmd);
            Reflektory.w?.Rysuj(ctx, cmd, kam, KOLOR, (c, v, r) =>
            {
                c.SetGlobalMatrix(Id.kierunekNieba, (GL.GetGPUProjectionMatrix(r, false) * BezPrzesuniecia(v)).inverse);
                c.DrawProcedural(Matrix4x4.identity, niebo, 0, MeshTopology.Triangles, 3);
            });
            if (Lustro.w) Lustro.w.Odbij(ctx, cmd, kam, s.kh, KOLOR);
            cmd.SetGlobalFloat(Id.mipBias, Mathf.Log((float)s.kw / w, 2));
            cmd.SetGlobalVector(Id.kamera, kam.transform.position);

            kam.depthTextureMode = DepthTextureMode.MotionVectors; // Unity pamięta poprzednie położenia ruchomych obiektów (Shadery/Ruchome)
            cmd.SetGlobalFloat(Id.jaskrawosc, Obraz.jaskrawosc);
            RendererList Lista(ShaderTagId tag, RenderQueueRange zakres, SortingCriteria kolejnosc, PerObjectData dane = PerObjectData.None) => ctx.CreateRendererList(new RendererListDesc(tag, widoczne, kam) { renderQueueRange = zakres, sortingCriteria = kolejnosc, rendererConfiguration = dane });

            if (!szumChmur.IsCreated())
            {
                szumChmur.Create();
                cmd.SetRenderTarget(szumChmur);
                cmd.DrawProcedural(Matrix4x4.identity, niebo, 1, MeshTopology.Triangles, 3);
                cmd.SetGlobalTexture(Id.chmury, szumChmur);
            }

            cmd.BeginSample("Scena");
            cmd.SetRenderTarget(s.kolor, RenderBufferLoadAction.DontCare, RenderBufferStoreAction.Store, s.glebia, RenderBufferLoadAction.DontCare, RenderBufferStoreAction.Store);
            cmd.SetViewProjectionMatrices(widok, drgajacy);
            cmd.ClearRenderTarget(RTClearFlags.All, Color.clear, 1, 0);
            // Pełne bryły, głębia kart z alfą (mają to przejście tylko one), kolor kart: każdy piksel liścia cieniowany raz.
            // Rośliny na wietrze osobno, bo piszą też wektory ruchu; reszta stoi, więc ma tam zero
            const int BRYLY = 2000, KARTY = 2450, KONIEC = 2500;
            cmd.DrawRendererList(Lista(KOLOR, new RenderQueueRange(0, BRYLY + WIATR - 1), SortingCriteria.CommonOpaque));
            cmd.DrawRendererList(Lista(GLEBIA, new RenderQueueRange(KARTY, KARTY + WIATR - 1), SortingCriteria.CommonOpaque));
            cmd.DrawRendererList(Lista(KOLOR, new RenderQueueRange(KARTY, KARTY + WIATR - 1), SortingCriteria.CommonOpaque));
            cmd.SetRenderTarget(s.ruch, RenderBufferLoadAction.DontCare, RenderBufferStoreAction.Store);
            cmd.ClearRenderTarget(false, true, Color.clear);
            cmd.SetGlobalMatrix(Id.poprzedniVP, s.poprzedni);
            (dwa[0], dwa[1]) = (s.kolor, s.ruch);
            cmd.SetRenderTarget(dwa, s.glebia);
            cmd.DrawRendererList(Lista(KOLOR, new RenderQueueRange(BRYLY + WIATR, KARTY - 1), SortingCriteria.CommonOpaque, PerObjectData.MotionVectors));
            cmd.DrawRendererList(Lista(GLEBIA, new RenderQueueRange(KARTY + WIATR, KONIEC), SortingCriteria.CommonOpaque));
            cmd.DrawRendererList(Lista(KOLOR, new RenderQueueRange(KARTY + WIATR, KONIEC), SortingCriteria.CommonOpaque));
            cmd.SetRenderTarget(s.kolor, s.glebia);
            cmd.SetGlobalMatrix(Id.kierunekNieba, (GL.GetGPUProjectionMatrix(rzut, false) * BezPrzesuniecia(widok)).inverse);
            cmd.DrawProcedural(Matrix4x4.identity, niebo, 0, MeshTopology.Triangles, 3);
            cmd.DrawRendererList(Lista(KOLOR, RenderQueueRange.transparent, SortingCriteria.CommonTransparent));
            cmd.EndSample("Scena");

            cmd.BeginSample("Obraz");
            cmd.SetGlobalTexture(Id.glebia, s.glebia);
            cmd.SetGlobalFloat(Id.klucz, Obraz.klucz);
            cmd.SetGlobalMatrix(Id.odwrotna, odwrotna);
            cmd.SetGlobalVector(Id.oko, kam.transform.position);
            if (Latarka.w is { swieci: true })
            {
                cmd.SetRenderTarget(s.kolor);
                cmd.DrawProcedural(Matrix4x4.identity, obraz, (int)P.Snop, MeshTopology.Triangles, 3);
            }
            if (Reflektory.w is { swieci: true })
            {
                cmd.SetRenderTarget(s.kolor);
                cmd.DrawProcedural(Matrix4x4.identity, obraz, (int)P.SnopAuta, MeshTopology.Triangles, 3);
            }
            var klatka = s.kolor;
            if (Obraz.mgla.w > 0)
            {
                cmd.SetGlobalVector(Id.mgla, Obraz.mgla);
                Przejscie(cmd, P.Mgla, s.kolor, s.mgla);
                klatka = s.mgla;
            }
            cmd.SetGlobalTexture(Id.adaptacja, s.adaptacja[0]);
            cmd.SetGlobalTexture(Id.historia, s.historia[0]);
            cmd.SetGlobalMatrix(Id.powrot, s.poprzedni * odwrotna);
            cmd.SetGlobalVector(Id.drganie, drganie);
            cmd.SetGlobalFloat(Id.odNowa, odNowa ? 1 : 0);
            cmd.SetGlobalFloat(Id.klatka, s.klatka % 61);
            cmd.SetGlobalTexture(Id.ruchRoslin, s.ruch);
            Przejscie(cmd, P.Sasiedztwo, klatka, s.srednia, s.sigma, s.ruchBliski);
            cmd.SetGlobalTexture(Id.ruchBliski, s.ruchBliski);
            cmd.SetGlobalTexture(Id.srednia, s.srednia);
            cmd.SetGlobalTexture(Id.sigma, s.sigma);
            cmd.SetGlobalTexture(Id.wagi, s.wagi[0]);
            Przejscie(cmd, P.TAA, klatka, s.historia[1], s.wagi[1]);
            (s.wagi[0], s.wagi[1]) = (s.wagi[1], s.wagi[0]);
            (s.historia[0], s.historia[1]) = (s.historia[1], s.historia[0]);
            s.poprzedni = vp;
            var gotowy = s.historia[0];

            Przejscie(cmd, P.Pomiar, gotowy, s.pomiar);
            cmd.GenerateMips(s.pomiar);
            float dt = Mathf.Min(Time.deltaTime, 0.1f) * (Obraz.aparat ? 1.8f : 1), tempo = 1 - Mathf.Exp(-dt * Obraz.tempo), jasno = 1 - Mathf.Exp(-dt * Obraz.tempo * 2); // automat aparatu jest szybszy niż oko
            cmd.SetGlobalVector(Id.tempo, ciecie ? Vector2.one : new Vector2(tempo, jasno));
            Przejscie(cmd, P.Adaptacja, s.pomiar, s.adaptacja[1]);
            (s.adaptacja[0], s.adaptacja[1]) = (s.adaptacja[1], s.adaptacja[0]);
            cmd.SetGlobalTexture(Id.adaptacja, s.adaptacja[0]);

            cmd.SetGlobalFloat(Id.limit, Obraz.limit);
            cmd.SetGlobalFloat(Id.kompensacja, Mathf.Pow(2, Obraz.ev + Obraz.jasnosc + Swiat.OtwartePole(kam.transform.position)));
            cmd.SetGlobalFloat(Id.adapt0, Obraz.adapt);
            cmd.SetGlobalFloat(Id.adaptJasne, Obraz.adaptJasne);
            cmd.SetGlobalFloat(Id.odniesienie, Obraz.odniesienie);
            cmd.SetGlobalFloat(Id.wnetrze, Obraz.aparat ? 0 : Obraz.wnetrze); // aparat przepala okna
            cmd.SetGlobalFloat(Id.noc, Obraz.noc);
            cmd.SetGlobalVector(Id.blysk, Obraz.blysk);
            cmd.SetGlobalFloat(Id.film, Obraz.film);
            cmd.SetGlobalFloat(Id.naEkran, 0);

            Przejscie(cmd, P.DoPoswiaty, klatka, s.b[0]);
            for (int i = 0; i < STOPNI; i++)
            {
                cmd.SetGlobalFloat(Id.srodek, srodki[i]);
                cmd.SetGlobalInt(Id.par, JADRA[i] / 2);
                cmd.SetGlobalVectorArray(Id.pary, pary[i]);
                cmd.SetGlobalVector(Id.kierunek, new Vector2(1f / s.a[i].width, 0));
                Przejscie(cmd, P.Rozmycie, i == 0 ? s.b[0] : s.b[i - 1], s.a[i]);
                cmd.SetGlobalVector(Id.kierunek, new Vector2(0, 1f / s.a[i].height));
                Przejscie(cmd, P.Rozmycie, s.a[i], s.b[i]);
            }
            var stopnie = new Vector4[STOPNI];
            for (int i = 0; i < STOPNI; i++)
            {
                float sila = 3 * Obraz.poswiata * (1 + 0.6f * Obraz.film) * Mathf.Lerp(WAGI_POSWIATY[i], 1.2f - WAGI_POSWIATY[i], PROMIEN_POSWIATY);
                stopnie[i] = sila * new Vector4(1, 1 + (POSWIATA[i].x - 1) * Obraz.film, 1 + (POSWIATA[i].y - 1) * Obraz.film);
                cmd.SetGlobalTexture(Id.p[i], s.b[i]);
            }
            cmd.SetGlobalVectorArray(Id.stopnie, stopnie);
            Przejscie(cmd, P.Skladanie, s.b[0], s.a[0]);

            cmd.SetGlobalTexture(Id.poswiata, s.a[0]);
            var ostatni = P.Wynik;
            if (Obraz.aparat)
            {
                Przejscie(cmd, P.Naswietlenie, gotowy, s.srednia); // sąsiedztwo TAA nie jest już potrzebne
                cmd.SetGlobalVector(Id.aparat, new Vector3(Obraz.aparatObraz.x * s.kh / 1080, Obraz.aparatObraz.y, Obraz.aparatObraz.z));
                cmd.SetGlobalFloat(Id.ruch, Obraz.aparatRuch);
                Przejscie(cmd, P.Optyka, s.srednia, s.Kadr());
                cmd.GenerateMips(gotowy = s.kadr);
                ostatni = P.Kodek;
            }
            cmd.SetGlobalTexture(Id.zrodlo, gotowy);
            bool ekran = kam.targetTexture == null;
            cmd.SetGlobalFloat(Id.naEkran, ekran ? 1 : 0);
            cmd.SetRenderTarget(ekran ? BuiltinRenderTextureType.CameraTarget : new RenderTargetIdentifier(kam.targetTexture), RenderBufferLoadAction.DontCare, RenderBufferStoreAction.Store);
            if (ekran) cmd.SetViewport(kam.pixelRect);
            cmd.DrawProcedural(Matrix4x4.identity, obraz, (int)ostatni, MeshTopology.Triangles, 3);
            cmd.EndSample("Obraz");
            s.klatka++;

            ctx.ExecuteCommandBuffer(cmd);
            CommandBufferPool.Release(cmd);
#if UNITY_EDITOR
            if (UnityEditor.Handles.ShouldRenderGizmos()) { ctx.DrawGizmos(kam, GizmoSubset.PreImageEffects); ctx.DrawGizmos(kam, GizmoSubset.PostImageEffects); }
#endif
            ctx.Submit();
        }

        static Matrix4x4 BezPrzesuniecia(Matrix4x4 v) { v.m03 = v.m13 = v.m23 = 0; return v; }

        readonly RenderTargetIdentifier[] dwa = new RenderTargetIdentifier[2], trzy = new RenderTargetIdentifier[3];

        void Przejscie(CommandBuffer cmd, P p, RenderTexture z, RenderTexture cel, RenderTexture drugi = null, RenderTexture trzeci = null)
        {
            cmd.SetGlobalTexture(Id.zrodlo, z);
            if (trzeci)
            {
                (trzy[0], trzy[1], trzy[2]) = (cel, drugi, trzeci);
                cmd.SetRenderTarget(trzy, trzy[0]);
            }
            else if (drugi)
            {
                (dwa[0], dwa[1]) = (cel, drugi);
                cmd.SetRenderTarget(dwa, dwa[0]);
            }
            else cmd.SetRenderTarget(cel, RenderBufferLoadAction.DontCare, RenderBufferStoreAction.Store);
            cmd.DrawProcedural(Matrix4x4.identity, obraz, (int)p, MeshTopology.Triangles, 3);
        }
    }

    static class CommandBufferPool
    {
        static readonly Stack<CommandBuffer> wolne = new();
        public static CommandBuffer Get(string n) { var c = wolne.Count > 0 ? wolne.Pop() : new CommandBuffer(); c.name = n; return c; }
        public static void Release(CommandBuffer c) { c.Clear(); wolne.Push(c); }
    }
}
