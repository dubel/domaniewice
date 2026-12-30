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
