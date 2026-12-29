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
#endif
