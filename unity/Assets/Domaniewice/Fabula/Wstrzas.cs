using UnityEngine;

namespace Domaniewice
{
    /// <summary>Wstrząsy kamery: uderzenia dokładają się, gasną same, a obraz drży z ich kwadratem. Sama rotacja, żeby oko nie wchodziło w ściany</summary>
    public static class Wstrzas
    {
        const float GASNIE = 1.6f, STOPNIE = 3.2f;
        static float sila, czas;
        public static float Sila => sila;

        /// <summary>Uderzenie 0..1; z daleka słabsze</summary>
        public static void Dodaj(float ile, Vector3? skad = null, float zasieg = 5)
        {
            if (skad is Vector3 s && Camera.main is { } k) ile /= 1 + Mathf.Pow(Vector3.Distance(s, k.transform.position) / zasieg, 2);
            sila = Mathf.Min(1, sila + ile);
        }

        public static void Zeruj() => sila = 0;

        public static Quaternion Obrot(float dt)
        {
            if (sila <= 0) return Quaternion.identity;
            czas += dt;
            sila = Mathf.Max(0, sila - dt * GASNIE * (0.25f + sila));
            float a = sila * sila * STOPNIE * Opcje.Wstrzasy;
            float S(float ziarno) => (Mathf.PerlinNoise(czas * 23, ziarno) - 0.5f) * 2;
            return Quaternion.Euler(a * S(1.3f), a * S(7.7f), a * 1.3f * S(13.1f));
        }
    }
}
