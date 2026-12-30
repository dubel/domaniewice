using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Domaniewice
{
    /// <summary>
    /// Prawdziwa okolica: droga, tory, stacja i miejsca, do których da się dojść pieszo. Dane leżą poza repo (Dane/Resources/swiat.json z build/okolica, opis w docs/POTOK.md);
    /// bez nich Jest = false, a na stację prowadzi brama i zaciemnienie, jak w wersji publicznej. Punkty płaskie: x wschód, y północ.
    /// </summary>
    public static class Swiat
    {
        [Serializable] class Dane { public float[] S, O, trasa, granice, miejsca, mapa, ramka, drzwi; public float polnoc; public string[] nazwy; }
        /// <summary>Miejsce na mapie: gdzie się staje i na co się patrzy</summary>
        public class Miejsce { public string nazwa; public Vector2 nogi, na; }

        static readonly Dane d = Resources.Load<TextAsset>("swiat") is { } t ? JsonUtility.FromJson<Dane>(t.text) : null;
        public static bool Jest => d != null;
        static Vector2[] Pary(float[] v) => Enumerable.Range(0, v.Length / 2).Select(i => new Vector2(v[i * 2], v[i * 2 + 1])).ToArray();

        /// <summary>Droga auta z intra, co 2 m, kończy się na postoju pod domem</summary>
        public static readonly Vector2[] trasa = Jest ? Pary(d.trasa) : new Vector2[0];
        /// <summary>Wielokąt, z którego gracz nie wychodzi</summary>
        public static readonly Vector2[] granice = Jest ? Pary(d.granice) : new Vector2[0];
        /// <summary>O ile osie gry są obrócone względem prawdziwej północy, która na mapie jest u góry [°]</summary>
        public static float Polnoc => d.polnoc;
        /// <summary>Miejsce na arkuszu mapy: ułamek szerokości i wysokości od lewego górnego rogu</summary>
        public static Vector2 NaMapie(Vector2 p)
        {
            float a = d.polnoc * Mathf.Deg2Rad, x = p.x * Mathf.Cos(a) - p.y * Mathf.Sin(a), y = p.x * Mathf.Sin(a) + p.y * Mathf.Cos(a);
            return new(d.ramka[0] + (x - d.mapa[0]) / (d.mapa[1] - d.mapa[0]) * d.ramka[2], d.ramka[1] + (d.mapa[3] - y) / (d.mapa[3] - d.mapa[2]) * d.ramka[3]);
        }
        public static readonly Miejsce[] miejsca = Jest ? d.nazwy.Select((n, i) => new Miejsce { nazwa = n, nogi = new(d.miejsca[i * 4], d.miejsca[i * 4 + 1]), na = new(d.miejsca[i * 4 + 2], d.miejsca[i * 4 + 3]) }).ToArray() : new Miejsce[0];
        public static Miejsce Wez(string nazwa) => miejsca.First(m => m.nazwa == nazwa);

        /// <summary>Drzwi sąsiadów: próg, kierunek na zewnątrz i rodzaj z narzędzia układu okolicy</summary>
        public readonly struct Drzwi
        {
            public readonly Vector3 p, n; readonly int rodzaj;
            public Drzwi(Vector3 p, Vector3 n, int rodzaj) => (this.p, this.n, this.rodzaj) = (p, n, rodzaj);
            public bool Dom => rodzaj is 8 or 9 or 10;
            public bool Garaz => rodzaj == 12;
        }
        public static readonly Drzwi[] drzwi = d?.drzwi == null ? new Drzwi[0] : Enumerable.Range(0, d.drzwi.Length / 6).Select(i => new Drzwi(new(d.drzwi[i * 6], d.drzwi[i * 6 + 1], d.drzwi[i * 6 + 2]), new Vector3(d.drzwi[i * 6 + 3], 0, d.drzwi[i * 6 + 4]).normalized, (int)d.drzwi[i * 6 + 5])).ToArray();

        /// <summary>Punkt w układzie stacji: s wzdłuż torów, t w poprzek, w górę od poziomu peronu</summary>
        public static Vector3 Tory(float s, float t, float w = 0) => new(d.O[0] + s * d.S[0] - t * d.S[1], d.O[2] + w, d.O[1] + s * d.S[1] + t * d.S[0]);

        static readonly Vector2 S0 = new Vector2(-0.14f, 0.99f).normalized; static readonly Vector3 O0 = new(-253, -0.25f, 134);
        /// <summary>Rzecz ustawiona na stacji z wersji publicznej, przeniesiona tam, gdzie stacja stoi naprawdę</summary>
        public static (Vector3 p, Quaternion q) NaStacji(Vector3 p, Quaternion q)
        {
            if (!Jest) return (p, q);
            Vector3 r = p - O0;
            return (Tory(r.x * S0.x + r.z * S0.y, r.z * S0.x - r.x * S0.y, r.y), Quaternion.Euler(0, (Mathf.Atan2(d.S[0], d.S[1]) - Mathf.Atan2(S0.x, S0.y)) * Mathf.Rad2Deg, 0) * q);
        }

        public static Vector2 Plasko(Vector3 p) => new(p.x, p.z);
        static readonly RaycastHit[] trafienia = new RaycastHit[32];
        /// <summary>Ziemia albo jezdnia w tym miejscu, a nie gałąź czy dach nad nią</summary>
        public static Vector3 Ziemia(Vector2 p)
        {
            int n = Physics.RaycastNonAlloc(new Vector3(p.x, 30, p.y), Vector3.down, trafienia, 60, Skrzydla.CHODZENIE);
            float dol = float.MaxValue, y = float.MinValue;
            for (int i = 0; i < n; i++) dol = Mathf.Min(dol, trafienia[i].point.y);
            for (int i = 0; i < n; i++) if (trafienia[i].point.y < dol + 0.6f) y = Mathf.Max(y, trafienia[i].point.y);
            return new Vector3(p.x, n > 0 ? y : 0, p.y);
        }

        /// <summary>Podwórko z podjazdem: tu zegar fabuły idzie zwykłym tempem i tu trwa oblężenie</summary>
        public static bool NaDzialce(Vector3 p) => p.y > -20 && new Vector2(p.x, p.z).magnitude < 46;

        /// <summary>Korekta ekspozycji [EV]: na drodze między polami niebo zajmuje pół kadru i pomiar uśredniony przyciemnia całą resztę</summary>
        public static float OtwartePole(Vector3 oko) => Jest ? 0.7f * Mathf.InverseLerp(30, 90, new Vector2(oko.x, oko.z).magnitude) * (1 - Obraz.noc) : 0;

        public static bool WGranicach(Vector2 p)
        {
            bool w = false;
            for (int i = 0, j = granice.Length - 1; i < granice.Length; j = i++)
            {
                Vector2 a = granice[i], b = granice[j];
                if (a.y > p.y != b.y > p.y && p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x) w = !w;
            }
            return w;
        }

        /// <summary>Nazwa miejsca na mapie, przy którym się stoi; null, gdy daleko od wszystkich</summary>
        public static string Przy(Vector3 p) => miejsca.Where(m => (m.nogi - Plasko(p)).magnitude < 30).OrderBy(m => (m.nogi - Plasko(p)).magnitude).FirstOrDefault()?.nazwa;
    }
}
