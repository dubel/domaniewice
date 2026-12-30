using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEngine;

namespace Domaniewice
{
    /// <summary>Próby trybu fabularnego i kadry z wybranych chwil nocy</summary>
    public partial class Proby
    {
        Fabula f;

        IEnumerator Zacznij()
        {
            var tr = FindAnyObjectByType<Tryby>(FindObjectsInactive.Include);
            f = tr.fabula;
            yield return tr.Opowiadaj();
            spacer.enabled = false;
        }

        // ---------- kadry: -czesc kadry -opis plik.json

        [Serializable] class KadrF { public string nazwa, opcje = ""; public float minuta, czekaj = 1.5f, zostaw; public float[] pos, na; }
        [Serializable] class KadryF { public KadrF[] kadry; }

        /// <summary>
        /// Zrzuty z ekranem gry. Opcje po spacji: latarka lopata krzyz cios maska stacja rozdarcie prad0 ogien nafta kartka lampy, otworz:SKRZYDŁO, zabij:PRZEJŚCIE, wylam:PRZEJŚCIE,
        /// z:stoi|idzie|lezy|plonie|wylazi:x,n (dla wylazi: miejsce na szczelinie). Położenia: x, wysokość, północ.
        /// </summary>
        IEnumerator KadryFabuly()
        {
            yield return Zacznij();
            Vector3 V(float[] a) => new(a[0], a[1], a[2]);
            string mierz = Flagi.Tekst("mierz"); var wynik = new List<string>(); // -mierz wynik.json: zamiast zrzutu czas karty w rozdzielczości laptopa i skali, którą na nim dobiera Plynnosc
            if (mierz != null) { QualitySettings.vSyncCount = 0; Application.targetFrameRate = -1; Obraz.skala = Flagi.Liczba("skala", 0.875f); dom.kamera.targetTexture = new RenderTexture(2880, 1920, UnityEngine.Experimental.Rendering.GraphicsFormat.R8G8B8A8_SRGB, UnityEngine.Experimental.Rendering.GraphicsFormat.None); }
            foreach (var k in JsonUtility.FromJson<KadryF>(File.ReadAllText(Flagi.Tekst("opis"))).kadry)
            {
                if (k.zostaw == 0)
                {
                    f.Zacznij();
                    f.bohater.sterowanie = () => (k.opcje.Contains("cios"), k.opcje.Contains("krzyz"));
                }
                var o = k.opcje.Split(' ', StringSplitOptions.RemoveEmptyEntries).Select(x => x.Split(':')).ToArray();
                oko.position = V(k.pos); oko.LookAt(V(k.na)); var gdzie = oko.position;
                spacer.transform.position = new Vector3(k.pos[0], k.pos[1] - 1.6f, k.pos[2]);
                foreach (var x in o)
                    switch (x[0])
                    {
                        case "lopata": f.st.lopata = true; break;
                        case "krzyz": f.st.krzyz = true; f.bohater.zar = 1; break;
                        case "maska": f.auto.Maska(true, true); break;
                        case "stacja": f.PokazStacje(); break;
                        case "rozdarcie": (f.rozdarcie.cel, f.rozdarcie.tempo) = (1, 99); break;
                        case "prad0": dom.prad = false; break;
                        case "ogien": skrzydla.Przelacz(skrzydla.Wez("palenisko"), true); break;
                        case "nafta": dom.efekty.nafta.Przelacz(true); break;
                        case "lampy": swiatlo.lampy = new() { "kuchnia", "pokoj" }; break;
                        case "otworz": { var s = skrzydla.Wez(x[1]); if (!s.Otwarte) skrzydla.Przelacz(s, true); break; }
                        case "zabij": { var p = f.szturm.przejscia.Find(q => q.nazwa == x[1]); foreach (var s in p.s) if (s.Otwarte) skrzydla.Przelacz(s, true); for (int i = 0; i < 3; i++) p.Zabij(); break; }
                        case "wylam": { var p = f.szturm.przejscia.Find(q => q.nazwa == x[1]); foreach (var s in p.s) if (s.Otwarte) skrzydla.Przelacz(s, true); p.Wylam(-p.Na); break; }
                    }
                f.Przestaw(k.minuta);
                foreach (var x in o.Where(x => x[0] == "z"))
                {
                    var l = x[2].Split(',').Select(q => float.Parse(q, CultureInfo.InvariantCulture)).ToArray();
                    var z = f.szturm.Wolny;
                    if (x[1] == "wylazi") { var (p, d) = f.rozdarcie.Brzeg(l[0], true); z.Wylaz(p, d); continue; }
                    var m = new Vector3(l[0], 0.2f, l[1]); if (Physics.Raycast(m + Vector3.up * 1.4f, Vector3.down, out var h, 5, 1)) m.y = h.point.y;
                    z.Postaw(m, oko.position);
                    if (x[1] == "idzie") z.Napadnij();
                    if (x[1] == "lezy") { z.Napadnij(); z.Trafiony(200, z.Miejsce - oko.position); }
                    if (x[1] == "plonie") z.Spal();
                }
                dom.efekty.latarka.wl = k.opcje.Contains("latarka"); dom.efekty.latarka.skok = true;
                if (k.opcje.Contains("kartka")) f.ekran.Kartka(Kartki.Tresc(3, 5));
                yield return Swiatlo_(); (Obraz.wnetrze, Obraz.noc) = Wejscie.Miejsce(gdzie, dom.efekty);
                float tempo = Obraz.tempo; Obraz.tempo = 1000; Obraz.ciecie = true;
                yield return new WaitForSeconds(k.czekaj);
                Obraz.tempo = tempo;
                if (mierz != null) { yield return Wejscie.Mierz(k.nazwa, wynik); continue; }
                yield return Klatki(4);
                foreach (var z in f.szturm.pula.Where(z => z.stan != Zombie.Stan.Nic)) Debug.Log($"[kadr] {k.nazwa} {z.stan} {z.Miejsce} głowa {z.Glowa} jasność {Potok.Jasnosc(dom.kamera)}");
                yield return Zrzut(k.nazwa);
            }
            if (mierz != null) File.WriteAllText(mierz, "{" + string.Join(",\n ", wynik) + "}\n");
            f.bohater.sterowanie = null;
        }

        // ---------- pomocnicze

        const float SZYBKO = 3;

        IEnumerator Az(Func<bool> co, float najwyzej) { for (float t = 0; t < najwyzej && !co(); t += Time.deltaTime) yield return null; }

        /// <summary>Bohater staje, patrzy, a E robi to, co podpowiada celownik; dłuższe czynności trzyma do końca</summary>
        IEnumerator Zrob(string nazwa, Vector3 nogi, Vector3 na, string opis, Func<bool> skutek)
        {
            spacer.Postaw(nogi, na); yield return null;
            var c = Celuj(nogi + Vector3.up * Spacer.OKO, na);
            if (c == null || !c.opis.StartsWith(opis)) { Proba(nazwa, false, $"celownik: {Co(c)}"); yield break; }
            float ile = c.rzecz?.trzymaj ?? 0;
            f.trzyma = () => (true, false);
            dom.Uzyj();
            yield return Az(skutek, ile + 5);
            f.trzyma = () => (false, false);
            Spoczynek();
            Proba(nazwa, skutek(), c.opis);
            yield return null;
        }

        void Otworz(string nazwa) { var s = skrzydla.Wez(nazwa); if (!s.Otwarte) skrzydla.Przelacz(s, true); Spoczynek(); }
        void Zamknij(string nazwa) { var s = skrzydla.Wez(nazwa); if (s.Otwarte) skrzydla.Przelacz(s, true); Spoczynek(); }

        bool Czysto(out string co)
        {
            var zle = new List<string>();
            if (Obraz.jaskrawosc != 1) zle.Add("jaskrawość"); if (swiatlo.zmierzch != null) zle.Add("zmierzch"); if (!dom.prad) zle.Add("prąd"); if (Time.timeScale != 1) zle.Add("czas"); if (AudioListener.pause) zle.Add("dźwięk");
            if (f.szturm.pula.Any(z => z.stan != Zombie.Stan.Nic)) zle.Add("postacie"); if (skrzydla.lista.Any(s => s.wyrwane)) zle.Add("wyrwane skrzydła"); if (f.szturm.przejscia.Any(p => p.deski > 0)) zle.Add("deski na oknach");
            if (f.rozdarcie.t > 0) zle.Add("rozdarcie"); if (GameObject.Find("deska")) zle.Add("stos desek"); if (f.lopata.gameObject.activeSelf || f.krzyz.gameObject.activeSelf) zle.Add("broń w dłoniach"); if (!f.lopataWSieni.activeSelf) zle.Add("łopata w sieni");
            if (spacer.fabula || spacer.stoi) zle.Add("ruch"); if (dom.celownik.rzeczy.Any(r => r.trzymaj > 0)) zle.Add("rzeczy fabuły"); if (f.auto.Otwarta) zle.Add("maska"); if (f.NaStacji) zle.Add("stacja");
            co = string.Join(", ", zle); return zle.Count == 0;
        }

        // ---------- dzień: szukanie, naprawa, zapiski, deski, droga

        IEnumerator Fabula_()
        {
            yield return Zacznij();
            f.trzyma = () => (false, false); f.bohater.sterowanie = () => default;
            yield return Az(() => f.narrator.dziennik.Contains("start2"), 20);
            Proba("początek: 16:10, auto zgasło, bez latarki", f.Trwa && f.minuta is >= 970 and < 985 && !f.st.latarka && !spacer.maLatarke && f.narrator.dziennik.Contains("start2"), f.minuta);
            yield return Zrzut("fabula1");
            Time.timeScale = SZYBKO;
            var auto = f.auto; Vector3 Grunt(Vector3 p) => Physics.Raycast(new Vector3(p.x, 1.2f, p.z), Vector3.down, out var h, 4, 1) ? h.point : new Vector3(p.x, 0, p.z);
            var kier = Grunt(auto.Kierowca - auto.transform.right * 0.75f);
            var przod = Grunt(auto.transform.TransformPoint(new Vector3(0, 0, 2.95f)));
            Proba("zegar płynie", f.minuta > 970.5f, f.minuta);
            yield return Zrob("latarka ze schowka", kier, auto.Kierowca, "zajrzyj do schowka", () => f.st.latarka && spacer.maLatarke);
            yield return Zrob("pod maskę", przod, auto.Silnik, "otwórz maskę", () => auto.Otwarta && f.st.maskaOgladana);
            Proba("bez części nie ma czego naprawiać", f.ekran.Cel.Contains("klucz do świec") && f.ekran.Cel.Contains("cewka"), f.ekran.Cel.Replace("\n", " / "));
            yield return Zrob("klucz w sieni", new(6.2f, -0.2f, 1.9f), Fabula.KLUCZ.p, "weź klucz", () => f.st.klucz && !f.lezyKlucz.activeSelf);
            yield return Zrob("łopata w sieni", new(6.2f, -0.2f, 1.9f), f.lopataWSieni.GetComponent<Renderer>().bounds.center, "weź łopatę", () => f.st.lopata && !f.lopataWSieni.activeSelf);
            Zamknij("kredens_gora0");
            var c = Celuj(new(2.7f, 1.65f, 1.4f), Fabula.SWIECE.p);
            Proba("przez zamkniętą szafkę świec nie widać", c?.rzecz == null, Co(c));
            Otworz("kredens_gora0");
            yield return Zrob("świece z kredensu", new(2.7f, 0, 1.4f), Fabula.SWIECE.p, "weź świece", () => f.st.swiece);
            yield return Zrob("szuflada: pierwsza kartka", new(1.3f, 0, 5.3f), new(0.5f, 0.45f, 5.27f), "przeszukaj szufladę", () => f.ekran.Czyta);
            float m = f.minuta; yield return new WaitForSeconds(0.6f);
            Proba("przy czytaniu zegar stoi i nie da się iść", f.minuta == m && spacer.stoi);
            f.Odloz(); Proba("kartka odłożona", !f.ekran.Czyta && !spacer.stoi && f.st.zapiski == 1);
            Otworz("lodowka");
            yield return Zrob("kartka w lodówce", new(1.6f, 0, 2.2f), Fabula.KARTKI[1].p, "przeczytaj", () => f.ekran.Czyta); f.Odloz();
            Otworz("szafa_srodek"); Otworz("szafa_prawe");
            yield return Zrob("kartka w szafie", new(2.6f, 0, 5.7f), Fabula.KARTKI[2].p, "przeczytaj", () => f.ekran.Czyta); f.Odloz();
            yield return Zrob("krzyż w szafie", new(2.6f, 0, 5.5f), Fabula.KRZYZ.p, "weź krzyż", () => f.st.krzyz);
            yield return Zrob("młotek i deski", new(18.2f, -0.45f, -3.4f), Fabula.MLOTEK.p, "weź młotek", () => f.st.mlotek && f.st.deski == Fabula.NIESIE_DESEK && f.st.stos == 6);

            // Zabijanie okna
            var w2 = f.szturm.przejscia.Find(p => p.nazwa == "okno_W2"); foreach (var s in w2.s) if (s.Otwarte) skrzydla.Przelacz(s, true); Spoczynek();
            spacer.Postaw(new(1.5f, 0.1f, 3.9f), w2.srodek); Celuj(new(1.5f, 1.75f, 3.9f), w2.srodek); yield return null;
            Proba("okno można zabić", f.DoZabicia(out var opis) == w2, opis);
            f.trzyma = () => (false, true); yield return Az(() => w2.deski == 2, 8); f.trzyma = () => (false, false);
            Proba("Q przybija deski", w2.deski == 2 && f.st.deski == 4 && w2.Zamkniete, w2.deski);
            yield return Zrzut("fabula_deski");
            Celuj(new(1.5f, 1.75f, 3.9f), w2.srodek + new Vector3(0, 0, -0.2f)); Uzyj();
            Proba("próba otwarcia odrywa deskę zamiast otworzyć", w2.deski == 1 && f.st.deski == 5 && !w2.s[0].Otwarte);

            // Stacja
            m = f.minuta;
            yield return Zrob("za bramę, na stację", Grunt(new(25.2f, 0, -4.8f)), new(26.4f, 0.6f, -4.85f), "idź na stację", () => f.NaStacji);
            yield return Az(() => !spacer.stoi, 12);
            Proba("droga trwa 35 minut", f.minuta - m is >= 35 and < 42, f.minuta - m);
            yield return Zrob("cewka na ławce", Grunt(Fabula.CEWKA.p + new Vector3(1.2f, 0, 0)), Fabula.CEWKA.p, "weź cewkę", () => f.st.cewka);
            yield return Zrob("kartka na ławce", Grunt(Fabula.KARTKI[3].p + new Vector3(1.2f, 0, 0)), Fabula.KARTKI[3].p, "przeczytaj", () => f.ekran.Czyta); f.Odloz();
            yield return Zrob("powrót do domu", Grunt(Fabula.PERON + new Vector3(1.4f, 0, -3f)), new(Fabula.PERON.x + 1.4f, 0.6f, Fabula.PERON.z - 4.5f), "wróć do domu", () => !f.NaStacji);
            yield return Az(() => !spacer.stoi, 12);
            Proba("po powrocie stoi na podwórku", spacer.transform.position.x is > 20 and < 27, spacer.transform.position);

            // Naprawa
            yield return Zrob("maska zamknięta", przod, auto.Silnik, auto.Otwarta ? "wymień świece" : "otwórz maskę", () => f.st.swieceWymienione || auto.Otwarta);
            if (!f.st.swieceWymienione) yield return Zrob("świece wymienione", przod, auto.Silnik, "wymień świece", () => f.st.swieceWymienione);
            yield return Zrob("cewka wkręcona", przod, auto.Silnik, "wkręć cewkę", () => f.st.cewkaWkrecona && auto.cewka.activeSelf);
            yield return Zrob("maska w dół", przod, auto.Silnik, "zamknij maskę", () => !auto.Otwarta);
            m = f.minuta;
            yield return Zrob("odpala", kier, auto.Kierowca, "przekręć kluczyk", () => spacer.stoi);
            yield return Az(() => !spacer.stoi, 25);
            Proba("nocą droga wraca na to samo podwórko", f.zakonczenie == null && !spacer.stoi && f.minuta - m > 20 && Vector3.Distance(spacer.transform.position, kier) < 1.2f, f.minuta - m);

            // Odpoczynek, zapiski za wycieraczką
            m = f.minuta;
            yield return Zrob("odpoczynek na ławie", new(1.6f, 0, 1.5f), new(1.5f, 0.5f, 0.6f), "odpocznij", () => spacer.stoi); yield return Az(() => !spacer.stoi, 12);
            Proba("odpoczynek zabiera godzinę", f.minuta - m is >= 60 and < 66, f.minuta - m);
            f.Przestaw(22 * 60 + 20); yield return null;
            Proba("kartka za wycieraczką od 22:15", f.kartki[4].activeSelf);
            yield return Zrob("ostatnia kartka", Grunt(auto.transform.TransformPoint(new Vector3(-1.35f, 0, 1.0f))), f.kartki[4].transform.position, "przeczytaj", () => f.ekran.Czyta); f.Odloz();
            Proba("komplet zapisków", f.st.zapiski == Kartki.ILE, f.st.zapiski);

            // Pauza i wyjście
            var tr = GetComponent<Wejscie>().tryby;
            tr.Pauza(true); m = f.minuta; yield return new WaitForSecondsRealtime(0.6f);
            Proba("pauza zatrzymuje zegar i dźwięk", f.minuta - m < 0.1f && Time.timeScale == 0 && AudioListener.pause && tr.glowne.strona == MenuGlowne.Strona.Pauza);
            tr.Pauza(false); spacer.enabled = false; yield return new WaitForSeconds(0.5f);
            Proba("po pauzie zegar rusza", f.minuta > m && tr.glowne.strona == MenuGlowne.Strona.Brak);
            yield return tr.Spaceruj(); yield return Swiatlo_(); spacer.enabled = false;
            Proba("spacer po fabule jest taki jak przedtem", Czysto(out var brud), brud);
        }

        // ---------- wieczór, północ, wyłamywanie, śmierć

        IEnumerator Noc_()
        {
            yield return Zacznij();
            f.trzyma = () => (false, false); f.bohater.sterowanie = () => default;
            Time.timeScale = SZYBKO;
            void Stan(Vector3 p, Vector3 na) { spacer.Postaw(p, na); oko.position = p + Vector3.up * Spacer.OKO; oko.LookAt(na); (Obraz.wnetrze, Obraz.noc) = Wejscie.Miejsce(p, dom.efekty); }
            Stan(new(2.2f, 0.1f, 1.6f), new(4.4f, 1.4f, 1.6f));
            f.Zacznij(); f.st.latarka = f.st.krzyz = f.st.lopata = true; f.Przestaw(18 * 60 + 25); Stan(new(2.2f, 0.1f, 1.6f), new(4.4f, 1.4f, 1.6f));
            swiatlo.lampy = new() { "kuchnia", "pokoj" }; swiatlo.Zmien();
            foreach (var (n, g, min) in new[] { ("strych", 18, 30), ("ciemno", 18, 55), ("kredens", 19, 40), ("telewizor", 20, 15), ("drzwi", 20, 55), ("prad", 21, 30), ("strych2", 21, 50), ("postac", 22, 10) })
            {
                f.minuta = Mathf.Max(f.minuta, g * 60 + min + 0.5f); yield return Az(() => f.wydarzylo.Contains(n), 2);
                bool ok = f.wydarzylo.Contains(n);
                if (n == "kredens") ok &= skrzydla.Wez("kredens_gora1").Otwarte && skrzydla.Wez("kredens_dol1").Otwarte;
                if (n == "telewizor") ok &= dom.efekty.tv.wl;
                if (n == "drzwi") { bool byly = skrzydla.Wez("drzwi_pokoj").Otwarte; yield return new WaitForSeconds(2.2f); ok &= skrzydla.Wez("drzwi_pokoj").Otwarte != byly; }
                Proba("zdarzenie: " + n, ok, f.minuta);
            }
            var ten = f.szturm.pula.FirstOrDefault(z => z.stan == Zombie.Stan.Stoi);
            Proba("ktoś stoi za płotem", ten != null);
            if (ten != null)
            {
                var skad = new Vector3(-6, 0, 5.2f); if (Physics.Raycast(skad + Vector3.up * 3, Vector3.down, out var h, 8, 1)) skad = h.point;
                Stan(skad, ten.Glowa); dom.efekty.latarka.wl = true; yield return Swiatlo_(); yield return Zrzut("noc_postac");
                yield return Az(() => ten.stan == Zombie.Stan.Nic, 5);
                Proba("oświetlony znika", ten.stan == Zombie.Stan.Nic);
            }
            Stan(new(2.2f, 0.1f, 1.6f), new(4.4f, 1.4f, 1.6f));
            f.minuta = 22 * 60 + 51; yield return Az(() => skrzydla.lista.Count(s => s.Otwarte && s.typ == "szafka") > 6, 6);
            Proba("wszystkie szafki naraz", skrzydla.lista.Count(s => s.Otwarte && s.typ == "szafka") > 6, skrzydla.lista.Count(s => s.Otwarte));
            foreach (var p in f.szturm.przejscia) foreach (var s in p.s) if (s.Otwarte) skrzydla.Przelacz(s, true);
            Spoczynek(); f.szturm.przejscia[0].Zabij();
            f.minuta = Fabula.ZAPIS + 0.2f; yield return Az(() => f.wydarzylo.Contains("zapis"), 2);
            Proba("zapis o 23:55", f.wydarzylo.Contains("zapis"));
            f.minuta = Fabula.POLNOC; yield return Az(() => f.szturm.trwa, 25);
            Proba("północ: ziemia pęka, prądu nie ma", f.szturm.trwa && f.rozdarcie.t > 0.5f && !dom.prad && swiatlo.lampy.Count == 0 && !dom.efekty.tv.wl, f.rozdarcie.t);
            yield return Az(() => f.szturm.Ilu >= 2, 25);
            Proba("wychodzą z rozdarcia", f.szturm.Ilu >= 2, f.szturm.Ilu);
            Stan(new(-3.2f, 0, -1.2f), f.rozdarcie.Srodek + Vector3.up); f.bohater.hp = 1000; yield return Zrzut("noc_wychodza"); Stan(new(2.2f, 0.1f, 1.6f), new(4.4f, 1.4f, 1.6f));
            f.bohater.hp = 100;
            string pekly = ""; f.szturm.zdarzenie += (co, p) => { if (co != "uderzono") pekly += $"{co} {p.nazwa} "; };
            f.szturm.sila = 6;
            yield return Az(() => f.szturm.przejscia.Any(p => p.wylamane), 60);
            Proba("wyłamują drzwi albo okno", f.szturm.przejscia.Any(p => p.wylamane), pekly);
            f.szturm.sila = 12;
            yield return Az(() => f.bohater.hp < 100, 60);
            Proba("wchodzą i dosięgają bohatera", f.bohater.hp < 100, $"{f.bohater.hp:F0}, {pekly}");
            yield return Zrzut("noc_w_domu");
            yield return Az(() => !f.bohater.Zyje, 60);
            Proba("można zginąć", !f.bohater.Zyje, f.bohater.hp);
            yield return Az(() => f.bohater.Zyje && !spacer.stoi, 25);
            Proba("po śmierci znowu 23:55, drzwi całe, deska na miejscu", f.minuta is >= Fabula.ZAPIS and < Fabula.ZAPIS + 3 && f.bohater.hp == 100 && dom.prad && f.szturm.przejscia.All(p => !p.wylamane) && f.szturm.przejscia[0].deski == 1 && f.szturm.Ilu == 0 && f.rozdarcie.t == 0 && f.st.krzyz && f.st.lopata, $"{f.minuta} {f.bohater.hp}");
            yield return Az(() => f.szturm.trwa, 40);
            Proba("północ przychodzi drugi raz", f.szturm.trwa, f.minuta);
            var tr = GetComponent<Wejscie>().tryby; yield return tr.Tytul();
            Time.timeScale = 1; yield return null;
            Proba("tytuł w środku szturmu sprząta świat", Czysto(out var brud), brud);
        }

        /// <summary>
        /// Cała noc z prostym graczem, do strojenia trudności; nie jest próbą zaliczeniową. -bot: „bierny” siedzi w pokoju,
        /// „deski” najpierw zabija drzwi na dwór i okna, „lopata” i „krzyz” do tego walczą przy piecu w kuchni
        /// </summary>
        IEnumerator Wywazenie()
        {
            yield return Zacznij();
            string bot = Flagi.Tekst("bot", "bierny"), dzieje = ""; bool walczy = bot is "lopata" or "krzyz";
            f.trzyma = () => (false, false); f.bohater.sterowanie = () => default;
            f.Zacznij(); f.st.latarka = true; (f.st.lopata, f.st.krzyz) = (walczy, bot == "krzyz");
            f.minuta = 23 * 60 + 50; f.Przestaw(f.minuta);
            foreach (var p in f.szturm.przejscia) foreach (var s in p.s) if (s.Otwarte) skrzydla.Przelacz(s, true);
            skrzydla.Przelacz(skrzydla.Wez("palenisko"), true); Spoczynek();
            var stoje = walczy ? new Vector3(1.9f, 0.1f, 1.3f) : new Vector3(3.2f, 0.1f, 5.2f);
            void Patrz(Vector3 na) { spacer.Postaw(stoje, na); oko.position = stoje + Vector3.up * Spacer.OKO; oko.LookAt(na); }
            Patrz(new(4.4f, 1.4f, 1.6f));
            Time.timeScale = 4;
            yield return Az(() => f.minuta >= Fabula.ZAPIS + 1, 60);
            if (bot != "bierny") foreach (var p in f.szturm.przejscia) if (p.okno || p.nazwa == "drzwi_dwor") for (int i = 0; i < 2; i++) p.Zabij();
            f.szturm.zdarzenie += (co, p) => { if (co != "uderzono") dzieje += $"\n     {f.minuta - Fabula.POLNOC,4:F0} min: {co} {p.nazwa}, zdrowie {f.bohater.hp:F0}"; };
            float cios = 0, najmniej = 100, naprawa = 0; int zapas = 4; // z dwunastu desek osiem jest już przybitych
             bool gora = false; int bylo = 0; float ostatnie = 100;
            f.bohater.sterowanie = () => { bool c = cios > 0.9f; if (c) cios = 0; return (c, gora); };
            while (f.minuta < Fabula.SWIT && f.bohater.Zyje)
            {
                cios += Time.deltaTime;
                Zombie naj = null; float dal = 9;
                foreach (var z in f.szturm.pula) if (z.Napastnik) { float d = (z.Piers - oko.position).magnitude; if (d < dal && f.szturm.Widzi(z.Piers)) (naj, dal) = (z, d); }
                if (walczy && naj != null) Patrz(naj.Piers);
                if (dal > 1.7f) cios = Mathf.Min(cios, 0.5f); // zamach dopiero w zasięgu
                gora = bot == "krzyz" && naj != null && dal < 3.5f && (gora ? f.bohater.zar > 0 : f.bohater.zar > 0.35f);
                if (gora) cios = 0;
                // Gdy w domu spokój, co kilka sekund dobija deskę tam, gdzie jest najgorzej: tyle trwa dojście i praca
                naprawa = naj == null || Droga.Strefa(naj.Miejsce) == "dwor" ? naprawa + Time.deltaTime : 0;
                if (Mathf.Floor(f.minuta / 20) != Mathf.Floor((f.minuta - Time.deltaTime * 0.6f) / 20)) dzieje += $"\n     {f.minuta - Fabula.POLNOC,4:F0} min: żar {f.bohater.zar:F2} ogień {dom.efekty.ogien.moc:F1} do ognia {Droga.Plasko(oko.position - dom.efekty.ogien.Miejsce).magnitude:F2} m, napastników {f.szturm.Ilu}, najbliższy {dal:F1} m, spalonych {f.szturm.spalonych}";
                var piec = skrzydla.Wez("palenisko"); if (bot == "krzyz" && naprawa > 4 && !piec.Otwarte) skrzydla.Przelacz(piec, true); // podsyca ogień
                if (bot == "krzyz" && zapas > 0 && naprawa > 7 && f.szturm.przejscia.Where(p => (p.okno || p.nazwa == "drzwi_dwor") && p.deski == 0).OrderBy(p => p.hp).FirstOrDefault() is { } slabe) { slabe.Zabij(); zapas--; naprawa = 0; dzieje += $"\n     {f.minuta - Fabula.POLNOC,4:F0} min: deska na {slabe.nazwa}"; }
                najmniej = Mathf.Min(najmniej, f.bohater.hp);
                if (f.bohater.hp < ostatnie - 5) bylo++; ostatnie = f.bohater.hp;
                yield return null;
            }
            Time.timeScale = 1;
            Proba($"bot {bot}", true, $"{(f.bohater.Zyje ? "dożył świtu" : $"zginął {f.minuta - Fabula.POLNOC:F0} min po północy")}, najmniej zdrowia {najmniej:F0}, trafiony {bylo} razy, spalonych {f.szturm.spalonych}{dzieje}");
        }

        // ---------- walka i zakończenia

        IEnumerator Konce()
        {
            var tr = FindAnyObjectByType<Tryby>(FindObjectsInactive.Include);
            void Stan(Vector3 p, Vector3 na) { spacer.Postaw(p, na); oko.position = p + Vector3.up * Spacer.OKO; oko.LookAt(na); (Obraz.wnetrze, Obraz.noc) = Wejscie.Miejsce(p, dom.efekty); }
            IEnumerator Od(float minuta)
            {
                yield return Zacznij();
                f.trzyma = () => (false, false); f.bohater.sterowanie = () => default;
                Time.timeScale = SZYBKO;
                f.st.latarka = f.st.krzyz = f.st.lopata = true;
                foreach (var p in f.szturm.przejscia) foreach (var s in p.s) if (s.Otwarte) skrzydla.Przelacz(s, true);
                Spoczynek(); f.Przestaw(minuta); dom.prad = false;
                Stan(new(2.2f, 0.1f, 1.6f), new(4.4f, 1.4f, 1.6f)); yield return Swiatlo_();
            }
            Zombie Nowy(Vector3 p) { var z = f.szturm.Wolny; if (Physics.Raycast(p + Vector3.up * 1.5f, Vector3.down, out var h, 5, 1)) p.y = h.point.y; z.Postaw(p, spacer.transform.position); z.Napadnij(); return z; }

            yield return Od(24 * 60 + 60);
            // Łopata
            var z = Nowy(new(3.5f, 0.2f, 1.6f)); bool cios = false; int ciosy = 0;
            f.bohater.sterowanie = () => { cios = !cios; if (cios) ciosy++; return (cios, false); };
            yield return Az(() => { oko.LookAt(z.Piers); f.bohater.hp = 100; return z.stan is Zombie.Stan.Pada or Zombie.Stan.Lezy; }, 20);
            f.bohater.sterowanie = () => default;
            Proba("łopata przewraca", z.stan is Zombie.Stan.Pada or Zombie.Stan.Lezy, z.stan);
            yield return Az(() => z.stan == Zombie.Stan.Lezy, 6); dom.efekty.latarka.wl = true; oko.LookAt(z.Glowa);
            yield return Zrzut("walka_lezy");
            var cel = z.Glowa; Stan(Droga.Plasko(cel) + new Vector3(-0.9f, 0.1f, 0.1f), cel); yield return null;
            var c = dom.Cel(); Proba("leżącemu można obejrzeć twarz", c?.opis == "obejrzyj twarz", Co(c));
            if (c?.opis == "obejrzyj twarz") { f.trzyma = () => (true, false); dom.Uzyj(); yield return Az(() => f.st.twarz, 3); f.trzyma = () => (false, false); }
            Proba("to ta sama twarz", f.st.twarz);
            yield return Az(() => z.stan == Zombie.Stan.Idzie, 40); Proba("po chwili wstaje", z.Napastnik && z.stan != Zombie.Stan.Lezy, z.stan);
            // Krzyż
            Stan(new(2.0f, 0.1f, 1.6f), new(4.4f, 1.4f, 1.6f)); f.bohater.zar = 1; f.bohater.sterowanie = () => (false, true);
            yield return Az(() => { oko.LookAt(z.Piers); f.bohater.hp = 100; return z.stan == Zombie.Stan.Plonie; }, 8);
            Proba("rozgrzany krzyż zapala", z.stan == Zombie.Stan.Plonie, z.stan); yield return Az(() => z.stan == Zombie.Stan.Nic, 6);
            Proba("zostaje popiół", z.stan == Zombie.Stan.Nic && f.szturm.spalonych == 1);
            yield return Az(() => f.bohater.zar <= 0, 12); yield return Klatki(2); Proba("krzyż stygnie", f.bohater.zar <= 0 && !f.bohater.swieci);
            z = Nowy(new(3.9f, 0.2f, 1.6f)); yield return Az(() => { f.bohater.hp = 100; return false; }, 2.5f); Proba("zimny nic nie da", z.Napastnik && !z.Przypiekany); f.bohater.sterowanie = () => default; z.Zniknij();
            // Grzanie przy piecu
            Otworz("palenisko"); var og = Droga.Plasko(dom.efekty.ogien.Miejsce); Stan(og + (new Vector3(2.9f, 0, 1.3f) - og).normalized * 1.3f + Vector3.up * 0.1f, dom.efekty.ogien.Miejsce); yield return Az(() => f.bohater.zar > 0.2f, 12);
            Proba("przy ogniu żar wraca", f.bohater.zar > 0.2f, $"{f.bohater.zar:F2}, {Droga.Plasko(oko.position - dom.efekty.ogien.Miejsce).magnitude:F2} m, ogień {og}");
            // Okno
            Stan(new(3.0f, 0.1f, 4.6f), new(0.2f, 1.4f, 3.9f)); var w2 = f.szturm.przejscia.Find(p => p.nazwa == "okno_W2"); w2.Wylam(-w2.Na);
            z = Nowy(new(-1.6f, 0, 3.9f)); bool oknem = false;
            yield return Az(() => { oknem |= z.stan == Zombie.Stan.Okno; f.bohater.hp = 100; return z.stan != Zombie.Stan.Okno && Droga.Strefa(z.Miejsce) == "pokoj"; }, 15);
            Proba("wyłamanym oknem wchodzi do pokoju", oknem && Droga.Strefa(z.Miejsce) == "pokoj" && z.Miejsce.y is > -0.1f and < 0.4f, z.Miejsce); z.Zniknij();

            // Świt i odjazd
            int noc = Fabula.Noc; bool konczy = false; void K() => konczy = true; f.koniec += K;
            for (int i = 0; i < 3; i++) Nowy(new(-3 - i, 0, 0)); f.szturm.trwa = true;
            f.st.swieceWymienione = f.st.cewkaWkrecona = true; f.minuta = Fabula.SWIT; yield return Az(() => !f.szturm.trwa && f.szturm.Ilu == 0, 8);
            Proba("o świcie płoną wszyscy", f.szturm.Ilu == 0 && !f.szturm.trwa);
            f.Przestaw(Fabula.SWIT + 5); var auto = f.auto; var kier = auto.Kierowca - auto.transform.right * 0.75f; kier.y = -0.4f;
            yield return Zrob("rano odpala", kier, auto.Kierowca, "przekręć kluczyk", () => f.zakonczenie == "odjazd");
            yield return Az(() => konczy, 60); Proba("zakończenie: odjazd", konczy && Fabula.Noc == noc + 1, Fabula.Noc);
            yield return Az(() => tr.tryb == Tryby.Tryb.Tytul && !tr.przelacza, 10); Time.timeScale = 1; yield return null; Proba("po zakończeniu ekran tytułowy, świat czysty", tr.tryb == Tryby.Tryb.Tytul && Czysto(out _), Czysto(out var b1) ? "" : b1);

            // Nie zdążył
            konczy = false; yield return Od(Fabula.SWIT + 60); f.minuta = Fabula.KONIEC; yield return Az(() => konczy, 60);
            Proba("zakończenie: zostajesz", konczy && f.zakonczenie == "zostajesz" && Fabula.Noc == noc + 2, f.zakonczenie);
            yield return Az(() => tr.tryb == Tryby.Tryb.Tytul && !tr.przelacza, 10);

            // Wpuść ich
            konczy = false; yield return Od(25 * 60); f.st.zapiski = Kartki.ILE; f.szturm.trwa = true; for (int i = 0; i < 4; i++) Nowy(new(2 + i, 0, -3));
            Proba("drzwi bez wiedzy o twarzy tylko się otwierają", !dom.przechwyc(f.szturm.Dwor.s[0])); f.st.twarz = true; Stan(new(5.3f, -0.2f, 1.2f), new(5.3f, 1.2f, 0));
            Proba("z wiedzą zaczynają zakończenie", dom.przechwyc(f.szturm.Dwor.s[0])); yield return Az(() => f.zakonczenie == "wpusc", 2);
            yield return new WaitForSeconds(16); yield return Zrzut("koniec_wpusc"); yield return Az(() => konczy, 70);
            Proba("zakończenie: wpuść ich", konczy && f.zakonczenie == "wpusc" && Fabula.Noc == noc + 3, f.zakonczenie);
            f.koniec -= K; yield return Az(() => tr.tryb == Tryby.Tryb.Tytul && !tr.przelacza, 10); Time.timeScale = 1; yield return null;
            Proba("świat czysty po trzech nocach", Czysto(out var b2), b2);
        }

        // ---------- pamięć: kilka nocy pod rząd

        IEnumerator Wycieki()
        {
            var tr = FindAnyObjectByType<Tryby>(FindObjectsInactive.Include);
            (Dictionary<string, int> ile, float mb, float rss) Policz()
            {
                var d = new Dictionary<string, int>();
                foreach (var o in Resources.FindObjectsOfTypeAll<UnityEngine.Object>()) { string n = o.GetType().Name; d[n] = d.GetValueOrDefault(n) + 1; }
                float rss = 0; if (File.Exists("/proc/self/statm")) rss = long.Parse(File.ReadAllText("/proc/self/statm").Split(' ')[1]) * 4096f / 1048576;
                return (d, UnityEngine.Profiling.Profiler.GetTotalAllocatedMemoryLong() / 1048576f, rss);
            }
            var pomiary = new List<(Dictionary<string, int> ile, float mb, float rss)>();
            for (int noc = 0; noc < 5; noc++)
            {
                yield return Zacznij();
                f.trzyma = () => (false, false); bool cios = false; f.bohater.sterowanie = () => { cios = !cios; return (cios, false); };
                Time.timeScale = SZYBKO;
                f.st.latarka = f.st.lopata = f.st.mlotek = true; f.Przestaw(23 * 60 + 50); f.minuta = Fabula.ZAPIS + 0.1f; yield return null; yield return null;
                f.minuta = Fabula.POLNOC; yield return Az(() => f.szturm.trwa, 25);
                spacer.Postaw(new(3.2f, 0.1f, 1.6f), new(4.4f, 1.4f, 1.6f)); f.szturm.sila = 12; f.szturm.naraz = 8;
                foreach (var p in f.szturm.przejscia.Take(4)) { p.Zabij(); p.Zabij(); }
                yield return Az(() => { f.bohater.hp = 100; return false; }, 14);
                foreach (var p in f.szturm.przejscia) if (!p.wylamane) p.Wylam(-p.Na);
                foreach (var x in f.szturm.pula.ToArray()) x.Spal();
                yield return new WaitForSeconds(3);
                f.bohater.hp = 0; yield return Az(() => f.bohater.Zyje && !spacer.stoi, 25); // śmierć i powrót
                yield return tr.Tytul(); Time.timeScale = 1;
                yield return new WaitForSeconds(2.5f); // dźwięki cichną
                yield return Resources.UnloadUnusedAssets(); GC.Collect(); yield return Klatki(3);
                pomiary.Add(Policz()); var q = pomiary[^1]; wyniki.Add($"     noc {noc + 1}: obiektów {q.ile.Values.Sum()}, zajęte {q.mb:F1} MB, proces {q.rss:F0} MB");
            }
            var (a, b) = (pomiary[2], pomiary[^1]); // pierwsze noce zakładają pule (głosy dźwięku rosną do największej liczby naraz)
            var roznice = b.ile.Where(k => k.Value != a.ile.GetValueOrDefault(k.Key)).Select(k => $"{k.Key} {k.Value - a.ile.GetValueOrDefault(k.Key):+0;-0}").ToArray();
            // Źródło dźwięku to cztery obiekty, a ile ich jest, zależy od losowego nałożenia się odgłosów; pilnuje ich limit puli
            int Bez(Dictionary<string, int> d) => d.Values.Sum() - 4 * d.GetValueOrDefault("AudioSource");
            Proba("liczba obiektów nie rośnie", Bez(b.ile) - Bez(a.ile) <= 2, string.Join(", ", roznice));
            Proba("źródła dźwięku w granicach puli", b.ile["AudioSource"] <= Dzwiek.NARAZ + 24, b.ile["AudioSource"]);
            Proba("tekstury, siatki i materiały nie rosną", new[] { "Texture2D", "Texture3D", "Cubemap", "RenderTexture", "Mesh", "Material" }.All(n => b.ile.GetValueOrDefault(n) <= a.ile.GetValueOrDefault(n)));
            Proba("pamięć silnika nie rośnie", b.mb - a.mb < 8, $"{b.mb - a.mb:+0.0;-0.0} MB");
            Proba("pamięć procesu nie rośnie", b.rss - a.rss < 60, $"{b.rss - a.rss:+0;-0} MB");
        }
    }
}
