using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using Random = UnityEngine.Random;

namespace Domaniewice
{
    /// <summary>Oblężenie: przejścia do domu, droga do gracza i stała pula postaci, które wychodzą z rozdarcia</summary>
    public class Szturm
    {
        public const int MAKS = 8;
        public readonly Dom dom;
        public readonly Spacer gracz;
        public readonly Czastki czastki;
        public readonly Rozdarcie rozdarcie;
        public readonly List<Przejscie> przejscia = new();
        public readonly Droga droga;
        public readonly List<Zombie> pula = new();
        public readonly List<Pies> psy = new();
        /// <summary>Zombie i psy razem; wrogiem jest ten, kto jest Napastnikiem</summary>
        public readonly List<IWrog> wrogowie = new();
        /// <summary>Ile światła auta pada na punkt, 0..1</summary>
        public Func<Vector3, float> swiatla = _ => 0;
        /// <summary>Płonąca benzyna: miejsce i jasność</summary>
        public (Vector3 p, float jasno)? ognisko;
        /// <summary>Kto dostał gracza</summary>
        public Action<Zombie> trafil = _ => { };
        /// <summary>uderzono, wylamano, wchodzi (oknem)</summary>
        public event Action<string, Przejscie> zdarzenie;
        public bool trwa;
        /// <summary>Jak bardzo się spieszą, 0..1</summary>
        public float szal;
        public int naraz = 2, spalonych;
        /// <summary>Mnożnik siły uderzeń w drzwi (próby)</summary>
        public float sila = 1;
        float nastepny, ciszaJekow, ciszaAtakow;

        public Przejscie Dwor => przejscia[0];

        public Szturm(Transform rodzic, Dom dom, Spacer gracz, Czastki czastki, Rozdarcie rozdarcie, GameObject wzor, GameObject wzorPsa, GameObject[] deski)
        {
            (this.dom, this.gracz, this.czastki, this.rozdarcie) = (dom, gracz, czastki, rozdarcie);
            void P(string n, Vector3 zewn, Vector3 wewn, Vector3 podDeski, bool wzdluzX, float hp, params string[] s) => przejscia.Add(new Przejscie(n, dom, czastki, deski, zewn, wewn, podDeski, wzdluzX, hp, s));
            P("drzwi_dwor", new(5.32f, 0, -0.62f), new(5.32f, 0, 0.75f), new(5.32f, 0, 0.17f), true, 260, "drzwi_dwor");
            P("drzwi_kuchnia", new(5.15f, 0, 1.58f), new(3.85f, 0, 1.52f), new(4.40f, 0, 1.58f), false, 180, "drzwi_kuchnia");
            P("drzwi_pokoj", new(1.86f, 0, 2.45f), new(1.86f, 0, 3.65f), new(1.86f, 0, 3.12f), true, 180, "drzwi_pokoj");
            P("okno_W1", new(-0.55f, 0, 6.0f), new(1.05f, 0, 6.0f), new(0.20f, 0, 6.0f), false, 170, "okno_W1_l", "okno_W1_p");
            P("okno_W2", new(-0.55f, 0, 3.88f), new(1.45f, 0, 3.95f), new(0.20f, 0, 3.88f), false, 170, "okno_W2_l", "okno_W2_p");
            P("okno_W3", new(-0.55f, 0, 1.75f), new(1.45f, 0, 1.25f), new(0.20f, 0, 1.75f), false, 170, "okno_W3_l", "okno_W3_p");
            droga = new Droga(przejscia);
            if (wzor) for (int i = 0; i < MAKS; i++) pula.Add(new Zombie(this, wzor, rodzic));
            if (wzorPsa) foreach (var (rozmiar, odcien) in new[] { (1, Color.white), (0.86f, new Color(0.62f, 0.55f, 0.50f)), (1.1f, new Color(0.5f, 0.5f, 0.5f)) }) psy.Add(new Pies(this, wzorPsa, rodzic, rozmiar, odcien));
            wrogowie.AddRange(pula); wrogowie.AddRange(psy);
        }

        public int Ilu => pula.Count(z => z.Napastnik);
        public Zombie Wolny => pula.FirstOrDefault(z => z.stan == Zombie.Stan.Nic);
        public int IluPrzy(Przejscie p, Zombie bez) { int n = 0; foreach (var z in pula) if (z != bez && z.przy == p) n++; return n; }

        public Zombie Wypusc()
        {
            var z = Wolny;
            if (z == null) return null;
            var (p, dokad) = rozdarcie.Brzeg(Random.Range(-0.6f, 0.6f), Random.value < 0.8f);
            z.Wylaz(p, dokad);
            czastki.Ziemia(p, 0.7f);
            dom.dzwiek.Odtworz("warkot", p, 1, Random.Range(0.8f, 1), 9);
            return z;
        }

        public void Krok(float dt)
        {
            ciszaJekow -= dt; ciszaAtakow -= dt;
            if (trwa && (nastepny -= dt) < 0 && Ilu < naraz) { nastepny = Random.Range(11f, 19) * (1 - 0.5f * szal); Wypusc(); }
            foreach (var z in pula) z.Krok(dt);
            foreach (var p in psy) p.Krok(dt, gracz.transform.position);
            foreach (var p in przejscia) p.Krok(dt);
        }

        /// <summary>Najjaśniejszy ogień: płonąca postać albo benzyna za progiem</summary>
        public bool Pochodnia(out Vector3 p, out float jasno)
        {
            (p, jasno) = ognisko ?? default;
            foreach (var z in wrogowie) if (z.Plomien > jasno) (p, jasno) = (z.Piers, z.Plomien);
            return jasno > 0;
        }

        /// <summary>Wolna droga wzroku do gracza</summary>
        public bool Widzi(Vector3 skad)
        {
            var d = gracz.transform.position + Vector3.up * (gracz.oko * 0.85f) - skad;
            return !Physics.Raycast(skad, d.normalized, d.magnitude - 0.1f, 1 | 1 << Skrzydla.RUCHOME);
        }

        /// <summary>Nie rzucają się wszyscy naraz</summary>
        public bool MozeAtakowac(Zombie z) { if (ciszaAtakow > 0) return false; ciszaAtakow = 1.5f; return true; }

        public void Jek(Zombie z, float dal)
        {
            if (ciszaJekow > 0) return;
            ciszaJekow = 0.9f;
            dom.dzwiek.Odtworz(Random.value < 0.75f ? "jek" : "warkot", z.Glowa, 0.9f, Random.Range(0.85f, 1.12f), 5);
        }

        public void Uderza(Zombie z, Przejscie p)
        {
            bool puscilo = p.Uderz(Random.Range(1.1f, 1.9f) * (1 + 0.5f * szal) * sila, Droga.Strefa(z.Miejsce) == Droga.Strefa(p.wewn));
            zdarzenie?.Invoke(puscilo ? "wylamano" : "uderzono", p);
        }
        public void Wchodzi(Przejscie p, bool doSrodka) { if (doSrodka) zdarzenie?.Invoke("wchodzi", p); }

        public Vector3 Rozsun(Zombie z)
        {
            var v = Vector3.zero;
            foreach (var x in pula)
            {
                if (x == z || !x.Napastnik) continue;
                var d = Droga.Plasko(z.Miejsce - x.Miejsce); float m = d.magnitude;
                if (m < 0.75f && m > 1e-3f) v += d / m * (0.75f - m) * 1.6f;
            }
            return v;
        }

        public void Zeruj()
        {
            (trwa, szal, naraz, spalonych, nastepny, sila) = (false, 0, 2, 0, 0, 1);
            foreach (var z in pula) z.Zniknij();
            foreach (var p in psy) p.Zeruj();
            ognisko = null;
            foreach (var p in przejscia) p.Zeruj();
        }

        public void Zwolnij() { foreach (var z in pula) z.Zwolnij(); foreach (var p in psy) p.Zwolnij(); }
    }
}
