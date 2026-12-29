// Wychylenie roślin na wietrze: funkcja samego miejsca (układ three), wagi z Edytor/WagiWiatru.cs, siła i fazy ze Spacer/Wiatr.cs
#ifndef DOMANIEWICE_WIATR
#define DOMANIEWICE_WIATR

float4 _WiatrSila;                  // x teraz, y w poprzedniej klatce; 1 = zwykły dzień, 0 = bezruch
float4 _WiatrFaza, _WiatrFazaByla;  // x podmuchy, y pnie, z konary, w gałązki; mod 2π, więc mnożyć tylko przez liczby całkowite
static const float2 WIATR_KIERUNEK = float2(0.926, 0.379); // jak dryf pyłków w Drobiny.shader

// 0,3–1: grzbiety podmuchów co ok. 25 m idą przez podwórko i pole z wiatrem
float podmuch(float3 p, float4 f) { return 0.65 + 0.35 * sin(f.x - 0.25 * dot(p.xz, WIATR_KIERUNEK) + 0.6 * sin(0.21 * p.z)); }

float3 wychylenie(float3 p, float2 w, float s, float4 f)
{
    float g = podmuch(p, f), a = dot(p.xz, WIATR_KIERUNEK);
#if defined(_WIATR_TRAWA)
    // Źdźbło kładzie się tym mocniej, im wyżej; fala co ok. 4 m i drobne drżenie
    float2 bok = float2(-WIATR_KIERUNEK.y, WIATR_KIERUNEK.x);
    float lezy = min(s * g * (0.13 + 0.08 * sin(f.z - 1.5 * a + sin(1.1 * p.z)) + 0.035 * sin(f.w + 9.0 * p.x + 11.0 * p.z)), 0.85);
    float2 d = w.x * (lezy * WIATR_KIERUNEK + min(0.05 * s * g, 0.2) * sin(f.w - 7.0 * p.x + 8.0 * p.z) * bok);
    return float3(d.x, -0.5 * w.x * lezy * lezy, d.y);
#else
    float3 pien = float3(WIATR_KIERUNEK.x, 0.0, WIATR_KIERUNEK.y) * (0.045 * g + 0.030 * sin(f.y - 0.12 * a + 0.15 * p.y));
    float3 konary = 0.030 * g * float3(sin(f.z + dot(p, float3(0.9, 0.6, -0.7))), 0.6 * sin(f.z + dot(p, float3(-0.5, 0.4, 1.0)) + 2.0), sin(f.z + dot(p, float3(0.7, -0.5, 0.8)) + 4.0));
    float3 galazki = 0.024 * g * float3(sin(f.w + dot(p, float3(2.6, 1.9, 2.2))), 0.8 * sin(f.w + dot(p, float3(-1.8, 2.4, 2.0)) + 1.0), sin(f.w + dot(p, float3(2.1, -2.3, 1.7)) + 3.0))
        + 0.006 * g * float3(sin(2.0 * f.w + dot(p, float3(8.0, 5.0, -6.0))), sin(2.0 * f.w + dot(p, float3(-6.0, 7.0, 5.0)) + 2.0), 0.0);
    return s * (w.x * (pien + konary) + w.y * galazki);
#endif
}
#endif
