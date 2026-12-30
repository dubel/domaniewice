using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Domaniewice
{
    /// <summary>
    /// Mapa samochodowa okolicy: Tab (pad: View) rozkłada arkusz, długopisowa strzałka pokazuje, gdzie się stoi, a wybór miejsca prowadzi do niego od razu.
    /// Obrazek i miejsca leżą poza repo (Swiat.cs); bez nich mapy nie ma. Co się dzieje ze światem, decyduje Tryby.
    /// </summary>
    [RequireComponent(typeof(UIDocument))]
    public class Mapa : MonoBehaviour
    {
        public StyleSheet styl;
        public Tryby tryby;
        VisualElement root, strzalka;
        Label opis;
        readonly Dictionary<string, Button> znaki = new();
        static readonly Dictionary<string, string> NAZWY = new() { ["dom"] = "Dom", ["stacja"] = "Stacja kolejowa", ["przejazd"] = "Przejazd kolejowy", ["kapliczka"] = "Kapliczka", ["wierzba"] = "Wierzba przy drodze" };
        public bool Otwarta { get; private set; }
        public string Opis => opis.text;
        public Vector2 Strzalka { get; private set; }

        void Awake()
        {
            root = GetComponent<UIDocument>().rootVisualElement;
            root.pickingMode = PickingMode.Ignore;
            if (!Swiat.Jest) { enabled = false; return; }
            root.styleSheets.Add(styl);
            T N<T>(T e, string klasa, VisualElement r) where T : VisualElement { e.AddToClassList(klasa); e.pickingMode = PickingMode.Ignore; r.Add(e); return e; }
            root = N(new VisualElement(), "mapa", root);
            var obraz = Resources.Load<Texture2D>("mapa");
            var arkusz = N(new VisualElement(), "mapa-arkusz", root);
            arkusz.style.backgroundImage = obraz;
            arkusz.style.width = 930f * obraz.width / obraz.height;
            foreach (var m in Swiat.miejsca)
            {
                var b = N(new Button(() => { if (Otwarta) tryby.Podroz(m); }), "mapa-znak", arkusz);
                b.pickingMode = PickingMode.Position;
                Poloz(b, Swiat.NaMapie(m.nogi));
                b.RegisterCallback<PointerEnterEvent>(_ => b.Focus());
                b.RegisterCallback<FocusInEvent>(_ => opis.text = $"{NAZWY[m.nazwa]}   ·   {tryby.OpisDrogi(m)}");
                znaki[m.nazwa] = b;
            }
            strzalka = N(new VisualElement(), "mapa-strzalka", arkusz);
            strzalka.generateVisualContent += Rysuj;
            opis = N(new Label(), "mapa-opis", root);
            N(new Label("strzałki albo mysz: wybór miejsca   ·   Enter: idź   ·   Tab albo Esc: złóż mapę"), "mapa-stopka", root);
            root.style.display = DisplayStyle.None;
        }

        static void Poloz(VisualElement e, Vector2 p) => (e.style.left, e.style.top) = (Length.Percent(p.x * 100), Length.Percent(p.y * 100));

        static void Rysuj(MeshGenerationContext c)
        {
            var r = c.visualElement.contentRect; float w = r.width, h = r.height;
            var m = c.painter2D;
            (m.fillColor, m.strokeColor, m.lineWidth, m.lineJoin) = (new Color(0.10f, 0.16f, 0.55f), new Color(0.98f, 0.97f, 0.90f), 3, LineJoin.Round);
            m.BeginPath(); m.MoveTo(new(w * 0.5f, 0)); m.LineTo(new(w * 0.88f, h)); m.LineTo(new(w * 0.5f, h * 0.74f)); m.LineTo(new(w * 0.12f, h)); m.ClosePath(); m.Fill(); m.Stroke();
        }

        /// <summary>Rozkłada albo składa arkusz</summary>
        public void Pokaz(bool wl)
        {
            if (Otwarta == wl) return;
            Otwarta = wl;
            tryby.CzytaMape(wl);
            root.style.display = wl ? DisplayStyle.Flex : DisplayStyle.None;
            tryby.dom.dzwiek.Odtworz("kartka", null, 0.8f, wl ? 0.85f : 0.95f);
            if (!wl) return;
            var s = tryby.spacer;
            Strzalka = Swiat.NaMapie(Swiat.Plasko(s.transform.position));
            Poloz(strzalka, new(Mathf.Clamp01(Strzalka.x), Mathf.Clamp01(Strzalka.y)));
            strzalka.style.rotate = new Rotate(Angle.Degrees(s.obrot - Swiat.Polnoc));
            znaki[Swiat.Przy(s.transform.position) == "dom" ? "stacja" : "dom"].Focus();
        }

        // Po wszystkich Update: klawisz, który składa mapę, nie otwiera od razu menu
        void LateUpdate()
        {
            Keyboard k = Keyboard.current; Gamepad p = Gamepad.current;
            bool przelacz = (k?.tabKey.wasPressedThisFrame ?? false) || (p?.selectButton.wasPressedThisFrame ?? false);
            if (Otwarta) { if (przelacz || (k?.escapeKey.wasPressedThisFrame ?? false) || (p?.buttonEast.wasPressedThisFrame ?? false)) Pokaz(false); }
            else if (przelacz && tryby.MoznaMape) Pokaz(true);
        }
    }
}
