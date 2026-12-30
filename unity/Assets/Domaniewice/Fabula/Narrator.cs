using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Domaniewice
{
    /// <summary>Głos bohatera z offu i napisy. Kwestie czekają w kolejce; pilna przerywa to, co czeka</summary>
    public class Narrator
    {
        [Serializable] class Kwestia { public string id, tekst; }
        [Serializable] class Spis { public Kwestia[] kwestie; }
        const float PRZERWA = 0.35f;

        readonly Dictionary<string, string> teksty;
        readonly Dzwiek dzwiek;
        readonly Queue<string> kolejka = new();
        readonly HashSet<string> bylo = new();
        float koniec, od;
        /// <summary>Napis na ekranie; null, gdy cisza</summary>
        public string napis { get; private set; }
        public readonly List<string> dziennik = new();
        /// <summary>Milczy: w ujęciach do trailera głos dokłada montaż</summary>
        public bool niemy;
        public bool Mowi => napis != null || kolejka.Count > 0;

        public Narrator(TextAsset kwestie, Dzwiek dzwiek)
        {
            this.dzwiek = dzwiek;
            teksty = JsonUtility.FromJson<Spis>(kwestie.text).kwestie.ToDictionary(k => k.id, k => k.tekst);
        }

        public void Powiedz(params string[] id) { foreach (var i in id) if (teksty.ContainsKey(i)) kolejka.Enqueue(i); else Debug.LogError("[fabula] nie ma kwestii " + i); }
        /// <summary>Tylko za pierwszym razem w tej nocy</summary>
        public void Raz(params string[] id) { if (bylo.Add(id[0])) Powiedz(id); }
        public void Pilnie(params string[] id) { kolejka.Clear(); Powiedz(id); }
        /// <summary>Kończy napis; samo nagranie urywa Dzwiek.Urwij</summary>
        public void Cisza() { napis = null; koniec = 0; }
        public void Zapomnij() { kolejka.Clear(); bylo.Clear(); napis = null; koniec = 0; }

        public void Krok(float dt)
        {
            if (niemy) kolejka.Clear();
            od += dt;
            if (napis != null && od > koniec) napis = null;
            if (od < koniec + PRZERWA || kolejka.Count == 0) return;
            string id = kolejka.Dequeue(), t = teksty[id];
            float trwa = dzwiek.Odtworz("glos_" + id, null, 1.0f);
            (napis, od, koniec) = (t, 0, trwa > 0 ? trwa + 0.4f : 1.2f + t.Length * 0.055f);
            dziennik.Add(id);
        }
    }
}
