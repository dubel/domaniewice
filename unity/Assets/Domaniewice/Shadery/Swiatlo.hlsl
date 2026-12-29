// Wypalone światło: lightmapa z kierunkiem, światło wierzchołków, sondy i mapy odbić izb (port web/probes.js i web/izby.js)
#ifndef DOMANIEWICE_SWIATLO
#define DOMANIEWICE_SWIATLO
#include "Wspolne.hlsl"

SamplerState s_linear_clamp_sampler;
Texture2D _Lightmapa, _LightmapaKierunek, _Dfg;
TextureCubeArray _Odbicia; // 0 kuchnia, 1 pokój, 2 sień, 3 dwór
Texture3D _SondaPX, _SondaNX, _SondaPY, _SondaNY, _SondaPZ, _SondaNZ;
float3 _SondyPoczatek, _SondyZasieg, _SondyWymiar;
float3 _PudloLo, _PudloHi, _PudloSrodek; // dwór: pudło sond i punkt zdjęcia mapy
float4 _IzbaSrodek[3];
float4 _ZarowkaMoc[2]; // [W/sr], zero = zgaszona
float _DroGamma, _DroOdbarwienie, _Mokrosc;

static const float3 IZBA_LO[3] = { float3(0.18, 0.14, -2.92), float3(0.18, 0.14, -7.20), float3(4.60, 0.0, -2.72) };
static const float3 IZBA_HI[3] = { float3(4.42, 2.38, -0.18), float3(4.42, 2.38, -3.08), float3(7.30, 2.40, -0.08) };
static const float3 ZAROWKA[2] = { float3(2.3, 1.93, -1.45), float3(2.75, 1.92, -3.95) };
#define MAKS_LOD 5.0

// Izba, w której leży punkt widziany z v (szyba i ościeże należą do strony, z której się patrzy); 3 = dwór
uint ktoraIzba(float3 p, float3 v)
{
    p += 0.2 * v;
    if (p.x < 0.1 || p.x > 7.33 || p.z > -0.06 || p.z < -7.25 || p.y > 2.43 || p.y < -0.3) return 3;
    if (p.x > 4.55) return p.z > -2.75 ? 2 : 3;
    return p.z > -3.0 ? 0 : 1;
}

float3 swiatloSond(float3 p, float3 n)
{
    float3 t = saturate((p - _SondyPoczatek) / _SondyZasieg), uvw = (t * (_SondyWymiar - 1.0) + 0.5) / _SondyWymiar, n2 = n * n;
    float3 ex = n.x > 0.0 ? _SondaPX.SampleLevel(s_linear_clamp_sampler, uvw, 0).rgb : _SondaNX.SampleLevel(s_linear_clamp_sampler, uvw, 0).rgb;
    float3 ey = n.y > 0.0 ? _SondaPY.SampleLevel(s_linear_clamp_sampler, uvw, 0).rgb : _SondaNY.SampleLevel(s_linear_clamp_sampler, uvw, 0).rgb;
    float3 ez = n.z > 0.0 ? _SondaPZ.SampleLevel(s_linear_clamp_sampler, uvw, 0).rgb : _SondaNZ.SampleLevel(s_linear_clamp_sampler, uvw, 0).rgb;
    return n2.x * ex + n2.y * ey + n2.z * ez;
}

float3 swiatloLightmapy(float2 uv, float3 n)
{
    float4 k = _LightmapaKierunek.SampleLevel(s_linear_clamp_sampler, uv, 0);
    return _Lightmapa.SampleLevel(s_linear_clamp_sampler, uv, 0).rgb * ((dot(n, k.xyz * 2.0 - 1.0) * 0.5 + 0.5) / max(k.w, 0.05));
}

// Jak kamera z nagrań: rozjaśnione cienie (DRO) i balans bieli, na irradiancji
float3 dro(float3 e)
{
    float l = max(luminancja(e), 1e-4), ciemno = 1.0 - smoothstep(0.15, 1.6, l);
    return lerp(e, l, _DroOdbarwienie * ciemno) * pow(max(1.4 / l, 1.0), _DroGamma);
}

struct Material_
{
    float3 barwa; float metal; float szorstkosc;
};

float3 ggx(float3 l, float3 v, float3 n, float3 f0, float szorstkosc)
{
    float a = szorstkosc * szorstkosc, a2 = a * a;
    float3 h = normalize(l + v);
    float nl = saturate(dot(n, l)), nv = saturate(dot(n, v)), nh = saturate(dot(n, h)), vh = saturate(dot(v, h));
    float3 f = f0 + (1.0 - f0) * exp2((-5.55473 * vh - 6.98316) * vh);
    float g = 0.5 / max(nl * sqrt(a2 + (1.0 - a2) * nv * nv) + nv * sqrt(a2 + (1.0 - a2) * nl * nl), 1e-6);
    float d = nh * nh * (a2 - 1.0) + 1.0;
    return f * (g * a2 / (PI * d * d));
}

// p, n, v w układzie three; irr: irradiancja wypalona. rozproszone i polysk osobno, bo szyba tłumi tylko pierwsze
void oswietl(Material_ m, float3 p, float3 n, float3 v, float3 irr, out float3 rozproszone, out float3 polysk)
{
    float3 po = dro(irr);
    float2 dfg = _Dfg.SampleLevel(s_linear_clamp_sampler, float2(m.szorstkosc, saturate(dot(n, v))), 0).rg;
    float ess = dfg.x + dfg.y;
    const float3 F0 = 0.04;
    float3 fss = F0 * dfg.x + dfg.y, favg = F0 + (1.0 - F0) * 0.047619, wiel = fss * favg / (1.0 - (1.0 - ess) * favg) * (1.0 - ess);
    rozproszone = po * m.barwa * ((1.0 - m.metal) / PI) * (1.0 - fss - wiel);

    float3 r = normalize(lerp(reflect(-v, n), n, pow(m.szorstkosc, 4.0)));
    uint nr = ktoraIzba(p, v);
    float3 lo = nr == 3 ? _PudloLo : IZBA_LO[nr % 3], hi = nr == 3 ? _PudloHi : IZBA_HI[nr % 3], q = nr == 3 ? p : clamp(p, lo + 0.01, hi - 0.01);
    float3 dal = max((hi - q) / r, (lo - q) / r);
    float3 d = q + r * min(min(dal.x, dal.y), dal.z) - (nr == 3 ? _PudloSrodek : _IzbaSrodek[nr % 3].xyz);
    float3 blask = _Odbicia.SampleLevel(s_linear_clamp_sampler, float4(d, nr), MAKS_LOD * m.szorstkosc * (2.0 - m.szorstkosc)).rgb;
    float otoczenie = PI * luminancja(_Odbicia.SampleLevel(s_linear_clamp_sampler, float4(n, nr), MAKS_LOD).rgb);
    blask *= saturate(luminancja(irr) / max(otoczenie, 1e-4)); // okluzja: mapa zdjęta jest w otwartym miejscu
    polysk = blask * lerp(fss, m.barwa * dfg.x + dfg.y, m.metal);

    if (nr < 2 && _ZarowkaMoc[nr].r > 0.0) // odblask żarówki; w cieniu lightmapa jest ciemniejsza, niż dałaby sama żarówka
    {
        float3 z = ZAROWKA[nr] - p; float d2 = dot(z, z); float3 l = z / sqrt(d2);
        float3 e = _ZarowkaMoc[nr].rgb * max(dot(n, l), 0.0) / max(d2, 0.02);
        polysk += e * smoothstep(0.4, 0.9, luminancja(irr) / max(luminancja(e), 1e-6)) * ggx(l, v, n, lerp(F0, m.barwa, m.metal), m.szorstkosc);
    }
}
#endif
