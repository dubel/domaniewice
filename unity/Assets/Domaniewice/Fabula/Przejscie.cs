using System.Collections.Generic;
using UnityEngine;

namespace Domaniewice
{
    /// <summary>Drzwi albo okno, którym mogą wejść: wytrzymałość, deski, drżenie od łomotu i wyrwanie z zawiasów</summary>
    public class Przejscie
    {
        public const float DESKA = 110;
        public const int MAKS_DESEK = 3;
        public readonly string nazwa;
        public readonly bool okno;
        public readonly Skrzydla.Skrzydlo[] s;
        public readonly Vector3 zewn, wewn, srodek, os; // gdzie staje się po obu stronach; os: wzdłuż ściany
        public readonly Vector2 wymiar;
        public readonly float maks;
        readonly Dom dom;
        readonly Czastki czastki;
        readonly List<GameObject> belki = new();
        readonly GameObject[] wzory;
        readonly Vector3 podDeski; // środek desek, od środka domu

        /// <summary>Ile razy słabiej działają uderzenia (linka na klamce) i ile wytrzymuje jedna deska (śruby)</summary>
        public float odpornosc = 1, deska = DESKA;
        public float hp { get; private set; }
        public int deski => belki.Count;
        public bool wylamane { get; private set; }
        float hpDeski, wstrzas, czas, pada = -1;
        Matrix4x4 poza0; Vector3 zawias;

        public bool Zamkniete => deski > 0 || !wylamane && !s[0].Otwarte;
        /// <summary>Od środka na zewnątrz</summary>
        public Vector3 Na => (zewn - wewn).normalized;

        public Przejscie(string nazwa, Dom dom, Czastki czastki, GameObject[] wzory, Vector3 zewn, Vector3 wewn, Vector3 podDeski, bool wzdluzX, float maks, params string[] skrzydla)
        {
            (this.nazwa, this.dom, this.czastki, this.wzory, this.zewn, this.wewn, this.podDeski, this.maks) = (nazwa, dom, czastki, wzory, zewn, wewn, podDeski, maks);
            okno = skrzydla.Length > 1;
            s = System.Array.ConvertAll(skrzydla, dom.skrzydla.Wez);
            var b = s[0].pudlo; foreach (var x in s) b.Encapsulate(x.pudlo);
            (srodek, os, wymiar) = (b.center, wzdluzX ? Vector3.right : Vector3.forward, new Vector2(wzdluzX ? b.size.x : b.size.z, b.size.y));
            hp = maks;
        }

        Vector3 Obszar => os * (wymiar.x * 0.5f) + Vector3.up * (wymiar.y * 0.5f) + new Vector3(0.05f, 0, 0.05f);

        /// <summary>Uderzenie z zewnątrz; true, gdy właśnie puściło</summary>
        public bool Uderz(float ile, bool odSrodka = false)
        {
            if (!Zamkniete) return false;
            ile /= odpornosc;
            var wDom = odSrodka ? Na : -Na;
            dom.dzwiek.Odtworz("lomot", srodek, okno ? 0.9f : 1.25f, Random.Range(0.88f, 1.08f), 4.5f);
            (wstrzas, czas) = (1, 0);
            Wstrzas.Dodaj(0.34f, srodek, 2.6f);
            czastki.Pyl(srodek, Obszar, wDom, 0.9f);
            czastki.Pyl(srodek + Vector3.up * wymiar.y * 0.5f, os * wymiar.x * 0.5f, Vector3.down * 0.5f, 0.6f);
            if (Random.value < 0.5f) dom.dzwiek.Odtworz("sypie_pyl", srodek, 0.5f, 1, 3, 0.12f);
            if (deski > 0)
            {
                hpDeski -= ile;
                czastki.Drzazgi(podDeski, Obszar * 0.6f, wDom, 0.25f);
                if (hpDeski > 0) return false;
                Object.Destroy(belki[^1]); belki.RemoveAt(belki.Count - 1);
                hpDeski = deska;
                dom.dzwiek.Odtworz("pekniecie", srodek, 1.1f, 1, 5);
                czastki.Drzazgi(podDeski, Obszar * 0.7f, wDom, 2.2f);
                Wstrzas.Dodaj(0.3f, srodek, 3);
                return false;
            }
            float bylo = hp / maks; hp -= ile; float jest = hp / maks;
            foreach (float prog in new[] { 0.7f, 0.4f, 0.18f })
                if (bylo > prog && jest <= prog)
                {
                    dom.dzwiek.Odtworz(okno ? "szyba" : "pekniecie", srodek, 1, 1, 5);
                    if (okno) czastki.Szklo(srodek, Obszar * 0.7f, wDom); else czastki.Drzazgi(srodek, Obszar, wDom, 1.6f);
                }
            if (hp > 0) return false;
            Wylam(wDom);
            return true;
        }

        public void Wylam(Vector3 wDom)
        {
            hp = 0; wylamane = true;
            dom.dzwiek.Odtworz("wylamanie", srodek, 1.5f, 1, 7);
            if (okno) dom.dzwiek.Odtworz("szyba", srodek, 1.2f, 1, 6);
            Wstrzas.Dodaj(0.85f, srodek, 4);
            czastki.Drzazgi(srodek, Obszar, wDom, 5); czastki.Pyl(srodek, Obszar, wDom * 1.6f, 3.5f);
            if (okno) czastki.Szklo(srodek, Obszar * 0.7f, wDom * 1.4f);
            foreach (var x in s)
            {
                x.wyrwane = true; x.drga = 0;
                foreach (var c in x.grupa.GetComponentsInChildren<Collider>()) c.enabled = false;
            }
            var gr = s[0].grupa;
            (poza0, pada, padaW) = (Matrix4x4.TRS(gr.localPosition, gr.localRotation, Vector3.one), 0, wDom);
            zawias = new Vector3(srodek.x, s[0].pudlo.min.y, srodek.z);
            if (okno) foreach (var x in s) // skrzydła odskakują na oścież, szyb już nie ma
            {
                var m = x.Poza(1.08f); x.grupa.SetLocalPositionAndRotation(m.GetPosition(), m.rotation); x.t = 1; x.cel = 1;
                foreach (var r in x.grupa.GetComponentsInChildren<MeshRenderer>()) if (r.sharedMaterial.renderQueue > 2500) r.enabled = false;
            }
        }
        Vector3 padaW;

        public void Zabij()
        {
            if (deski >= MAKS_DESEK) return;
            int n = deski;
            float y = okno ? srodek.y + new[] { 0.02f, 0.36f, -0.34f }[n] : srodek.y + new[] { 0.05f, 0.55f, -0.50f }[n];
            var o = Object.Instantiate(wzory[n % wzory.Length]);
            o.name = "deska";
            // Przód deski to −z, ma patrzeć do izby
            o.transform.SetPositionAndRotation(new Vector3(podDeski.x, y, podDeski.z) - Na * (0.004f * n), Quaternion.LookRotation(Na) * Quaternion.Euler(0, 0, Random.Range(-7f, 7)));
            o.transform.localScale = new Vector3((wymiar.x + 0.34f) / 1.30f, 1, 1);
            o.SetActive(true);
            belki.Add(o);
            hpDeski = deska;
            if (!wylamane) hp = Mathf.Min(maks, hp + 0.25f * maks);
        }

        public bool Odbij()
        {
            if (deski == 0) return false;
            Object.Destroy(belki[^1]); belki.RemoveAt(belki.Count - 1);
            return true;
        }

        public void Krok(float dt)
        {
            czas += dt;
            if (wstrzas > 0)
            {
                wstrzas = Mathf.Max(0, wstrzas - dt * 3.2f);
                float d = (s[0].Drzwi ? 0.030f : 0.018f) * wstrzas * wstrzas * Mathf.Sin(czas * 62);
                if (!wylamane) foreach (var x in s) x.drga = d;
                foreach (var b in belki) b.transform.localRotation *= Quaternion.Euler(0, 0, d * 6);
            }
            if (pada < 0 || okno) return;
            pada += dt;
            // Skrzydło leci do środka wokół dolnej krawędzi, odbija się i kładzie na ziemi
            float k = Mathf.Clamp01(pada / 0.62f), kat = 87 * k * k;
            if (pada > 0.62f) kat = 87 - 7 * Mathf.Abs(Mathf.Sin((pada - 0.62f) * 13)) * Mathf.Exp(-(pada - 0.62f) * 7);
            var q = Quaternion.AngleAxis(kat, Vector3.Cross(Vector3.up, padaW));
            float dol = s[0].typ == "drzwi" && nazwa == "drzwi_kuchnia" ? 0 : 0.03f;
            var m = Matrix4x4.TRS(zawias + Vector3.up * dol + padaW * (0.25f * k), q, Vector3.one) * Matrix4x4.Translate(-zawias) * poza0;
            s[0].grupa.SetLocalPositionAndRotation(m.GetPosition(), m.rotation);
            if (pada - dt < 0.62f && pada >= 0.62f) { dom.dzwiek.Odtworz("lomot", srodek, 1.3f, 0.7f, 6); Wstrzas.Dodaj(0.5f, srodek, 4); czastki.Pyl(zawias + padaW, new(0.6f, 0.05f, 0.6f), Vector3.up * 0.8f, 2.5f); }
            if (pada > 1.6f) pada = -1;
        }

        public void Zeruj()
        {
            while (Odbij()) { }
            (hp, wylamane, wstrzas, pada) = (maks, false, 0, -1);
            foreach (var x in s)
            {
                (x.wyrwane, x.drga) = (false, 0);
                foreach (var c in x.grupa.GetComponentsInChildren<Collider>(true)) c.enabled = true;
                foreach (var r in x.grupa.GetComponentsInChildren<MeshRenderer>(true)) r.enabled = true;
            }
        }
        /// <summary>Stan z zapisu o 23:55</summary>
        public void Przywroc(int ile) { Zeruj(); for (int i = 0; i < ile; i++) Zabij(); }
    }
}
