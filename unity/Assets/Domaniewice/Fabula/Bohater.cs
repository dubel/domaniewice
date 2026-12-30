using System;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Domaniewice
{
    /// <summary>
    /// Bohater w pierwszej osobie: zdrowie, łopata w prawej ręce i krzyż w lewej. LPM albo prawy spust uderza, PPM albo lewy bark podnosi krzyż.
    /// Krzyż świeci tylko rozgrzany; żaru przybywa przy ogniu w piecu i przy lampie naftowej.
    /// </summary>
    public class Bohater
    {
        public const float ZASIEG_KRZYZA = 6.5f, ZASIEG_LOPATY = 1.75f;
        const float ZAMACH = 0.68f, CIOS = 0.30f, SWIECI = 7, GRZEJE = 8;
        static readonly int KOLOR = Shader.PropertyToID("_PunktKolor"), MIEJSCE = Shader.PropertyToID("_PunktMiejsce"), SWIECENIE = Shader.PropertyToID("_Swiecenie");

        readonly Dom dom;
        readonly Spacer spacer;
        readonly Czastki czastki;
        readonly Transform lopata, krzyz, prawa, lewa, lewaKrzyza;
        readonly Material[] zarzace; readonly Color[] barwy;
        public bool maLopate, maKrzyz;
        public float hp = 100, zar;
        /// <summary>Krzyż w górze i płonie</summary>
        public bool swieci { get; private set; }
        public bool grzejeSie { get; private set; }
        public bool Zyje => hp > 0;
        /// <summary>Błysk obrażeń na ekranie</summary>
        public float bol { get; private set; }
        /// <summary>Próby podają przyciski same</summary>
        public Func<(bool cios, bool krzyz)> sterowanie;

        float zamach = -1, uniesiony, opoznienie, bezObrazen = 99, serce, faza, blysk;
        bool uderzyl;
        Quaternion bylaKamera = Quaternion.identity; Vector2 wleczenie;
        Dzwiek.Tlo gra, dudni;

        public Bohater(Dom dom, Spacer spacer, Czastki czastki, Transform lopata, Transform krzyz)
        {
            (this.dom, this.spacer, this.czastki, this.lopata, this.krzyz) = (dom, spacer, czastki, lopata, krzyz);
            var r = krzyz.GetComponentsInChildren<MeshRenderer>(true);
            zarzace = Array.FindAll(Array.ConvertAll(r, x => x.material), m => m.name.StartsWith("dab") || m.name.StartsWith("mosiadz")); // kopie, zwalnia je Zwolnij
            barwy = Array.ConvertAll(zarzace, m => m.name.StartsWith("mosiadz") ? new Color(1, 0.62f, 0.22f) : new Color(1, 0.30f, 0.05f));
            (prawa, lewa, lewaKrzyza) = (lopata.Find("reka_prawa"), lopata.Find("reka_lewa"), krzyz.Find("reka_lewa"));
            Zeruj();
        }

        public void Zwolnij() { foreach (var m in zarzace) UnityEngine.Object.Destroy(m); Zgas(); }

        public void Zeruj()
        {
            (maLopate, maKrzyz, hp, zar, zamach, uniesiony, bol, bezObrazen, swieci, blysk) = (false, false, 100, 0, -1, 0, 0, 99, false, 0);
            lopata.gameObject.SetActive(false); krzyz.gameObject.SetActive(false);
            Zgas();
        }
        void Zgas() { Shader.SetGlobalVector(KOLOR, Vector3.zero); foreach (var t in new[] { gra, dudni }) if (t != null) (t.cel, t.czas) = (0, 0.2f); gra = dudni = null; }

        public void Obrazenia(float ile, Vector3 skad)
        {
            if (!Zyje) return;
            hp = Mathf.Max(0, hp - ile);
            (bol, bezObrazen) = (1, 0);
            Wstrzas.Dodaj(0.8f);
            dom.dzwiek.Odtworz("stekniecie", null, 1, UnityEngine.Random.Range(0.94f, 1.05f));
            dom.dzwiek.Odtworz("lopata_cialo", null, 0.6f, 0.7f);
        }

        /// <summary>Bandaż w ostatniej chwili</summary>
        public void Opatrz(float ile) => (hp, bezObrazen) = (ile, 0);

        (bool cios, bool krzyz) Przyciski()
        {
            if (sterowanie != null) return sterowanie();
            Mouse m = Mouse.current; Gamepad p = Gamepad.current;
            return ((m?.leftButton.wasPressedThisFrame ?? false) || (p?.rightTrigger.wasPressedThisFrame ?? false) || (p?.rightShoulder.wasPressedThisFrame ?? false), (m?.rightButton.isPressed ?? false) || (p?.leftShoulder.isPressed ?? false));
        }

        public void Krok(float dt, Szturm szturm, bool wolno)
        {
            var (cios, gora) = wolno && Zyje ? Przyciski() : default;
            var k = spacer.kamera.transform;
            bol = Mathf.Max(0, bol - dt * 1.3f); blysk = Mathf.Max(0, blysk - dt * 4);
            bezObrazen += dt;
            if (Zyje && bezObrazen > 5) hp = Mathf.Min(100, hp + dt * 6);
            // Serce słychać, gdy jest źle
            serce -= dt;
            if (hp < 45 && Zyje && serce < 0) serce = Mathf.Max(1.2f, dom.dzwiek.Odtworz("serce", null, Mathf.Lerp(1, 0.3f, hp / 45)));

            Lopata(dt, cios && maLopate, szturm, k);
            Krzyz(dt, gora && maKrzyz, szturm, k);
            Rece(dt, k);
        }

        void Lopata(float dt, bool cios, Szturm szturm, Transform k)
        {
            if (cios && zamach < 0 && !swieci) { (zamach, uderzyl) = (0, false); dom.dzwiek.Odtworz("zamach", null, 0.8f, UnityEngine.Random.Range(0.92f, 1.08f)); }
            if (zamach < 0) return;
            zamach += dt;
            if (!uderzyl && zamach > CIOS)
            {
                uderzyl = true;
                IWrog naj = null; float ocena = 9;
                foreach (var z in szturm.wrogowie)
                {
                    if (!z.Napastnik) continue;
                    var d = z.Piers - k.position; float dal = Droga.Plasko(d).magnitude, kat = Vector3.Angle(Droga.Plasko(d), Droga.Plasko(k.forward));
                    if (dal > ZASIEG_LOPATY || kat > 48 && dal > 0.5f || !szturm.Widzi(z.Piers)) continue;
                    if (dal + kat * 0.01f < ocena) (naj, ocena) = (z, dal + kat * 0.01f);
                }
                if (naj != null) { naj.Trafiony(UnityEngine.Random.Range(46f, 60f), Droga.Plasko(naj.Miejsce - k.position).normalized); Wstrzas.Dodaj(0.42f); Zatrzymaj = 0.055f; }
                else if (Physics.Raycast(k.position, k.forward, out var h, 1.5f, Skrzydla.PRZESZKODY | 1 << Skrzydla.RUCHOME)) { dom.dzwiek.Odtworz("lopata_sciana", h.point, 0.8f); czastki.Pyl(h.point, Vector3.one * 0.05f, h.normal, 0.4f); Wstrzas.Dodaj(0.25f); }
            }
            if (zamach > ZAMACH) zamach = -1;
        }
        /// <summary>Króciutkie zatrzymanie czasu po trafieniu (Fabula je zużywa)</summary>
        public float Zatrzymaj;

        void Krzyz(float dt, bool gora, Szturm szturm, Transform k)
        {
            var oko = k.position;
            var e = dom.efekty;
            // Odległość od ognia: od pieca i od lampy naftowej, w tej samej izbie
            float Dal(Vector3 p) => Droga.Strefa(oko) == "kuchnia" ? Vector3.Distance(Droga.Plasko(oko), Droga.Plasko(p)) : 99;
            float ciepla = Mathf.Max(e.ogien.moc > 0.4f ? Mathf.InverseLerp(2.1f, 1.2f, Dal(e.ogien.Miejsce)) : 0, e.nafta.moc > 0.4f ? 0.5f * Mathf.InverseLerp(1.7f, 0.9f, Dal(e.nafta.miejsce)) : 0);
            grzejeSie = maKrzyz && ciepla > 0 && zar < 1 && !swieci;
            if (grzejeSie) zar = Mathf.Min(1, zar + dt * ciepla / GRZEJE);
            uniesiony = Mathf.MoveTowards(uniesiony, gora ? 1 : 0, dt * 4.5f);
            bool pali = gora && uniesiony > 0.8f && zar > 0;
            if (pali && !swieci) { dom.dzwiek.Odtworz("krzyz_zapal", null, 0.8f); gra = dom.dzwiek.Rozpocznij("krzyz_swiatlo", 0.7f, 0.15f); blysk = 1; Wstrzas.Dodaj(0.2f); }
            if (!pali && swieci) { if (gra != null) (gra.cel, gra.czas) = (0, 0.35f); gra = null; if (zar <= 0) dom.dzwiek.Odtworz("krzyz_gasnie", null, 0.9f); }
            swieci = pali;
            var miejsce = k.position + k.forward * 0.55f + k.up * 0.05f - k.right * 0.12f;
            if (swieci)
            {
                zar = Mathf.Max(0, zar - dt / SWIECI);
                foreach (var z in szturm.wrogowie)
                {
                    if (!z.Napastnik || z.przy is { deski: >= 2 }) continue; // za dwiema deskami światło go nie dosięga: albo mur, albo ogień
                    var d = z.Piers - oko; float dal = d.magnitude;
                    if (dal < ZASIEG_KRZYZA && Vector3.Angle(Droga.Plasko(d), Droga.Plasko(k.forward)) < (dal < 1.5f ? 70 : 34) && !Physics.Raycast(oko, d / dal, dal - 0.2f, 1)) z.Swiec(dt * Mathf.Lerp(1.25f, 0.7f, dal / ZASIEG_KRZYZA) * (Droga.Strefa(z.Miejsce) == Droga.Strefa(oko) ? 1 : 0.45f), oko); // przez okno ledwie cofa
                }
                if (UnityEngine.Random.value < dt * 14) czastki.Iskry(miejsce + k.up * 0.1f, new(0.08f, 0.14f, 0.08f), Vector3.up * 0.5f, 1, 0.6f);
            }
            faza += dt;
            float drzy = 0.85f + 0.3f * Mathf.PerlinNoise(faza * 6, 2.2f), moc = swieci ? 1 : 0.02f * zar * uniesiony;
            // Jedno światło punktowe: krzyż albo ten, kto najjaśniej płonie
            if (!swieci && szturm.Pochodnia(out var plonie, out float jasno)) { Swiatlo(plonie, new Vector3(1, 0.40f, 0.10f) * (jasno * drzy * 0.9f)); }
            else Swiatlo(miejsce, maKrzyz ? new Vector3(1, 0.62f, 0.26f) * ((moc * drzy * 0.42f + blysk * 0.9f) * Mathf.Clamp01(Obraz.jaskrawosc * 12)) : Vector3.zero);
            float zarz = (swieci ? 1 : 0.10f * zar + (grzejeSie ? 0.05f : 0)) * drzy * Mathf.Min(Obraz.jaskrawosc, 0.15f);
            for (int i = 0; i < zarzace.Length; i++) zarzace[i].SetVector(SWIECENIE, (Vector4)barwy[i] * zarz * 4);
        }

        static void Swiatlo(Vector3 p, Vector3 barwa) { Shader.SetGlobalVector(KOLOR, barwa); Shader.SetGlobalVector(MIEJSCE, new Vector4(p.x, p.y, -p.z, 1 / (9f * 9))); }

        /// <summary>Dłoń trzyma rzecz stale w tym samym miejscu, a przedramię idzie do łokcia przy tułowiu (układ kamery)</summary>
        static void Dlon(Transform dlon, Transform rzecz, Transform k, Vector3 lokiec)
        {
            var kier = (k.TransformPoint(lokiec) - dlon.position).normalized;
            var plasko = Vector3.ProjectOnPlane(kier, rzecz.up).normalized;
            dlon.rotation = Quaternion.FromToRotation(plasko, Vector3.RotateTowards(plasko, kier, 0.7f, 0)) * Quaternion.LookRotation(-plasko, rzecz.up);
        }

        static float Gladko(float a, float b, float x) => Mathf.SmoothStep(0, 1, Mathf.InverseLerp(a, b, x));

        void Rece(float dt, Transform k)
        {
            // Rzeczy w dłoniach zostają odrobinę za wzrokiem i kołyszą się w takt kroków
            var d = Quaternion.Inverse(bylaKamera) * k.rotation; bylaKamera = k.rotation;
            float X(float a) => a > 180 ? a - 360 : a;
            wleczenie = Vector2.Lerp(wleczenie, new Vector2(Mathf.Clamp(X(d.eulerAngles.y) / Mathf.Max(dt, 1e-3f), -220, 220), Mathf.Clamp(X(d.eulerAngles.x) / Mathf.Max(dt, 1e-3f), -220, 220)), 1 - Mathf.Exp(-dt * 9));
            var kolys = new Vector3(Mathf.Sin(spacer.faza) * 0.010f - wleczenie.x * 0.00018f, -Mathf.Abs(Mathf.Cos(spacer.faza)) * 0.012f + wleczenie.y * 0.00018f, 0);

            lopata.gameObject.SetActive(maLopate);
            if (maLopate)
            {
                var p = new Vector3(0.34f, -0.45f, 0.64f); var q = Quaternion.Euler(16, -12, 3);
                float schowana = Mathf.Max(uniesiony * 0.6f, 0);
                p += new Vector3(0.05f, -0.16f, 0) * schowana;
                if (zamach >= 0)
                {
                    float wznos = Gladko(0, 0.20f, zamach) * (1 - Gladko(0.20f, 0.32f, zamach)), ciosT = Gladko(0.19f, 0.34f, zamach) * (1 - Gladko(0.42f, ZAMACH, zamach));
                    p += new Vector3(0.10f, 0.16f, -0.10f) * wznos + new Vector3(-0.34f, 0.16f, 0.16f) * ciosT;
                    q = Quaternion.Slerp(q, Quaternion.Euler(-24, 26, -26), wznos);
                    q = Quaternion.Slerp(q, Quaternion.Euler(76, -48, 38), ciosT);
                }
                lopata.SetPositionAndRotation(k.TransformPoint(p + kolys), k.rotation * q);
                Dlon(prawa, lopata, k, new(0.32f, -0.80f, 0)); Dlon(lewa, lopata, k, new(-0.22f, -0.80f, 0.05f));
            }
            krzyz.gameObject.SetActive(maKrzyz && uniesiony > 0.01f);
            if (uniesiony > 0.01f)
            {
                float u = Mathf.SmoothStep(0, 1, uniesiony), drga = swieci ? 0.0025f : 0;
                var p = Vector3.Lerp(new Vector3(-0.26f, -0.55f, 0.36f), new Vector3(-0.13f, -0.10f, 0.52f), u) + new Vector3(Mathf.Sin(faza * 43), Mathf.Sin(faza * 37), 0) * drga;
                krzyz.SetPositionAndRotation(k.TransformPoint(p + kolys * 0.7f), k.rotation * Quaternion.Euler(Mathf.Lerp(50, 4, u), 6, Mathf.Lerp(30, 3, u)));
                Dlon(lewaKrzyza, krzyz, k, new(-0.34f, -0.70f, 0));
            }
        }
    }
}
