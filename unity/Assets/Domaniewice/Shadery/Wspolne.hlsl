// Wspólne dla shaderów sceny. Światło liczymy w układzie three.js i bakera (x wschód, y góra, −z północ), więc wzory są te same
// co w web/probes.js; Unity ma odwróconą oś z i to jedyna różnica: naThree().
#ifndef DOMANIEWICE_WSPOLNE
#define DOMANIEWICE_WSPOLNE
#define PI 3.14159265359

cbuffer UnityPerDraw
{
    float4x4 unity_ObjectToWorld;
    float4x4 unity_WorldToObject;
    float4 unity_LODFade;
    float4 unity_WorldTransformParams;
#if defined(RUCHOMY_OBIEKT)
    float4x4 unity_MatrixPreviousM;
    float4x4 unity_MatrixPreviousMI;
    float4 unity_MotionVectorsParams; // x: siatka ma poprzednie położenia, y: 0 = obiekt stoi
#endif
};
float4x4 unity_MatrixVP;
float3 _WorldSpaceCameraPos;
float _Jaskrawosc; // ile razy ciemniej niż w dzień: tyle przygasają rzeczy świecące same, bo oko przywykło do mroku
float _MipBias; // log2(skala renderu): TAA składa z mniejszej klatki pełną rozdzielczość

float3 naThree(float3 v) { return float3(v.xy, -v.z); }
float luminancja(float3 c) { return dot(c, float3(0.2126, 0.7152, 0.0722)); }

float3 zRGB9E5(uint v)
{
    return float3(v & 511, (v >> 9) & 511, (v >> 18) & 511) * exp2(float(v >> 27) - 24.0);
}

float3 zOktaedru(float2 e)
{
    float3 n = float3(e, 1.0 - abs(e.x) - abs(e.y));
    float t = saturate(-n.z);
    n.xy += n.xy >= 0.0 ? -t : t;
    return normalize(n);
}

// Szum wartości jak SZUM w web/materialy.js i web/niebo.js
float los(float2 p) { float3 q = frac(p.xyx * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
float szum(float2 p)
{
    float2 i = floor(p), f = frac(p); f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(los(i), los(i + float2(1, 0)), f.x), lerp(los(i + float2(0, 1)), los(i + float2(1, 1)), f.x), f.y);
}
// Trójwymiarowy, jak SZUM w web/ogien.js
float los3(float3 p) { p = frac(p * float3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return frac((p.x + p.y) * p.z); }
float szum3(float3 p)
{
    float3 i = floor(p), f = frac(p); f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(lerp(los3(i), los3(i + float3(1, 0, 0)), f.x), lerp(los3(i + float3(0, 1, 0)), los3(i + float3(1, 1, 0)), f.x), f.y),
        lerp(lerp(los3(i + float3(0, 0, 1)), los3(i + float3(1, 0, 1)), f.x), lerp(los3(i + float3(0, 1, 1)), los3(i + float3(1, 1, 1)), f.x), f.y), f.z);
}
#endif
