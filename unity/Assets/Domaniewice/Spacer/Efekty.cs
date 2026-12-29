using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Video;

namespace Domaniewice
{
    /// <summary>
    /// Wszystko, co się w domu i nad nim rusza samo: ogień, lampa naftowa, telewizor, burza, deszcz, wiatr w roślinach, pyłki i kurz. Spis siatek i danych robi Import.
    /// Krok woła Dom, a w trybach narzędzi Wejscie.
    /// </summary>
    [DefaultExecutionOrder(-50)] // Dom w Awake już z tego korzysta
    public class Efekty : MonoBehaviour
    {
        public Swiatlo swiatlo;
        public Skrzydla skrzydla;
        public Dzwiek dzwiek;
        public Camera kamera;
        public Shader shaderOgnia, shaderDrobin;
        public Ogien.Palenisko palenisko;
        public MeshRenderer klosz, ekran; // lampy naftowej, telewizora
        public Vector3 kierunekEkranu;
        public VideoClip[] programy;
        public AudioClip[] glosy;
        public Wiatr.Sprezyna[] sprezyny; // pnie, konary, gałęzie, pnącza

        public Ogien ogien { get; private set; }
        public LampaNaftowa nafta { get; private set; }
        public Telewizor tv { get; private set; }
        public Burza burza { get; private set; }
        public Drobiny drobiny { get; private set; }
        public readonly Kamera2013 aparat = new();
        public Wiatr wiatr { get; private set; }
        public Latarka latarka { get; private set; }

        public static readonly Bounds WSZEDZIE = new(Vector3.zero, Vector3.one * 2000);

        /// <summary>Punkt albo kierunek między układem Unity a three (w obie strony)</summary>
        public static Vector3 Three(Vector3 v) => new(v.x, v.y, -v.z);
        /// <summary>smoothstep z GLSL</summary>
        public static float Prog(float a, float b, float x) => Mathf.SmoothStep(0, 1, (x - a) / (b - a));

        /// <summary>Osobny czworokąt na każde miejsce (osie three): POSITION = miejsce, uv = róg w prostokącie, uv1 = dane</summary>
        public static Mesh Karty((Vector3 miejsce, Vector4 dane)[] l, Rect rog, Bounds granice)
        {
            var m = new Mesh { name = "karty", indexFormat = IndexFormat.UInt32 };
            m.SetVertices(l.SelectMany(x => Enumerable.Repeat(x.miejsce, 4)).ToArray());
            m.SetUVs(0, l.SelectMany(_ => new[] { rog.min, new Vector2(rog.xMax, rog.yMin), rog.max, new Vector2(rog.xMin, rog.yMax) }).ToArray());
            m.SetUVs(1, l.SelectMany(x => Enumerable.Repeat(x.dane, 4)).ToArray());
            m.SetIndices(Enumerable.Range(0, l.Length).SelectMany(i => new[] { i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3 }).ToArray(), MeshTopology.Triangles, 0, false);
            m.bounds = granice;
            return m;
        }

        public static MeshRenderer Obiekt(Transform rodzic, string nazwa, Mesh siatka, Shader shader, string odmiana, int kolejka)
        {
            var g = new GameObject(nazwa);
            g.transform.SetParent(rodzic, false);
            g.AddComponent<MeshFilter>().sharedMesh = siatka;
            var r = g.AddComponent<MeshRenderer>();
            r.sharedMaterial = new Material(shader) { name = nazwa, renderQueue = kolejka };
            r.sharedMaterial.EnableKeyword(odmiana);
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.lightProbeUsage = LightProbeUsage.Off;
            r.reflectionProbeUsage = ReflectionProbeUsage.Off;
            r.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
            r.allowOcclusionWhenDynamic = false;
            return r;
        }

        void Awake()
        {
            var t = transform;
            wiatr = new Wiatr(sprezyny);
            latarka = new Latarka(t);
            ogien = new Ogien(t, shaderOgnia, skrzydla.Wez("palenisko"), palenisko);
            nafta = new LampaNaftowa(t, shaderOgnia, klosz);
            tv = new Telewizor(t, ekran, kierunekEkranu, programy, glosy, dzwiek);
            burza = new Burza(t, shaderDrobin, dzwiek, kamera.transform);
            drobiny = new Drobiny(t, shaderDrobin, Dom.OKNA.Select(o => skrzydla.Wez(o).pudlo).Zip(new[] { 1, 2, 3 }, (b, i) => { b.Encapsulate(skrzydla.Wez($"okno_W{i}_p").pudlo); return b; }).ToArray());
            swiatlo.poZmianie += PoZmianie;
            PoZmianie();
        }

        void OnDestroy() { swiatlo.poZmianie -= PoZmianie; wiatr.Dispose(); latarka.Dispose(); }

        void PoZmianie()
        {
            drobiny.Ustaw(swiatlo);
            burza.Ustaw(swiatlo.pogoda == "burza", Mathf.Max(1e-4f, Vector3.Dot(swiatlo.horyzont, new Vector3(0.2126f, 0.7152f, 0.0722f))), Obraz.mgla.w);
        }

        /// <summary>Obraz surowy albo filmowy; w surowym nie ma też kurzu</summary>
        public void Film(bool wl) { Obraz.film = wl ? 1 : 0; drobiny.Ustaw(swiatlo); }

        /// <summary>Izba ma własne światło: żarówkę, ogień albo telewizor; oko widzi wtedy barwy</summary>
        public bool Jasna(string izba) => izba != null && (swiatlo.lampy.Contains(izba) || (izba == "kuchnia" ? ogien.moc > 0.5f || nafta.moc > 0.5f : tv.wl));

        public void Krok(float dt)
        {
            var p = kamera.transform.position;
            string izba = Wejscie.Izba(p);
            bool Ciemno(string n) => swiatlo.pora == "noc" && !swiatlo.lampy.Contains(n);
            float Pan(Vector3 c) => dzwiek.dom.Pan(c);
            wiatr.Krok(dt, swiatlo.pogoda);
            latarka.Krok(dt, kamera.transform, swiatlo.pogoda);
            drobiny.Krok(dt);
            nafta.Krok(dt, Ciemno("kuchnia"));
            ogien.Krok(dt, Ciemno("kuchnia"));
            dzwiek.Ogien(ogien.moc, Vector3.Distance(p, ogien.Miejsce) * (izba == "kuchnia" ? 1 : 2.5f), Pan(ogien.Miejsce)); // zza ściany ciszej
            tv.Krok(dt, Ciemno("pokoj"), Vector3.Distance(p, tv.miejsce) * (izba == "pokoj" ? 1 : 2.2f), Pan(tv.miejsce));
            burza.Krok(dt, Jasna(izba));
            aparat.Krok(dt, kamera, Obraz.wnetrze, izba != null && swiatlo.lampy.Contains(izba));
        }

        public void PrzelaczLatarke()
        {
            latarka.wl = !latarka.wl;
            dzwiek.Graj("pstryk", 0.3f, latarka.wl ? 1.5f : 1.38f, pan: 0.25f); // mały przycisk w prawej ręce
        }

        /// <summary>Lampa naftowa z zapałką i dźwiękiem</summary>
        public void PrzelaczNafte()
        {
            nafta.Przelacz();
            dzwiek.LampaNaftowa(nafta.wl, dzwiek.dom.Pan(nafta.miejsce));
        }
    }
}
