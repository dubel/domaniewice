using System;
using System.Collections.Generic;
using UnityEngine;

namespace Domaniewice
{
    /// <summary>
    /// Co zrobi E (port Celownik z web/akcje.js): jeden cel, najlepiej pasujący do patrzenia. To, w co się celuje wprost, zawsze wygrywa;
    /// dopiero gdy niczego takiego nie ma, liczy się najmniejsze odchylenie od środka ekranu (z bliska dużo, z daleka mało).
    /// </summary>
    public class Celownik
    {
        /// <summary>Sprzęt z własną obsługą: telewizor, lampa naftowa, rzeczy fabuły. Pusty opis: teraz nie ma czego użyć; trzymaj: ile sekund trzeba przytrzymać; wglab: ile metrów może być za ścianką bryły kolizji (bagażnik)</summary>
        public class Rzecz { public Bounds pudlo; public Func<string> opis; public Action uzyj; public float trzymaj, wglab; }
        public class Cel { public Skrzydla.Skrzydlo skrzydlo; public Rzecz rzecz; public string izba, opis; public float dl; internal Vector3 punkt; internal float ocena, luz; }

        public const float ZASIEG = 2.3f;
        /// <summary>Włączniki na ścianach (wnetrze.py): izba, której żarówkę zapala, i miejsce</summary>
        public static readonly (string izba, Vector3 miejsce)[] WLACZNIKI = { ("kuchnia", new(4.42f, 1.56f, 1.02f)), ("pokoj", new(1.27f, 1.56f, 3.04f)) };
        static readonly Dictionary<string, (string otworz, string zamknij, float luz)> TYPY = new() // luz [rad]: o ile można chybić
        {
            ["okno"] = ("otwórz okno", "zamknij okno", 0.35f), ["drzwi"] = ("otwórz drzwi", "zamknij drzwi", 0.45f), ["lodowka"] = ("otwórz lodówkę", "zamknij lodówkę", 0.4f),
            ["piec"] = ("rozpal ogień w piecu", "zgaś ogień", 0.4f), ["szafka"] = ("otwórz szafkę", "zamknij szafkę", 0.2f), ["szafa"] = ("otwórz szafę", "zamknij szafę", 0.3f),
        };

        readonly Skrzydla skrzydla;
        readonly Swiatlo swiatlo;
        /// <summary>Fabuła dokłada tu swoje</summary>
        public readonly List<Rzecz> rzeczy;
        readonly Dictionary<Transform, Skrzydla.Skrzydlo> wedlugGrupy = new();
        readonly List<Cel> cele = new();

        public Celownik(Skrzydla skrzydla, Swiatlo swiatlo, params Rzecz[] rzeczy)
        {
            (this.skrzydla, this.swiatlo, this.rzeczy) = (skrzydla, swiatlo, new List<Rzecz>(rzeczy));
            foreach (var s in skrzydla.lista) wedlugGrupy[s.grupa] = s;
        }

        public Cel Sprawdz(Vector3 o, Vector3 k)
        {
            cele.Clear();
            foreach (var (izba, p) in WLACZNIKI)
            {
                var d = p - o; float dl = d.magnitude, kat = Vector3.Angle(d, k) * Mathf.Deg2Rad;
                if (dl < ZASIEG) cele.Add(new Cel { izba = izba, dl = dl, punkt = p, ocena = kat < Mathf.Atan(0.13f / dl) ? -1 : kat, luz = Mathf.Atan(0.32f / dl) });
            }
            if (Physics.Raycast(o, k, out var h, ZASIEG, 1 << Skrzydla.RUCHOME | 1 << Skrzydla.DRZWICZKI))
                cele.Add(new Cel { skrzydlo = wedlugGrupy[h.rigidbody.transform], dl = h.distance, punkt = h.point, ocena = -0.5f });
            foreach (var r in rzeczy)
            {
                var q = DoPudla(o, k, r.pudlo, Matrix4x4.identity); // z pudeł zachodzących na siebie wygrywa mniejsze: linka w bagażniku, nie bagażnik
                if (q.dl < ZASIEG && r.opis() != null) cele.Add(new Cel { rzecz = r, dl = q.dl, punkt = q.punkt, ocena = q.kat > 0 ? q.kat + 0.02f * q.dl : -0.4f - 0.05f / (1 + 20 * r.pudlo.size.x * r.pudlo.size.y * r.pudlo.size.z), luz = 0.25f });
            }
            // Skrzydło w bieżącej pozie i otwór, który zamyka: po otwarciu drzwi patrzy się w otwór
            foreach (var s in skrzydla.lista)
            {
                if (s.wyrwane) continue;
                Dodaj(s, DoPudla(o, k, s.pudlo, s.grupa.localToWorldMatrix * (s.Drzwi ? s.Poza(1).inverse : Matrix4x4.identity)));
                Dodaj(s, DoPudla(o, k, s.otwor, Matrix4x4.identity));
            }
            Cel naj = null;
            cele.Sort((a, b) => a.ocena.CompareTo(b.ocena));
            foreach (var c in cele) if ((c.ocena < 0 || c.ocena < c.luz) && !Zasloniete(o, c.punkt, c.rzecz?.wglab ?? 0)) { naj = c; break; } // przez ścianę się nie da
            if (naj == null) return null;
            if (naj.izba != null) naj.opis = swiatlo.lampy.Contains(naj.izba) ? "zgaś światło" : "zapal światło";
            else if (naj.rzecz != null) naj.opis = naj.rzecz.opis();
            else { var t = TYPY[naj.skrzydlo.typ]; naj.opis = naj.skrzydlo.Otwarte ? t.zamknij : t.otworz; }
            return naj;
        }

        void Dodaj(Skrzydla.Skrzydlo s, (float kat, float dl, Vector3 punkt) q)
        {
            if (q.dl < ZASIEG) cele.Add(new Cel { skrzydlo = s, dl = q.dl, punkt = q.punkt, ocena = q.kat + 0.02f * q.dl, luz = TYPY[s.typ].luz });
        }

        /// <summary>Kąt [rad] między promieniem a najbliższym mu punktem pudła, odległość i ten punkt</summary>
        static (float kat, float dl, Vector3 punkt) DoPudla(Vector3 o, Vector3 k, Bounds b, Matrix4x4 poza)
        {
            var odwr = poza.inverse;
            Vector3 p = odwr.MultiplyPoint3x4(o), w = odwr.MultiplyVector(k);
            float od = float.NegativeInfinity, doo = float.PositiveInfinity;
            for (int i = 0; i < 3; i++)
            {
                float a = (b.min[i] - p[i]) / w[i], c = (b.max[i] - p[i]) / w[i];
                od = Mathf.Max(od, Mathf.Min(a, c)); doo = Mathf.Min(doo, Mathf.Max(a, c));
            }
            if (doo >= Mathf.Max(od, 0)) { float t = od >= 0 ? od : doo; return (0, t, poza.MultiplyPoint3x4(p + w * t)); }
            (float kat, float dl, Vector3 punkt) naj = (9, float.PositiveInfinity, default);
            float s = Mathf.Sqrt(b.SqrDistance(p));
            for (int i = 0; i < 12; i++, s += ZASIEG / 12) // punkt promienia, najbliższy mu punkt pudła
            {
                var q = b.ClosestPoint(p + w * s); var d = q - p; float dl = d.magnitude, kat = dl < 0.05f ? 0 : Vector3.Angle(d, w) * Mathf.Deg2Rad;
                if (kat < naj.kat) naj = (kat, dl, poza.MultiplyPoint3x4(q));
            }
            return naj;
        }

        static bool Zasloniete(Vector3 o, Vector3 cel, float wglab)
        {
            var d = cel - o; float dl = d.magnitude;
            return dl >= 0.25f && Physics.Raycast(o, d / dl, dl - 0.12f - wglab, Skrzydla.PRZESZKODY);
        }
    }
}
