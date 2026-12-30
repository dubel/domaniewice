using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Domaniewice
{
    /// <summary>Thalia na podwórku: maska i klapa bagażnika na zawiasach, światła, miejsce po cewce zapłonowej. Przód auta to +z</summary>
    public class Auto : MonoBehaviour
    {
        /// <summary>Gniazdo trzeciej cewki, z narzedzia/thalia.py</summary>
        public static readonly Vector3 GNIAZDO = new(0.005f, 0.776f, 1.495f);
        const float KAT = 58, CZAS = 1.4f, KAT_KLAPY = 76;
        public enum Swiatla { Zgaszone, Mijania, Drogowe }
        public Transform maska, klapa, nadwozie;
        public Dom dom;
        public Spacer spacer;
        /// <summary>Przód lewe, przód prawe, tył lewe, tył prawe</summary>
        public Transform[] kola;
        public GameObject podporka, cewka, linka, kanister, karton; // trzy ostatnie leżą w bagażniku
        public bool Otwarta { get; private set; }
        public bool Bagaznik { get; private set; }
        public Swiatla swiatla { get; private set; }
        /// <summary>Naciśnięty hamulec (czołówka i odjazd)</summary>
        [System.NonSerialized] public bool hamuje;
        /// <summary>Ile prądu daje akumulator, 0..1; poza fabułą zawsze pełny</summary>
        [System.NonSerialized] public float prad = 1;
        /// <summary>To, co przy aucie robi E poza fabułą i w niej: światła, bagażnik; maska tylko poza nią, bo w fabule pod maską jest robota</summary>
        public readonly List<Celownik.Rzecz> rzeczy = new();
        public Reflektory reflektory { get; private set; }
        float t, tk, zarzenie;
        // Żarniki i klosze: materiał ze sceny, jego własna kopia na czas gry i to, jak mocno świeci pełną mocą
        readonly List<(Material m, Vector3 barwa, char co)> lampy = new();
        Vector3 postoj; Quaternion kurs;
        const float KOLO = 0.29f; // promień [m]

        void Awake()
        {
            (postoj, kurs) = (transform.position, transform.rotation);
            var kopie = new Dictionary<Material, Material>();
            foreach (var r in nadwozie.GetComponentsInChildren<MeshRenderer>(true))
            {
                var (barwa, co) = r.sharedMaterial.name switch
                {
                    "lampa_przod" => (new Vector3(1, 0.86f, 0.66f) * 110, 'p'), "klosz" => (new Vector3(1, 0.86f, 0.66f) * 2.2f, 'p'),
                    "lampa_tyl" => (new Vector3(1, 0.030f, 0.015f) * 0.8f, 't'), "lampa_stop" => (new Vector3(1, 0.045f, 0.02f) * 11, 's'), _ => (Vector3.zero, ' '),
                };
                if (co == ' ') continue;
                if (!kopie.TryGetValue(r.sharedMaterial, out var m)) { kopie[r.sharedMaterial] = m = new Material(r.sharedMaterial); lampy.Add((m, barwa, co)); }
                r.sharedMaterial = m;
            }
            reflektory = new Reflektory(transform, new Vector3(-0.60f, 0.69f, 1.83f), new Vector3(0.60f, 0.69f, 1.83f), new Vector3(0, 0.69f, 2.16f), new Vector3(0, 0.80f, -2.14f));
            dom.swiatlo.poZmianie += reflektory.OdNowa;

            Bounds B(Vector3 s, Vector3 w) { var b = new Bounds(transform.TransformPoint(s), Vector3.zero); for (int i = 0; i < 8; i++) b.Encapsulate(transform.TransformPoint(s + Vector3.Scale(w / 2, new Vector3(i % 2 * 2 - 1, i / 2 % 2 * 2 - 1, i / 4 * 2 - 1)))); return b; }
            Celownik.Rzecz R(Vector3 s, Vector3 w, System.Func<string> opis, System.Action uzyj) { var r = new Celownik.Rzecz { pudlo = B(s, w), opis = opis, uzyj = uzyj }; rzeczy.Add(r); return r; }
            string Opis() => swiatla switch { Swiatla.Zgaszone => "włącz światła  (H)", Swiatla.Mijania => "włącz długie  (H)", _ => "zgaś światła  (H)" };
            foreach (int x in new[] { -1, 1 }) R(new Vector3(0.62f * x, 0.70f, 1.86f), new Vector3(0.36f, 0.24f, 0.3f), Opis, Przelacz);
            R(new Vector3(0, 0.85f, -1.95f), new Vector3(1.2f, 0.4f, 0.4f), () => Bagaznik ? "zamknij bagażnik" : "otwórz bagażnik", () => Klapa(!Bagaznik));
            R(new Vector3(0, 0.85f, 1.45f), new Vector3(0.9f, 0.3f, 0.7f), () => spacer.fabula ? null : Otwarta ? "zamknij maskę" : "otwórz maskę", () => { Maska(!Otwarta); dom.dzwiek.Odtworz(Otwarta ? "maska_otwarcie" : "maska_zamkniecie", Silnik, 1); });
        }

        void Start() { dom.auto = this; dom.celownik.rzeczy.AddRange(rzeczy); }

        void OnDestroy()
        {
            dom.swiatlo.poZmianie -= reflektory.OdNowa;
            reflektory.Dispose();
            foreach (var (m, _, _) in lampy) Destroy(m);
        }

        /// <summary>Gracz stoi dość blisko, żeby sięgnąć do przełącznika</summary>
        public bool Obok(Vector3 p) => Mathf.Abs(transform.InverseTransformPoint(p).x) < 2.6f && Mathf.Abs(transform.InverseTransformPoint(p).z) < 4;

        /// <summary>Zgaszone, mijania, drogowe i od nowa</summary>
        public void Przelacz()
        {
            Swiec((Swiatla)(((int)swiatla + 1) % 3));
            dom.dzwiek.Odtworz("przelacznik_auta", Kierowca, 0.8f, swiatla == Swiatla.Zgaszone ? 0.92f : 1, 3);
        }
        public void Swiec(Swiatla s, bool natychmiast = false) { swiatla = s; if (natychmiast) zarzenie = s == Swiatla.Zgaszone ? 0 : 1; }

        public void Klapa(bool otwarta, bool natychmiast = false)
        {
            if (Bagaznik != otwarta && !natychmiast) dom.dzwiek.Odtworz(otwarta ? "bagaznik_otwarcie" : "bagaznik_zamkniecie", Tyl, 1);
            Bagaznik = otwarta;
            if (natychmiast) { tk = otwarta ? 1 : 0; Ustaw(); }
        }
        public Vector3 Tyl => transform.TransformPoint(new Vector3(0, 0.8f, -1.9f));

        /// <summary>Światła i zawiasy jak po przyjeździe: wszystko zgaszone i zamknięte</summary>
        public void Zeruj() { Maska(false, true); Klapa(false, true); Swiec(Swiatla.Zgaszone, true); (hamuje, prad) = (false, 1); }

        /// <summary>Jazda w intrze: miejsce na drodze, udział pozy z postoju, przebyta droga, skręt kół [°], prędkość [m/s] i szarpanie chorego silnika</summary>
        public void Jedz(Vector3 p, Quaternion q, float parkuje, float droga, float skret, float v, float szarpie)
        {
            transform.SetPositionAndRotation(Vector3.Lerp(p, postoj, parkuje), Quaternion.Slerp(q, kurs, parkuje));
            float obrot = droga / KOLO * Mathf.Rad2Deg % 360, s = Mathf.Clamp01(v / 11);
            for (int i = 0; i < 4; i++) kola[i].localRotation = Quaternion.Euler(0, i < 2 ? Mathf.Clamp(skret, -28, 28) * (1 - parkuje) : 0, 0) * Quaternion.Euler(obrot, 0, 0);
            // Nadwozie na resorach: nierówności asfaltu, a przy awarii szarpnięcia
            float w = Mathf.PerlinNoise(droga * 0.35f, 0.5f) - 0.5f, d = Mathf.PerlinNoise(droga * 0.21f, 7.5f) - 0.5f, sz = szarpie * Mathf.Clamp01(v) * (Mathf.PerlinNoise(Time.time * 9, 3) - 0.5f);
            nadwozie.localPosition = new Vector3(0, 0.035f * w * s, 0);
            nadwozie.localRotation = Quaternion.Euler(1.1f * d * s + 1.4f * sz, 0, 1.3f * w * s);
        }
        /// <summary>Auto stoi pod domem, jakby nigdy nie jechało</summary>
        public void Zaparkuj()
        {
            transform.SetPositionAndRotation(postoj, kurs);
            nadwozie.SetLocalPositionAndRotation(Vector3.zero, Quaternion.identity);
            foreach (var k in kola) k.localRotation = Quaternion.identity;
            Kolizje(true);
        }
        public void Kolizje(bool wl) { foreach (var c in GetComponents<BoxCollider>()) c.enabled = wl; Physics.SyncTransforms(); }

        public void Maska(bool otwarta, bool natychmiast = false) { Otwarta = otwarta; if (natychmiast) { t = otwarta ? 1 : 0; Ustaw(); } }
        public Vector3 Silnik => transform.TransformPoint(new Vector3(0, 0.85f, 1.75f));
        public Vector3 Kierowca => transform.TransformPoint(new Vector3(-0.85f, 0.95f, 0.25f));

        void Update()
        {
            // Włókno rozgrzewa się i stygnie; słaby akumulator żółknie i miga
            zarzenie = Mathf.MoveTowards(zarzenie, swiatla == Swiatla.Zgaszone ? 0 : 1, Time.deltaTime / 0.12f);
            float slaby = Mathf.Clamp01(prad / 0.25f), migot = slaby < 1 ? 0.75f + 0.25f * Mathf.PerlinNoise(Time.time * 11, 5) : 1, moc = zarzenie * slaby * slaby * migot;
            (reflektory.przod, reflektory.tyl) = (moc, moc);
            reflektory.dlugie = Mathf.MoveTowards(reflektory.dlugie, swiatla == Swiatla.Drogowe ? 1 : 0, Time.deltaTime / 0.1f);
            reflektory.stop = Mathf.MoveTowards(reflektory.stop, hamuje ? 1 : 0, Time.deltaTime / 0.08f);
            foreach (var (m, barwa, co) in lampy) m.SetVector(SWIECENIE, barwa * (co == 'p' ? moc * (1 + 0.5f * reflektory.dlugie) : co == 't' ? moc + 1.5f * reflektory.stop : reflektory.stop + 0.03f * moc));
            reflektory.Krok(dom.swiatlo.pogoda);

            float cel = Otwarta ? 1 : 0, celKlapy = Bagaznik ? 1 : 0;
            if (t == cel && tk == celKlapy) return;
            t = Mathf.MoveTowards(t, cel, Time.deltaTime / CZAS);
            tk = Mathf.MoveTowards(tk, celKlapy, Time.deltaTime / (Bagaznik ? 1.1f : 0.6f));
            Ustaw();
        }
        static readonly int SWIECENIE = Shader.PropertyToID("_Swiecenie");

        void Ustaw()
        {
            maska.localRotation = Quaternion.Euler(-KAT * Mathf.SmoothStep(0, 1, t), 0, 0);
            klapa.localRotation = Quaternion.Euler(KAT_KLAPY * Mathf.SmoothStep(0, 1, tk), 0, 0);
            podporka.SetActive(t > 0.97f);
        }
    }
}
