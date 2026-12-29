using UnityEngine;

namespace Domaniewice
{
    /// <summary>
    /// Automatyka aparatu, którym nagrano dom (port web/kamera2013.js): ostrzenie, balans bieli i ruch obrazu dla kodeka. Spóźnia się i przestrzeliwuje jak prawdziwa.
    /// Obraz robią przejścia 9–11 w Obraz.shader.
    /// </summary>
    public class Kamera2013
    {
        float cel = 0.5f, predkosc, czeka, czas, odleglosc = 3, pomiarOd;
        Vector3 miejsce; Quaternion obrot = Quaternion.identity;
        bool ciecie = true;
        /// <summary>Dioptrie: 1 / odległość [m]; dokąd jest i dokąd powinno być ustawione</summary>
        public float ostrosc { get; private set; } = 0.5f;
        public float powinno { get; private set; } = 0.5f;

        public void Przelacz(bool wl) { Obraz.aparat = wl; ciecie = true; }

        public void Krok(float dt, Camera k, float wnetrze, bool zarowka)
        {
            if (!Obraz.aparat) return;
            bool c = ciecie || Obraz.ciecie; // nowe ujęcie: automatyka od razu na miejscu
            ciecie = false;
            czas += dt;
            pomiarOd += dt;
            if (c || pomiarOd > 0.12f)
            {
                pomiarOd = 0;
                odleglosc = Physics.Raycast(k.transform.position, k.transform.forward, out var h, 40, ~(1 << Skrzydla.GRACZ | 1 << Skrzydla.BRYLY)) ? h.distance : 40;
            }
            powinno = 1 / Mathf.Clamp(odleglosc, 0.25f, 40);
            // Ruch obrazu w wysokościach kadru na sekundę: obrót i przesunięcie względem tego, na co patrzy
            float v = c ? 0 : (Quaternion.Angle(k.transform.rotation, obrot) / k.fieldOfView + Vector3.Distance(k.transform.position, miejsce) * powinno) / Mathf.Max(dt, 1e-3f);
            Obraz.aparatRuch = Mathf.Lerp(Obraz.aparatRuch, Mathf.Min(v / 1.2f, 1), c ? 1 : 1 - Mathf.Exp(-dt * 9));
            (miejsce, obrot) = (k.transform.position, k.transform.rotation);
            // Kontrastowy autofokus: zauważa zmianę po ułamku sekundy, jedzie za daleko i wraca
            if (c) { cel = ostrosc = powinno; predkosc = czeka = 0; }
            czeka = Mathf.Abs(powinno - cel) > 0.10f + 0.12f * cel ? czeka + dt : 0;
            if (czeka > 0.45f && Obraz.aparatRuch < 0.6f) { cel = powinno; czeka = 0; }
            for (float t = Mathf.Min(dt, 0.1f); t > 0; t -= 0.01f)
            {
                float kr = Mathf.Min(t, 0.01f);
                predkosc += (42 * (cel - ostrosc) - 4.6f * predkosc) * kr;
                ostrosc += predkosc * kr;
            }
            // Balans bieli płynie między chłodnym a żółtozielonym, w izbie wyraźniej; żarówkę koryguje tylko częściowo
            float fala = Mathf.Sin(czas * 0.31f) * 0.6f + Mathf.Sin(czas * 0.13f + 1.7f) * 0.4f, a = 0.02f + 0.05f * wnetrze, e = c ? 1 : 1 - Mathf.Exp(-dt * 0.9f);
            float r = (1 - 0.03f * wnetrze + a * fala) * (zarowka ? 0.86f : 1), b = (1.03f + 0.05f * wnetrze - 1.4f * a * fala) * (zarowka ? 1.25f : 1);
            var o = Obraz.aparatObraz;
            Obraz.aparatObraz = new Vector3(Mathf.Min(Mathf.Abs(ostrosc - powinno) * 9, 11), Mathf.Lerp(o.y, r, e), Mathf.Lerp(o.z, b, e));
        }
    }
}
