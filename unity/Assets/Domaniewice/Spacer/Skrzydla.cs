using System;
using System.Linq;
using UnityEngine;

namespace Domaniewice
{
    /// <summary>
    /// Ruchome skrzydła drzwi, okien i mebli (port web/akcje.js). Każde to osobny obiekt obracany wokół zawiasów; poza zerowa to poza z bake'u.
    /// Wnęki (lodówka, kredens, szafa) stoją w miejscu: widać je dopiero po uchyleniu skrzydła, a światła wpada tyle, ile jest otwarte.
    /// Spis robi Import z ruch.json. Układ Unity.
    /// </summary>
    public class Skrzydla : MonoBehaviour
    {
        /// <summary>Warstwy kolizji: skrzydła drzwi i okien; drzwiczki mebli i drobiazgi (tylko cel, nie zatrzymują); mebel zamknięty na stałe (tylko zatrzymuje); ciało gracza, którego żaden promień nie widzi</summary>
        public const int RUCHOME = 8, DRZWICZKI = 9, BRYLY = 10, POSTACIE = 11, GRACZ = 2;
        public const int CHODZENIE = ~(1 << DRZWICZKI | 1 << GRACZ), PRZESZKODY = ~(1 << RUCHOME | 1 << DRZWICZKI | 1 << BRYLY | 1 << POSTACIE | 1 << GRACZ);

        [Serializable] public class Skrzydlo
        {
            public string nazwa, typ, para;
            public bool start; // na nagraniu jest po drugiej stronie niż w bake'u
            public Vector3 os, srodek;
            public float kat;
            public Transform grupa;
            public Material[] materialy;
            public Bounds pudlo; // w pozie zamkniętej, wtedy skrzydło leży wzdłuż osi
            [NonSerialized] public float t, podmuch = 1, sila;
            [NonSerialized] public int cel;
            /// <summary>Drganie od łomotu (ułamek kąta) i skrzydło wyrwane z zawiasów: tym rusza fabuła</summary>
            [NonSerialized] public float drga;
            [NonSerialized] public bool wyrwane;
            [NonSerialized] public Bounds otwor; // co zamyka; para okna to jeden otwór

            public bool Drzwi => typ == "drzwi";
            /// <summary>Poza z bake'u nie zawsze znaczy „zamknięte”: okna i meble wypalone zamknięte, drzwi otwarte</summary>
            public bool Otwarte => cel == 1 != Drzwi;
            public Vector3 Miejsce => grupa.TransformPoint(srodek);

            /// <summary>Obrót wokół zawiasów o ułamek u pełnego kąta</summary>
            public Matrix4x4 Poza(float u)
            {
                var q = Quaternion.Euler(0, kat * u, 0);
                return Matrix4x4.TRS(os - q * os, q, Vector3.one);
            }
        }

        [Serializable] public class Wneka
        {
            public string nazwa;
            public int[] skrzydla;
            public MeshRenderer[] siatki;
            public Material[] materialy;
            [NonSerialized] public float poza;
        }

        public Skrzydlo[] lista;
        public Wneka[] wneki;

        const float CZAS_PODMUCHU = 2.6f;
        static readonly int POZA = Shader.PropertyToID("_Poza");

        /// <summary>Sekundy, dopasowane do skrzypnięć</summary>
        public static float Czas(string typ) => typ switch { "okno" => 1.6f, "drzwi" => 1.9f, "lodowka" => 1.1f, "piec" => 1.0f, "szafka" => 0.9f, _ => 1.5f };

        void Awake()
        {
            foreach (var s in lista)
            {
                s.otwor = s.pudlo;
                foreach (var x in lista) if (!string.IsNullOrEmpty(s.para) && x.para == s.para) s.otwor.Encapsulate(x.pudlo);
            }
            Krok(0, true);
        }

        public Skrzydlo Wez(string nazwa) => lista.First(s => s.nazwa == nazwa);

        public void Przelacz(Skrzydlo s, bool natychmiast = false)
        {
            int cel = 1 - s.cel;
            foreach (var x in lista)
                if (x == s || !string.IsNullOrEmpty(s.para) && x.para == s.para) { x.cel = cel; if (natychmiast) x.t = cel; }
            if (natychmiast) Krok(0, true);
        }

        /// <summary>Wiatr rusza otwartym oknem</summary>
        public void Powiew(Skrzydlo s, float sila) { s.podmuch = 0; s.sila = sila; }

        public void Krok(float dt, bool wymus = false)
        {
            bool ruch = false;
            foreach (var s in lista)
            {
                if (s.wyrwane || s.t == s.cel && s.podmuch == 1 && s.drga == 0 && !wymus) continue;
                s.t = Mathf.MoveTowards(s.t, s.cel, dt / Czas(s.typ));
                s.podmuch = Mathf.Min(1, s.podmuch + dt / CZAS_PODMUCHU);
                float wychylenie = 0.09f * s.sila * Mathf.Pow(Mathf.Sin(Mathf.PI * s.podmuch), 2); // wiatr przymyka skrzydło i puszcza
                var m = s.Poza(s.t * s.t * s.t * (s.t * (s.t * 6 - 15) + 10) - wychylenie + s.drga);
                s.grupa.SetLocalPositionAndRotation(m.GetPosition(), m.rotation);
                foreach (var x in s.materialy) x.SetFloat(POZA, s.t);
                ruch = true;
            }
            if (!ruch) return;
            Physics.SyncTransforms();
            foreach (var w in wneki)
            {
                w.poza = w.skrzydla.Average(i => Mathf.SmoothStep(0, 1, lista[i].t / 0.7f));
                foreach (var r in w.siatki) r.enabled = w.poza > 0;
                foreach (var x in w.materialy) x.SetFloat(POZA, w.poza);
            }
        }
    }
}
