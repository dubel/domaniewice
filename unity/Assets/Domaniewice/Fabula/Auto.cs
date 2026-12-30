using System.Linq;
using UnityEngine;

namespace Domaniewice
{
    /// <summary>Thalia na podwórku: maska na zawiasach i miejsce po cewce zapłonowej. Przód auta to +z</summary>
    public class Auto : MonoBehaviour
    {
        /// <summary>Gniazdo trzeciej cewki, z narzedzia/thalia.py</summary>
        public static readonly Vector3 GNIAZDO = new(0.005f, 0.776f, 1.495f);
        const float KAT = 58, CZAS = 1.4f;
        public Transform maska, nadwozie;
        /// <summary>Przód lewe, przód prawe, tył lewe, tył prawe</summary>
        public Transform[] kola;
        public GameObject podporka, cewka;
        public bool Otwarta { get; private set; }
        float t;
        Vector3 postoj; Quaternion kurs;
        const float KOLO = 0.29f; // promień [m]

        void Awake() { (postoj, kurs) = (transform.position, transform.rotation); }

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
            float cel = Otwarta ? 1 : 0;
            if (t == cel) return;
            t = Mathf.MoveTowards(t, cel, Time.deltaTime / CZAS);
            Ustaw();
        }

        void Ustaw()
        {
            maska.localRotation = Quaternion.Euler(-KAT * Mathf.SmoothStep(0, 1, t), 0, 0);
            podporka.SetActive(t > 0.97f);
        }
    }
}
