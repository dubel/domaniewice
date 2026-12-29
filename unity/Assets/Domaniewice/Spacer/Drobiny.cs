using System.Linq;
using UnityEngine;

namespace Domaniewice
{
    /// <summary>
    /// To, co lata w powietrzu: deszcz, pyłki i muszki na dworze, kurz w smugach słońca w izbach (port web/kurz.js i web/niebo.js). Ruch liczy Drobiny.shader.
    /// </summary>
    public class Drobiny
    {
        static readonly int CZAS = Shader.PropertyToID("_Czas"), BARWA = Shader.PropertyToID("_Barwa"), WIATR = Shader.PropertyToID("_Wiatr");
        readonly MeshRenderer kurz, pylki, deszcz;
        float czas;
        public bool Kurz => kurz.enabled;
        public bool Pylki => pylki.enabled;
        public bool Deszcz => deszcz.enabled;

        /// <summary>okna: otwory w ścianie zachodniej, przez które wpada słońce, układ Unity</summary>
        public Drobiny(Transform rodzic, Shader shader, Bounds[] okna)
        {
            var los = new System.Random(5);
            MeshRenderer R(string n, int ile, string odmiana, int kolejka) =>
                Efekty.Obiekt(rodzic, n, Efekty.Karty(Enumerable.Range(0, ile).Select(_ => (Vector3.zero, new Vector4((float)los.NextDouble(), (float)los.NextDouble(), (float)los.NextDouble(), (float)los.NextDouble()))).ToArray(), new Rect(-1, -1, 2, 2), Efekty.WSZEDZIE), shader, odmiana, kolejka);
            // Szyby mają kolejkę 3000: dwór jest za nimi, kurz w izbie przed nimi
            deszcz = R("deszcz", 9000, "_DESZCZ", 2950);
            pylki = R("pylki", 1400, "_PYLKI", 2951);
            kurz = R("kurz", 5000, "_KURZ", 3001);
            deszcz.sharedMaterial.SetFloat("_Zrodlo_", 5); // SrcAlpha
            deszcz.sharedMaterial.SetFloat("_Cel_", 10); // OneMinusSrcAlpha
            pylki.sharedMaterial.SetFloat("_Cel_", 10);
            // Trzy okna i drzwi na dwór
            var lo = okna.Select(b => new Vector4(0, b.min.y, -b.max.z)).Append(new Vector4(4.93f, -0.2f, 0)).ToArray();
            var hi = okna.Select(b => new Vector4(0, b.max.y, -b.min.z)).Append(new Vector4(5.72f, 1.5f, 0)).ToArray();
            kurz.sharedMaterial.SetVectorArray("_OtworMin", lo);
            kurz.sharedMaterial.SetVectorArray("_OtworMax", hi);
        }

        public void Ustaw(Swiatlo s)
        {
            bool slonce = s.slonce != Vector3.zero, pada = s.pogoda is "deszcz" or "burza";
            deszcz.enabled = pada;
            pylki.enabled = s.pora != "noc" && !pada && s.pogoda != "mgła";
            pylki.sharedMaterial.SetVector(BARWA, s.horyzont * (slonce ? 1.6f : 1));
            pylki.sharedMaterial.SetFloat(WIATR, slonce ? 0.7f : 1);
            kurz.enabled = slonce && Obraz.film > 0;
        }

        public void Krok(float dt)
        {
            czas = (czas + dt) % 3600;
            foreach (var x in new[] { kurz, pylki }) x.sharedMaterial.SetFloat(CZAS, czas);
            deszcz.sharedMaterial.SetFloat(CZAS, czas % 600);
        }
    }
}
