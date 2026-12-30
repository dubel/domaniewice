using System.Collections.Generic;
using UnityEngine;

namespace Domaniewice
{
    /// <summary>
    /// Trzyma stałe tempo (domyślnie 60 kl./s) i dobiera do niego skalę rysowanej sceny; resztę pikseli składa TAA.
    /// Klatka co drugie albo trzecie odświeżenie na szybkich ekranach jest równa, a bez tego czas skakałby między 8 a 17 ms.
    /// </summary>
    public class Plynnosc : MonoBehaviour
    {
        /// <summary>Sama decyzja, bez Unity, żeby dało się ją sprawdzić na modelu karty</summary>
        public class Dobor
        {
            public const int STOPNI = 16, MIN = 8; // skala w szesnastych: każda zmiana zakłada nowe tekstury, więc nie może być płynna
            const float OKNO = 0.5f, ZAPAS = 0.7f, SPOKOJ = 2, KARA = 30;
            public int stopien;
            float okno, spokoj, czas, suma;
            int sufit = STOPNI; float sufitDo;
            readonly List<float> gpu = new();
            int klatek, spoznionych;

            /// <summary>Kolejna klatka: ile trwała, ile pracowała karta i ile ma trwać [ms]; zwraca, czy zmienić skalę</summary>
            public bool Klatka(float trwala, float praca, float cel)
            {
                czas += trwala / 1000; okno += trwala / 1000; suma += trwala; klatek++;
                if (trwala > cel * 1.25f) spoznionych++;
                if (praca > 0) gpu.Add(praca);
                if (okno < OKNO) return false;
                gpu.Sort();
                float g = gpu.Count > 0 ? gpu[gpu.Count / 2] : 0; int przed = stopien;
                bool gubi = spoznionych > klatek * 0.1f || suma > klatek * cel * 1.05f; // kompozytor potrafi oddawać klatki trochę po czasie, ale równo: żadna nie jest spóźniona, a tempo spada
                // Sam długi czas karty nic nie znaczy: przy małym obciążeniu zwalnia zegar. Scenę zmniejszają dopiero spóźnione klatki, i to spóźnione przez kartę
                if (gubi && g > cel * 0.8f)
                {
                    sufit = stopien - 1; sufitDo = czas + KARA;
                    stopien = Mathf.Max(MIN, Mathf.Min(stopien - 1, Mathf.FloorToInt(stopien * Mathf.Sqrt(cel * 0.85f / g))));
                }
                if (czas > sufitDo) sufit = STOPNI;
                float wyzej = (stopien + 1f) / stopien;
                spokoj = !gubi && g > 0 && stopien < sufit && g * wyzej * wyzej < cel * ZAPAS ? spokoj + okno : 0;
                if (spokoj >= SPOKOJ) { stopien++; spokoj = 0; }
                okno = suma = klatek = spoznionych = 0; gpu.Clear();
                return stopien != przed;
            }
        }

        Dobor dobor;
        Vector2Int okno;
        readonly FrameTiming[] t = new FrameTiming[1];
        readonly bool dziennik = Flagi.Jest("plynnosc"); // -plynnosc: co 5 s wpis do dziennika playera
        readonly List<float> trwa = new(), praca = new();
        float doWpisu = 5;
        float pomin = 3; // pierwsze sekundy to wczytywanie i pierwsze użycie shaderów

        void Update()
        {
            float hz = (float)Screen.currentResolution.refreshRateRatio.value;
            if (!(hz > 20)) hz = 60;
            int co = Mathf.Clamp(Mathf.RoundToInt(hz / Flagi.Liczba("fps", 60)), 1, 4);
            QualitySettings.vSyncCount = co;
            if (okno != new Vector2Int(Screen.width, Screen.height)) // inny rozmiar okna to inna praca karty: od nowa ze skali domyślnej
            {
                okno = new Vector2Int(Screen.width, Screen.height);
                Obraz.skala = 0;
                dobor = new Dobor { stopien = Mathf.Clamp(Mathf.RoundToInt(Obraz.Skala(okno.x, okno.y) * Dobor.STOPNI), Dobor.MIN, Dobor.STOPNI) };
                pomin = Mathf.Max(pomin, 0.5f);
            }
            if (Opcje.Skala > 0) { Obraz.skala = Opcje.Skala / 100f; pomin = 0.5f; return; }
            FrameTimingManager.CaptureFrameTimings();
            if ((pomin -= Time.unscaledDeltaTime) > 0 || !Application.isFocused) return;
            float gpu = FrameTimingManager.GetLatestTimings(1, t) > 0 ? (float)t[0].gpuFrameTime : 0;
            if (Obraz.skala == 0 || dobor.Klatka(Time.unscaledDeltaTime * 1000, gpu, 1000 * co / hz)) Obraz.skala = (float)dobor.stopien / Dobor.STOPNI;
            if (!dziennik) return;
            if (gpu > 0) praca.Add(gpu);
            trwa.Add(Time.unscaledDeltaTime * 1000);
            if ((doWpisu -= Time.unscaledDeltaTime) > 0) return;
            trwa.Sort(); praca.Sort();
            Debug.Log(System.FormattableString.Invariant($"[dom] płynność: {trwa.Count / 5f:F1} kl./s, najdłuższa {trwa[^1]:F1} ms, karta {(praca.Count > 0 ? praca[praca.Count / 2] : 0):F1} ms, skala {Obraz.skala:F3} z {Screen.width}×{Screen.height}, co {co}. odświeżenie {hz:F0} Hz"));
            trwa.Clear(); praca.Clear(); doWpisu = 5;
        }
    }
}
