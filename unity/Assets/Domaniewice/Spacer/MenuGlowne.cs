using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Domaniewice
{
    /// <summary>
    /// Ekran tytułowy, opcje i pauza fabuły: neonowe napisy z obracającymi się ostrosłupami przy wybranym (styl z nocnych dryblingów).
    /// Sam wygląd i wybór; co się dzieje ze światem, decyduje Tryby. Strzałki, WASD, Enter, mysz i pad obsługuje UI Toolkit.
    /// </summary>
    [RequireComponent(typeof(UIDocument))]
    public class MenuGlowne : MonoBehaviour
    {
        public enum Strona { Brak, Tytul, Opcje, Pauza }
        public StyleSheet styl;
        public Dzwiek dzwiek;
        /// <summary>Wybrana pozycja: spacer, fabula, wroc, tytul</summary>
        public event Action<string> wybrano;

        VisualElement root, lista, zaslona, przyciemnienie, tlo;
        Label tytul, podtytul, stopka, licznik;
        Strona powrot;
        float obrot, klatki, czasKlatek;
        bool wlasnieOtwarte;
        public Strona strona { get; private set; }
        public IEnumerable<Button> Przyciski => lista.Query<Button>().ToList();

        void Awake()
        {
            root = GetComponent<UIDocument>().rootVisualElement;
            root.styleSheets.Add(styl);
            root.pickingMode = PickingMode.Ignore;
            T Nowy<T>(T e, string klasa, VisualElement rodzic, bool klikalny = false) where T : VisualElement { e.AddToClassList(klasa); if (!klikalny) e.pickingMode = PickingMode.Ignore; rodzic.Add(e); return e; }
            tlo = Nowy(new VisualElement(), "mg-zaslona", root);
            przyciemnienie = Nowy(new VisualElement(), "mg-przyciemnienie", root);
            tytul = Nowy(new Label("DOMANIEWICE"), "mg-tytul", root);
            podtytul = Nowy(new Label("dom, którego już nie ma"), "mg-podtytul", root);
            lista = Nowy(new VisualElement(), "mg-lista", root);
            stopka = Nowy(new Label(), "mg-stopka", root);
            zaslona = Nowy(new VisualElement(), "mg-zaslona", root);
            licznik = Nowy(new Label(), "mg-licznik", root);
            Pokaz(Strona.Brak);
            Opcje.Zastosuj();
        }

        // ---------- strony

        public void Pokaz(Strona s)
        {
            if (s == Strona.Opcje) powrot = strona;
            strona = s;
            lista.Clear();
            lista.EnableInClassList("mg-opcje", s == Strona.Opcje);
            foreach (var e in new VisualElement[] { tytul, lista, stopka, przyciemnienie }) e.style.display = s == Strona.Brak ? DisplayStyle.None : DisplayStyle.Flex;
            podtytul.style.display = s == Strona.Tytul ? DisplayStyle.Flex : DisplayStyle.None;
            tytul.text = s switch { Strona.Opcje => "OPCJE", Strona.Pauza => "PAUZA", _ => "DOMANIEWICE" };
            tytul.EnableInClassList("mg-maly", s != Strona.Tytul);
            przyciemnienie.EnableInClassList("mg-mocno", s is Strona.Opcje or Strona.Pauza);
            stopka.text = s switch { Strona.Brak => "", Strona.Opcje => "strzałki, A i D albo klik: zmiana wartości   ·   Esc: powrót", _ => "strzałki albo W i S, Enter   ·   pad: krzyżak i A" };
            switch (s)
            {
                case Strona.Tytul:
                    if (Fabula.ZapisanyDzien > 0) Pozycja($"KONTYNUUJ: DZIEŃ {Fabula.ZapisanyDzien}", () => wybrano?.Invoke("dalej"));
                    Pozycja("TRYB FABULARNY", () => wybrano?.Invoke("fabula"));
                    Pozycja("SPACER", () => wybrano?.Invoke("spacer"));
                    Pozycja("OPCJE", () => Pokaz(Strona.Opcje));
                    Pozycja("WYJŚCIE", () => StartCoroutine(Wyjdz()));
                    break;
                case Strona.Pauza:
                    Pozycja("WRÓĆ DO GRY", () => wybrano?.Invoke("wroc"));
                    Pozycja("OPCJE", () => Pokaz(Strona.Opcje));
                    Pozycja("MENU GŁÓWNE", () => wybrano?.Invoke("tytul"));
                    break;
                case Strona.Opcje:
                    static string Proc(float v) => $"{Mathf.RoundToInt(v * 100)}%";
                    Wartosc("GŁOŚNOŚĆ", () => Proc(Opcje.Glosnosc), k => Opcje.Glosnosc += 0.1f * k);
                    Wartosc("MUZYKA", () => Opcje.Muzyka < 0.05f ? "NIE" : Proc(Opcje.Muzyka), k => Opcje.Muzyka += 0.1f * k);
                    Wartosc("CZUŁOŚĆ MYSZY", () => Proc(Opcje.Mysz), k => Opcje.Mysz += 0.1f * k);
                    Wartosc("POLE WIDZENIA", () => $"{Opcje.Pole:F0}°", k => Opcje.Pole += 5 * k);
                    Wartosc("JASNOŚĆ", () => Opcje.Jasnosc.ToString("+0.00;-0.00;0"), k => Opcje.Jasnosc += 0.25f * k);
                    Wartosc("WSTRZĄSY EKRANU", () => Opcje.Wstrzasy == 0 ? "NIE" : Proc(Opcje.Wstrzasy), k => Opcje.Wstrzasy += 0.25f * k);
                    Wartosc("NAPISY", () => Opcje.Napisy ? "TAK" : "NIE", _ => Opcje.Napisy = !Opcje.Napisy);
                    Wartosc("ROZDZIELCZOŚĆ", () => Opcje.Skala == 0 ? "AUTO" : $"{Opcje.Skala}%", k => Opcje.Skala = Opcje.SKALE[(Array.IndexOf(Opcje.SKALE, Opcje.Skala) + k + Opcje.SKALE.Length) % Opcje.SKALE.Length]);
                    Wartosc("LICZNIK KLATEK", () => Opcje.Fps ? "TAK" : "NIE", _ => Opcje.Fps = !Opcje.Fps);
                    Pozycja("POWRÓT", Wstecz);
                    break;
            }
            wlasnieOtwarte = true;
            lista.Q<Button>()?.Focus();
            wlasnieOtwarte = false;
        }

        void Wstecz() { var p = powrot; Pokaz(p); if (p != Strona.Brak) lista.Query<Button>().ToList().First(b => b.text == "OPCJE").Focus(); }

        Button Pozycja(string tekst, Action co)
        {
            var b = new Button { text = tekst };
            b.clicked += () => { if (zajete) return; Pstryk("menu_wybor", 0.8f); co?.Invoke(); };
            b.AddToClassList("mg-pozycja");
            var rzad = new VisualElement { pickingMode = PickingMode.Ignore };
            rzad.AddToClassList("mg-rzad");
            foreach (int strona in new[] { -1, 1 })
            {
                var o = new VisualElement { pickingMode = PickingMode.Ignore, name = strona < 0 ? "lewy" : "prawy" };
                o.AddToClassList("mg-ostrze");
                o.generateVisualContent += c => Ostroslup(c, -strona);
                if (strona > 0) rzad.Add(b);
                rzad.Add(o);
            }
            b.RegisterCallback<PointerEnterEvent>(_ => b.Focus());
            b.RegisterCallback<FocusOutEvent>(_ => rzad.RemoveFromClassList("mg-wybrany"));
            b.RegisterCallback<FocusInEvent>(_ => { rzad.AddToClassList("mg-wybrany"); if (!wlasnieOtwarte) Pstryk("menu_ruch", 0.5f); });
            lista.Add(rzad);
            return b;
        }

        void Wartosc(string nazwa, Func<string> ile, Action<int> zmien)
        {
            string Tekst() => $"{nazwa}: {ile()}";
            Button b = null;
            void Zmien(int k) { zmien(k); b.text = Tekst(); Pstryk("menu_ruch", 0.6f); }
            b = Pozycja(Tekst(), () => Zmien(1));
            b.RegisterCallback<NavigationMoveEvent>(e =>
            {
                int k = e.direction switch { NavigationMoveEvent.Direction.Left => -1, NavigationMoveEvent.Direction.Right => 1, _ => 0 };
                if (k == 0) return;
                Zmien(k);
                e.StopPropagation(); b.focusController.IgnoreEvent(e);
            }, TrickleDown.TrickleDown);
        }

        void Pstryk(string n, float glosnosc) => dzwiek.Odtworz(n, glosnosc: glosnosc);

        /// <summary>Czterościan foremny obrócony wokół osi wskazującej napis, rzut równoległy z cieniowaniem ścian</summary>
        void Ostroslup(MeshGenerationContext c, int zwrot)
        {
            var r = c.visualElement.contentRect;
            float s = r.height * 0.5f;
            var srodek = r.center;
            var p = new Vector3[5]; // wierzchołek i kwadrat podstawy
            p[0] = Vector3.right * 1.25f;
            for (int i = 0; i < 4; i++) { float a = obrot + i * Mathf.PI / 2; p[i + 1] = new Vector3(-0.75f, Mathf.Sin(a) * 0.62f, Mathf.Cos(a) * 0.62f); }
            Vector2 E(Vector3 v) => srodek + new Vector2(v.x * zwrot, -v.y) * s;
            var m = c.painter2D;
            for (int i = 0; i < 4; i++)
            {
                Vector3 a = p[i + 1], b = p[(i + 1) % 4 + 1], n = Vector3.Cross(a - p[0], b - p[0]).normalized;
                if (n.x < 0) n = -n;
                if (n.z <= 0) continue; // tylna ściana
                float j = 0.35f + 0.65f * Mathf.Max(0, Vector3.Dot(n, new Vector3(0.2f, 0.7f, 0.68f)));
                m.fillColor = new Color(0.95f * j, 0.07f * j, 0.08f * j);
                m.BeginPath(); m.MoveTo(E(p[0])); m.LineTo(E(a)); m.LineTo(E(b)); m.ClosePath(); m.Fill();
            }
        }

        // ---------- zasłona

        bool zajete;
        /// <summary>Czarny ekran: 1 zakrywa, 0 odsłania; w tym czasie nic nie da się wybrać</summary>
        public IEnumerator Zaslona(float cel, float czas)
        {
            zajete = true;
            float od = zaslona.resolvedStyle.opacity;
            for (float t = 0; t < czas; t += Mathf.Min(Time.unscaledDeltaTime, 0.05f)) { zaslona.style.opacity = Mathf.SmoothStep(od, cel, t / czas); yield return null; }
            zaslona.style.opacity = cel;
            zajete = false;
        }

        /// <summary>Zakrywa sam świat, napisy zostają (cięcie między ujęciami)</summary>
        public void Tlo(float ile) => tlo.style.opacity = ile;

        IEnumerator Wyjdz() { yield return Zaslona(1, 0.5f); Application.Quit(); }

        void Update()
        {
            obrot += Time.unscaledDeltaTime * 3.8f;
            if (strona != Strona.Brak && lista.focusController?.focusedElement is Button b && lista.Contains(b))
                foreach (var o in b.parent.Children()) o.MarkDirtyRepaint();
            // Neon tytułu: równe brzęczenie i co kilkanaście sekund krótka przerwa w dopływie prądu
            float n = Time.unscaledTime, przerwa = Mathf.Repeat(n, 13.7f);
            if (strona == Strona.Tytul) tytul.style.opacity = przerwa < 0.45f && Mathf.PerlinNoise(n * 23, 3) < 0.55f ? 0.35f : 0.94f + 0.06f * Mathf.Sin(n * 31);
            else tytul.style.opacity = 1;
            if (strona == Strona.Opcje && (Keyboard.current?.escapeKey.wasPressedThisFrame == true || Gamepad.current?.buttonEast.wasPressedThisFrame == true)) Wstecz();
            else if (strona != Strona.Brak && !zajete && lista.focusController?.focusedElement == null) lista.Q<Button>()?.Focus(); // klik obok nie zostawia menu bez zaznaczenia
            klatki++; czasKlatek += Time.unscaledDeltaTime;
            licznik.style.display = Opcje.Fps ? DisplayStyle.Flex : DisplayStyle.None;
            if (czasKlatek > 0.5f) { if (Opcje.Fps) licznik.text = $"{klatki / czasKlatek:F0} kl./s   skala {Obraz.Skala(Screen.width, Screen.height):P0}"; klatki = czasKlatek = 0; }
        }
    }
}
