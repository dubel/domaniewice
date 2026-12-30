// Rzeczy, których nie ma w bake'u: auto, postacie, przedmioty, deski. Światło z sond, do tego wszystkie człony analityczne z Swiatlo.hlsl.
// Kolejka 2010 (Potok.WIATR): piksele zapisują własny ruch, więc TAA nie ciągnie za postacią smug.
Shader "Domaniewice/Ruchome"
{
    Properties
    {
        _Kolor ("Kolor (liniowy)", Vector) = (1,1,1,1)
        [NoScaleOffset] _Mapa ("Kolor", 2D) = "white" {}
        [NoScaleOffset] _MapaNormalna ("Normalne", 2D) = "bump" {}
        [NoScaleOffset] _MapaORM ("R zasłonięcie, G szorstkość, B metal", 2D) = "white" {}
        _Metal ("Metal", Float) = 0
        _Szorstkosc ("Szorstkość", Float) = 1
        _SilaNormalnej ("Siła normalnej", Float) = 1
        _Lakier ("Lakier bezbarwny na wierzchu", Float) = 0
        _Brud ("Błoto od dołu, kurz z góry", Float) = 0
        _Swiecenie ("Świecenie", Vector) = (0,0,0,0)
        _Zar ("Ile postaci już spłonęło (0..1)", Float) = 0
        _Trafienie ("Błysk trafienia", Float) = 0
        _Kruchosc ("Rozmiar płatów spalania [1/m]", Float) = 9
        _WDloni ("W dłoni: głębia tuż przed kamerą, więc nie wchodzi w ściany", Float) = 0
        _Os ("Oś części w układzie auta: brud układa się wzdłuż całego nadwozia", Vector) = (0,0,0,0)
        _Odbija ("Odbija własne otoczenie auta (Potok/Reflektory)", Float) = 0
        [HideInInspector] _Cull ("", Float) = 2
        [HideInInspector] _Zapis ("", Float) = 1
        [HideInInspector] _Zr ("", Float) = 1
        [HideInInspector] _Cel ("", Float) = 0
    }
    HLSLINCLUDE
    #pragma target 4.5
    #define RUCHOMY_OBIEKT
    #include "Swiatlo.hlsl"
    float _Klatka; float4x4 _PoprzedniVP;
    Texture2D _Mapa, _MapaNormalna, _MapaORM; SamplerState sampler_Mapa;
    cbuffer UnityPerMaterial
    {
        float4 _Kolor, _Swiecenie, _Os;
        float _Metal, _Szorstkosc, _SilaNormalnej, _Lakier, _Brud, _Zar, _Trafienie, _Kruchosc, _WDloni, _Odbija;
    };
    #pragma shader_feature_local _SKORA
    struct Wierzcholek
    {
        float3 poz : POSITION; float3 n : NORMAL; float2 uv : TEXCOORD0; float4 barwa : COLOR; // alfa: wypalone zasłonięcie
    #if defined(_SKORA)
        float3 byl : TEXCOORD4; // położenie po szkielecie w poprzedniej klatce
    #endif
    };
    float4 rzut(float3 poz) { return mul(unity_MatrixVP, float4(mul(unity_ObjectToWorld, float4(poz, 1.0)).xyz, 1.0)); }
    // Płonąca postać znika płatami; brzeg płata żarzy się
    float plat(float3 lokalnie) { return szum3(lokalnie * _Kruchosc) * 0.65 + szum3(lokalnie * _Kruchosc * 3.1 + 7.0) * 0.35; }

    // Otoczenie auta zdjęte z jego środka w sześć stron (Potok/Reflektory.cs); poprawka na to, że odbija blacha, a nie środek auta
    Texture2DArray<float4> _AutoOdbicie; float4 _AutoSrodek; float _AutoOdbicieWl; // w = wysokość środka nad gruntem
    float3 otoczenieAuta(float3 p, float3 r, float szorstkosc) // układ Unity
    {
        const float R = 6.0; float3 q = p - _AutoSrodek.xyz;
        float b = dot(q, r), t = -b + sqrt(max(b * b - dot(q, q) + R * R, 0.0));
        if (r.y < -0.02) t = min(t, max(-(q.y + _AutoSrodek.w) / r.y, 0.05));
        float3 d = q + r * t, m = abs(d), f, g = float3(0, 1, 0); float strona;
        if (m.x >= m.y && m.x >= m.z) { f = float3(sign(d.x), 0, 0); strona = d.x > 0.0 ? 0.0 : 1.0; }
        else if (m.y >= m.z) { f = float3(0, sign(d.y), 0); g = float3(0, 0, 1); strona = d.y > 0.0 ? 2.0 : 3.0; }
        else { f = float3(0, 0, sign(d.z)); strona = d.z > 0.0 ? 4.0 : 5.0; }
        float2 uv = float2(dot(d, cross(g, f)), dot(d, g)) / (dot(d, f) * 1.02) * 0.5 + 0.5;
        return _AutoOdbicie.SampleLevel(s_linear_clamp_sampler, float3(uv, strona), 9.0 * szorstkosc * (2.0 - szorstkosc)).rgb;
    }
    // Obce wnętrza (Fabula/FabulaZnaleziska.cs) leżą pod ziemią, poza siatką sond. Jedyne światło to okno w ścianie z = +2,1:
    // jasność nieba bierze się z sondy na dworze, więc zmierzch przychodzi tam razem z dworem
    static const float3 POKOJ_OKNO = float3(2.3, 1.5, -7.30);
    float3 zaOknem() { return swiatloSond(float3(-6.0, 2.5, -4.0), float3(0, 1, 0)); }
    float3 swiatloPokoju(float3 p, float3 n)
    {
        float3 q = float3(p.x, p.y + (p.y < -65.0 ? 70.0 : 60.0), p.z), e = zaOknem(), suma = 0.0;
        for (int i = 0; i < 4; ++i) // cztery części szyby: bliska ściana nie dostaje jednego jasnego punktu
        {
            float3 d = POKOJ_OKNO + float3((i & 1) ? 0.3 : -0.3, (i & 2) ? 0.27 : -0.27, 0.0) - q; float r2 = dot(d, d); float3 l = d / sqrt(r2);
            suma += e * (0.33 * 0.32 * max(dot(n, l) * 0.94 + 0.06, 0.0) * saturate(-l.z) / (r2 + 0.10));
        }
        return suma + e * (0.026 + 0.012 * saturate(-n.z + 0.3) + 0.010 * saturate(-n.y));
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
            Blend [_Zr] [_Cel], One OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma vertex w
            #pragma fragment f
            #pragma shader_feature_local_fragment _MAPA
            #pragma shader_feature_local_fragment _NORMALNA
            #pragma shader_feature_local_fragment _ORM
            #pragma shader_feature_local_fragment _SZKLO
            #pragma shader_feature_local_fragment _WYCINANA
            struct Piksel { float4 sv : SV_Position; float3 p : TEXCOORD0; float3 n : TEXCOORD1; float3 uvAo : TEXCOORD2; float3 lok : TEXCOORD3; float4 teraz : TEXCOORD4; float4 bylo : TEXCOORD5; };

            Piksel w(Wierzcholek v)
            {
                Piksel o;
                float3 s = mul(unity_ObjectToWorld, float4(v.poz, 1.0)).xyz;
                o.sv = mul(unity_MatrixVP, float4(s, 1.0));
                if (_WDloni > 0.0) o.sv.z = 0.5 * (o.sv.z + o.sv.w); // głębia odwrócona: bliżej niż wszystko poza dwoma centymetrami przed okiem
                o.p = naThree(s); o.lok = v.poz; o.uvAo = float3(v.uv, v.barwa.a);
                o.n = naThree(mul((float3x3)unity_ObjectToWorld, v.n));
                float3 byl = v.poz;
            #if defined(_SKORA)
                if (unity_MotionVectorsParams.x > 0.0) byl = v.byl;
            #endif
                o.teraz = mul(_PoprzedniVP, float4(s, 1.0));
                o.bylo = unity_MotionVectorsParams.y == 0.0 ? o.teraz : mul(_PoprzedniVP, float4(mul(unity_MatrixPreviousM, float4(byl, 1.0)).xyz, 1.0));
                return o;
            }

        #if defined(_SZKLO)
            float4 f(Piksel i, bool przod : SV_IsFrontFace) : SV_Target
            {
        #else
            float4 f(Piksel i, bool przod : SV_IsFrontFace, out float4 ruch : SV_Target1) : SV_Target0
            {
                ruch = float4(min(i.teraz.w, i.bylo.w) > 0.05 ? 0.5 * (i.bylo.xy / i.bylo.w - i.teraz.xy / i.teraz.w) : 0.0, 0.0, 1.0);
        #endif
                float3 p = i.p, v = normalize(naThree(_WorldSpaceCameraPos) - p), nG = i.n / max(length(i.n), 1e-4);
                if (dot(nG, v) < 0.0 && !przod) nG = -nG;
                float zar = 0.0;
                [branch] if (_Zar > 0.0) { float q = plat(i.lok) - _Zar * 1.1; clip(q); zar = smoothstep(0.10, 0.0, q) + 0.25 * smoothstep(0.35, 0.0, q); }
                float3 n = nG; float2 uv = i.uvAo.xy;
                float4 k = _Kolor; float metal = _Metal, szorstkosc = _Szorstkosc, ao = i.uvAo.z;
            #if defined(_MAPA)
                k *= _Mapa.SampleBias(sampler_Mapa, uv, _MipBias);
            #endif
            #if defined(_WYCINANA)
                clip(k.a - 0.4);
            #endif
            #if defined(_ORM)
                float3 orm = _MapaORM.SampleBias(sampler_Mapa, uv, _MipBias).rgb; ao *= orm.r; szorstkosc *= orm.g; metal *= orm.b;
            #endif
            #if defined(_NORMALNA)
                float3 q0 = ddx(p), q1 = ddy(p), r = cross(q1, nG), s = cross(nG, q0); float2 s0 = ddx(uv), s1 = ddy(uv);
                float3 T = r * s0.x + s * s1.x, B = r * s0.y + s * s1.y; float skala = rsqrt(max(max(dot(T, T), dot(B, B)), 1e-20)) * (dot(cross(q0, q1), nG) < 0.0 ? -1.0 : 1.0);
                float3 m; m.xy = (_MapaNormalna.SampleBias(sampler_Mapa, uv, _MipBias).rg * 2.0 - 1.0) * _SilaNormalnej; m.z = sqrt(saturate(1.0 - dot(m.xy, m.xy)));
                n = (T * m.x + B * m.y) * skala + nG * m.z; n /= max(length(n), 1e-4);
            #endif
                float brud = 0.0, lakier = _Lakier;
                [branch] if (_Brud > 0.0)
                {
                    float3 l = i.lok + _Os.xyz; float sz = szum3(l * 7.0) * 0.5 + szum3(l * 23.0) * 0.3 + szum3(l * 71.0) * 0.2;
                    float dol = smoothstep(0.62, 0.12, l.y + 0.35 * (sz - 0.5)), prysk = smoothstep(0.66, 0.80, szum3(l * 420.0) * 0.7 + szum3(l * 170.0) * 0.3 + 0.28 * smoothstep(0.75, 0.2, l.y) - 0.12);
                    float gora = saturate(nG.y) * (0.05 + 0.08 * sz), smuga = smoothstep(0.55, 0.9, szum(float2((l.x + l.z) * 34.0, l.y * 2.2))) * saturate(1.0 - abs(nG.y)) * 0.035; // zacieki po deszczu
                    brud = saturate(dol * (0.30 + 0.75 * sz) + 0.40 * prysk * smoothstep(0.85, 0.25, l.y) + gora + smuga) * _Brud;
                }
                k.rgb = lerp(k.rgb, float3(0.105, 0.082, 0.060), brud); metal *= 1.0 - brud; szorstkosc = lerp(szorstkosc, 0.93, brud); lakier *= 1.0 - brud * brud; // cienki kurz przygasza bazę, a lakier pod nim dalej lśni

                // Odcięcie szorstkością tam, gdzie wypukłość jest mniejsza od piksela: inaczej lakier iskrzy
                float3 dn = max(abs(ddx(nG)), abs(ddy(nG))); szorstkosc = min(1.0, sqrt(szorstkosc * szorstkosc + min(0.18, dot(dn, dn) * 0.5)));
                Material_ mat; mat.barwa = k.rgb; mat.metal = metal; mat.szorstkosc = max(szorstkosc, 0.045); mat.ziarno = ziarnoPiksela(i.sv.xy, _Klatka); mat.cienLatarki = _WDloni > 0.0 ? 0.10 : 1.0;
                bool obce = p.y < -40.0;
                float3 irr = (obce ? swiatloPokoju(p, n) : swiatloSond(p + nG * 0.12, n) * przyciemnienieSieni(p)) * ao, rozproszone, polysk;
                if (_Odbija * _AutoOdbicieWl > 0.0) wlasneOdbicie = float4(otoczenieAuta(naThree(p), naThree(reflect(-v, n)), mat.szorstkosc), 1.0);
                oswietl(mat, p, n, v, irr, rozproszone, polysk);
                polysk *= lerp(1.0, saturate(ao * 1.6), 0.8);
                [branch] if (lakier > 0.0) // gładka warstwa na metalicznej bazie: odbija niebo i dom, a bazie zabiera tyle samo
                {
                    Material_ cc = mat; cc.barwa = 0.0; cc.metal = 0.0; cc.szorstkosc = 0.05; float3 zero, odbicie;
                    if (_Odbija * _AutoOdbicieWl > 0.0) wlasneOdbicie = float4(otoczenieAuta(naThree(p), naThree(reflect(-v, nG)), 0.0), 1.0);
                    oswietl(cc, p, nG, v, irr, zero, odbicie);
                    float fr = 0.04 + 0.96 * pow(1.0 - saturate(dot(nG, v)), 5.0);
                    rozproszone *= 1.0 - lakier * fr; polysk = polysk * (1.0 - lakier * fr) + lakier * odbicie * saturate(ao * 1.6);
                }
                float3 swieci = _Swiecenie.w > 0.0 ? _Swiecenie.rgb * zaOknem() : _Swiecenie.rgb; // w: szyba, za którą widać dwór
                [branch] if (_WDloni > 0.0) swieci *= 0.25 + 1.5 * smoothstep(0.35, 0.75, szum3(i.lok * float3(170.0, 26.0, 170.0)) * 0.6 + szum3(i.lok * 60.0) * 0.4) + 0.5 * pow(1.0 - saturate(dot(n, v)), 2.0); // rozżarzone słoje drewna
                polysk += swieci + zar * float3(5.0, 1.1, 0.12) * _Jaskrawosc + _Trafienie * float3(1.0, 0.75, 0.4) * _Jaskrawosc * pow(1.0 - saturate(dot(n, v)), 2.0);
            #if defined(_SZKLO)
                float alfa = saturate(k.a + 0.5 * brud);
                return float4(rozproszone * alfa + polysk, alfa);
            #else
                return float4(clamp(rozproszone + polysk, 0.0, 2000.0), 1.0); // jeden piksel bez wartości zaraża poświatę i ekspozycję
            #endif
            }
            ENDHLSL
        }
        Pass // mapa cieni latarki
        {
            Name "Cien"
            Tags { "LightMode" = "Cien" }
            Cull Off
            ColorMask 0
            HLSLPROGRAM
            #pragma vertex wc
            #pragma fragment fc
            struct PikselC { float4 sv : SV_Position; float3 lok : TEXCOORD0; };
            PikselC wc(Wierzcholek v) { PikselC o; o.sv = rzut(v.poz); o.lok = v.poz; return o; }
            void fc(PikselC i) { if (_Zar > 0.0) clip(plat(i.lok) - _Zar * 1.1); }
            ENDHLSL
        }
    }
}
