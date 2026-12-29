// Relief: promień wzroku wchodzi pod powierzchnię i szuka miejsca, w którym trafia w mapę wysokości (parallax occlusion mapping).
// Sylwetka bryły zostaje gładka, przesuwa się tylko wzór na niej.
float _ReliefWl;

// Jaką część głębokości przeszedł promień (0 = trafił w wierzch). du: przesunięcie na mapie przy pełnej głębokości.
// wneka: ile światła dochodzi w to miejsce, bo dno szpary widzi mniej nieba niż jej otoczenie
float zaglebienie(Texture2D mapa, SamplerState s, float2 u, float2 du, float lod, int kroki, out float wneka)
{
    float krok = 1.0 / kroki, t = 0.0, nad = 1.0 - mapa.SampleLevel(s, u, lod).r, przed = nad; // nad: jak wysoko promień jest nad dnem
    [loop] for (int i = 0; i < kroki && nad > 0.0; ++i)
    {
        t += krok;
        przed = nad;
        nad = 1.0 - t - mapa.SampleLevel(s, u + du * t, lod).r;
    }
    if (nad < 0.0) t += krok * nad / (przed - nad); // przecięcie odcinka między dwoma ostatnimi krokami
    t = saturate(t);
    float2 dno = u + du * t;
    wneka = 1.0 - 1.3 * max(0.0, mapa.SampleLevel(s, dno, lod + 4.0).r - mapa.SampleLevel(s, dno, lod).r);
    return t;
}

// Cień, który relief rzuca sam na siebie. du: przesunięcie w stronę światła na pełną głębokość, t: zagłębienie miejsca
float cienReliefu(Texture2D mapa, SamplerState s, float2 dno, float2 du, float lod, float t, float ziarno)
{
    const int KROKI = 6;
    float zaslania = 0.0;
    [loop] for (int i = 0; i < KROKI; ++i)
    {
        float k = t * (i + ziarno) / KROKI; // promień wychodzi z dna ku wierzchowi
        zaslania = max(zaslania, mapa.SampleLevel(s, dno + du * k, lod).r - (1.0 - t + k));
    }
    return saturate(1.0 - 8.0 * zaslania);
}
