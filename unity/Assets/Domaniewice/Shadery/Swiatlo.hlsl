// Wypalone światło: lightmapa z kierunkiem, światło wierzchołków, sondy i mapy odbić izb (port web/probes.js i web/izby.js)
#ifndef DOMANIEWICE_SWIATLO
#define DOMANIEWICE_SWIATLO
#include "Wspolne.hlsl"
#include "Latarka.hlsl"

SamplerState s_linear_clamp_sampler;
Texture2D _Lightmapa, _LightmapaKierunek, _Dfg;
TextureCubeArray _Odbicia; // 0 kuchnia, 1 pokój, 2 sień, 3 dwór
Texture3D _SondaPX, _SondaNX, _SondaPY, _SondaNY, _SondaPZ, _SondaNZ;
float3 _SondyPoczatek, _SondyZasieg, _SondyWymiar;
float3 _PudloLo, _PudloHi, _PudloSrodek; // dwór: pudło sond i punkt zdjęcia mapy
float4 _IzbaSrodek[3];
float4 _ZarowkaMoc[2]; // [W/sr], zero = zgaszona
float _DroGamma, _DroOdbarwienie, _Mokrosc;
float _ZamknietaSien; // 1 = zamknięte drzwi na dwór, w sieni ciemno
float3 _LodowkaKolor; float _LodowkaUchyl; // żaróweczka w lodówce: kolor × światłość; ile światła wypuszczają drzwiczki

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

float przyciemnienieSieni(float3 p)
{
    return 1.0 - 0.75 * _ZamknietaSien * step(4.6, p.x) * step(p.x, 7.32) * step(-2.74, p.z) * step(p.z, -0.06) * step(p.y, 2.4);
}

// Żaróweczka w lodówce świeci analitycznie, tylko w kuchni (port web/probes.js)
float3 swiatloLodowki(float3 p, float3 n)
{
    [branch] if (_LodowkaKolor.r <= 0.0 || p.x < 0.0 || p.x > 4.5 || p.y > 2.45 || abs(p.z + 1.565) > 1.415) return 0.0;
    const float3 Z = float3(0.675, 1.018, -2.59);
    float3 d = Z - p; float r2 = dot(d, d), wprost = max(dot(n, d / sqrt(r2 + 1e-6)), 0.0) / (r2 + 0.012);
    if (p.x < 0.772 && p.x > 0.32 && p.y > 0.208 && p.y < 1.378 && p.z > -2.878 && p.z < -2.302)
        return _LodowkaKolor * (p.y < 1.055 ? wprost + 1.6 : 0.5 + 0.5 * n.x); // białe wnętrze rozprasza światło; zamrażalnik ma tylko odbite
    if (p.x <= 0.70) return 0.0;
    // Do izby wychodzi otworem: promień musi przeciąć jego prostokąt, reszta to świecące białe wnętrze
    float2 q = lerp(Z.zy, p.zy, (0.768 - Z.x) / max(p.x - Z.x, 0.05)), w = min(q - float2(-2.845, 0.25), float2(-2.335, 1.06) - q);
    float3 o = float3(0.768, clamp(p.y, 0.35, 0.95), -2.59) - p; float o2 = dot(o, o); o /= sqrt(o2 + 1e-6);
    return _LodowkaKolor * _LodowkaUchyl * (wprost * smoothstep(-0.015, 0.03, min(w.x, w.y)) + 0.30 * max(0.25 - o.x, 0.0) * max(dot(n, o) + 0.1, 0.0) / (o2 + 0.12));
}

// Ogień w piecu, lampa naftowa i telewizor: człony analityczne (port web/probes.js), wszystko w układzie three
float3 _OgienKolor, _OgienLo, _OgienHi, _OgienFajerka, _NaftaKolor, _NaftaMiejsce, _TvKolor, _TvMiejsce, _TvKierunek;

float3 swiatloOgnia(float3 p, float3 n)
{
    [branch] if (_OgienKolor.r <= 0.0) return 0.0;
    if (all(p > _OgienLo - 0.012) && all(p < _OgienHi + 0.012)) return _OgienKolor * 0.2 * (1.15 - (p.y - _OgienLo.y) / (_OgienHi.y - _OgienLo.y));
    if (p.x <= 0.0 || p.x >= 4.45 || p.y >= 2.45 || abs(p.z + 1.565) >= 1.415) return 0.0; // tylko kuchnia: ściany zatrzymują
    float3 d = float3(0.5 * (_OgienLo.xy + _OgienHi.xy), _OgienHi.z) - p, g = _OgienFajerka - p;
    float r2 = dot(d, d), g2 = dot(g, g) + 1e-4; float3 l = d / sqrt(r2), h = g / sqrt(g2);
    // Otwór, szczeliny fajerek i 0,03: światło odbite w izbie (strumień otworu, 45 m² ścian, albedo 0,3)
    return _OgienKolor * (max(-l.z, 0.0) * max(dot(n, l), 0.0) / (r2 + 0.06) + 0.02 * max(-h.y, 0.0) * max(dot(n, h) + 0.15, 0.0) / (g2 + 0.01) + 0.03);
}

// 1 w cieniu rzuconym w dół przez poziomą krawędź prostokąta (x, z) na wysokości y: chlebak i lodówka pod lampą
float podBlatem(float3 zr, float3 p, float y, float4 r)
{
    if (p.y > y) return 0.0;
    float2 q = lerp(zr.xz, p.xz, (zr.y - y) / (zr.y - p.y)), d = min(q - r.xy, r.zw - q);
    return smoothstep(-0.02, 0.02, min(d.x, d.y));
}

float3 swiatloNafty(float3 p, float3 n)
{
    [branch] if (_NaftaKolor.r <= 0.0 || p.x <= 0.0 || p.x >= 4.5 || p.y >= 2.45 || abs(p.z + 1.565) >= 1.415) return 0.0;
    float3 d = _NaftaMiejsce - p; float r2 = dot(d, d); float3 l = d / sqrt(r2 + 1e-6);
    if (p.y >= _NaftaMiejsce.y - 0.045 && p.y <= _NaftaMiejsce.y + 0.15 && length(d.xz) <= 0.047) return 0.0; // klosz jest przezroczysty, więc sam się nie oświetla
    float cien = max(podBlatem(_NaftaMiejsce, p, 1.588, float4(0.32, -2.778, 0.56, -2.362)), podBlatem(_NaftaMiejsce, p, 1.395, float4(0.24, -2.882, 0.80, -2.298)));
    cien = max(cien, smoothstep(0.62, 0.78, l.y)); // zbiornik i palnik pod płomieniem
    return _NaftaKolor * (max(dot(n, l), 0.0) * (1.0 - cien) / (r2 + 0.02) + 0.10); // 0,10: światło odbite od ścian
}

float3 swiatloTelewizora(float3 p, float3 n)
{
    [branch] if (_TvKolor.g <= 0.0 || p.x <= 0.0 || p.x >= 4.5 || p.y >= 2.45 || p.z >= -2.95 || p.z <= -7.35) return 0.0;
    float3 d = _TvMiejsce - p; float r2 = dot(d, d); float3 l = d / sqrt(r2 + 1e-6); // ekran 37 × 29 cm = 0,09 m², dalej światło odbite od ścian
    return _TvKolor * (0.09 * max(dot(-l, _TvKierunek), 0.0) * max(dot(n, l), 0.0) / (r2 + 0.045) + 0.008 + 0.25 * smoothstep(0.30, 0.20, sqrt(r2)) * max(dot(n, l) + 0.3, 0.0));
}

// Blask rozdarcia na podwórku (Fabula/Rozdarcie.cs): na dworze z cieniem domu, do izb wpada oknami od zachodu i kładzie na ścianach ich kształt
float3 _PiekloKolor; float4 _PiekloMiejsce; // układ three; w = kwadrat promienia źródła
float3 swiatloPiekla(float3 p, float3 n, uint izba)
{
    [branch] if (_PiekloKolor.r <= 0.0) return 0.0;
    float3 d = _PiekloMiejsce.xyz - p; float r2 = dot(d, d); float3 l = d / sqrt(r2 + 1e-6);
    float widac = 1.0, tlo = 0.0;
    if (izba < 3)
    {
        float2 q = lerp(_PiekloMiejsce.zy, p.zy, saturate(_PiekloMiejsce.x / min(_PiekloMiejsce.x - p.x, -0.01)));
        float okno = 0.0;
        const float2 OKNA[3] = { float2(-6.43, -5.58), float2(-4.32, -3.44), float2(-2.21, -1.28) };
        for (int i = 0; i < 3; ++i) // szprosy: krzyż w środku okna
        {
            float s = 0.5 * (OKNA[i].x + OKNA[i].y); float2 b = min(q - float2(OKNA[i].x, 0.84), float2(OKNA[i].y, 1.98) - q);
            float rama = min(abs(q.x - s) - 0.035, abs(q.y - 1.56) - 0.03);
            okno = max(okno, smoothstep(-0.01, 0.05, min(min(b.x, b.y), rama)));
        }
        widac = izba == 2 ? 0.0 : okno; tlo = izba == 2 ? 0.004 : 0.03;
    }
    else if (p.x > -0.05 && p.z < 0.1 && p.z > -7.5 || p.x > 0.0) // za domem cień
    {
        float2 o = float2(p.x, p.z), s = _PiekloMiejsce.xz - o;
        float2 t0 = (float2(0.0, -7.4) - o) / s, t1 = (float2(7.4, 0.0) - o) / s, a = min(t0, t1), b = max(t0, t1);
        float od = max(a.x, a.y), doo = min(b.x, b.y);
        widac = 1.0 - smoothstep(0.0, 0.06, doo - max(od, 0.0)); tlo = 0.02;
    }
    float w = 1.0 / (r2 + _PiekloMiejsce.w);
    return _PiekloKolor * w * (max(dot(n, l) * 0.85 + 0.15, 0.0) * widac + tlo);
}

// Krzyż w dłoni i błyski (Fabula): małe światło bez cienia
float3 _PunktKolor; float4 _PunktMiejsce; // układ three; w = 1 / zasięg²
float3 swiatloPunktu(float3 p, float3 n)
{
    [branch] if (_PunktKolor.r <= 0.0) return 0.0;
    float3 d = _PunktMiejsce.xyz - p; float r2 = dot(d, d), okno = saturate(1.0 - r2 * r2 * _PunktMiejsce.w * _PunktMiejsce.w);
    return _PunktKolor * (okno * okno * max(dot(n, d / sqrt(r2 + 1e-6)) * 0.9 + 0.1, 0.0) / (r2 + 0.02));
}

struct Material_
{
    float3 barwa; float metal; float szorstkosc;
    float ziarno;  // szum piksela, do miękkiego cienia latarki
    float cienLatarki; // cień, który rzuca na siebie relief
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

// Światło odbite od plamy latarki: plama świeci jak mała matowa płytka, a w izbie dochodzi do niego to, co krąży między ścianami
float3 odbicieLatarki(float3 p, float3 n, uint izba)
{
    if (_OdbicieKolor.r <= 0.0 || (int)izba != _OdbicieIzba) return 0.0;
    float3 d = naThree(_OdbicieMiejsce) - p; float r2 = dot(d, d); float3 l = d / sqrt(r2 + 1e-6);
    return _OdbicieKolor * (max(dot(-l, naThree(_OdbicieNormalna)), 0.0) * max(dot(n, l) * 0.9 + 0.1, 0.0) / (r2 + _OdbiciePromien2) + (izba < 3 ? 0.03 : 0.0));
}

// Tylne lampy auta: czerwona poświata na betonie i trawie za zderzakiem
float3 swiatloTylu(float3 p, float3 n)
{
    [branch] if (_AutoTyl.r <= 0.0) return 0.0;
    float3 d = naThree(_AutoTylMiejsce) - p; float r2 = dot(d, d); float3 l = d / sqrt(r2 + 1e-6);
    return _AutoTyl * (max(dot(n, l) * 0.9 + 0.1, 0.0) * saturate(dot(l, naThree(_AutoOsie[2].xyz)) * 1.6 + 0.35) / (r2 + 0.15));
}

// Mrugająca latarnia przy podwórku: oprawa świeci w dół, w trybie fabularnym (Fabula/FabulaZnaleziska.cs)
float3 _LatarniaKolor, _LatarniaMiejsce;
float3 swiatloLatarni(float3 p, float3 n)
{
    [branch] if (_LatarniaKolor.r <= 0.0) return 0.0;
    float3 d = _LatarniaMiejsce - p; float r2 = dot(d, d); float3 l = d / sqrt(r2 + 1e-6);
    return _LatarniaKolor * (max(dot(n, l) * 0.92 + 0.08, 0.0) * smoothstep(0.02, 0.45, l.y) / (r2 + 0.5));
}

static float4 wlasneOdbicie = 0.0; // rgb: otoczenie odbite w lakierze auta, a: czy jest (Ruchome.shader)

// p, n, v w układzie three; irr: irradiancja wypalona. rozproszone i polysk osobno, bo szyba tłumi tylko pierwsze
void oswietl(Material_ m, float3 p, float3 n, float3 v, float3 irr, out float3 rozproszone, out float3 polysk)
{
    uint nr = ktoraIzba(p, v);
    float3 po = dro(irr) + swiatloLodowki(p, n) + swiatloOgnia(p, n) + swiatloNafty(p, n) + swiatloTelewizora(p, n) + odbicieLatarki(p, n, nr) + swiatloPiekla(p, n, nr) + swiatloPunktu(p, n) + swiatloTylu(p, n) + (nr == 3 ? swiatloLatarni(p, n) : 0.0), latarka = 0.0, dl = 0.0, auto_ = 0.0, da = 0.0;
    [branch] if (_LatarkaKolor.r > 0.0)
    {
        dl = naThree(_LatarkaMiejsce) - p; float r2 = dot(dl, dl); dl /= sqrt(r2 + 1e-6);
        float nl = dot(n, dl);
        if (nl > 0.0) latarka = _LatarkaKolor * (nl / (r2 + 0.01) * m.cienLatarki * snop(naThree(p + n * (0.004 + 0.003 * sqrt(r2))), m.ziarno, 4));
        po += latarka;
    }
    [branch] if (_AutoKolor.r > 0.0 && nr == 3)
    {
        auto_ = _AutoKolor * reflektory(naThree(p + n * 0.03), naThree(n), m.ziarno, 4, da); da = naThree(da);
        po += auto_;
    }
    float2 dfg = _Dfg.SampleLevel(s_linear_clamp_sampler, float2(m.szorstkosc, saturate(dot(n, v))), 0).rg;
    float ess = dfg.x + dfg.y;
    const float3 F0 = 0.04;
    float3 fss = F0 * dfg.x + dfg.y, favg = F0 + (1.0 - F0) * 0.047619, wiel = fss * favg / (1.0 - (1.0 - ess) * favg) * (1.0 - ess);
    rozproszone = po * m.barwa * ((1.0 - m.metal) / PI) * (1.0 - fss - wiel);

    float3 r = normalize(lerp(reflect(-v, n), n, pow(m.szorstkosc, 4.0)));
    float3 lo = nr == 3 ? _PudloLo : IZBA_LO[nr % 3], hi = nr == 3 ? _PudloHi : IZBA_HI[nr % 3], q = nr == 3 ? p : clamp(p, lo + 0.01, hi - 0.01);
    float3 dal = max((hi - q) / r, (lo - q) / r);
    float3 d = q + r * min(min(dal.x, dal.y), dal.z) - (nr == 3 ? _PudloSrodek : _IzbaSrodek[nr % 3].xyz);
    float3 blask = _Odbicia.SampleLevel(s_linear_clamp_sampler, float4(d, nr), MAKS_LOD * m.szorstkosc * (2.0 - m.szorstkosc)).rgb;
    float otoczenie = PI * luminancja(_Odbicia.SampleLevel(s_linear_clamp_sampler, float4(n, nr), MAKS_LOD).rgb);
    blask *= saturate(luminancja(irr) / max(otoczenie, 1e-4)); // okluzja: mapa zdjęta jest w otwartym miejscu
    if (wlasneOdbicie.a > 0.0) blask = wlasneOdbicie.rgb; // zdjęte przy samym aucie, więc bez poprawki na okluzję
    polysk = blask * lerp(fss, m.barwa * dfg.x + dfg.y, m.metal);

    if (latarka.r > 0.0) polysk += latarka * ggx(dl, v, n, lerp(F0, m.barwa, m.metal), m.szorstkosc);
    if (auto_.r > 0.0) polysk += auto_ * ggx(da, v, n, lerp(F0, m.barwa, m.metal), max(m.szorstkosc, 0.12));
    if (nr < 2 && _ZarowkaMoc[nr].r > 0.0) // odblask żarówki; w cieniu lightmapa jest ciemniejsza, niż dałaby sama żarówka
    {
        float3 z = ZAROWKA[nr] - p; float d2 = dot(z, z); float3 l = z / sqrt(d2);
        float3 e = _ZarowkaMoc[nr].rgb * max(dot(n, l), 0.0) / max(d2, 0.02);
        polysk += e * smoothstep(0.4, 0.9, luminancja(irr) / max(luminancja(e), 1e-6)) * ggx(l, v, n, lerp(F0, m.barwa, m.metal), m.szorstkosc);
    }
}
#endif
