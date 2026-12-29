using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.UIElements;

namespace Domaniewice
{
    /// <summary>
    /// Próby zachowania w gotowym playerze (odpowiedniki narzedzia/akcje_test.mjs, trasa.mjs i dzwiek_test.mjs): narzedzia/unity.sh proby.
    /// -proby katalog, -czesc akcje|wejscie|dzwiek; wynik w katalog/czesc.txt, zrzuty okna obok. Kod wyjścia 1, gdy któraś zawiedzie.
    /// Akcje i trasa liczą czas same, wejście idzie przez wirtualną klawiaturę, mysz i pad, dźwięk mierzy miks na wyjściu.
    /// Położenia jak w tamtych testach, w osiach three.js.
    /// </summary>
    public class Proby : MonoBehaviour
    {
        readonly List<string> wyniki = new();
        int zle;
        string katalog, stoi; // stoi: gdzie i na czym utknął ostatni marsz
        Dom dom; Skrzydla skrzydla; Spacer spacer; Swiatlo swiatlo; Dzwiek dzwiek; Menu menu; Transform oko;

        static Vector3 T(float x, float y, float z) => new(x, y, -z);

        void Proba(string nazwa, bool ok, object info = null)
        {
            if (!ok) zle++;
            wyniki.Add($"{(ok ? "OK  " : "BŁĄD")} {nazwa}{(info == null || info is string { Length: 0 } ? "" : $"  [{info}]")}");
        }

        IEnumerator Start()
        {
            var we = GetComponent<Wejscie>();
            (dom, spacer, swiatlo, dzwiek, menu, oko) = (we.dom, we.spacer, we.swiatlo, we.dzwiek, we.menu, we.kamera.transform);
            skrzydla = dom.skrzydla;
            katalog = Flagi.Tekst("proby");
            Directory.CreateDirectory(katalog);
            string czesc = Flagi.Tekst("czesc", "akcje");
            Application.logMessageReceived += (t, _, typ) => { if (typ is LogType.Exception or LogType.Error) Proba("wyjątek", false, t); };
            while (!swiatlo.gotowe) yield return null;
            var r = czesc switch { "wejscie" => Wejscie_(), "dzwiek" => Dzwiek_(), _ => Akcje() };
            while (true)
            {
                bool dalej;
                try { dalej = r.MoveNext(); } catch (Exception e) { Proba("wyjątek", false, e); break; }
                if (!dalej) break;
                yield return r.Current;
            }
            File.WriteAllLines(Path.Combine(katalog, czesc + ".txt"), wyniki.Append(zle == 0 ? $"{czesc}: OK, prób {wyniki.Count}" : $"{czesc}: BŁĄD, nieudanych {zle} z {wyniki.Count}"));
            Application.Quit(zle == 0 ? 0 : 1);
        }

        // ---------- pomocnicze

        Celownik.Cel Celuj(Vector3 skad, Vector3 dokad)
        {
            oko.position = skad;
            oko.LookAt(dokad);
            return dom.Cel();
        }

        static string Co(Celownik.Cel c) => c == null ? "nic" : $"{c.skrzydlo?.nazwa ?? c.izba}: {c.opis}";

        /// <summary>Doprowadza ruch skrzydeł do końca</summary>
        void Spoczynek() { for (int i = 0; i < 200; i++) skrzydla.Krok(1 / 60f); dom.Stan(); }

        void Uzyj() { dom.Uzyj(); Spoczynek(); }

        /// <summary>Idzie prosto do celu; zwraca, czy doszedł, i czy po drodze nie przeniknął przez coś</summary>
        (bool doszedl, bool czysto, float skok) Do(Vector3 cel, int krokow = 360)
        {
            bool czysto = true; float skok = 0;
            Vector2 Zostalo() => new(cel.x - spacer.transform.position.x, cel.z - spacer.transform.position.z);
            for (int i = 0; i < krokow && Zostalo().magnitude > 0.12f; i++)
            {
                spacer.Patrz(new Vector3(cel.x, spacer.transform.position.y + spacer.oko, cel.z));
                var a = spacer.transform.position;
                spacer.Krok(Vector2.up, false, 1 / 60f);
                var b = spacer.transform.position;
                skok = Mathf.Max(skok, b.y - a.y);
                foreach (float h in new[] { 0.3f, 1.0f, 1.5f })
                    if (Physics.Linecast(a + Vector3.up * h, new Vector3(b.x, a.y + h, b.z), Skrzydla.CHODZENIE)) czysto = false;
            }
            return (Zostalo().magnitude < 0.2f, czysto, skok);
        }

        bool Idz(Vector2 a, Vector2 b)
        {
            spacer.Postaw(T(a.x, 1.7f, a.y), T(b.x, 1.7f, b.y));
            bool doszedl = Do(T(b.x, 0, b.y)).doszedl;
            var c = spacer.transform.position;
            stoi = doszedl ? "" : $"stoi w {c.x:F2}, {-c.z:F2}: " + string.Join(", ", Physics.OverlapCapsule(c + Vector3.up * 0.4f, c + Vector3.up * 1.2f, 0.34f, Skrzydla.CHODZENIE).Select(x => x.name).Distinct());
            return doszedl;
        }

        static IEnumerator Klatki(int n) { for (int i = 0; i < n; i++) yield return null; }

        // ---------- drzwi, meble, włączniki, trasa

        IEnumerator Akcje()
        {
            spacer.enabled = false;
            Skrzydla.Skrzydlo S(string n) => skrzydla.Wez(n);

            Proba("start: szafa jak na nagraniu", S("szafa_srodek").Otwarte && !S("szafa_prawe").Otwarte && S("drzwi_dwor").Otwarte && !S("lodowka").Otwarte);

            // Trasa: podjazd, turkusowe drzwi, sień, kuchnia, pokój; potem marsze w ściany
            spacer.Postaw(T(5.3f, 1.7f, 5), T(5.3f, 1.7f, 0));
            float najwyzej = 0;
            foreach (var (x, z) in new[] { (5.32f, 0.8f), (5.32f, -1.1f), (5f, -1.55f), (3.4f, -1.55f), (1.86f, -1.95f), (1.86f, -3.5f), (1.75f, -4.6f) })
            {
                var d = Do(T(x, 0, z), 600);
                najwyzej = Mathf.Max(najwyzej, d.skok);
                Proba($"trasa do {x}, {z}", d.doszedl && d.czysto, d.doszedl ? "" : $"utknął w {spacer.transform.position:F2}, przenikanie {!d.czysto}");
            }
            Proba("trasa: stopnie bez skoków", najwyzej <= 0.26f, najwyzej);
            foreach (var (n, a, b) in new[] { ("kuchnia, ściana za lodówką", new Vector2(1.2f, -2), new Vector2(1.2f, -5)), ("kuchnia, ściana południowa", new(3.3f, -1.5f), new(3.3f, 3)), ("pokój, okno W1", new(1.6f, -5.9f), new(-3, -5.9f)),
                ("pokój, ściana północna", new(2, -4.6f), new(2, -10)), ("sień, komórka", new(5.8f, -1.5f), new(5.8f, -5)), ("dwór, ściana zachodnia", new(-3, -3), new(3, -3)), ("dwór, szczyt", new(2.4f, 4), new(2.4f, -3)) })
            {
                spacer.Postaw(T(a.x, 1.7f, a.y), T(b.x, 1.7f, b.y));
                var d = Do(T(b.x, 0, b.y), 500);
                Proba($"zatrzymuje: {n}", !d.doszedl && d.czysto, d.doszedl || !d.czysto ? $"{spacer.transform.position:F2}" : "");
            }

            foreach (var (n, skad, a, b) in new[] { ("drzwi_dwor", T(5.3f, 1.6f, -0.9f), new Vector2(5.32f, 1.2f), new Vector2(5.32f, -1)), ("drzwi_kuchnia", T(5.4f, 1.6f, -1.6f), new(5.4f, -1.55f), new(3.4f, -1.55f)), ("drzwi_pokoj", T(1.7f, 1.6f, -4.4f), new(1.84f, -2.2f), new(1.84f, -4.2f)) })
            {
                Proba($"{n}: otwarte przepuszczają", Idz(a, b), stoi);
                var c = Celuj(skad, S(n).srodek);
                Proba($"{n}: celownik", c?.skrzydlo == S(n) && c.opis == "zamknij drzwi", Co(c));
                Uzyj();
                Proba($"{n}: E zamyka", !S(n).Otwarte);
                Proba($"{n}: zamknięte zatrzymują", !Idz(a, b));
                if (!S(n).Otwarte) skrzydla.Przelacz(S(n), true);
                Proba($"{n}: znów przepuszczają", Idz(a, b), stoi);
            }
            foreach (var (n, skad) in new[] { ("okno_W1", T(1.5f, 1.6f, -5.9f)), ("okno_W2", T(1.5f, 1.6f, -4)), ("okno_W3", T(1.5f, 1.6f, -1.7f)) })
            {
                var sr = S(n + "_l").srodek;
                var c = Celuj(new Vector3(skad.x, skad.y, sr.z), sr + Vector3.up * 0.1f);
                Proba($"{n}: celownik ze środka", c?.skrzydlo?.para == n, Co(c));
                Uzyj();
                Proba($"{n}: otwiera się para", S(n + "_l").Otwarte && S(n + "_p").Otwarte);
            }
            { // firanki: średnia z 40 s, bo wiatr ma przerwy
                Vector3 Srednia() { var s = Vector3.zero; for (int i = 0; i < 2700; i++) { var w = dom.Firanki(1 / 60f); if (i >= 300) s += w / 2400; } return s; }
                var otwarte = Srednia(); skrzydla.Przelacz(S("okno_W2_l"), true); var zamkniete = Srednia();
                Proba("firanki: falują mocniej przy otwartym oknie", Mathf.Min(otwarte.x, otwarte.y, otwarte.z) > 0.03f && zamkniete.y < 0.012f && zamkniete.x > 0.03f, $"{otwarte:F3} {zamkniete:F3}");
                skrzydla.Przelacz(S("okno_W1_l"), true); skrzydla.Przelacz(S("okno_W3_l"), true);
            }
            {
                var skad = T(1.9f, 1.6f, -2.3f);
                var c = Celuj(skad, T(0.8f, 0.9f, -2.6f));
                Proba("lodówka: celownik", c?.opis == "otwórz lodówkę", Co(c));
                Color L() => Shader.GetGlobalVector("_LodowkaKolor");
                bool ciemna = L().r == 0 && !dom.zaroweczka.enabled;
                Uzyj();
                Proba("lodówka: E otwiera, lampka świeci", S("lodowka").Otwarte && ciemna && L().r > 0 && dom.zaroweczka.enabled && Shader.GetGlobalFloat("_LodowkaUchyl") == 1);
                Proba("lodówka: otwarta przepuszcza do pokoju", Idz(new(1.84f, -2.2f), new(1.84f, -4.2f)), stoi);
                c = Celuj(T(1.9f, 1.6f, -2), S("lodowka").Miejsce);
                Proba("lodówka: celownik na otwartych drzwiczkach", c?.opis == "zamknij lodówkę", Co(c));
                Uzyj();
                Proba("lodówka: E zamyka, lampka gaśnie", !S("lodowka").Otwarte && L().r == 0 && !dom.zaroweczka.enabled);
            }
            foreach (var (skad, dokad, co) in new[] { (T(5.3f, 1.6f, -1.4f), T(5.3f, 1.2f, 0), "drzwi_dwor"), (T(5.4f, 1.6f, 1.3f), T(5.3f, 1.1f, 0), "drzwi_dwor"), (T(3.4f, 1.6f, -1.5f), T(4.6f, 1.2f, -1.55f), "drzwi_kuchnia"), (T(5.6f, 1.5f, -1.5f), T(4.6f, 1.2f, -1.55f), "drzwi_kuchnia"),
                (T(1.84f, 1.6f, -2), T(1.84f, 1.2f, -3), "drzwi_pokoj"), (T(1.8f, 1.6f, -4.3f), T(1.84f, 1.2f, -3), "drzwi_pokoj"), (T(1.5f, 1.6f, -6), T(0, 1.4f, -6), "okno_W1"), (T(1.6f, 1.6f, -4.1f), T(0, 1.3f, -3.9f), "okno_W2"), (T(1.5f, 1.6f, -1.7f), T(0, 1.4f, -1.7f), "okno_W3"),
                (T(1.9f, 1.6f, -2.4f), T(0.8f, 0.9f, -2.6f), "lodowka"), (T(3.45f, 1.55f, -1.2f), T(3.45f, 0.6f, -2.1f), "palenisko"), (T(3.45f, 1.55f, -1), T(3.35f, 0.95f, -2.1f), "palenisko") })
            {
                var a = Celuj(skad, dokad); Uzyj(); var b = dom.Cel(); Uzyj(); var c = dom.Cel();
                Proba($"tam i z powrotem bez ruchu: {co}", new[] { a, b, c }.All(x => x?.skrzydlo?.nazwa.StartsWith(co) == true) && a.opis != b.opis && c.opis == a.opis, $"{Co(a)} / {Co(b)} / {Co(c)}");
            }
            { // rozgląda się po izbach: najwyżej jeden cel, nigdy zza ściany i nigdy zamiast tego, w co się celuje wprost
                int cele = 0, wszystkie = 0, inne = 0, daleko = 0;
                foreach (var p in new[] { T(2.4f, 1.6f, -1.6f), T(3.3f, 1.6f, -1.2f), T(1.6f, 1.6f, -4.5f), T(2.6f, 1.6f, -5.6f), T(5.4f, 1.4f, -1.3f) })
                    for (int i = 0; i < 72; i++) foreach (float y in new[] { -0.5f, -0.2f, 0, 0.2f })
                    {
                        float k = i * Mathf.PI / 36;
                        var c = Celuj(p, p + new Vector3(Mathf.Cos(k), y, Mathf.Sin(k)));
                        wszystkie++;
                        if (c == null) continue;
                        cele++; if (c.dl > Celownik.ZASIEG) daleko++;
                        if (c.skrzydlo == null || !Physics.Raycast(oko.position, oko.forward, out var h, Celownik.ZASIEG, ~(1 << Skrzydla.BRYLY | 1 << Skrzydla.GRACZ)) || !h.rigidbody) continue;
                        var wprost = skrzydla.lista.First(s => s.grupa == h.rigidbody.transform);
                        if (wprost != c.skrzydlo && (string.IsNullOrEmpty(wprost.para) || wprost.para != c.skrzydlo.para)) inne++;
                    }
                Proba("celowanie wprost wygrywa", inne == 0 && daleko == 0 && cele > 0.1f * wszystkie, $"cele {cele} z {wszystkie}, inne {inne}, daleko {daleko}");
            }
            Skrzydla.Wneka W(string n) => skrzydla.wneki.First(w => w.nazwa == n);
            bool Widac(Skrzydla.Wneka w) => w.siatki.All(r => r.enabled);
            bool Nic(Skrzydla.Wneka w) => w.siatki.All(r => !r.enabled);
            foreach (var (n, y) in new[] { ("dol0", 1.2f), ("dol1", 1.2f), ("dol2", 1.2f), ("bok0", 1.55f), ("bok1", 1.55f), ("gora0", 1.65f), ("gora1", 1.65f), ("gora2", 1.65f) })
            {
                var s = S("kredens_" + n); var w = W("kredens_" + n); var skad = new Vector3(s.srodek.x, y, s.srodek.z + 1.25f);
                var a = Celuj(skad, s.srodek); bool przed = Nic(w); Uzyj();
                var b = Celuj(skad, s.srodek); bool wTrakcie = Widac(w) && w.poza == 1; Uzyj();
                Proba($"kredens {n}: tam i z powrotem", a?.skrzydlo == s && a.opis == "otwórz szafkę" && b?.skrzydlo == s && b.opis == "zamknij szafkę" && przed && wTrakcie && Nic(w), $"{Co(a)} / {Co(b)}");
            }
            Proba("kredens: przed zamkniętym można przejść", Idz(new(4.2f, -1.3f), new(2.4f, -1.3f)));
            foreach (var s in skrzydla.lista) if (s.typ == "szafka") skrzydla.Przelacz(s, true);
            Proba("kredens: otwarty nie łapie", Idz(new(4.2f, -1.3f), new(2.4f, -1.3f)));
            Proba("kredens: do środka się nie wejdzie", !Idz(new(3.16f, -1.5f), new(3.16f, -0.4f)));
            foreach (var s in skrzydla.lista) if (s.typ == "szafka") skrzydla.Przelacz(s, true);
            {
                var w = W("szafa"); var skad = T(2, 1.6f, -5); Vector3 prawe = S("szafa_prawe").srodek, srodkowe = S("szafa_srodek").srodek;
                var stany = new List<string>(); var cele = new List<string>();
                void Stan_() => stany.Add($"{w.poza} {(Widac(w) ? "widać" : Nic(w) ? "nic" : "?")}");
                Stan_();
                foreach (var p in new[] { prawe, srodkowe, prawe }) { cele.Add(Co(Celuj(skad, p))); Uzyj(); Stan_(); }
                Proba("szafa: E otwiera i zamyka oba skrzydła", cele.SequenceEqual(new[] { "szafa_prawe: otwórz szafę", "szafa_srodek: zamknij szafę", "szafa_prawe: zamknij szafę" }), string.Join(" / ", cele));
                Proba("szafa: wnętrze widać, póki coś jest otwarte", string.Join(", ", stany.Select(x => x.Replace(',', '.'))) == "0.5 widać, 1 widać, 0.5 widać, 0 nic", string.Join(", ", stany));
            }
            foreach (var (izba, skad, wl) in new[] { ("kuchnia", T(3.3f, 1.65f, -1.2f), T(4.42f, 1.56f, -1.02f)), ("pokoj", T(1.46f, 1.65f, -4.6f), T(1.27f, 1.56f, -3.04f)) })
            {
                var c = Celuj(skad, wl);
                dom.Uzyj();
                while (!swiatlo.gotowe) yield return null;
                float moc = Shader.GetGlobalVectorArray("_ZarowkaMoc")[izba == "kuchnia" ? 0 : 1].x;
                Proba($"włącznik {izba}", c?.izba == izba && c.opis == "zapal światło" && swiatlo.lampy.Contains(izba) && moc > 0, $"{Co(c)}, moc {moc}");
            }
            { // złota godzina zdejmuje chmury na swój czas i oddaje poprzednią pogodę; szybkie zmiany nie gubią się i kończą na ostatniej
                dom.Pora("dzień"); dom.Pogoda("pochmurno"); dom.Pora("złota godzina"); string z = $"{swiatlo.pora}, {swiatlo.pogoda}"; dom.Pora("noc"); string n = $"{swiatlo.pora}, {swiatlo.pogoda}";
                while (!swiatlo.gotowe) yield return null;
                Proba("złota godzina: słońce, potem znów chmury", z == "złota godzina, słońce" && n == "noc, pochmurno", $"{z} / {n}");
                Proba("szybkie zmiany: liczy się ostatnia", Shader.GetGlobalFloat("_NiebNoc") == 1);
                dom.Pora("dzień");
            }
            { // kucanie: oczy niżej, wolniejszy chód, pod deską nie wstaje
                void Kroki(int n, Vector2 v) { for (int i = 0; i < n; i++) spacer.Krok(v, false, 1 / 60f); }
                float Droga() { spacer.Postaw(T(0.9f, 1.7f, -6), T(3.2f, 1.7f, -6)); var a = spacer.transform.position; Kroki(30, Vector2.up); return Vector3.Distance(a, spacer.transform.position); }
                spacer.Postaw(T(0.9f, 1.7f, -6), T(3.2f, 1.7f, -6)); Kroki(60, default);
                float stoi = spacer.oko, d1 = Droga();
                spacer.kucanie = true; Kroki(60, default);
                float kuca = spacer.oko, d2 = Droga();
                var deska = new GameObject("deska").AddComponent<BoxCollider>();
                deska.size = new Vector3(3, 0.05f, 3); deska.transform.position = spacer.transform.position + Vector3.up * 1.2f; Physics.SyncTransforms();
                spacer.kucanie = false; Kroki(60, default);
                float pod = spacer.oko;
                DestroyImmediate(deska.gameObject); Physics.SyncTransforms(); Kroki(60, default);
                Proba("kucanie: oczy niżej i z powrotem", Mathf.Abs(stoi - 1.65f) < 0.02f && Mathf.Abs(kuca - 0.95f) < 0.02f && Mathf.Abs(spacer.oko - 1.65f) < 0.02f, $"{stoi:F2} {kuca:F2} {spacer.oko:F2}");
                Proba("kucanie: wolniejszy chód", d2 > 0.1f && d2 < 0.65f * d1, $"{d1:F2} {d2:F2}");
                Proba("kucanie: pod deską nie wstaje", pod < 1.2f, pod);
            }
        }

        // ---------- klawiatura, mysz, pad, menu

        Keyboard klawiatura; Mouse mysz; Gamepad pad;

        IEnumerator Klawisz(Key k) { InputSystem.QueueStateEvent(klawiatura, new KeyboardState(k)); yield return Klatki(3); InputSystem.QueueStateEvent(klawiatura, new KeyboardState()); yield return Klatki(3); }
        IEnumerator Przycisk(GamepadButton b) { InputSystem.QueueStateEvent(pad, new GamepadState(b)); yield return Klatki(3); InputSystem.QueueStateEvent(pad, new GamepadState()); yield return Klatki(3); }

        IEnumerator Zrzut(string n)
        {
            yield return new WaitForSeconds(1);
            ScreenCapture.CaptureScreenshot(Path.Combine(katalog, n + ".png"));
            yield return Klatki(5);
        }

        IEnumerator Swiatlo_() { yield return null; while (!swiatlo.gotowe) yield return null; }

        IEnumerator Wejscie_()
        {
            foreach (var d in InputSystem.devices.ToArray()) InputSystem.DisableDevice(d);
            InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
            (klawiatura, mysz, pad) = (InputSystem.AddDevice<Keyboard>(), InputSystem.AddDevice<Mouse>(), InputSystem.AddDevice<Gamepad>());
            Vector3 srodekPokoju = T(0.9f, 1.7f, -6), dalej = T(3.2f, 1.7f, -6);
            var okno = skrzydla.Wez("okno_W1_l");
            void PrzyOknie() => spacer.Postaw(T(1.5f, 1.6f, -5.9f), okno.srodek);

            yield return Klawisz(Key.Escape);
            Proba("Esc otwiera menu", menu.Otwarte && UnityEngine.Cursor.lockState == CursorLockMode.None);
            PrzyOknie();
            yield return Zrzut("menu");
            yield return Klawisz(Key.E);
            var byl = spacer.transform.position;
            InputSystem.QueueStateEvent(klawiatura, new KeyboardState(Key.W)); yield return new WaitForSeconds(0.4f); InputSystem.QueueStateEvent(klawiatura, new KeyboardState());
            Proba("menu: E i chodzenie nie działają", okno.cel == 0 && Vector3.Distance(byl, spacer.transform.position) < 0.02f);
            Button B(string t) => menu.Przyciski.First(b => b.text == t);
            void Wcisnij(string t) { using var e = NavigationSubmitEvent.GetPooled(); var b = B(t); e.target = b; b.SendEvent(e); }
            foreach (var (t, ok) in new (string, Func<bool>)[] { ("rano", () => swiatlo.pora == "rano"), ("mgła", () => swiatlo.pogoda == "mgła"), ("pokój", () => swiatlo.lampy.Contains("pokoj")) })
            {
                Wcisnij(t);
                yield return Swiatlo_(); yield return Klatki(2);
                Proba($"menu: przycisk {t}", ok() && B(t).ClassListContains("wl"));
            }
            { Wcisnij("pokój"); Wcisnij("dzień"); Wcisnij("pochmurno"); yield return Swiatlo_(); }
            yield return Klawisz(Key.Escape);
            Proba("Esc zamyka menu", !menu.Otwarte);
            yield return new WaitForSeconds(1.8f); // aż zniknie komunikat o pogodzie
            Proba("podpowiedź z klawiszem", menu.Napis == "E  otwórz okno", menu.Napis);
            yield return Zrzut("podpowiedz");

            IEnumerator Marsz(KeyboardState s, List<float> wy)
            {
                spacer.Postaw(srodekPokoju, dalej);
                var a = spacer.transform.position; float t = Time.time;
                InputSystem.QueueStateEvent(klawiatura, s); yield return new WaitForSeconds(0.5f);
                wy.Add(Vector3.Distance(a, spacer.transform.position) / (Time.time - t));
                InputSystem.QueueStateEvent(klawiatura, new KeyboardState()); yield return Klatki(3);
            }
            var v = new List<float>();
            yield return Marsz(new KeyboardState(Key.W), v); yield return Marsz(new KeyboardState(Key.UpArrow), v); yield return Marsz(new KeyboardState(Key.W, Key.LeftShift), v);
            Proba("W i strzałka idą, Shift biegnie", v[0] > 1.1f && v[0] < 1.7f && v[1] > 1.1f && v[2] > 1.6f * v[0], string.Join(" ", v.Select(x => x.ToString("F2"))) + " m/s");
            float o0 = spacer.obrot, p0 = spacer.pochyl;
            InputSystem.QueueStateEvent(mysz, new MouseState { delta = new Vector2(100, 50) }); yield return Klatki(2); InputSystem.QueueStateEvent(mysz, new MouseState()); yield return Klatki(2);
            Proba("mysz: w prawo i w górę", spacer.obrot - o0 is > 5 and < 12 && spacer.pochyl - p0 is < -2 and > -6, $"{spacer.obrot - o0:F1}° {spacer.pochyl - p0:F1}°");
            yield return Klawisz(Key.C); yield return new WaitForSeconds(0.7f);
            float nisko = spacer.oko; yield return Klawisz(Key.C); yield return new WaitForSeconds(0.7f);
            Proba("C kuca i wstaje", nisko < 1.0f && spacer.oko > 1.6f, $"{nisko:F2} {spacer.oko:F2}");
            PrzyOknie(); yield return Klawisz(Key.E); yield return new WaitForSeconds(2);
            Proba("E otwiera okno", okno.cel == 1 && okno.t == 1);
            yield return Klawisz(Key.L); yield return Swiatlo_(); bool pali = swiatlo.lampy.Contains("pokoj"); yield return Klawisz(Key.L); yield return Swiatlo_();
            Proba("L zapala i gasi w izbie", pali && swiatlo.lampy.Count == 0);
            foreach (var (k, f) in new (Key, Func<string>)[] { (Key.T, () => swiatlo.pora), (Key.P, () => swiatlo.pogoda) })
            {
                string przed = f(); float najdluzsza = 0, t = Time.realtimeSinceStartup;
                InputSystem.QueueStateEvent(klawiatura, new KeyboardState(k)); yield return null; yield return null;
                InputSystem.QueueStateEvent(klawiatura, new KeyboardState());
                do { yield return null; najdluzsza = Mathf.Max(najdluzsza, Time.unscaledDeltaTime); } while (!swiatlo.gotowe);
                t = Time.realtimeSinceStartup - t; yield return null; najdluzsza = Mathf.Max(najdluzsza, Time.unscaledDeltaTime);
                Proba($"{k} zmienia światło", f() != przed && menu.Napis == $"{swiatlo.pora}, {swiatlo.pogoda}", $"{przed} → {f()}, {t * 1000:F0} ms, najdłuższa klatka {najdluzsza * 1000:F0} ms");
            }
            bool gral = dzwiek.Wlaczony; yield return Klawisz(Key.M); bool po = dzwiek.Wlaczony; yield return Klawisz(Key.M);
            Proba("M wycisza i włącza", po != gral && dzwiek.Wlaczony == gral);

            // Pad
            yield return Przycisk(GamepadButton.Start);
            bool otwarte = menu.Otwarte;
            PrzyOknie(); int stan = okno.cel;
            yield return Przycisk(GamepadButton.South); yield return Klatki(5);
            Proba("pad: Menu otwiera, A na „Wejdź” zamyka i nie rusza okna", otwarte && !menu.Otwarte && okno.cel == stan, $"otwarte {otwarte}, potem {menu.Otwarte}; okno gry {(Application.isFocused ? "z fokusem" : "BEZ FOKUSU: UI nie słucha pada, powtórz próbę")}");
            yield return new WaitForSeconds(1.8f);
            Proba("pad: podpowiedź z A", menu.Napis == "A  zamknij okno", menu.Napis);
            string cel = Co(dom.Cel());
            yield return Przycisk(GamepadButton.South);
            Proba("pad: A używa", okno.cel != stan, $"{cel}, potem {Co(dom.Cel())}");
            spacer.Postaw(srodekPokoju, dalej); byl = spacer.transform.position;
            InputSystem.QueueStateEvent(pad, new GamepadState { leftStick = Vector2.up }); yield return new WaitForSeconds(0.5f);
            float szedl = Vector3.Distance(byl, spacer.transform.position); byl = spacer.transform.position;
            InputSystem.QueueStateEvent(pad, new GamepadState { leftStick = new Vector2(0.09f, 0.09f) }); yield return Klatki(3); byl = spacer.transform.position; yield return new WaitForSeconds(0.3f);
            Proba("pad: lewa gałka chodzi, martwa strefa trzyma", szedl > 0.5f && Vector3.Distance(byl, spacer.transform.position) < 0.01f, $"{szedl:F2} m");
            o0 = spacer.obrot;
            InputSystem.QueueStateEvent(pad, new GamepadState { rightStick = Vector2.right }); yield return new WaitForSeconds(0.4f); InputSystem.QueueStateEvent(pad, new GamepadState()); yield return Klatki(2);
            Proba("pad: prawa gałka obraca w prawo", spacer.obrot - o0 is > 35 and < 90, $"{spacer.obrot - o0:F0}°");
            yield return Przycisk(GamepadButton.East); yield return new WaitForSeconds(0.7f); nisko = spacer.oko; yield return Przycisk(GamepadButton.East);
            Proba("pad: B kuca", nisko < 1.0f, nisko);
            string pora = swiatlo.pora, pogoda = swiatlo.pogoda;
            yield return Przycisk(GamepadButton.West); yield return Przycisk(GamepadButton.North); yield return Przycisk(GamepadButton.RightShoulder); yield return Swiatlo_();
            Proba("pad: X żarówka, Y pora, RB pogoda", swiatlo.lampy.Contains("pokoj") && swiatlo.pora != pora && swiatlo.pogoda != pogoda, $"{swiatlo.pora}, {swiatlo.pogoda}");
        }

        // ---------- dźwięk

        IEnumerator Dzwiek_()
        {
            spacer.enabled = false;
            dzwiek.Wlaczony = true;
            float szczyt = 0;
            void Stan_(Vector3 skad, Vector3 dokad) { spacer.Postaw(skad, dokad); oko.position = skad; }
            IEnumerator Mierz(float rozbieg, float ile, Action<(float dB, float przed, float szczyt)> wy)
            {
                yield return new WaitForSeconds(rozbieg); dzwiek.Poziom(); yield return new WaitForSeconds(ile);
                var p = dzwiek.Poziom(); szczyt = Mathf.Max(szczyt, p.szczyt); wy(p);
            }
            (float dB, float przed, float szczyt) dwor = default, kuchnia = default, otwarta = default, deszcz = default, cisza = default;
            Stan_(T(-1.9f, 1.55f, 4.5f), T(3, 1.35f, 0)); yield return Mierz(5, 5, p => dwor = p);
            Stan_(T(2.4f, 1.7f, -1.6f), T(1, 1.5f, -1.6f)); skrzydla.Przelacz(skrzydla.Wez("drzwi_kuchnia"), true); yield return Mierz(2, 5, p => kuchnia = p);
            Proba("poziom: na dworze słychać, w domu ciszej", dwor.dB > -60 && kuchnia.dB < dwor.dB - 3, $"{dwor.dB:F1} dB, {kuchnia.dB:F1} dB");
            skrzydla.Przelacz(skrzydla.Wez("okno_W3_l"), true); yield return Mierz(2, 5, p => otwarta = p);
            Proba("poziom: otwarte okno wpuszcza dwór", otwarta.dB > kuchnia.dB + 1.5f, $"{otwarta.dB:F1} dB");

            foreach (var (x, z, pod) in new[] { (5f, 2f, "beton"), (2f, 6.5f, "trawa"), (5.9f, -1.5f, "klepisko"), (3f, -1.5f, "drewno"), (1.5f, -4.9f, "drewno") })
            {
                spacer.Postaw(T(x, 1.7f, z), T(x, 1.7f, z - 1));
                int od = dzwiek.dziennik.Count; float dol = 9, gora = -9;
                dzwiek.Kroki(0); od = dzwiek.dziennik.Count;
                for (int i = 0; i < 90; i++) { spacer.Krok(i < 45 ? Vector2.up : Vector2.down, false, 1 / 60f); dzwiek.Kroki(0); dol = Mathf.Min(dol, spacer.kolysze.y); gora = Mathf.Max(gora, spacer.kolysze.y); }
                var l = dzwiek.dziennik.Skip(od).Where(n => n is "drewno" or "beton" or "trawa" or "klepisko").ToList();
                Proba($"kroki: {pod}", l.Count >= 2 && l.All(n => n == pod) && gora - dol is > 0.003f and < 0.03f, $"{string.Join(" ", l)}, kołysanie {(gora - dol) * 1000:F0} mm");
            }

            IEnumerator Lista(Action co, float s, Action<string, float> wy)
            {
                var chce = new[] { "zawias", "drzwi", "drewno", "pstryk", "brzek", "lodowka_otw", "lodowka_zam" };
                dzwiek.Poziom(); int od = dzwiek.dziennik.Count; co(); yield return new WaitForSeconds(s);
                var p = dzwiek.Poziom(); szczyt = Mathf.Max(szczyt, p.szczyt);
                wy(string.Join(",", dzwiek.dziennik.Skip(od).Where(chce.Contains)), p.dB);
            }
            dzwiek.Przyspiesz(); // powiew, pies, kot i pociąg od razu; okno w kuchni jest otwarte
            Stan_(T(1.6f, 1.6f, -1.7f), T(0, 1.3f, -1.7f));
            var w3 = skrzydla.Wez("okno_W3_l"); float kat = w3.grupa.eulerAngles.y, wychylenie = 0; int n0 = dzwiek.dziennik.Count;
            for (float t = 0; t < 3; t += Time.deltaTime) { yield return null; wychylenie = Mathf.Max(wychylenie, Mathf.Abs(Mathf.DeltaAngle(kat, w3.grupa.eulerAngles.y))); }
            var zagrane = dzwiek.dziennik.Skip(n0).ToList();
            Proba("pies, kot i pociąg grają i planują następne", new[] { "pies", "kot", "pociag" }.All(zagrane.Contains) && dzwiek.DoPociagu > 890, $"następny pociąg za {dzwiek.DoPociagu:F0} s");
            Proba("wiatr skrzypi oknem i je rusza", zagrane.Contains("zawias") && wychylenie is > 2 and < 16, $"{wychylenie:F1}°");
            skrzydla.Przelacz(w3, true); // żeby powiew nie wpadał w spis
            foreach (var (n, czas, otwiera, zamyka) in new[] { ("okno_W2_l", 1.9f, "zawias", "zawias,drewno"), ("drzwi_pokoj", 2.2f, "drzwi", "drzwi,drewno"), ("lodowka", 1.4f, "lodowka_otw,pstryk", "lodowka_zam,pstryk"), ("kredens_gora1", 1.2f, "pstryk,zawias,brzek", "zawias,drewno,brzek"), ("szafa_prawe", 1.8f, "pstryk,zawias", "zawias,drewno"), ("palenisko", 1.3f, "zawias,drewno", "zawias,drewno") })
            {
                var s = skrzydla.Wez(n); string a = null, b = null; float da = 0, db = 0;
                Stan_(new Vector3(1.9f, 1.6f, 1.7f), s.srodek);
                if (s.Otwarte) skrzydla.Przelacz(s, true);
                yield return Lista(() => dom.Przelacz(s), czas, (x, d) => (a, da) = (x, d)); yield return Lista(() => dom.Przelacz(s), czas, (x, d) => (b, db) = (x, d));
                Proba($"dźwięk: {n}", a == otwiera && b == zamyka && Mathf.Min(da, db) > -70, $"{a} / {b}, {da:F0} i {db:F0} dB");
            }
            Stan_(T(-1.9f, 1.55f, 4.5f), T(3, 1.35f, 0)); dom.Pogoda("burza"); yield return Mierz(6, 4, p => deszcz = p);
            Proba("ulewa: głośniej niż w pogodę", deszcz.dB > dwor.dB + 3, $"{deszcz.dB:F1} dB, szczyt {deszcz.przed:F2} przed sufitem, {deszcz.szczyt:F2} za nim");
            Proba("bez przesterowania", szczyt < 1, $"szczyt {szczyt:F2}");
            dom.PrzelaczDzwiek(); yield return Mierz(3, 1, p => cisza = p);
            Proba("M: cisza", cisza.dB < -70, $"{cisza.dB:F0} dB");
            dom.PrzelaczDzwiek();
            PlayerPrefs.DeleteKey("dzwiek");
        }
    }
}
