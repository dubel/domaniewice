// Jedyny shader powierzchni: wypalone światło (lightmapa, wierzchołki albo sondy) + odbicia izb. Warianty wybiera Import z nazwy materiału.
Shader "Domaniewice/Powierzchnia"
{
    Properties
    {
        _Kolor ("Kolor (liniowy)", Vector) = (1,1,1,1)
        [NoScaleOffset] _Mapa ("Kolor", 2D) = "white" {}
        [NoScaleOffset] _MapaNormalna ("Normalne", 2D) = "bump" {}
        [NoScaleOffset] _MapaMR ("G szorstkość, B metal", 2D) = "white" {}
        [NoScaleOffset] _MapaDetalu ("Detal", 2D) = "gray" {}
        [NoScaleOffset] _MapaWysokosci ("Wysokość", 2D) = "white" {}
        _Relief ("Relief: głębokość w m, 1 = na kaflu detalu", Vector) = (0,0,0,0)
        _Metal ("Metal", Float) = 0
        _Szorstkosc ("Szorstkość", Float) = 1
        _SilaNormalnej ("Siła normalnej", Float) = 1
        _Prog ("Próg alfy", Float) = 0.5
        _Detal ("Detal: rozmiar u, v, jasność, normalna", Vector) = (1,1,0,0)
        _Orto ("Ortofoto: szerokość, wysokość w m", Vector) = (1,1,0,0)
        _Mokre ("Moknie", Float) = 0
        _Swiecenie ("Świecenie; w = numer lampy, z którą się zapala, albo -1: zawsze", Vector) = (0,0,0,0)
        _Krotka ("Zasłona krótka", Float) = 1
        _Srodek ("Skrzydło: środek w pozie z bake'u; komora: punkt przed otworem", Vector) = (0,0,0,0)
        _Udzial ("Skrzydło: ile światła sond dochodzi w ciemny kąt", Float) = 1
        _Poza ("Skrzydło: 0 jak w bake'u, 1 po drugiej stronie; wnęka: ile otwarte", Float) = 0
        [HideInInspector] _Cull ("", Float) = 2
        [HideInInspector] _Zapis ("", Float) = 1
        [HideInInspector] _Test ("", Float) = 4
        [HideInInspector] _Zr ("", Float) = 1
        [HideInInspector] _Cel ("", Float) = 0
    }
    HLSLINCLUDE
    #pragma target 4.5
    #include "Swiatlo.hlsl"
    float _Klatka;
    #include "Odmiany.hlsl"
    #include "Kineskop.hlsl"
    #include "Wiatr.hlsl"
    #include "Rozdarcie.hlsl"
    #pragma shader_feature_local_fragment _KINESKOP
    #pragma shader_feature_local _WIERZCHOLKI _SONDY _
    #pragma shader_feature_local _MAPA
    #pragma shader_feature_local_vertex _FIRANKA
    #pragma shader_feature_local _WIATR _WIATR_TRAWA _
    #if defined(_WIATR) || defined(_WIATR_TRAWA)
        #define ROSLINA
    #endif
    #pragma shader_feature_local_fragment _TNIJ
    #pragma shader_feature_local_fragment _PO_GLEBI
    #pragma shader_feature_local_fragment _ODM_KURZ _ODM_BIALE _ODM_PODL_KUCHNIA _ODM_PODL_POKOJ _ODM_SUFIT _ODM_TAP_KUCHNIA _ODM_TRZON _ODM_TAP_POKOJ _ODM_LISCIE _ODM_ZBOZE _ODM_LAS _ODM_ST_LISCIE _ODM_PNACZA _ODM_KORA _ODM_LAKA _ODM_ST_KEPY _ODM_TUJA _ODM_POLE _ODM_ST_CEGLA _
    Texture2D _Mapa, _MapaNormalna, _MapaMR, _MapaDetalu, _MapaWysokosci;
    SamplerState sampler_Mapa, sampler_MapaDetalu;
    cbuffer UnityPerMaterial
    {
        float4 _Kolor, _Detal, _Orto, _Swiecenie, _Mapa_TexelSize, _Srodek, _Relief;
        float _Metal, _Szorstkosc, _SilaNormalnej, _Prog, _Mokre, _Krotka, _Udzial, _Poza;
    };
    // glTF liczy v od góry obrazu, Unity od dołu
    #define UV(uv) float2((uv).x, 1.0 - (uv).y)

    struct Wierzcholek
    {
        float3 poz : POSITION;
        float2 uv : TEXCOORD0;
        float2 normalna : TEXCOORD2; // oktaedr
    #if defined(_WIERZCHOLKI)
        uint irr : TEXCOORD1; // numer w _Irradiancja: światło wszystkich wierzchołków leży w jednym buforze, więc zmiana pory dnia nie rusza siatek
    #else
        float2 uv1 : TEXCOORD1;
    #endif
    #if defined(ROSLINA)
        uint2 sprezyna : TEXCOORD3; // numer, waga · 65535
        float4 drzenie : TEXCOORD4;
    #endif
    };
    struct Piksel
    {
        precise float4 sv : SV_Position;
        float3 p : TEXCOORD0; // układ three
        float3 n : TEXCOORD1;
        float2 uv : TEXCOORD2;
    #if defined(_WIERZCHOLKI)
        float3 swiatlo : TEXCOORD3;
    #else
        float2 swiatlo : TEXCOORD3;
    #endif
    #if defined(ROSLINA)
        float2 ruch : TEXCOORD4; // o ile dalej niż nieruchomy punkt leży ten sam punkt w poprzednim obrazie, w uv
    #endif
    };
    #if defined(_WIERZCHOLKI)
    StructuredBuffer<uint> _Irradiancja; // RGB9E5
    #endif
    float _FirankiCzas; float3 _FirankiWiatr; // siła przy oknie W1, W2, W3
    float4x4 _PoprzedniVP;
    float3 polozenie(Wierzcholek w)
    {
        precise float3 poz = w.poz;
    #if defined(ROSLINA)
        precise float3 o = wychylenie(naThree(poz), w.sprezyna, w.drzenie, _WiatrSprezyny, _WiatrFaza, _WiatrPodmuch);
        poz += naThree(o);
    #endif
    #if defined(_WIATR_TRAWA)
        if (_RozdarcieWymiar.z > 0.0) poz.y -= 1.5 * smoothstep(0.30, 0.02, rozdarcie(poz.xz * float2(1.0, -1.0))); // trawa zapada się w pęknięcie
    #endif
    #if defined(_FIRANKA)
        // Port web/firanki.js: z wybiera okno, y mówi, jak daleko od karnisza
        float3 p = naThree(poz), d = 0.0;
        float sila = p.z > -2.8 ? _FirankiWiatr.z : p.z > -4.9 ? _FirankiWiatr.y : _FirankiWiatr.x, c = _FirankiCzas;
        float t = clamp((2.12 - p.y) / 1.3, 0.0, 1.25), zwis = t * sqrt(t) * _Krotka;
        float brzuch = 0.62 + 0.38 * sin(c * 0.9 + p.z * 1.7) * sin(c * 0.37 + 1.3), fala = 0.20 * sin(p.z * 7.0 - c * 2.3 + p.y * 2.6) + 0.10 * sin(p.z * 15.0 + c * 3.7 - p.y * 5.0);
        d.x = sila * zwis * max(brzuch + fala, -0.05);
        d.y = 0.9 * sila * sila * zwis * brzuch;
        d.z = sila * zwis * 0.12 * sin(c * 1.3 + p.y * 3.0);
        poz += naThree(d);
    #endif
        precise float3 swiat = mul(unity_ObjectToWorld, float4(poz, 1.0)).xyz;
        return swiat;
    }
    // precise: głębia z przejścia Glebia musi wyjść co do bitu taka sama jak w Kolor
    float4 rzut(float3 swiat) { precise float4 sv = mul(unity_MatrixVP, float4(swiat, 1.0)); return sv; }
    Piksel wierzcholki(Wierzcholek w)
    {
        Piksel o;
        float3 swiat = polozenie(w);
        o.sv = rzut(swiat);
        o.p = naThree(swiat);
        o.n = naThree(mul((float3x3)unity_ObjectToWorld, zOktaedru(w.normalna)));
        o.uv = w.uv;
    #if defined(_WIERZCHOLKI)
        o.swiatlo = zRGB9E5(_Irradiancja[w.irr]);
    #else
        o.swiatlo = w.uv1;
    #endif
    #if defined(ROSLINA)
        float3 byl = w.poz + naThree(wychylenie(naThree(w.poz), w.sprezyna, w.drzenie, _WiatrSprezynyByly, _WiatrFazaByla, _WiatrPodmuchByl));
        float4 a = mul(_PoprzedniVP, float4(byl, 1.0)), b = mul(_PoprzedniVP, float4(swiat, 1.0));
        o.ruch = min(a.w, b.w) > 0.05 ? 0.5 * (a.xy / a.w - b.xy / b.w) : 0.0;
    #endif
        return o;
    }
    ENDHLSL

    SubShader
    {
        Tags { "RenderPipeline" = "Domaniewice" }
        Pass
        {
            Name "Kolor"
            Tags { "LightMode" = "Domaniewice" }
            Cull [_Cull]
            ZWrite [_Zapis]
            ZTest [_Test]
            Blend [_Zr] [_Cel], One OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma vertex wierzcholki
            #pragma fragment piksel
            #pragma shader_feature_local_fragment _NORMALNA
            #pragma shader_feature_local_fragment _MR
            #pragma shader_feature_local_fragment _DWUSTRONNY
            #pragma shader_feature_local_fragment _DETAL_ZACHOD _DETAL_POLUDNIE _DETAL_POZIOM _
            #pragma shader_feature_local_fragment _BOKI
            #pragma shader_feature_local_fragment _RELIEF
            #pragma shader_feature_local_fragment _PRZEZROCZYSTY _SZKLO _
            // Skrzydło drzwi albo okna; wnętrze mebla wypalone przy otwartych drzwiczkach; komora lodówki, której bake nie zna
            #pragma shader_feature_local_fragment _RUCH _WNEKA _KOMORA _
        #if defined(_DETAL_ZACHOD)
            #define OS_U float3(0, 0, 1)
            #define OS_V float3(0, 1, 0)
            #define UV_D(p) float2(p.z, p.y)
        #elif defined(_DETAL_POLUDNIE)
            #define OS_U float3(1, 0, 0)
            #define OS_V float3(0, 1, 0)
            #define UV_D(p) float2(p.x, p.y)
        #elif defined(_DETAL_POZIOM)
            #define OS_U float3(1, 0, 0)
            #define OS_V float3(0, 0, -1)
            #define UV_D(p) float2(p.x, -p.z)
        #endif

            // Skrzydło obraca się w całości: wzór na nim i kierunek wypalonego światła liczą się w pozie z bake'u
        #if defined(_RUCH)
            float3 doPozy(float3 v) { return naThree(mul((float3x3)unity_WorldToObject, naThree(v))); }
            float3 zPozy(float3 v) { return naThree(mul((float3x3)unity_ObjectToWorld, naThree(v))); }
            float3 punktPozy(float3 p) { return naThree(mul(unity_WorldToObject, float4(naThree(p), 1.0)).xyz); }
            float3 punktSwiata(float3 p) { return naThree(mul(unity_ObjectToWorld, float4(naThree(p), 1.0)).xyz); }
        #else
            float3 doPozy(float3 v) { return v; }
            float3 zPozy(float3 v) { return v; }
            float3 punktPozy(float3 p) { return p; }
        #endif

        #if defined(_RELIEF) // pochodne sprzed przesunięcia: na krawędziach reliefu współrzędne skaczą i karta wzięłaby zły poziom mipmapy
            #include "Relief.hlsl"
            #define PROBKA(mapa, s, u, dx, dy) mapa.SampleGrad(s, u, dx, dy)
        #else
            #define PROBKA(mapa, s, u, dx, dy) mapa.SampleBias(s, u, _MipBias)
        #endif

        #if defined(ROSLINA)
            float4 piksel(Piksel i, bool przod : SV_IsFrontFace, out float4 ruch : SV_Target1) : SV_Target0
            {
                ruch = float4(i.ruch, 0.0, 1.0);
        #else
            float4 piksel(Piksel i, bool przod : SV_IsFrontFace) : SV_Target
            {
        #endif
                float3 p = i.p, kamera = naThree(_WorldSpaceCameraPos), v = normalize(kamera - p), nG = normalize(i.n);
            #if defined(_DWUSTRONNY)
              #if defined(_WIATR_TRAWA)
                if (!przod) nG.xz = -nG.xz; // źdźbła mają normalne uniesione ku niebu z obu stron
              #else
                if (!przod) nG = -nG;
              #endif
            #endif
                float4 k = _Kolor; float3 p0 = punktPozy(p);
            #if defined(_NORMALNA) || defined(_RELIEF)
                // Styczne z pochodnych, jak w three.js (siatki nie mają własnych): r i s to układ dwoisty do przesunięcia o piksel w prawo i w dół
                float2 s0 = ddx(i.uv), s1 = ddy(i.uv);
                float3 q0 = ddx(p), q1 = ddy(p), r = cross(q1, nG), s = cross(nG, q0);
            #endif
                float ziarno = ziarnoPiksela(i.sv.xy, _Klatka), cienLatarki = 1.0;
            #if defined(_RELIEF)
                float ostrosc = exp2(_MipBias), wneka = 1.0;
                float2 mx = ostrosc * s0 * float2(1.0, -1.0), my = ostrosc * s1 * float2(1.0, -1.0);
              #if defined(OS_U)
                float2 dx = ostrosc * UV_D(ddx(p0)) / _Detal.xy, dy = ostrosc * UV_D(ddy(p0)) / _Detal.xy;
              #endif
                // Widać go, dopóki głębokość zajmuje więcej niż piksel. Ścianki, na które zdjęcie pada bokiem, zostają gładkie
                float widac = _ReliefWl * smoothstep(1.5, 5.0, _Relief.x / max(length(q0), length(q1)));
              #if defined(_BOKI)
                widac *= step(0.5, abs(dot(doPozy(nG), cross(OS_U, OS_V))));
              #endif
                [branch] if (widac > 0.0)
                {
                    float nv = dot(v, nG);
                    float3 w = (nG * nv - v) * (_Relief.x * widac / max(nv, 0.25)), wPozy = doPozy(w); // przesunięcie po powierzchni przy pełnej głębokości
                    float2 duv = (s0 * dot(w, r) + s1 * dot(w, s)) / dot(q0, r), u = UV(i.uv), du = duv * float2(1.0, -1.0), gx = mx, gy = my, rozmiar;
                  #if defined(OS_U)
                    if (_Relief.y > 0.0) { u = UV_D(p0) / _Detal.xy; du = UV_D(wPozy) / _Detal.xy; gx = dx; gy = dy; }
                  #endif
                    _MapaWysokosci.GetDimensions(rozmiar.x, rozmiar.y);
                    float lod = max(0.0, 0.5 * log2(max(dot(gx * rozmiar, gx * rozmiar), dot(gy * rozmiar, gy * rozmiar))));
                    float t = zaglebienie(_MapaWysokosci, sampler_Mapa, u, du, lod, (int)lerp(20.0, 8.0, saturate(nv)), wneka);
                    [branch] if (_LatarkaKolor.r > 0.0)
                    {
                        float3 l = normalize(naThree(_LatarkaMiejsce) - p); float nl = dot(l, nG);
                        w = (l - nG * nl) * (_Relief.x * widac / max(nl, 0.15));
                        float2 dl = (s0 * dot(w, r) + s1 * dot(w, s)) / dot(q0, r) * float2(1.0, -1.0);
                      #if defined(OS_U)
                        if (_Relief.y > 0.0) dl = UV_D(doPozy(w)) / _Detal.xy;
                      #endif
                        cienLatarki = lerp(1.0, cienReliefu(_MapaWysokosci, sampler_Mapa, u + du * t, dl, lod, t, ziarno), widac);
                    }
                    i.uv += duv * t; p0 += wPozy * t; wneka = lerp(1.0, wneka, widac);
                }
            #endif
            #if defined(_MAPA)
              #if defined(_BOKI)
                // Ortofoto na ściankach bocznych głębokości dałoby smugi: współrzędna głębokości przesuwa odczyt po zdjęciu
                float3 nD = abs(normalize(cross(ddx(p0), ddy(p0)))), os = cross(OS_U, OS_V);
                float bok = 1.0 - step(0.5, dot(nD, abs(os))), pozioma = step(0.5, dot(nD, abs(OS_V))), gl = dot(p0, os);
                float2 kier = bok * float2((1.0 - pozioma) / _Orto.x, pozioma / _Orto.y), uvB = UV(i.uv + kier * gl);
                k *= _Mapa.SampleBias(sampler_Mapa, uvB, _MipBias);
              #else
                k *= PROBKA(_Mapa, sampler_Mapa, UV(i.uv), mx, my);
              #endif
            #endif
            #if defined(OS_U)
                float3 det = PROBKA(_MapaDetalu, sampler_MapaDetalu, UV_D(p0) / _Detal.xy, dx, dy).rgb * 2.0 - 1.0;
                k.rgb *= max(0.15, 1.0 + det.r * _Detal.z);
            #endif
                float kurz = 0.0;
                odmiana(k, kurz, p0, i.uv, _Mapa_TexelSize.zw, nG, kamera);
            #if defined(_TNIJ) && !defined(_PO_GLEBI)
                clip(k.a - _Prog);
            #endif
                float szorstkosc = _Szorstkosc, metal = _Metal;
            #if defined(_MR)
                float2 mr = PROBKA(_MapaMR, sampler_Mapa, UV(i.uv), mx, my).gb;
                szorstkosc *= mr.x; metal *= mr.y;
            #endif
                szorstkosc = lerp(szorstkosc, 0.95, 0.8 * kurz);
                if (_Mokre * _Mokrosc > 0.0) // mokre ciemnieje i zaczyna odbijać niebo; tylko to, na co pada z góry
                {
                    float gora = _Mokrosc * smoothstep(0.0, 0.8, nG.y);
                    k.rgb *= 1.0 - 0.45 * max(gora, 0.5 * _Mokrosc);
                    szorstkosc = lerp(szorstkosc, 0.28, gora);
                }
                float3 n = nG;
            #if defined(_NORMALNA)
                {
                    float3 t = r * s0.x + s * s1.x, bt = -r * s0.y - s * s1.y;
                    float det_ = max(dot(t, t), dot(bt, bt)), skala = det_ == 0.0 ? 0.0 : rsqrt(det_) * (dot(cross(q0, q1), nG) < 0.0 ? -1.0 : 1.0);
                  #if defined(_DWUSTRONNY)
                    if (!przod) skala = -skala; // three.js odwraca styczne na tylnej stronie
                  #endif
                    float2 m = (PROBKA(_MapaNormalna, sampler_Mapa, UV(i.uv), mx, my).rg * 2.0 - 1.0);
                    float mz = sqrt(saturate(1.0 - dot(m, m)));
                    m *= _SilaNormalnej;
                    n = normalize(t * (skala * m.x) + bt * (skala * m.y) + nG * mz);
                }
            #endif
            #if defined(OS_U)
                n = normalize(n - zPozy(OS_U * det.g + OS_V * det.b) * _Detal.w);
            #endif
                float3 dn = max(abs(ddx(nG)), abs(ddy(nG)));
                Material_ mat;
                mat.barwa = k.rgb; mat.metal = metal; mat.ziarno = ziarno; mat.cienLatarki = cienLatarki;
                mat.szorstkosc = min(max(szorstkosc, 0.045) + max(max(dn.x, dn.y), dn.z), 1.0);

            #if defined(_WIERZCHOLKI)
                float3 irr = i.swiatlo;
            #elif defined(_SONDY)
                float3 irr = swiatloSond(p, n);
            #else
                float3 irr = swiatloLightmapy(i.swiatlo, doPozy(n));
            #endif
            #if defined(_WNEKA)
                irr *= _Poza;
            #elif defined(_RUCH) || defined(_KOMORA)
                [branch] if (_Poza > 0.0) // przestawione skrzydło: światło z sond w nowym miejscu zamiast wypalonego w starym
                {
                    float3 nS = normalize(lerp(nG, n, 0.35)); // sześć kierunków sondy przesadza z reliefem
                  #if defined(_KOMORA)
                    float3 z = swiatloSond(_Srodek.xyz, nS) * lerp(1.0, 0.35, smoothstep(0.0, 0.5, _Srodek.x - 0.35 - p.x)); // światło wpada tylko przodem: im głębiej, tym ciemniej
                  #else
                    // Kilka punktów przed skrzydłem i najjaśniejszy z nich: sonda zagrzebana w murze lub piecu tylko przyciemnia
                    float3 z = 0.0, sr = punktSwiata(_Srodek.xyz);
                    for (int j = 0; j < 4; ++j) z = max(z, swiatloSond(sr + nG * (0.5 + 0.3 * j), nS));
                    z *= _Udzial;
                  #endif
                    irr = lerp(irr, lerp(z, luminancja(z), _DroOdbarwienie), smoothstep(0.0, 0.35, _Poza));
                }
            #endif
                irr *= przyciemnienieSieni(p);
            #if defined(_RELIEF)
                irr *= wneka;
            #endif
                float3 rozproszone, polysk;
                oswietl(mat, p, n, v, irr, rozproszone, polysk);
                if (_Swiecenie.w < 0.0 || _Swiecenie.w > 0.0 && _ZarowkaMoc[(int)_Swiecenie.w - 1].r > 0.0) polysk += _Swiecenie.rgb;
            #if defined(_KINESKOP)
                [branch] if (_TvStan.y + _TvObraz_.z > 0.0) return float4(rozproszone + polysk + kineskop(float2(i.uv.x, 1.0 - i.uv.y)), 0.94); // alfa = znacznik ruchu dla TAA
            #endif
            #if defined(_SZKLO)
                return float4(rozproszone * k.a + polysk, k.a); // odblask dodaje się w całości, krycie dotyczy tła
            #elif defined(_PRZEZROCZYSTY)
                return float4(rozproszone + polysk, k.a);
            #else
                return float4(rozproszone + polysk, 1.0);
            #endif
            }
            ENDHLSL
        }
        Pass // tylko karty z alfą (Import: Karty)
        {
            Name "Glebia"
            Tags { "LightMode" = "Glebia" }
            Cull [_Cull]
            ColorMask 0
            HLSLPROGRAM
            #pragma vertex glebiaW
            #pragma fragment glebiaP
            struct PikselG { precise float4 sv : SV_Position; float2 uv : TEXCOORD0; };
            PikselG glebiaW(Wierzcholek w) { PikselG o; o.sv = rzut(polozenie(w)); o.uv = w.uv; return o; }
            void glebiaP(PikselG i)
            {
                float a = _Kolor.a * _Mapa.SampleBias(sampler_Mapa, UV(i.uv), _MipBias).a;
                clip(a * krycie(i.uv, _Mapa_TexelSize.zw) - _Prog);
            }
            ENDHLSL
        }
        Pass // mapa cieni latarki
        {
            Name "Cien"
            Tags { "LightMode" = "Cien" }
            Cull [_Cull]
            ColorMask 0
            HLSLPROGRAM
            #pragma vertex cienW
            #pragma fragment cienP
            struct PikselC { float4 sv : SV_Position; float2 uv : TEXCOORD0; };
            PikselC cienW(Wierzcholek w) { PikselC o; o.sv = rzut(polozenie(w)); o.uv = w.uv; return o; }
            void cienP(PikselC i)
            {
            #if defined(_TNIJ)
                clip(_Kolor.a * _Mapa.Sample(sampler_Mapa, UV(i.uv)).a - _Prog);
            #endif
            }
            ENDHLSL
        }
    }
}
