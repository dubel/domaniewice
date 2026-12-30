// Wychylenie roślin na wietrze (układ three). Pień, konary, gałęzie i płaty pnączy to sprężyny ze Spacer/Wiatr.cs; które i jak mocno, mówi import (Edytor/WagiWiatru.cs)
#ifndef DOMANIEWICE_WIATR
#define DOMANIEWICE_WIATR

struct Sprezyna { float4 nasada; float4 koniec; }; // nasada: przesunięcie razem z rodzicem, w = siła wiatru w tym miejscu; koniec: wychylenie końca względem nasady
StructuredBuffer<Sprezyna> _WiatrSprezyny, _WiatrSprezynyByly;
float4 _WiatrFaza, _WiatrFazaByla;          // zegary drżenia: gałązki xy, liście zw; mod 2π, więc mnożyć tylko przez liczby całkowite
float4 _WiatrPodmuch, _WiatrPodmuchByl;     // przesunięcie pola podmuchów w okresach, z = siła
Texture2D<float> _WiatrPole;                // 64 m na okres, ten sam szum co w Wiatr.cs
SamplerState sampler_LinearRepeat;
static const float2 WIATR_KIERUNEK = float2(0.926, 0.379); // jak dryf pyłków w Drobiny.shader

// Drżenie z własną fazą i kierunkiem: dwie bliskie częstotliwości dudnią, więc nie widać powtórki
float3 drzenie(float faza, float2 zegary)
{
    float f = 6.2832 * faza;
    float3 os = float3(sin(5.0 * f), 0.7 * sin(7.0 * f + 1.0), sin(11.0 * f + 2.0));
    return os * (sin(zegary.x + f) + 0.7 * sin(zegary.y + 3.0 * f));
}

float3 wychylenie(float3 p, uint2 s, float4 d, StructuredBuffer<Sprezyna> sprezyny, float4 f, float4 pod)
{
#if defined(_WIATR_TRAWA)
    // Źdźbło kładzie się z podmuchem i drży tym szybciej, im mocniej wieje
    float h = s.y / 65535.0;
    float2 bok = float2(-WIATR_KIERUNEK.y, WIATR_KIERUNEK.x), m = float2(dot(p.xz, WIATR_KIERUNEK), dot(p.xz, bok)) / 64.0;
    float n = _WiatrPole.SampleLevel(sampler_LinearRepeat, m * float2(1.0, 0.6) - pod.xy, 0.0), u = pod.z * (0.2 + 1.6 * smoothstep(0.3, 0.75, n));
    float k = 6.2832 * d.y;
    float lezy = min(0.15 * u * u / (1.0 + 0.25 * u) + 0.03 * u * (sin(f.x + k) + 0.6 * sin(f.z + 3.0 * k)), 0.85);
    float2 o = h * (lezy * WIATR_KIERUNEK + min(0.03 * u, 0.1) * sin(f.y + 5.0 * k) * bok);
    return float3(o.x, -0.5 * h * lezy * abs(lezy), o.y);
#else
    Sprezyna q = sprezyny[s.x];
    float u = q.nasada.w, drga = u * u / (1.0 + 0.35 * u * u); // w ciszy między podmuchami liście prawie stoją
    return q.nasada.xyz + q.koniec.xyz * (s.y / 65535.0) + drga * (0.008 * d.x * drzenie(d.y, f.xy) + 0.007 * d.z * drzenie(d.w, f.zw));
#endif
}
#endif
