using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UIElements;

namespace Domaniewice
{
    /// <summary>Menu (pora dnia, pogoda, żarówki, dźwięk) i napisy w trakcie spaceru. Dom w tle żyje dalej. Wygląd w Menu.uss; mysz, klawiatura i pad obsługuje UI Toolkit</summary>
    [RequireComponent(typeof(UIDocument))]
    public class Menu : MonoBehaviour
    {
        const string AUTORZY = "https://github.com/dubel/domaniewice/blob/master/docs/CREDITS.md";
        public StyleSheet styl;
        public Dom dom;
        public event Action przelaczone, doTytulu;

        readonly List<(Button b, Func<bool> wl)> przelaczniki = new();
        VisualElement panel;
        Label podpowiedz;
        Button wejdz;
        string cel;
        float komunikatDo;
        bool otwarte;

        public IEnumerable<Button> Przyciski => panel.Query<Button>().ToList();
        public string Napis => podpowiedz.style.display == DisplayStyle.None ? null : podpowiedz.text;

        public bool Otwarte
        {
            get => otwarte;
            set
            {
                if (otwarte == value) return;
                otwarte = value;
                panel.style.display = value ? DisplayStyle.Flex : DisplayStyle.None;
                if (value) wejdz.Focus();
                przelaczone?.Invoke();
            }
        }

        void Awake()
        {
            var root = GetComponent<UIDocument>().rootVisualElement;
            root.styleSheets.Add(styl);
            root.pickingMode = PickingMode.Ignore;
            podpowiedz = new Label { pickingMode = PickingMode.Ignore };
            podpowiedz.AddToClassList("podpowiedz");
            root.Add(podpowiedz);

            panel = new VisualElement { style = { display = DisplayStyle.None } };
            panel.AddToClassList("menu");
            root.Add(panel);
            var tytul = new Label("Domaniewice");
            tytul.AddToClassList("tytul");
            panel.Add(tytul);
            var s = dom.swiatlo;
            Rzad("Pora", Swiatlo.PORY.Select(x => (x, (Action)(() => dom.Pora(x)), (Func<bool>)(() => s.pora == x))));
            Rzad("Pogoda", Swiatlo.POGODY.Select(x => (x, (Action)(() => dom.Pogoda(x)), (Func<bool>)(() => s.pogoda == x))));
            Rzad("Żarówki", Swiatlo.LAMPY.Select(x => (x == "pokoj" ? "pokój" : x, (Action)(() => dom.PrzelaczLampe(x)), (Func<bool>)(() => s.lampy.Contains(x)))));
            var e = dom.efekty;
            Rzad("Ogień", new[] { ("ogień w piecu", (Action)(() => dom.Przelacz(dom.skrzydla.Wez("palenisko"))), (Func<bool>)(() => dom.skrzydla.Wez("palenisko").Otwarte)), ("lampa naftowa", e.PrzelaczNafte, () => e.nafta.wl) });
            Rzad("Latarka", new[] { ("włączona", (Action)e.PrzelaczLatarke, (Func<bool>)(() => e.latarka.wl)) });
            Rzad("Telewizor", new[] { "program I", "program II" }.Select((x, i) => (x, (Action)(() => e.tv.Ustaw(e.tv.wl && e.tv.program == i ? null : i)), (Func<bool>)(() => e.tv.wl && e.tv.program == i))));
            Rzad("Obraz", new[] { ("filmowy", (Action)dom.PrzelaczFilm, (Func<bool>)(() => Obraz.film > 0)), ("kamera z 2013", dom.PrzelaczAparat, () => Obraz.aparat) });
            Rzad("Dźwięk", new[] { ("włączony", (Action)dom.PrzelaczDzwiek, (Func<bool>)(() => dom.dzwiek.Wlaczony)) });
            var pomoc = new Label("WASD i mysz, Shift bieg, C kucanie, E drzwi, okna, meble, włączniki, piec, lampa naftowa i telewizor\nL żarówka w izbie, G latarka, T pora dnia, P pogoda, M dźwięk, F obraz filmowy, K kamera z 2013, " + (Swiat.Jest ? "Tab mapa, " : "") + "Esc menu\n" +
                "Pad: gałki, LT bieg, B kucanie, A użyj, X żarówka, Y pora dnia, RB pogoda, LB dźwięk, krzyżak w górę obraz filmowy, w dół latarka, " + (Swiat.Jest ? "View mapa, " : "") + "Menu");
            pomoc.AddToClassList("pomoc");
            panel.Add(pomoc);
            var dol = Rzad("", new (string, Action, Func<bool>)[] { ("Wejdź", () => Otwarte = false, null), ("Menu główne", () => doTytulu?.Invoke(), null), ("Autorzy i licencje", () => Application.OpenURL(AUTORZY), null), ("Zakończ", Application.Quit, null) });
            wejdz = dol.Q<Button>();
            wejdz.AddToClassList("glowny");
        }

        VisualElement Rzad(string nazwa, IEnumerable<(string tekst, Action co, Func<bool> wl)> opcje)
        {
            var r = new VisualElement();
            r.AddToClassList("rzad");
            if (nazwa != "") r.Add(new Label(nazwa));
            foreach (var (tekst, co, wl) in opcje)
            {
                var b = new Button(co) { text = tekst };
                r.Add(b);
                if (wl != null) przelaczniki.Add((b, wl));
            }
            panel.Add(r);
            return r;
        }

        /// <summary>Co zrobi E; null chowa napis</summary>
        public void Podpowiedz(string tekst) => cel = tekst;
        public void Komunikat(string tekst) { podpowiedz.text = tekst; komunikatDo = Time.unscaledTime + 1.6f; }

        void Update()
        {
            if (Time.unscaledTime > komunikatDo && podpowiedz.text != (cel ?? "")) podpowiedz.text = cel ?? "";
            podpowiedz.style.display = podpowiedz.text == "" ? DisplayStyle.None : DisplayStyle.Flex;
            if (otwarte) foreach (var (b, wl) in przelaczniki) b.EnableInClassList("wl", wl());
        }
    }
}
