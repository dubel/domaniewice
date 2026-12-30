using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Domaniewice
{
    /// <summary>Wszystko, co fabuła pisze na ekranie: napisy narratora, zegar, cel, ekwipunek, kartka z zeszytu, zranienie i plansze końcowe. Wygląd w Fabula.uss</summary>
    [RequireComponent(typeof(UIDocument))]
    public class EkranFabuly : MonoBehaviour
    {
        public StyleSheet styl;
        public Font pismo;
        public Texture2D papier;
        VisualElement root, hud, pasy, pasek, wypelnienie, zarzacy, zar, krew, kartka, plansza;
        Label napis, zegar, cel, rzeczy, praca, tresc, planszaTekst, wskazowka, celownik, pomin;
        Texture2D winieta;
        public bool Czyta { get; private set; }
        public string Napis => napis.text;
        public string Cel => cel.text;
        public string Rzeczy => rzeczy.text;
        public string OpisPracy => praca.resolvedStyle.display == DisplayStyle.None ? null : praca.text;
        public string Plansza => plansza.resolvedStyle.opacity > 0.5f ? planszaTekst.text : null;

        void Awake()
        {
            root = GetComponent<UIDocument>().rootVisualElement;
            root.styleSheets.Add(styl);
            root.pickingMode = PickingMode.Ignore;
            T N<T>(T e, string klasa, VisualElement r) where T : VisualElement { e.AddToClassList(klasa); e.pickingMode = PickingMode.Ignore; r.Add(e); return e; }
            // Winieta zranienia: czerwień tylko przy brzegach
            winieta = new Texture2D(64, 64, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp, hideFlags = HideFlags.DontSave };
            for (int y = 0; y < 64; y++) for (int x = 0; x < 64; x++) { float a = new Vector2(x / 31.5f - 1, y / 31.5f - 1).magnitude; winieta.SetPixel(x, y, new Color(0.36f, 0.0f, 0.0f, Mathf.SmoothStep(0, 1, (a - 0.45f) / 0.9f))); }
            winieta.Apply(false, true);
            pasy = N(new VisualElement(), "f-caly", root);
            N(new VisualElement(), "f-pas-gora", pasy); N(new VisualElement(), "f-pas-dol", pasy);
            krew = N(new VisualElement(), "f-caly", root);
            krew.style.backgroundImage = winieta;
            hud = N(new VisualElement(), "f-caly", root);
            celownik = N(new Label("·"), "f-celownik", hud);
            zegar = N(new Label(), "f-zegar", hud);
            cel = N(new Label(), "f-cel", hud);
            rzeczy = N(new Label(), "f-rzeczy", hud);
            zarzacy = N(new VisualElement(), "f-zar", hud); zar = N(new VisualElement(), "f-zar-ile", zarzacy);
            pasek = N(new VisualElement(), "f-pasek", hud); wypelnienie = N(new VisualElement(), "f-pasek-ile", pasek);
            praca = N(new Label(), "f-praca", hud);
            kartka = N(new VisualElement(), "f-kartka", root);
            if (papier) kartka.style.backgroundImage = papier;
            tresc = N(new Label(), "f-tresc", kartka);
            tresc.style.unityFontDefinition = FontDefinition.FromFont(pismo);
            wskazowka = N(new Label("E: odłóż"), "f-wskazowka", root);
            pomin = N(new Label("Spacja: pomiń"), "f-pomin", root);
            plansza = N(new VisualElement(), "f-plansza", root);
            planszaTekst = N(new Label(), "f-plansza-tekst", plansza);
            napis = N(new Label(), "f-napis", root);
            Pokaz(false); Kartka(null); Film(false);
        }

        void OnDestroy() => Destroy(winieta);

        public void Pokaz(bool wl) { hud.style.display = wl ? DisplayStyle.Flex : DisplayStyle.None; if (!wl) { napis.text = ""; krew.style.opacity = 0; plansza.style.opacity = 0; } }

        public void Stan(string narrator, string godzina, string cel, string rzeczy, float zarKrzyza, bool grzeje, float bol, float hp, bool czerwony)
        {
            void T(Label l, string t) { t ??= ""; if (l.text != t) { l.text = t; l.style.display = t == "" ? DisplayStyle.None : DisplayStyle.Flex; } }
            T(napis, Opcje.Napisy ? narrator : null); T(zegar, godzina); T(this.cel, cel); T(this.rzeczy, rzeczy);
            zegar.EnableInClassList("f-czerwony", czerwony);
            zarzacy.style.display = zarKrzyza < 0 ? DisplayStyle.None : DisplayStyle.Flex;
            zar.style.width = Length.Percent(100 * Mathf.Clamp01(zarKrzyza));
            zar.EnableInClassList("f-grzeje", grzeje);
            float zle = Mathf.Clamp01((60 - hp) / 60);
            krew.style.opacity = Mathf.Clamp01(bol * 0.85f + zle * (0.55f + 0.12f * Mathf.Sin(Time.unscaledTime * 5)));
        }

        /// <summary>Kinowe pasy i podpowiedź, że intro da się pominąć</summary>
        public void Film(bool wl) { pasy.style.display = pomin.style.display = wl ? DisplayStyle.Flex : DisplayStyle.None; napis.EnableInClassList("f-film", wl); }
        public void Klatka(string narrator, float czern)
        {
            string n = Opcje.Napisy ? narrator ?? "" : "";
            if (napis.text != n) { napis.text = n; napis.style.display = n == "" ? DisplayStyle.None : DisplayStyle.Flex; }
            planszaTekst.text = ""; plansza.style.opacity = czern;
        }

        /// <summary>Czynność, którą trzeba przytrzymać: sam opis (ile ujemne) albo z paskiem; null chowa</summary>
        public void Praca(string co, float ile = -1)
        {
            praca.style.display = co == null ? DisplayStyle.None : DisplayStyle.Flex;
            pasek.style.display = co == null || ile < 0 ? DisplayStyle.None : DisplayStyle.Flex;
            if (co != null && praca.text != co) praca.text = co;
            wypelnienie.style.width = Length.Percent(100 * Mathf.Clamp01(ile));
        }

        /// <summary>Gazeta zamiast kartki z zeszytu; odkłada ją Kartka(null)</summary>
        public void Gazeta(Texture2D obraz) { Kartka(""); kartka.EnableInClassList("f-gazeta", true); kartka.style.backgroundImage = obraz; }

        public void Kartka(string tekst)
        {
            Czyta = tekst != null;
            kartka.EnableInClassList("f-gazeta", false);
            if (papier) kartka.style.backgroundImage = papier;
            kartka.style.display = wskazowka.style.display = Czyta ? DisplayStyle.Flex : DisplayStyle.None;
            if (Czyta) tresc.text = tekst;
        }

        /// <summary>Napis na czarnej planszy; null chowa</summary>
        public IEnumerator Napis_(string tekst, float czas)
        {
            if (tekst != null) planszaTekst.text = tekst;
            float od = plansza.resolvedStyle.opacity, cel = tekst == null ? 0 : 1;
            for (float t = 0; t < 1; t += Time.unscaledDeltaTime / Mathf.Max(czas, 0.01f)) { plansza.style.opacity = Mathf.Lerp(od, cel, t); yield return null; }
            plansza.style.opacity = cel;
        }
        public void Tekst(string t) => planszaTekst.text = t;
    }
}
