using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using Random = UnityEngine.Random;

namespace Domaniewice
{
    /// <summary>Ktoś, kogo sięga łopata, krzyż i ogień na progu: zombie albo piekielny ogar</summary>
    public interface IWrog
    {
        bool Napastnik { get; }
        Vector3 Miejsce { get; }
        Vector3 Piers { get; }
        /// <summary>Przejście, przy którym stoi</summary>
        Przejscie przy { get; }
        /// <summary>Jak jasno płonie, 0..1</summary>
        float Plomien { get; }
        bool Przypiekany { get; }
        bool Trafiony(float ile, Vector3 kierunek);
        void Swiec(float dt, Vector3 skad);
        void Spal();
    }

    /// <summary>
    /// Bezpański kundel. W dzień błąka się po podwórku i ucieka przed biegnącym; nakarmiony zostaje i szczeka na tych, którzy idą do domu.
    /// Nienakarmiony po północy zamienia się w ogara: goni gracza, wpada przez wyłamane okna i drzwi, ale zamkniętych nie ruszy.
    /// </summary>
    public class Pies : IWrog
    {
        public enum Stan { Nic, Czeka, Idzie, Ucieka, Je, Siedzi, Przemiana, Goni, Skok, Okno, Odskok, Plonie }
        const float CHOD = 1.05f, BIEG = 4.4f, POGON = 5.4f, UGRYZIENIE = 1.35f, OGAR = 1.42f, ODRODZI = 70;
        static readonly int ZAR = Shader.PropertyToID("_Zar"), TRAFIENIE = Shader.PropertyToID("_Trafienie"), KOLOR = Shader.PropertyToID("_Kolor"), SWIECENIE = Shader.PropertyToID("_Swiecenie");
        /// <summary>Dokąd się błąka: brzegi podwórka</summary>
        static readonly Vector2[] KATY = { new(-4.5f, -5), new(-6, 9), new(3, -7), new(9, 7), new(16, -6.5f), new(17, 2), new(2, 10.5f), new(-9, -1) };

        readonly Szturm sz;
        readonly GameObject g;
        readonly Animation an;
        readonly Material[] mat;
        readonly Vector4[] barwy;
        readonly float rozmiar;
        readonly List<Droga.Krok> kroki = new();

        public Stan stan { get; private set; }
        public bool ogar { get; private set; }
        /// <summary>Nakarmiony: trzyma się gracza i ostrzega</summary>
        public bool przyjaciel;
        /// <summary>Ugryzł gracza</summary>
        public System.Action<Pies> ugryzl = _ => { };
        /// <summary>Zaszczekał na nadchodzących</summary>
        public System.Action ostrzegl = () => { };
        public Vector3 Miejsce => g.transform.position;
        public Vector3 Piers => Miejsce + Vector3.up * (0.42f * g.transform.localScale.x);
        public bool Napastnik => ogar && stan is Stan.Goni or Stan.Skok or Stan.Okno or Stan.Odskok;
        public Przejscie przy => null;
        public bool Przypiekany => przypieka > 0.05f;
        public float Plomien => stan == Stan.Plonie ? Mathf.Clamp01(t * 3) * Mathf.Clamp01((1.9f - t) * 1.4f) : 0;

        float t, czeka, nowaDroga, hp, przypieka, blysk, glos, szczek, odrodzi, v, stoi;
        Vector3 cel, od, dokad, byl;
        bool trafil;

        public Pies(Szturm sz, GameObject wzor, Transform rodzic, float rozmiar, Color odcien)
        {
            (this.sz, this.rozmiar) = (sz, rozmiar);
            g = Object.Instantiate(wzor, rodzic);
            g.name = "Pies";
            foreach (var x in g.GetComponentsInChildren<Transform>(true)) x.gameObject.layer = Skrzydla.POSTACIE;
            an = g.GetComponentInChildren<Animation>(true);
            var r = g.GetComponentInChildren<Renderer>(true);
            mat = System.Array.ConvertAll(r.sharedMaterials, m => new Material(m));
            r.sharedMaterials = mat;
            foreach (var m in mat) if (!Oko(m)) m.SetVector(KOLOR, Vector4.Scale(m.GetVector(KOLOR), odcien));
            barwy = System.Array.ConvertAll(mat, m => m.GetVector(KOLOR));
            Zniknij();
        }
        static bool Oko(Material m) => m.name.StartsWith("pies_oko");

        public void Zwolnij() { Object.Destroy(g); foreach (var m in mat) Object.Destroy(m); }
        public void Zniknij() { (stan, ogar) = (Stan.Nic, false); g.SetActive(false); }

        void Graj(string klip, float tempo = 1, float przejscie = 0.25f) { var s = an[klip]; if (!s) return; s.speed = tempo; if (!an.IsPlaying(klip)) an.CrossFade(klip, przejscie); }

        /// <summary>Zwykły pies w tym miejscu</summary>
        public void Postaw(Vector2 p, Vector2 naCo)
        {
            g.SetActive(true);
            g.transform.SetPositionAndRotation(Swiat.Ziemia(p), Quaternion.LookRotation(new Vector3(naCo.x - p.x, 0, naCo.y - p.y)));
            (ogar, stan, t, czeka, hp, przypieka, blysk, odrodzi, stoi, nowaDroga) = (false, Stan.Czeka, 0, Random.Range(2f, 6), 100, 0, 0, 0, 0, 0);
            (glos, szczek) = (Random.Range(6f, 20), 0);
            Wyglad(0);
            an.Stop(); an.Play("Survey");
        }

        /// <summary>Siada i czeka, aż coś się z nim stanie</summary>
        public void Usiadz(Vector3 p, Vector3 naCo) { Postaw(Swiat.Plasko(p), Swiat.Plasko(naCo)); stan = Stan.Siedzi; }

        /// <summary>Sierść czernieje i pęka od żaru, oczy zapalają się, pies rośnie; 0..1</summary>
        void Wyglad(float k)
        {
            g.transform.localScale = Vector3.one * Mathf.Lerp(rozmiar, OGAR, k);
            for (int i = 0; i < mat.Length; i++)
            {
                bool oko = Oko(mat[i]);
                mat[i].SetVector(KOLOR, oko ? barwy[i] : Vector4.Scale(barwy[i], Vector4.Lerp(Vector4.one, new Vector4(0.16f, 0.12f, 0.11f, 1), k)));
                mat[i].SetVector(SWIECENIE, oko ? new Vector4(1, 0.20f, 0.03f, 0) * (0.35f * k * k) : Vector4.zero);
            }
            Ustaw(ZAR, 0.20f * k);
        }
        void Ustaw(int pole, float ile) { foreach (var m in mat) if (!Oko(m)) m.SetFloat(pole, ile); }

        public void Przemien()
        {
            if (stan == Stan.Nic || ogar) return;
            (stan, t, trafil) = (Stan.Przemiana, 0, false);
            sz.dom.dzwiek.Odtworz("skomlenie", Piers, 1.2f, 0.7f, 9);
        }

        // ---------- zwykły pies

        public void Zawolany(Vector3 gracz) { if (ogar) return; (stan, cel, v, t) = (Stan.Idzie, Obok(gracz, 1.5f), CHOD, 0); sz.dom.dzwiek.Odtworz("dyszenie", Piers, 0.7f, 1, 3); }
        public void Nakarmiony() { przyjaciel = true; (stan, t) = (Stan.Je, 0); sz.dom.dzwiek.Odtworz("dyszenie", Piers, 0.9f, 1.1f, 3); }
        Vector3 Obok(Vector3 p, float jak) => p + Droga.Plasko(Miejsce - p).normalized * jak;

        void Uciekaj(Vector3 przed, float jak)
        {
            var k = Quaternion.Euler(0, Random.Range(-35f, 35), 0) * Droga.Plasko(Miejsce - przed).normalized;
            (stan, cel, v, t, nowaDroga) = (Stan.Ucieka, Miejsce + k * jak, BIEG, 0, 0);
        }

        void Zwykly(float dt, Vector3 gracz, float dal)
        {
            // Zombie i ogary: pies szczeka w ich stronę i trzyma się z daleka
            if (sz.trwa || sz.wrogowie.Exists(z => z.Napastnik))
            {
                IWrog bliski = null; float ile = 11;
                foreach (var z in sz.wrogowie) if (z.Napastnik && z != (IWrog)this && (z.Miejsce - Miejsce).magnitude is var d && d < ile) (bliski, ile) = (z, d);
                szczek -= dt;
                if (bliski != null)
                {
                    if (ile < 3.2f && stan != Stan.Ucieka) Uciekaj(bliski.Miejsce, 7);
                    else if (szczek < 0)
                    {
                        szczek = Random.Range(2.2f, 6);
                        sz.dom.dzwiek.Odtworz(Random.value < 0.7f ? "szczek" : "warczenie", Piers, 1.3f, Random.Range(0.94f, 1.06f), 8);
                        if (przyjaciel) ostrzegl();
                    }
                    if (stan is Stan.Czeka or Stan.Idzie) { (stan, czeka) = (Stan.Czeka, 1); Graj("Survey", 1.5f); Obroc(bliski.Miejsce - Miejsce, dt, 6); return; }
                }
            }
            switch (stan)
            {
                case Stan.Czeka:
                    Graj("Survey", 0.9f);
                    if ((czeka -= dt) > 0) break;
                    if (przyjaciel) { if (dal > 4.2f && Swiat.NaDzialce(gracz)) (stan, cel, v) = (Stan.Idzie, Obok(gracz, 1.9f), dal > 8 ? BIEG : CHOD * 1.5f); else czeka = 0.6f; break; }
                    (stan, v, nowaDroga) = (Stan.Idzie, CHOD, 0);
                    var k = KATY[Random.Range(0, KATY.Length)]; cel = new Vector3(k.x + Random.Range(-1.5f, 1.5f), 0, k.y + Random.Range(-1.5f, 1.5f));
                    break;
                case Stan.Idzie:
                    if (przyjaciel && nowaDroga < 0.05f) cel = Obok(gracz, 1.9f);
                    if (!Krocz(dt, cel, v, false)) { (stan, czeka) = (Stan.Czeka, przyjaciel ? 0.8f : Random.Range(3f, 10)); break; }
                    if (!przyjaciel && dal < 1.7f) (stan, czeka) = (Stan.Czeka, 5);
                    break;
                case Stan.Ucieka:
                    if (!Krocz(dt, cel, v, false) || t > 3.5f) (stan, czeka) = (Stan.Czeka, Random.Range(1.5f, 4));
                    break;
                case Stan.Je:
                    Graj("Survey", 1.6f); Obroc(gracz - Miejsce, dt, 3);
                    if (t > 4) (stan, czeka) = (Stan.Czeka, 0.5f);
                    break;
            }
            if (!przyjaciel && stan is Stan.Czeka or Stan.Idzie && dal < 3.4f && sz.gracz.chod == Spacer.Chod.Bieg) { sz.dom.dzwiek.Odtworz("skomlenie", Piers, 0.8f, 1.1f, 5); Uciekaj(gracz, 9); }
            if ((glos -= dt) < 0) { glos = Random.Range(18f, 50); if (stan != Stan.Je) sz.dom.dzwiek.Odtworz(przyjaciel ? "dyszenie" : "szczek", Piers, 0.8f, Random.Range(0.94f, 1.08f), 6); }
        }

        // ---------- ogar

        public bool Trafiony(float ile, Vector3 kierunek)
        {
            if (!Napastnik) return false;
            hp -= ile; blysk = 1;
            sz.czastki.Cios(Piers, kierunek);
            sz.czastki.Iskry(Piers, Vector3.one * 0.15f, kierunek * 1.5f + Vector3.up, 14, 1.2f);
            sz.dom.dzwiek.Odtworz("lopata_cialo", Piers, 1.1f, 1.15f, 5);
            sz.dom.dzwiek.Odtworz("skomlenie", Piers, 1, 0.75f, 6);
            if (hp <= 0) { Spal(); return true; }
            Odskocz(kierunek, 6);
            return false;
        }
        void Odskocz(Vector3 kierunek, float jak) => (stan, t, cel, v, nowaDroga) = (Stan.Odskok, 0, Miejsce + Droga.Plasko(kierunek).normalized * jak, POGON, 0);

        public void Swiec(float dt, Vector3 skad)
        {
            if (!Napastnik) return;
            przypieka += dt;
            if (Random.value < dt * 26) sz.czastki.Iskry(Piers, new(0.25f, 0.3f, 0.25f), Vector3.up * 0.8f, 1);
            if (stan is Stan.Goni or Stan.Skok) Odskocz(Miejsce - skad, 5);
            if (przypieka > 1.1f) Spal();
        }

        public void Spal()
        {
            if (!ogar || stan is Stan.Nic or Stan.Plonie) return;
            (stan, t, odrodzi) = (Stan.Plonie, 0, ODRODZI);
            Graj("Survey", 2.5f, 0.1f);
            sz.dom.dzwiek.Odtworz("krzyz_zapal", Piers, 1, 1.1f, 5);
            sz.dom.dzwiek.Odtworz("wycie", Piers, 1, 1.25f, 8);
        }

        void Ogar(float dt, Vector3 gracz, float dal)
        {
            if ((glos -= dt) < 0) { glos = Random.Range(2.5f, 6); sz.dom.dzwiek.Odtworz(Random.value < 0.7f ? "warczenie" : "szczek", Piers, 1.1f, 0.68f, 6); }
            if (Random.value < dt * 9) sz.czastki.Iskry(Piers, new(0.18f, 0.12f, 0.3f), Vector3.up * 0.7f, 1);
            switch (stan)
            {
                case Stan.Goni:
                    if (dal < UGRYZIENIE + 0.5f && Mathf.Abs(gracz.y - Miejsce.y) < 1.2f && Droga.Strefa(gracz) == Droga.Strefa(Miejsce) && sz.Widzi(Piers)) { (stan, t, od, trafil) = (Stan.Skok, 0, Miejsce, false); sz.dom.dzwiek.Odtworz("warczenie", Piers, 1.3f, 0.8f, 6); break; }
                    if (!Krocz(dt, gracz, POGON, true)) { Graj("Survey", 1.8f); Obroc(gracz - Miejsce, dt, 6); } // zamknięte: krąży pod drzwiami
                    break;
                case Stan.Skok:
                    Graj("Run", 1.4f, 0.08f); Obroc(gracz - Miejsce, dt, 14);
                    var p = Vector3.Lerp(od, od + Droga.Plasko(gracz - od) * 0.72f, Mathf.Clamp01(t / 0.38f));
                    p.y = Swiat.Ziemia(Swiat.Plasko(p)).y + 0.55f * Mathf.Sin(Mathf.Clamp01(t / 0.45f) * Mathf.PI);
                    g.transform.position = p;
                    if (!trafil && t > 0.30f) { trafil = true; if (dal < UGRYZIENIE + 0.25f) ugryzl(this); }
                    if (t > 0.5f) Odskocz(Quaternion.Euler(0, Random.Range(-60f, 60), 0) * (Miejsce - gracz), 4.5f);
                    break;
                case Stan.Okno:
                    Graj("Run", 1, 0.1f);
                    var q = Vector3.Lerp(od, dokad, Mathf.Clamp01(t / 0.62f)); q.y += 1.15f * Mathf.Sin(Mathf.Clamp01(t / 0.62f) * Mathf.PI);
                    g.transform.position = q; Obroc(dokad - od, dt, 16);
                    if (t > 0.62f) { (stan, t, nowaDroga) = (Stan.Goni, 0, 0); sz.dom.dzwiek.Odtworz("pada_cialo", Miejsce, 0.6f, 1.4f, 5); }
                    break;
                case Stan.Odskok:
                    if (!Krocz(dt, cel, v, false) || t > 1.7f) (stan, t, nowaDroga) = (Stan.Goni, 0, 0);
                    break;
            }
        }

        // ---------- ruch

        void Obroc(Vector3 d, float dt, float jak) { d = Droga.Plasko(d); if (d.sqrMagnitude > 1e-4f) g.transform.rotation = Quaternion.Slerp(g.transform.rotation, Quaternion.LookRotation(d), 1 - Mathf.Exp(-dt * jak)); }

        /// <summary>Krok w stronę celu, wokół ścian i przez otwarte drzwi; false, gdy doszedł albo dalej się nie da</summary>
        bool Krocz(float dt, Vector3 dokad, float v, bool oknem)
        {
            if ((nowaDroga -= dt) < 0)
            {
                nowaDroga = Random.Range(0.35f, 0.6f);
                if (!sz.droga.Znajdz(Miejsce, dokad, kroki, x => x.Zamkniete || x.okno && !(oknem && x.wylamane) ? 1e4f : 0)) kroki.Clear();
            }
            if (kroki.Count == 0) return false;
            var krok = kroki[0];
            if (krok.przejscie is { } p)
            {
                if (p.Zamkniete || p.okno && !(oknem && p.wylamane)) return false;
                if (p.okno)
                {
                    (od, this.dokad) = (Miejsce, Droga.Plasko(krok.wchodzi ? p.wewn : p.zewn));
                    this.dokad.y = Swiat.Ziemia(Swiat.Plasko(this.dokad)).y;
                    (stan, t) = (Stan.Okno, 0);
                    return true;
                }
            }
            var d = Droga.Plasko(krok.p - Miejsce);
            if (d.magnitude < (kroki.Count > 1 ? 0.5f : 0.35f)) { kroki.RemoveAt(0); return kroki.Count > 0; }
            bool bieg = v > 2.4f;
            Graj(bieg ? "Run" : "Walk", bieg ? v / BIEG : v / CHOD / g.transform.localScale.x);
            Obroc(d, dt, bieg ? 9 : 5);
            var k = Vector3.Lerp(g.transform.forward, d.normalized, 0.6f).normalized;
            // Przeszkodę omija wzdłuż; gdy utknie, przechodzi
            if (stoi < 0.8f && Physics.SphereCast(Miejsce + Vector3.up * 0.4f, 0.16f, k, out var h, v * dt + 0.25f, 1) && h.normal.y < 0.6f) k = Vector3.ProjectOnPlane(k, Droga.Plasko(h.normal).normalized).normalized;
            var n = Miejsce + k * (v * dt);
            n.y = Mathf.Lerp(Miejsce.y, Swiat.Ziemia(Swiat.Plasko(n)).y, 1 - Mathf.Exp(-dt * 14));
            stoi = Droga.Plasko(n - byl).magnitude < 0.5f * v * dt ? stoi + dt : Mathf.Max(0, stoi - dt * 0.5f);
            byl = Miejsce;
            g.transform.position = n;
            return true;
        }

        public void Krok(float dt, Vector3 gracz)
        {
            if (stan == Stan.Nic)
            {
                if (odrodzi > 0 && sz.trwa && (odrodzi -= dt) <= 0) // wraca z rozdarcia, już jako ogar
                {
                    var (p, dokad) = sz.rozdarcie.Brzeg(Random.Range(-0.5f, 0.5f), false);
                    Usiadz(p + dokad, gracz); Przemien();
                }
                return;
            }
            t += dt;
            przypieka = Mathf.Max(0, przypieka - dt * 0.35f);
            if (blysk > 0) Ustaw(TRAFIENIE, blysk = Mathf.Max(0, blysk - dt * 5));
            float dal = Droga.Plasko(gracz - Miejsce).magnitude;
            switch (stan)
            {
                case Stan.Siedzi: Graj("Survey", 0.8f); Obroc(gracz - Miejsce, dt, 2); return;
                case Stan.Przemiana:
                    float k = Mathf.SmoothStep(0, 1, t / 3.2f);
                    Graj("Survey", 1 + 2.5f * k); Obroc(gracz - Miejsce, dt, 3);
                    g.transform.position += new Vector3(Random.Range(-1f, 1), 0, Random.Range(-1f, 1)) * (0.05f * dt * k);
                    Wyglad(k);
                    if (Random.value < dt * 50 * k) sz.czastki.Iskry(Piers, new(0.2f, 0.25f, 0.3f), Vector3.up * 1.2f, 2, 1.2f);
                    if (!trafil && t > 1.6f) { trafil = true; sz.dom.dzwiek.Odtworz("wycie", Piers, 1.4f, 0.72f, 16); }
                    if (t > 3.6f) { ogar = true; (stan, t, hp, glos, nowaDroga) = (Stan.Goni, 0, 100, 1.5f, 0); }
                    return;
                case Stan.Plonie:
                    float z = Mathf.Clamp01((t - 0.15f) / 1.6f);
                    Ustaw(ZAR, 0.20f + 0.80f * z);
                    if (Random.value < dt * 60) sz.czastki.Iskry(Piers, new(0.25f, 0.3f, 0.35f), Vector3.up * 1.5f, 2, 1.3f);
                    if (z >= 1) { sz.czastki.Popiol(Piers); Zniknij(); }
                    return;
            }
            if (ogar) Ogar(dt, gracz, dal); else Zwykly(dt, gracz, dal);
        }

        /// <summary>Nowa noc: nic się nie odradza</summary>
        public void Zeruj() { odrodzi = 0; przyjaciel = false; Zniknij(); }
    }
}
