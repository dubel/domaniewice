using UnityEngine;
using UnityEngine.Rendering;

namespace Domaniewice
{
    /// <summary>
    /// Własny potok renderowania zamiast URP: całe światło jest wypalone, jest jeden shader powierzchni i jedna obróbka obrazu,
    /// więc klatka to kolor, niebo, przezroczyste i kilka przejść pełnoekranowych.
    /// Przejście samej głębi mają tylko karty z alfą; dla całej sceny kosztowało na Radeonie 860M 0,2–0,9 ms i nic nie dawało, także w izbach (docs/MIGRACJA.md).
    /// </summary>
    public class PotokAsset : RenderPipelineAsset<Potok>
    {
        public Shader obraz, niebo;
        public override string renderPipelineShaderTag => "Domaniewice";
        protected override RenderPipeline CreatePipeline() => new Potok(this);
    }

    /// <summary>Ekspozycja i nastrój obrazu; wartości jak w web/main.js i web/post.js</summary>
    public static class Obraz
    {
        public static float ev = -0.15f, klucz = 0.24f, limit = 64, adapt = 1.08f, adaptJasne = 1.08f, odniesienie = 0.35f, tempo = 1.5f, poswiata = 0.012f;
        public static float wnetrze, noc, film = 1;
        public static Vector4 mgla; // kolor, gęstość
        public static Vector3 blysk;
        /// <summary>Jasność z opcji gracza [EV]</summary>
        public static float jasnosc;
        /// <summary>Obraz jak z nagrań z 2013 roku; stan automatyki aparatu liczy Kamera2013</summary>
        /// <summary>Jasność rzeczy, które świecą same (żar, ogień rozdarcia), wobec światła w scenie</summary>
        public static float jaskrawosc = 1;
        public static bool aparat;
        public static Vector3 aparatObraz = new(0, 1, 1); // rozmycie w pikselach przy 1080 wierszach, wzmocnienie R i B
        public static float aparatRuch;
        /// <summary>0 = tyle, ile mieści się w PIKSELE</summary>
        public static float skala;
        public const float PIKSELE = 2.1e6f;
        /// <summary>zacznij historię TAA i ekspozycję od nowa (cięcie kamery)</summary>
        public static bool ciecie = true;
        /// <summary>zacznij od nowa samą historię TAA (zmiana światła)</summary>
        public static bool odNowa;

        public static float Skala(int w, int h) => skala > 0 ? skala : Mathf.Clamp(Mathf.Sqrt(PIKSELE / ((float)w * h)), 0.5f, 1f);
    }
}
