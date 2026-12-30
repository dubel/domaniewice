// Latarka w ręku: reflektor z mapą cieni i jedno światło odbite od miejsca, w które świeci. Dane daje Potok/Latarka.cs. Wszystko w układzie Unity.
#ifndef DOMANIEWICE_LATARKA
#define DOMANIEWICE_LATARKA
Texture2D<float> _LatarkaCien, _LatarkaMaska;
SamplerComparisonState s_linear_clamp_compare_sampler;
SamplerState latarka_linear_clamp_sampler;
float4x4 _LatarkaVP;
float3 _LatarkaMiejsce, _LatarkaKolor; // kolor × światłość w środku snopa, zero = zgaszona
float3 _OdbicieMiejsce, _OdbicieNormalna, _OdbicieKolor; float _OdbiciePromien2; int _OdbicieIzba;

// Szum do rozrzucania próbek (Jimenez), w każdej klatce inny, więc TAA robi z niego miękki brzeg
float ziarnoPiksela(float2 sv, float klatka) { return frac(52.9829189 * frac(dot(sv + 5.588238 * klatka, float2(0.06711056, 0.00583715)))); }

// Ile światłości snopa dochodzi do punktu: maska reflektora × cień z tylu próbek
float snop(float3 u, float ziarno, int probek)
{
    float4 q = mul(_LatarkaVP, float4(u, 1.0));
    if (q.w < 0.05 || any(abs(q.xy) >= q.w)) return 0.0;
    float2 uv = q.xy / q.w * 0.5 + 0.5; float z = q.z / q.w, widac = 0.0;
    float maska = _LatarkaMaska.SampleLevel(latarka_linear_clamp_sampler, uv, 0);
    [branch] if (maska < 0.001) return 0.0;
    for (int i = 0; i < probek; ++i) // spirala Vogla; promień rośnie, bo odbłyśnik ma kilka centymetrów
    {
        float r = sqrt((i + 0.5) / probek) * 2.2 / 1024.0, a = 2.3999632 * i + 6.2831853 * ziarno;
        widac += _LatarkaCien.SampleCmpLevelZero(s_linear_clamp_compare_sampler, uv + r * float2(cos(a), sin(a)), z);
    }
    return maska * widac / probek;
}

// Reflektory auta (Potok/Reflektory.cs): dwie lampy, wiązka mijania z odcięciem albo drogowa, jedna wspólna mapa cieni; z tyłu słabe czerwone światło bez cienia
Texture2D<float> _AutoCien;
float4x4 _AutoVP; float4 _AutoLampy[2], _AutoOsie[3]; // osie auta: prawo, góra, przód
float3 _AutoKolor, _AutoTyl, _AutoTylMiejsce; float _AutoDlugie;

float wiazka(float3 d) // d w osiach auta, znormalizowane
{
    if (d.z < 0.15) return 0.0;
    float2 a = d.xy / d.z;
    float ciecie = -0.012 + clamp(0.27 * a.x, 0.0, 0.055); // na poboczu, po prawej, odcięcie idzie w górę
    float mijania = smoothstep(ciecie + 0.020, ciecie - 0.018, a.y) * (exp(-a.x * a.x / 0.10 - (a.y + 0.03) * (a.y + 0.03) / 0.006) + 0.34 * exp(-a.x * a.x / 0.55 - a.y * a.y / 0.05)) + 0.006 * exp(-dot(a, a) / 0.5);
    float drogowe = 1.25 * exp(-a.x * a.x / 0.035 - a.y * a.y / 0.010) + 0.40 * exp(-a.x * a.x / 0.35 - a.y * a.y / 0.045);
    return mijania + _AutoDlugie * drogowe;
}

// Oświetlenie od obu lamp podzielone przez kwadrat odległości; dl: średni kierunek do lamp. Wszystko w układzie Unity
float reflektory(float3 u, float3 n, float ziarno, int probek, out float3 dl)
{
    float suma = 0.0; dl = 0.0;
    for (int i = 0; i < 2; ++i)
    {
        float3 d = u - _AutoLampy[i].xyz; float r2 = dot(d, d); d /= sqrt(r2 + 1e-6);
        float e = wiazka(float3(dot(d, _AutoOsie[0].xyz), dot(d, _AutoOsie[1].xyz), dot(d, _AutoOsie[2].xyz))) * (dot(n, n) > 0.0 ? max(-dot(n, d), 0.0) : 1.0) / (r2 + 0.05);
        suma += e; dl -= d * e;
    }
    [branch] if (suma < 1e-5) return 0.0;
    dl = normalize(dl);
    float4 q = mul(_AutoVP, float4(u, 1.0));
    if (q.w < 0.05 || any(abs(q.xy) >= q.w)) return 0.0;
    float2 uv = q.xy / q.w * 0.5 + 0.5; float z = q.z / q.w, widac = 0.0;
    for (int k = 0; k < probek; ++k)
    {
        float r = sqrt((k + 0.5) / probek) * 1.6 / 1024.0, a = 2.3999632 * k + 6.2831853 * ziarno;
        widac += _AutoCien.SampleCmpLevelZero(s_linear_clamp_compare_sampler, uv + r * float2(cos(a), 2.0 * sin(a)), z);
    }
    return suma * widac / probek;
}
#endif
