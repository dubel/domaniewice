using UnityEngine;

namespace Domaniewice
{
    /// <summary>Wiatr w drzewach, pnączach i trawie: siła z pogody, wolne podmuchy i fazy fal dla Wiatr.hlsl, razem z poprzednią klatką, z której TAA zna ruch roślin</summary>
    public class Wiatr
    {
        static readonly int SILA = Shader.PropertyToID("_WiatrSila"), FAZA = Shader.PropertyToID("_WiatrFaza"), BYLA = Shader.PropertyToID("_WiatrFazaByla");
        static readonly Vector4 TEMPO = new(0.75f, 1.5f, 3.2f, 7); // rad/s w zwykły dzień: podmuchy, pnie, konary, gałązki

        /// <summary>1 = zwykły dzień; razem z podmuchem</summary>
        public float sila { get; private set; }
        /// <summary>Mnożnik z opcji -wiatr; 0 = bezruch, jak w bake'u</summary>
        public float mnoznik = 1;
        float pogoda = -1, czas;
        Vector4 faza;

        public void Krok(float dt, string jaka)
        {
            float cel = jaka switch { "mgła" => 0.3f, "deszcz" => 1.5f, "burza" => 2.4f, _ => 1 };
            pogoda = pogoda < 0 ? cel : Mathf.Lerp(pogoda, cel, 1 - Mathf.Exp(-dt * 0.8f));
            czas += dt;
            float byla = sila;
            var fazaByla = faza;
            sila = mnoznik * pogoda * (0.85f + 0.25f * Mathf.Sin(czas * 0.31f) + 0.15f * Mathf.Sin(czas * 0.83f + 2));
            for (int i = 0; i < 4; i++) faza[i] = Mathf.Repeat(faza[i] + dt * TEMPO[i] * (0.7f + 0.3f * Mathf.Min(sila, 3)), 2 * Mathf.PI); // silniejszy wiatr, szybszy ruch
            Shader.SetGlobalVector(SILA, new Vector4(sila, byla));
            Shader.SetGlobalVector(FAZA, faza);
            Shader.SetGlobalVector(BYLA, fazaByla);
        }
    }
}
