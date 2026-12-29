// Zmienność, której nie ma w powtarzalnej teksturze (port ODMIANY z web/materialy.js). p: położenie w układzie three, uv jak w glTF.
#ifndef DOMANIEWICE_ODMIANY
#define DOMANIEWICE_ODMIANY
#include "Wspolne.hlsl"

float odcinek(float2 p, float2 a, float2 b) { float2 u = p - a, v = b - a; return length(u - v * saturate(dot(u, v) / dot(v, v))); }

// Mipmapa uśrednia alfę cienkich gałązek poniżej progu i z daleka by znikały: krycie rośnie z poziomem mipmapy
float alfaZDaleka(float2 uv, float2 rozmiar, float k)
{
    float2 t = uv * rozmiar, a = ddx(t), b = ddy(t);
    return 1.0 + k * max(0.0, 0.5 * log2(max(dot(a, a), dot(b, b))) + _MipBias);
}

float krycie(float2 uv, float2 rozmiar)
{
#if defined(_ODM_LISCIE) || defined(_ODM_ST_LISCIE)
    return alfaZDaleka(uv, rozmiar, 0.24);
#elif defined(_ODM_ZBOZE) || defined(_ODM_ST_KEPY)
    return alfaZDaleka(uv, rozmiar, 0.14);
#elif defined(_ODM_LAS)
    return alfaZDaleka(uv, rozmiar, 0.15) * step(0.05, frac(uv.y * 2.0)); // góra kart jest pusta; bez cięcia mipmapy wnoszą tam dół drugiego pasa
#else
    return 1.0;
#endif
}

// n = brytów na kafel, tlo = barwa papieru bez wzoru, sila = jak mocno wzór blaknie
void tapeta(inout float3 c, float3 p, float2 uv, float n, float3 tlo, float sila)
{
    float2 s = float2(uv.x * n, p.y); float nr = floor(s.x), x = frac(s.x), w = p.x * 1.3 + p.z * 1.7, fw = fwidth(s.x);
    float duze = szum(float2(w * 0.55 + 3.0, s.y * 0.6)), srednie = szum(float2(w * 2.6, s.y * 2.1) + 11.0), drobne = szum(float2(w, s.y) * 13.0);
    c = lerp(c, tlo, sila * (0.45 + 0.75 * duze));
    c *= 0.94 + 0.12 * los(float2(nr, 7.0)) + 0.16 * (srednie - 0.5);
    float styk = min(x, 1.0 - x) / max(fw, 1e-4);
    c *= 1.0 - 0.30 * smoothstep(1.2, 0.0, styk) * (0.3 + 0.7 * srednie) * smoothstep(0.02, 0.004, fw);
    float zaciek = smoothstep(0.62, 0.95, szum(float2(w * 3.1, 2.0)) * 0.65 + szum(float2(w * 9.0, s.y * 0.7)) * 0.45) * smoothstep(1.1, 2.25, s.y + 0.5 * szum(float2(w * 6.0, 4.0)));
    float gora = smoothstep(2.0, 2.4, s.y) * (0.35 + 0.65 * srednie), dol = smoothstep(0.55, 0.0, s.y) * (0.3 + 0.7 * drobne);
    c *= lerp(1.0, float3(0.66, 0.54, 0.40), saturate(0.75 * zaciek + 0.35 * gora));
    c *= lerp(1.0, float3(0.62, 0.57, 0.52), 0.55 * dol + 0.20 * smoothstep(0.72, 0.9, drobne) * srednie);
}

// Podłoga: na przejściach farba wytarta, pod ścianami i meblami szary kurz. d = odległość od ścieżek w metrach
void podloga(inout float3 c, inout float kurz, float2 p, float d, float3 wytarte, float sila)
{
    float n = szum(p * 4.0), m = szum(p * float2(30.0, 34.0)), w = smoothstep(0.62, 0.12, d + 0.5 * (n - 0.5));
    c = lerp(c, wytarte * (0.55 + 0.9 * m), sila * w * (0.35 + 0.65 * m));
    kurz = (1.0 - w) * (0.35 + 0.65 * n) * 0.8;
    c = lerp(c, float3(0.15, 0.135, 0.115), 0.28 * kurz);
}

float3 laka(float3 c, float3 p)
{
    return dot(c, float3(0.3, 0.6, 0.1)) * float3(0.92, 1.12, 0.52) * lerp(float3(0.70, 0.78, 0.72), float3(1.35, 1.18, 1.05), 0.6 * szum(p.xz * 0.22) + 0.4 * szum(p.xz * 1.3));
}

// kurz: ile kurzu leży na powierzchni, matowi połysk
void odmiana(inout float4 k, inout float kurz, float3 p, float2 uv, float2 rozmiar, float3 n, float3 kamera)
{
    float3 c = k.rgb;
    k.a *= krycie(uv, rozmiar);
#if defined(_ODM_KURZ)
    kurz = smoothstep(0.6, 0.95, n.y) * (0.30 + 0.70 * szum(p.xz * 6.0)) * (0.75 + 0.25 * szum(p.xz * 70.0));
    c = lerp(c, float3(0.27, 0.245, 0.21), 0.34 * kurz);
    c *= 1.0 - 0.35 * smoothstep(0.28, 0.0, p.y + 0.12 * szum(p.xz * 9.0)) * (1.0 - smoothstep(0.3, 0.6, n.y));
#elif defined(_ODM_BIALE)
    float a = szum(float2(p.x + p.z, p.y) * 5.0), m = szum(float2(p.x * 1.3 - p.z, p.y * 0.5) * 38.0);
    float dol = smoothstep(0.45, 0.02, p.y + 0.25 * a), rece = smoothstep(0.30, 0.0, abs(p.y - 1.05)) * smoothstep(0.45, 0.8, a);
    c *= lerp(1.0, float3(0.60, 0.54, 0.46), saturate((0.65 * dol + 0.35 * rece) * (0.4 + 0.8 * m) + 0.12 * m));
#elif defined(_ODM_PODL_KUCHNIA)
    podloga(c, kurz, p.xz, min(odcinek(p.xz, float2(4.6, -1.5), float2(1.9, -1.9)), odcinek(p.xz, float2(1.9, -1.9), float2(1.86, -3.0))), float3(0.105, 0.082, 0.062), 0.55);
#elif defined(_ODM_PODL_POKOJ)
    podloga(c, kurz, p.xz, min(odcinek(p.xz, float2(1.86, -3.0), float2(1.9, -5.6)), odcinek(p.xz, float2(1.9, -4.4), float2(3.0, -5.4))), float3(0.150, 0.092, 0.060), 0.50);
#elif defined(_ODM_SUFIT)
    float a = szum(p.xz * 1.1 + 4.0) * 0.6 + szum(p.xz * 3.7) * 0.4, sadza = smoothstep(1.5, 0.2, distance(p.xz, float2(3.1, -2.4))) * step(-3.0, p.z);
    c *= lerp(1.0, float3(0.70, 0.60, 0.47), saturate(0.55 * smoothstep(0.52, 0.80, a) + 0.55 * sadza * (0.5 + 0.7 * a)));
#elif defined(_ODM_TAP_KUCHNIA)
    c *= float3(0.98, 1.13, 1.04);
    tapeta(c, p, uv, 3.0, float3(0.105, 0.185, 0.205), 0.42);
#elif defined(_ODM_TRZON)
    c *= lerp(1.0, float3(0.95, 1.16, 1.0), smoothstep(1.3, 2.0, c.b / max(c.r, 0.004)));
#elif defined(_ODM_TAP_POKOJ)
    tapeta(c, p, uv, 2.0, float3(0.555, 0.490, 0.275), 0.30);
#elif defined(_ODM_LISCIE)
    c *= 0.78 + 0.5 * szum(p.xz * 1.7 + p.y);
#elif defined(_ODM_ZBOZE)
    c *= lerp(float3(1.15, 1.02, 1.35), float3(1.55, 1.28, 1.65), szum(p.xz * 0.35));
#elif defined(_ODM_LAS)
    // samo krycie
#elif defined(_ODM_ST_LISCIE)
    c *= 0.8 + 0.45 * szum(p.xz * 1.3 + p.y);
#elif defined(_ODM_PNACZA)
    c *= lerp(float3(0.62, 0.60, 0.62), float3(1.55, 1.38, 1.22), szum(p.zy * 2.3 + p.x * 3.1) * 0.7 + szum(p.zy * 9.0 + 5.0) * 0.3);
#elif defined(_ODM_KORA)
    c *= lerp(float3(0.72, 0.74, 0.70), float3(1.25, 1.22, 1.18), szum(float2(p.x * 2.0 + p.z * 2.0, p.y * 0.8)));
#elif defined(_ODM_LAKA)
    c = laka(c, p);
#elif defined(_ODM_ST_KEPY)
    c = laka(c, p) * 0.82;
#elif defined(_ODM_TUJA)
    c *= 0.35 + 1.3 * szum(float2(p.x + p.z, p.y * 0.6) * 90.0);
#elif defined(_ODM_POLE)
    // Ozimina: rzędy z tekstury, koleiny opryskiwacza co 15 m, plamy wzrostu; pod ostrym kątem widać same źdźbła, nie ziemię
    float2 q = float2(p.x, -p.z); float3 v = normalize(kamera - p);
    float skos = 1.0 - smoothstep(0.03, 0.42, v.y);
    float plamy = 0.55 * szum(q * float2(0.045, 0.07)) + 0.30 * szum(q * float2(0.16, 0.24) + 3.0) + 0.15 * szum(q * float2(0.6, 1.1));
    float3 zdzblo = lerp(float3(0.080, 0.130, 0.052), float3(0.128, 0.182, 0.076), plamy);
    float m = q.y + 0.6 * sin(q.x * 0.03) - 13.4; m = abs(m - 15.0 * floor(m / 15.0) - 7.5);
    float s = fwidth(q.y) + 0.10, slad = (1.0 - smoothstep(0.16, 0.16 + s, abs(m - 0.9))) * min(1.0, 0.32 / s);
    c = lerp(c * (0.7 + 0.7 * plamy) * lerp(0.55, 1.0, smoothstep(12.0, 15.8, q.y)), zdzblo, 0.92 * skos * lerp(0.35, 1.0, smoothstep(11.0, 15.8, q.y)));
    c = lerp(c, float3(0.085, 0.075, 0.055), slad * lerp(0.8, 0.45, skos) * smoothstep(9.0, 11.0, q.y));
#elif defined(_ODM_ST_CEGLA)
    // Cegła stacji: sadza i zawilgocenia dużymi plamami, ciemniej przy ziemi i pod okapem
    float w = p.x + p.z, a = 0.6 * szum(float2(w * 0.35, p.y * 0.5)) + 0.4 * szum(float2(w * 1.9, p.y * 0.9) + 7.0);
    float smuga = smoothstep(0.45, 0.9, szum(float2(w * 2.6, p.y * 0.22) + 3.0)), dol = smoothstep(1.4, 0.2, p.y + 0.8 * a);
    c = lerp(c, dot(c, float3(0.3, 0.6, 0.1)), 0.22);
    c *= lerp(float3(1.24, 1.22, 1.20), float3(0.62, 0.61, 0.62), saturate(0.75 * smoothstep(0.42, 0.75, a) + 0.35 * smuga + 0.4 * dol));
#endif
    k.rgb = c;
}
#endif
