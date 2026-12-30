using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using Random = UnityEngine.Random;

namespace Domaniewice
{
    /// <summary>Rzeczy spoza głównego wątku: to, co przydaje się w nocy, drobiazgi bez znaczenia, obce domy, psy i latarnia</summary>
    public partial class Fabula
    {
        /// <summary>Środki podłóg dwóch wnętrz pod ziemią, daleko pod domem; do nich prowadzą drzwi sąsiadów. Światło liczy swiatloPokoju w Ruchome.shader</summary>
        public static readonly Vector3 IZBA = new(2.3f, -60, 5.2f), GARAZ = new(2.3f, -70, 5.2f);
        public static readonly Vector3 LATARNIA = new(13.5f, 0, -9.5f);
        /// <summary>Co gdzie leży; używa też Edytor/DodatkiFabula.cs. Bez okolicy nie ma obcych domów, więc to, co było w nich, leży u siebie</summary>
        public static (string nazwa, Vector3 p, Quaternion q)[] ZNALEZISKA => new[]
        {
            ("klucze", new Vector3(7.10f, 0.832f, 1.92f), Quaternion.Euler(0, 60, 0)),
            ("papierosy", new(4.02f, 0.605f, 2.16f), Quaternion.Euler(0, 25, 0)),
            ("gazeta", new(1.7f, 0.585f, 7.02f), Quaternion.Euler(0, 172, 0)),
            ("kielbasa", new(0.46f, 0.775f, 2.46f), Quaternion.Euler(0, 80, 0)),
            ("termos", new(0.42f, 0.885f, 1.36f), Quaternion.Euler(0, 40, 0)),
            ("akumulator", Swiat.Jest ? GARAZ + new Vector3(0.62f, 0.685f, 1.82f) : new(17.9f, -0.45f, -2.4f), Quaternion.Euler(0, 172, 0)),
            ("apteczka", Swiat.Jest ? IZBA + new Vector3(1.62f, 0.80f, -1.84f) : new(4.15f, 0.79f, 0.47f), Quaternion.Euler(0, Swiat.Jest ? 8 : 185, 0)),
        };

        public GameObject[] lezace; // w kolejności ZNALEZISKA
        public GameObject izba, garaz, latarnia, wzorPsa;
        public Texture2D gazeta;
        GameObject Lezy(string nazwa) => lezace.First(g => g.name == nazwa);
        public MuzykaGry muzyka { get; private set; }

        /// <summary>Jest w obcym domu albo garażu</summary>
        public bool WObcym => spacer.transform.position.y < -20;
        /// <summary>Obce drzwi, przez które wszedł</summary>
        Swiat.Drzwi? weszl;
        Celownik.Rzecz rDrzwi, rPies;
        Swiat.Drzwi drzwi; string coZaDrzwiami;
        float dymi, latarniaCzas; bool latarniaSwieci; Dzwiek.Tlo buczy;
        GameObject linkaNaDrzwiach;

        void RozstawZnaleziska()
        {
            string Gdy(bool b, string t) => b ? t : null;
            Bounds B(string n) => Pudlo(Lezy(n), 0.05f);
            R(B("klucze"), () => Gdy(Swiat.Jest && !st.klucze, "weź obce klucze"), () => Wez(() => st.klucze = true, "klucz_metal", "pek", "latarnia"));
            R(B("papierosy"), () => Gdy(st.papierosy > 0, "zapal papierosa"), Zapal, 0.8f);
            R(B("gazeta"), () => "przeczytaj gazetę", () =>
            {
                dom.dzwiek.Odtworz("kartka", null, 0.9f);
                ekran.Gazeta(gazeta); czyta = "gazeta";
                spacer.stoi = true; odCzytania = Time.unscaledTime;
            });
            R(B("kielbasa"), () => Gdy(!st.kielbasa && dom.skrzydla.Wez("lodowka").Otwarte, "weź kiełbasę"), () => Wez(() => st.kielbasa = st.maKielbase = true, "podnies", "kielbasa"));
            R(B("termos"), () => Gdy(!st.termos, "napij się"), () => Wez(() => st.termos = true, "lanie", "termos"), 0.8f);
            R(B("akumulator"), () => Gdy(!st.akumulator, "weź akumulator"), () => Wez(() => st.akumulator = st.maAkumulator = true, "podnies", "akumulator"), 0.8f);
            R(B("apteczka"), () => Gdy(!st.apteczka, "weź apteczkę"), () => Wez(() => st.apteczka = st.maApteczke = true, "podnies", "apteczka"));
            R(Pudlo(auto.linka), () => Gdy(auto.Bagaznik && st.linka == 0, "weź linkę z hakami"), () => Wez(() => st.linka = 1, "klucz_metal", "linka")).wglab = 0.9f;
            R(Pudlo(auto.kanister), () => Gdy(auto.Bagaznik && st.kanister == 0, "weź kanister"), () => Wez(() => st.kanister = 1, "podnies", "kanister")).wglab = 0.9f;
            R(Pudlo(auto.karton), () => Gdy(auto.Bagaznik && !st.sruby, "weź śruby i haki"), () => Wez(() => st.sruby = true, "podnies", "karton")).wglab = 0.9f;

            rDrzwi = R(NIGDZIE, () => coZaDrzwiami, () => PrzyDrzwiach());
            if (Swiat.Jest)
            {
                R(new Bounds(IZBA + new Vector3(0.45f, 1.05f, -2.1f), new Vector3(0.9f, 1.9f, 0.3f)), () => "wyjdź", () => StartCoroutine(Wyjdz()));
                R(new Bounds(GARAZ + new Vector3(0, 1.05f, -2.1f), new Vector3(1.9f, 1.9f, 0.3f)), () => "wyjdź", () => StartCoroutine(Wyjdz()));
            }
            rPies = R(NIGDZIE, () => st.maKielbase ? "daj psu kiełbasę" : "zawołaj psa", () =>
            {
                var p = PrzyPsie(); if (p == null) return;
                if (!st.maKielbase) { p.Zawolany(spacer.transform.position); narrator.Raz("pies1"); return; }
                st.maKielbase = false; st.pies = szturm.psy.IndexOf(p) + 1; p.Nakarmiony(); narrator.Raz("pies2");
            });
            foreach (var p in szturm.psy) { p.ugryzl = Ugryzl; p.ostrzegl = () => { if (!WObcym) narrator.Raz("pies3"); }; }

            linkaNaDrzwiach = Instantiate(auto.linka, transform); linkaNaDrzwiach.name = "linka na drzwiach";
            linkaNaDrzwiach.transform.SetPositionAndRotation(szturm.Dwor.wewn + new Vector3(0.30f, 0.86f, -0.60f), Quaternion.Euler(90, 0, 0));
            linkaNaDrzwiach.SetActive(false);
        }
        static readonly Bounds NIGDZIE = new(Vector3.down * 99, Vector3.one);

        void OdswiezZnaleziska()
        {
            void L(string n, bool jest) => Lezy(n).SetActive(jest);
            L("klucze", Swiat.Jest && !st.klucze); L("papierosy", true); L("gazeta", true); L("kielbasa", !st.kielbasa); L("termos", true);
            L("akumulator", !st.akumulator); L("apteczka", !st.apteczka);
            auto.linka.SetActive(st.linka == 0); auto.kanister.SetActive(st.kanister == 0); auto.karton.SetActive(!st.sruby);
            linkaNaDrzwiach.SetActive(st.linka == 2);
            szturm.Dwor.odpornosc = st.linka == 2 ? 2 : 1;
            foreach (var p in szturm.przejscia) p.deska = Przejscie.DESKA * (st.sruby ? 1.6f : 1);
            latarnia.SetActive(true);
        }

        void SprzatnijZnaleziska()
        {
            foreach (var g in lezace.Append(izba).Append(garaz).Append(latarnia).Append(linkaNaDrzwiach)) if (g) g.SetActive(false);
            foreach (var g in new[] { auto.linka, auto.kanister, auto.karton }) g.SetActive(true);
            (weszl, coZaDrzwiami, dymi, latarniaSwieci, plonieProg) = (null, null, 0, false, 0);
            szturm.ognisko = null; if (plomienieProgu) plomienieProgu.gameObject.SetActive(false);
            Buczenie(false);
            Shader.SetGlobalVector(LAMPA_K, Vector4.zero);
        }

        void KrokZnalezisk(float dt)
        {
            var p = spacer.transform.position;
            if (Time.frameCount % 12 == 0) { SzukajDrzwi(p); var pies = PrzyPsie(); rPies.pudlo = pies == null ? NIGDZIE : new Bounds(pies.Piers, new Vector3(0.8f, 0.8f, 0.8f)); }
            Latarnia(dt);
            Prog(dt);
            Akumulator(dt);
            if (dymi > 0) // dym z papierosa: zaciąga się co parę sekund
            {
                float bylo = dymi; dymi -= dt;
                var k = spacer.kamera.transform;
                if (Mathf.Repeat(bylo, 3.2f) > 2 && Mathf.Repeat(dymi, 3.2f) <= 2) dom.dzwiek.Odtworz("wydmuch", null, 0.5f, Random.Range(0.92f, 1.06f));
                if (Mathf.Repeat(dymi, 3.2f) is > 1 and < 2 && Random.value < dt * 12) czastki.Dym(k.position + k.forward * 0.45f - k.up * 0.12f, k.forward * 0.5f, 0.05f);
            }
        }

        void Zapal()
        {
            st.papierosy--; dymi = 15;
            dom.dzwiek.Odtworz("zapalniczka", null, 0.9f);
            narrator.Raz("zapalniczka");
        }

        // ---------- akumulator i światła

        const float MIJANIA = 1 / 420f, DROGOWE = 1 / 230f, ROZRUCH = 0.2f;
        void Akumulator(float dt)
        {
            if (stop || auto.swiatla == Auto.Swiatla.Zgaszone) return;
            float bylo = auto.prad;
            auto.prad = Mathf.Max(0, bylo - dt * (auto.swiatla == Auto.Swiatla.Drogowe ? DROGOWE : MIJANIA));
            if (bylo > 0.6f && auto.prad <= 0.6f) narrator.Raz("aku1");
            if (bylo > 0 && auto.prad == 0) narrator.Raz("aku2");
            if (szturm.trwa && szturm.pula.Exists(z => z.Napastnik && auto.reflektory.Oswietla(z.Piers) > 0.4f)) narrator.Raz("swiatla1");
        }

        // ---------- benzyna za progiem: zajmuje się od żaru tych, którzy przez nią idą

        static readonly Vector3 PROG = new(5.32f, 0, -1.05f);
        float plonieProg;
        MeshRenderer plomienieProgu;
        static readonly int OGNISKO = Shader.PropertyToID("_Ognisko");

        /// <summary>Kilka zasłon płomieni w poprzek i wzdłuż kałuży, w układzie świata; wygląd w Rozdarcie.shader</summary>
        MeshRenderer PlomienieProgu()
        {
            const int NU = 16, NK = 6;
            var pp = new List<Vector3>(); var uv = new List<Vector2>(); var ii = new List<int>();
            foreach (var (kat, bok) in new[] { (0f, -0.32f), (0, 0), (0, 0.32f), (90, -0.5f), (90, 0.5f) })
                for (int i = 0; i <= NU; i++) for (int j = 0; j <= NK; j++)
                {
                    float u = i / (float)NU * 2 - 1;
                    var m = Swiat.Ziemia(Swiat.Plasko(PROG + Quaternion.Euler(0, kat, 0) * new Vector3(u * (kat > 0 ? 0.55f : 0.95f), 0, bok)));
                    if (i < NU && j < NK) { int a = pp.Count, b = a + NK + 1; ii.AddRange(new[] { a, b, a + 1, a + 1, b, b + 1 }); }
                    pp.Add(m); uv.Add(new(u, j / (float)NK));
                }
            var me = new Mesh { name = "płomienie progu" }; me.SetVertices(pp); me.SetUVs(0, uv); me.SetTriangles(ii, 0);
            me.bounds = new Bounds(Swiat.Ziemia(Swiat.Plasko(PROG)) + Vector3.up * 0.6f, new Vector3(3, 2.5f, 3));
            var o = new GameObject("PlomienieProgu"); o.transform.SetParent(transform, false);
            o.AddComponent<MeshFilter>().sharedMesh = me;
            var r = o.AddComponent<MeshRenderer>(); (r.sharedMaterial, r.shadowCastingMode) = (new Material(plomien), UnityEngine.Rendering.ShadowCastingMode.Off);
            return r;
        }
        void ZwolnijZnaleziska() { if (!plomienieProgu) return; Destroy(plomienieProgu.GetComponent<MeshFilter>().sharedMesh); Destroy(plomienieProgu.sharedMaterial); }

        void Prog(float dt)
        {
            if (st.kanister != 2) return;
            bool Blisko(IWrog z) => z.Napastnik && Droga.Plasko(z.Miejsce - PROG).magnitude < 1.25f;
            if (plonieProg <= 0)
            {
                if (!szturm.trwa || !szturm.wrogowie.Exists(Blisko)) return;
                plonieProg = 26;
                dom.dzwiek.Odtworz("zajecie", PROG, 1.4f, 1, 8);
                narrator.Raz("ogien1");
            }
            plonieProg -= dt;
            float moc = Mathf.Clamp01(plonieProg / 5);
            var dol = Swiat.Ziemia(Swiat.Plasko(PROG));
            if (!plomienieProgu) plomienieProgu = PlomienieProgu();
            plomienieProgu.gameObject.SetActive(plonieProg > 0); plomienieProgu.sharedMaterial.SetFloat(OGNISKO, Mathf.Max(0.01f, moc * Mathf.Clamp01((26 - plonieProg) * 2.5f)));
            szturm.ognisko = (dol + Vector3.up * 0.4f, moc);
            for (float n = dt * 130 * moc; n > Random.value; n--) czastki.Iskry(dol + Vector3.up * 0.06f, new(0.95f, 0.03f, 0.40f), Vector3.up * Random.Range(0.7f, 1.7f), 1, 3.2f);
            if (Random.value < dt * 7 * moc) czastki.Dym(dol + Vector3.up * 0.9f, Vector3.up * 0.7f, 0.3f);
            foreach (var z in szturm.wrogowie) if (Blisko(z) && moc > 0.3f) z.Spal();
            if (plonieProg <= 0) { st.kanister = 3; szturm.ognisko = null; }
        }

        // ---------- psy

        Pies PrzyPsie() { var g = spacer.transform.position; return szturm.psy.Find(p => p.stan != Pies.Stan.Nic && !p.ogar && !p.przyjaciel && p.stan != Pies.Stan.Przemiana && (p.Miejsce - g).magnitude < 3.2f); }

        void RozstawPsy()
        {
            foreach (var p in szturm.psy) p.Zeruj();
            if (szturm.psy.Count == 0) return;
            szturm.psy[0].Postaw(new(-4.5f, -4), new(0, 0)); szturm.psy[1].Postaw(new(15, 4.5f), new(9, 0));
            if (st.pies > 0) szturm.psy[st.pies - 1].przyjaciel = true;
        }

        void Ugryzl(Pies p)
        {
            if (umiera || zakonczenie != null) return;
            Rana(Random.Range(8f, 12) * (1 + 0.25f * szturm.szal), p.Miejsce);
        }

        /// <summary>Po północy część psów przestaje być psami; każdej następnej nocy więcej</summary>
        IEnumerator Ogary()
        {
            yield return new WaitForSeconds(7);
            int ile = 0;
            foreach (var p in szturm.psy)
            {
                if (p.przyjaciel || ile >= st.dzien) continue;
                if (p.stan == Pies.Stan.Nic) p.Usiadz(rozdarcie.Brzeg(0.4f, false).p, spacer.transform.position);
                p.Przemien(); ile++;
                if (ile == 1) { yield return new WaitForSeconds(2.2f); narrator.Raz("ogar"); }
                yield return new WaitForSeconds(4);
            }
        }

        // ---------- obce domy

        Swiat.Drzwi[] sasiedzi; Swiat.Drzwi swoje, otwarty;
        void SzukajDrzwi(Vector3 p)
        {
            if (!Swiat.Jest || Swiat.drzwi.Length == 0 || WObcym) { rDrzwi.pudlo = NIGDZIE; return; }
            if (sasiedzi == null)
            {
                // Klucze pasują do domu najbliżej latarni, a otwarty jest pierwszy garaż po drodze
                float Dal(Swiat.Drzwi d) => Droga.Plasko(d.p).magnitude;
                sasiedzi = Swiat.drzwi.Where(d => Swiat.WGranicach(Swiat.Plasko(d.p + d.n * 1.2f))).ToArray();
                swoje = sasiedzi.Where(d => d.Dom).OrderBy(Dal).First(); otwarty = sasiedzi.Where(d => d.Garaz).OrderBy(Dal).First();
            }
            coZaDrzwiami = null; rDrzwi.pudlo = NIGDZIE;
            float naj = 4;
            foreach (var d in sasiedzi)
            {
                float dal = Droga.Plasko(d.p - p).magnitude;
                if (dal > naj || !(d.Dom || d.p == otwarty.p)) continue;
                (naj, drzwi) = (dal, d);
                rDrzwi.pudlo = new Bounds(d.p + Vector3.up * 1.05f, new Vector3(1.1f, 2, 1.1f));
                coZaDrzwiami = d.p == otwarty.p ? "wejdź do garażu" : d.p == swoje.p && st.klucze ? "otwórz kluczem z breloczka" : d.p == swoje.p && !st.klucze ? "zamknięte, w oknie nikogo" : "zapukaj";
            }
        }

        void PrzyDrzwiach()
        {
            if (drzwi.p == otwarty.p) StartCoroutine(Wejdz(false));
            else if (drzwi.p == swoje.p && st.klucze) StartCoroutine(Wejdz(true));
            else StartCoroutine(Zapukaj(drzwi.p));
        }

        IEnumerator Zapukaj(Vector3 p)
        {
            dom.dzwiek.Odtworz("pukanie", p + Vector3.up * 1.3f, 1, Random.Range(0.94f, 1.04f), 6);
            yield return new WaitForSeconds(Random.Range(1.6f, 3));
            if (Random.value < 0.4f) dom.dzwiek.Odtworz("szczek", p + Vector3.up * 0.5f, 0.6f, 0.9f, 4, 0.2f); // za drzwiami tylko pies
        }

        public IEnumerator Wejdz(bool doIzby)
        {
            if (wstrzymany > 0 || !Swiat.Jest) yield break;
            wstrzymany++; spacer.stoi = true;
            weszl = doIzby ? swoje : otwarty;
            dom.dzwiek.Odtworz("klucz_metal", null, doIzby ? 0.9f : 0.3f);
            yield return Czern(1, 0.7f);
            dom.dzwiek.Skrzydlo("drzwi", false, 1, 0, false);
            izba.SetActive(doIzby); garaz.SetActive(!doIzby); Physics.SyncTransforms();
            var o = doIzby ? IZBA : GARAZ;
            spacer.Postaw(o + new Vector3(doIzby ? 0.5f : 0, 0.3f, -1.45f), o + new Vector3(-0.1f, 1.1f, 1));
            Obraz.ciecie = true;
            yield return new WaitForSeconds(0.5f);
            yield return Czern(0, 0.9f);
            spacer.stoi = false; wstrzymany--;
            if (doIzby) narrator.Raz("obcy1", "obcy2"); else narrator.Raz("garaz1");
        }

        public IEnumerator Wyjdz()
        {
            if (wstrzymany > 0 || weszl is not { } d) yield break;
            wstrzymany++; spacer.stoi = true;
            yield return Czern(1, 0.7f);
            dom.dzwiek.Skrzydlo("drzwi", true, 1, 0, false);
            spacer.Postaw(d.p + d.n * 1.1f + Vector3.up * 0.4f, d.p + d.n * 9 + Vector3.up * 1.4f);
            Opusc();
            Obraz.ciecie = true;
            yield return new WaitForSeconds(0.4f);
            yield return Czern(0, 0.9f);
            spacer.stoi = false; wstrzymany--;
        }
        void Opusc() { weszl = null; izba.SetActive(false); garaz.SetActive(false); }

        // ---------- latarnia

        static readonly int LAMPA_K = Shader.PropertyToID("_LatarniaKolor"), LAMPA_M = Shader.PropertyToID("_LatarniaMiejsce"), ZARNIK = Shader.PropertyToID("_Swiecenie");
        Material zarnik; Transform oprawa;
        void Latarnia(float dt)
        {
            if (!zarnik) foreach (var r in latarnia.GetComponentsInChildren<MeshRenderer>()) if (r.sharedMaterial.name == "zarnik") zarnik = r.material;
            bool noc = minuta is > 1118 and < SWIT + 25;
            if (!noc) (latarniaSwieci, latarniaCzas) = (false, 0);
            else if ((latarniaCzas -= dt) < 0)
            {
                // Świeci po kilkanaście sekund, potem trzepocze i na chwilę gaśnie
                latarniaSwieci = !latarniaSwieci;
                latarniaCzas = latarniaSwieci ? Random.value < 0.3f ? Random.Range(4f, 13) : Random.Range(0.05f, 0.35f) : Random.value < 0.15f ? Random.Range(1f, 3.5f) : Random.Range(0.04f, 0.18f);
            }
            float moc = latarniaSwieci ? 0.9f + 0.1f * Mathf.Sin(Time.time * 71) : 0.02f * (noc ? 1 : 0);
            Buczenie(latarniaSwieci);
            var p = latarnia.transform.TransformPoint(new Vector3(0, 7.5f, 1.52f));
            Shader.SetGlobalVector(LAMPA_K, new Vector3(1, 0.56f, 0.20f) * (3.4f * moc));
            Shader.SetGlobalVector(LAMPA_M, new Vector4(p.x, p.y, -p.z, 0));
            if (zarnik) zarnik.SetVector(ZARNIK, new Vector4(1, 0.56f, 0.20f, 0) * (26 * moc));
        }
        void Buczenie(bool wl)
        {
            if (wl && buczy == null && dom.dzwiek.Ma("latarnia")) { buczy = dom.dzwiek.Rozpocznij("latarnia", 0.5f, 0.05f, false, latarnia.transform.position + Vector3.up * 5); buczy.zasieg = 5; }
            if (!wl && buczy != null) { (buczy.cel, buczy.czas) = (0, 0.05f); buczy = null; }
        }

        // ---------- następny dzień

        const string ZAPISANE = "fabula";
        static string wPamieci; // próby nie ruszają zapisu gracza
        static string Zapisane { get => Flagi.Jest("proby") ? wPamieci : PlayerPrefs.GetString(ZAPISANE, ""); set { if (Flagi.Jest("proby")) wPamieci = value; else { PlayerPrefs.SetString(ZAPISANE, value); PlayerPrefs.Save(); } } }
        /// <summary>Dzień, od którego można grać dalej; 0, gdy nie ma zapisu</summary>
        public static int ZapisanyDzien => string.IsNullOrEmpty(Zapisane) ? 0 : JsonUtility.FromJson<Stan>(Zapisane).dzien;

        /// <summary>Kto nie odjechał przed 5:45, zasypia i budzi się w aucie o 16:10. Dom jest cały, a to, co ma i co wie, zostaje przy nim</summary>
        IEnumerator NastepnyDzien()
        {
            wstrzymany++; spacer.stoi = true;
            Noc++;
            muzyka.Tlo("muz_wieczor");
            yield return Czern(1, 2.2f);
            narrator.Pilnie("koniec_zostan1", "koniec_zostan2");
            yield return null;
            while (narrator.Mowi) yield return null;
            st = Rano(st); st.prad = Mathf.Max(0.1f, auto.prad - 0.3f);
            Zapisane = JsonUtility.ToJson(st);
            ekran.Tekst($"ZOSTAJESZ\n\nDZIEŃ {st.dzien}");
            dom.dzwiek.Odtworz("dzwon", null, 0.5f, 0.9f);
            yield return new WaitForSeconds(3.5f);
            yield return OdRana();
            spacer.stoi = false; wstrzymany--;
            yield return ekran.Napis_(null, 1.6f);
            PowitajDzien();
        }

        static Stan Rano(Stan s)
        {
            var n = s.Kopia();
            n.dzien++;
            (n.deski, n.stos, n.zabite, n.zar, n.ogien, n.nafta) = (s.deski, Mathf.Min(20, 12 + 3 * (n.dzien - 1)), null, 0, false, false);
            (n.linka, n.kanister) = (s.linka == 2 ? 1 : s.linka, s.kanister == 1 ? 1 : 0); // bagażnik jest znów pełny
            (n.kielbasa, n.termos, n.papierosy) = (s.maKielbase, false, 5);
            return n;
        }

        /// <summary>Świat o 16:10 według stanu, pod czarną planszą</summary>
        IEnumerator OdRana()
        {
            szturm.Zeruj(); rozdarcie.Zeruj(); bohater.Zeruj(); czastki.Zeruj(); Wstrzas.Zeruj();
            if (pieklo != null) (pieklo.cel, pieklo.czas) = (0, 0.4f);
            (pieklo, zapis, minuta) = (null, null, START);
            Opusc();
            auto.Zeruj(); auto.prad = st.prad;
            dom.prad = true;
            dom.Ustaw("dzień", "pochmurno", new string[0], new string[0], false, 0);
            szturm.sila = 1 + 0.2f * (st.dzien - 1);
            Odswiez(); RozstawPsy(); ZdarzeniaOd(minuta); UstawSwiatlo(true);
            PrzyAucie();
            yield return null;
            while (!dom.swiatlo.gotowe) yield return null;
            Obraz.ciecie = true;
        }
        void PowitajDzien() => narrator.Powiedz("dzien" + Mathf.Clamp(st.dzien - 1, 1, 4));
    }
}
