using UnityEngine;

namespace Domaniewice
{
    /// <summary>Pył, drzazgi, iskry i popiół: cztery układy cząstek na całą grę, w każdy strzela się seriami, więc nic nie powstaje w trakcie</summary>
    public class Czastki
    {
        readonly ParticleSystem pyl, drobne, iskry;
        public int Ile => pyl.particleCount + drobne.particleCount + iskry.particleCount;

        public Czastki(Transform rodzic, Material klab, Material drobina, Material iskra)
        {
            pyl = Uklad("Pył", klab, 500, 0.02f, 1.1f, true);
            drobne = Uklad("Drzazgi", drobina, 700, 1.0f, 0.25f, false);
            iskry = Uklad("Iskry", iskra, 900, -0.12f, 0.8f, false);
            var szum = iskry.noise; (szum.enabled, szum.strength, szum.frequency) = (true, 0.7f, 0.6f);

            ParticleSystem Uklad(string nazwa, Material m, int maks, float ciazenie, float tlumienie, bool rosnie)
            {
                var g = new GameObject(nazwa); g.transform.SetParent(rodzic, false);
                var p = g.AddComponent<ParticleSystem>();
                p.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
                var gl = p.main;
                (gl.playOnAwake, gl.loop, gl.maxParticles, gl.simulationSpace, gl.gravityModifier) = (false, false, maks, ParticleSystemSimulationSpace.World, ciazenie);
                var e = p.emission; e.enabled = false;
                var s = p.shape; s.enabled = false;
                var o = p.limitVelocityOverLifetime; (o.enabled, o.drag, o.limit) = (true, tlumienie, 100);
                var k = p.colorOverLifetime; k.enabled = true;
                var gr = new Gradient();
                gr.SetKeys(new[] { new GradientColorKey(Color.white, 0) }, new[] { new GradientAlphaKey(rosnie ? 0 : 1, 0), new GradientAlphaKey(1, 0.08f), new GradientAlphaKey(rosnie ? 0.45f : 1, 0.5f), new GradientAlphaKey(0, 1) });
                k.color = gr;
                if (rosnie) { var w = p.sizeOverLifetime; w.enabled = true; w.size = new ParticleSystem.MinMaxCurve(1, AnimationCurve.EaseInOut(0, 0.35f, 1, 1.6f)); }
                if (nazwa == "Drzazgi") { var c = p.collision; (c.enabled, c.type, c.mode, c.bounce, c.dampen, c.quality, c.collidesWith) = (true, ParticleSystemCollisionType.World, ParticleSystemCollisionMode.Collision3D, 0.25f, 0.5f, ParticleSystemCollisionQuality.Medium, Skrzydla.PRZESZKODY); }
                var r = g.GetComponent<ParticleSystemRenderer>();
                (r.sharedMaterial, r.shadowCastingMode, r.lightProbeUsage) = (m, UnityEngine.Rendering.ShadowCastingMode.Off, UnityEngine.Rendering.LightProbeUsage.Off);
                if (nazwa != "Pył") (r.renderMode, r.lengthScale, r.velocityScale) = (ParticleSystemRenderMode.Stretch, nazwa == "Iskry" ? 1 : 3.5f, nazwa == "Iskry" ? 0.022f : 0);
                p.Play();
                return p;
            }
        }

        static void Seria(ParticleSystem p, int ile, Vector3 skad, Vector3 rozrzut, Vector3 dokad, float rozmach, float rozmiarOd, float rozmiarDo, float zycieOd, float zycieDo, Color a, Color b)
        {
            var e = new ParticleSystem.EmitParams();
            for (int i = 0; i < ile; i++)
            {
                e.position = skad + Vector3.Scale(Random.insideUnitSphere, rozrzut);
                e.velocity = dokad * Random.Range(0.4f, 1.2f) + Random.insideUnitSphere * rozmach;
                e.startSize = Random.Range(rozmiarOd, rozmiarDo);
                e.startLifetime = Random.Range(zycieOd, zycieDo);
                e.startColor = Color.Lerp(a, b, Random.value);
                e.rotation = Random.Range(0f, 360);
                p.Emit(e, 1);
            }
        }

        static readonly Color KURZ = new(0.62f, 0.56f, 0.48f, 0.34f), KURZ2 = new(0.48f, 0.42f, 0.35f, 0.20f), DREWNO = new(0.62f, 0.47f, 0.32f, 1), DREWNO2 = new(0.36f, 0.25f, 0.16f, 1);

        /// <summary>Pył sypiący się ze szpar po uderzeniu w drzwi</summary>
        public void Pyl(Vector3 p, Vector3 obszar, Vector3 dokad, float ile) => Seria(pyl, (int)(12 * ile), p, obszar, dokad * 0.7f + Vector3.down * 0.12f, 0.25f, 0.14f, 0.42f, 1.2f, 3.2f, KURZ, KURZ2);
        public void Drzazgi(Vector3 p, Vector3 obszar, Vector3 dokad, float ile) => Seria(drobne, (int)(14 * ile), p, obszar, dokad * 3.2f + Vector3.up * 1.2f, 1.5f, 0.006f, 0.020f, 1.0f, 2.6f, DREWNO, DREWNO2);
        public void Szklo(Vector3 p, Vector3 obszar, Vector3 dokad) => Seria(drobne, 60, p, obszar, dokad * 2.6f + Vector3.up * 0.6f, 1.2f, 0.006f, 0.022f, 1.2f, 2.6f, new(0.9f, 0.95f, 0.95f, 0.8f), new(0.6f, 0.7f, 0.7f, 0.7f));
        public void Ziemia(Vector3 p, float ile) { Seria(drobne, (int)(26 * ile), p, new(0.7f, 0.1f, 0.7f), Vector3.up * 5, 2.4f, 0.012f, 0.05f, 1.2f, 2.8f, new(0.35f, 0.27f, 0.2f, 1), new(0.2f, 0.15f, 0.11f, 1)); Seria(pyl, (int)(10 * ile), p, new(0.8f, 0.1f, 0.8f), Vector3.up * 1.6f, 0.7f, 0.4f, 1.1f, 1.6f, 3.6f, KURZ2, KURZ2); }
        /// <summary>Uderzenie łopatą: ciemne strzępy i kurz z ubrania</summary>
        public void Cios(Vector3 p, Vector3 dokad) { Seria(drobne, 16, p, Vector3.one * 0.08f, dokad * 2.2f, 1.6f, 0.006f, 0.018f, 0.6f, 1.6f, new(0.24f, 0.05f, 0.04f, 1), new(0.12f, 0.08f, 0.06f, 1)); Seria(pyl, 5, p, Vector3.one * 0.12f, dokad * 0.8f, 0.4f, 0.15f, 0.4f, 0.6f, 1.6f, KURZ, KURZ2); }
        public void Iskry(Vector3 p, Vector3 obszar, Vector3 dokad, int ile, float rozmiar = 1) => Seria(iskry, ile, p, obszar, dokad, 0.6f, 0.004f * rozmiar, 0.010f * rozmiar, 1.0f, 3.4f, new(1, 0.62f, 0.26f, 1), new(1, 0.44f, 0.12f, 1));
        public void Popiol(Vector3 p) { Seria(pyl, 10, p, new(0.3f, 0.8f, 0.3f), Vector3.up * 0.5f, 0.3f, 0.3f, 0.8f, 1.4f, 3, new(0.16f, 0.15f, 0.14f, 0.5f), new(0.1f, 0.1f, 0.1f, 0.4f)); }
        /// <summary>Para i dym spod maski; im gorzej, tym ciemniejszy</summary>
        public void Dym(Vector3 p, Vector3 v, float moc) => Seria(pyl, 1, p, Vector3.one * 0.08f, v + Vector3.up * 0.9f, 0.22f, 0.3f, 0.8f + 0.7f * moc, 1.4f, 3.6f, new(0.86f, 0.87f, 0.89f, 0.30f + 0.25f * moc), new(0.42f, 0.42f, 0.44f, 0.25f + 0.35f * moc));
        public void Zeruj() { foreach (var p in new[] { pyl, drobne, iskry }) p.Clear(); }
    }
}
