// To, co lata w powietrzu: kurz w smugach słońca, pyłki i muszki, deszcz, a także piorun (port web/kurz.js, web/niebo.js i web/burza.js).
// Siatki robi Spacer/Drobiny.cs i Spacer/Burza.cs; każda drobina to czworokąt, a jej miejsce liczy się tu z czterech liczb losowych.
// Alfa celu to znacznik ruchu dla TAA.
Shader "Domaniewice/Drobiny"
{
    Properties
    {
        [HideInInspector] _Zrodlo_ ("", Float) = 1
        [HideInInspector] _Cel_ ("", Float) = 1
    }
    SubShader
    {
        Tags { "RenderPipeline" = "Domaniewice" }
        Pass
        {
            Tags { "LightMode" = "Domaniewice" }
            Cull Off ZWrite Off
            Blend [_Zrodlo_] [_Cel_], Zero OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex w
            #pragma fragment f
            #pragma multi_compile_local _KURZ _PYLKI _DESZCZ _PIORUN
            #include "Wspolne.hlsl"
            #include "Latarka.hlsl"
            float4x4 glstate_matrix_projection;
            float2 _RozmiarK; // rysowana klatka [px]
            float _Czas, _Wiatr;
            float3 _Barwa, _Horyzont, _SlonceKierunek, _Slonce;
            float4 _OtworMin[4], _OtworMax[4]; // prostokąty okien i drzwi w osiach three, jeden wymiar zerowy
            static const float3 DOM_MIN = float3(-0.1, -1.0, -7.6), DOM_MAX = float3(7.3, 4.0, 0.05);

            struct W { float3 poz : POSITION; float2 rog : TEXCOORD0; float4 los : TEXCOORD1; };
            struct P { float4 sv : SV_Position; float2 rog : TEXCOORD0; float3 a : TEXCOORD1; };

            float3 modulo(float3 x, float3 y) { return x - y * floor(x / y); }
            float4 rzut(float3 p) { return mul(unity_MatrixVP, float4(naThree(p), 1.0)); }
            static const float4 POZA = float4(2.0, 2.0, 2.0, 1.0);
            // Kwadrat o boku px pikseli, jak gl_PointSize
            float4 punkt(float4 sv, float2 rog, float px) { sv.xy += rog * (clamp(px, 1.0, 5.0) + 1.0) / _RozmiarK * sv.w; return sv; }

            P w(W v)
            {
                P o; o.rog = v.rog; o.a = 0.0; o.sv = POZA;
                float3 kamera = naThree(_WorldSpaceCameraPos); float4 los = v.los;
            #if defined(_KURZ)
                const float3 LO = float3(0.2, -0.2, -7.2), ROZ = float3(7.0, 2.5, 7.0);
                float3 q = los.xyz * ROZ + float3(0.012, -0.004, 0.009) * _Czas * (los.w - 0.4);
                q += 0.05 * float3(sin(_Czas * 0.31 + los.w * 40.0), sin(_Czas * 0.23 + los.x * 50.0), cos(_Czas * 0.27 + los.y * 45.0));
                float3 p = LO + modulo(q, ROZ); float smuga = 0.0;
                // Drobina cofnięta wzdłuż kierunku słońca musi trafić w światło okna albo otwartych drzwi
                for (int i = 0; i < 4; i++)
                {
                    float3 lo = _OtworMin[i].xyz, hi = _OtworMax[i].xyz; bool front = hi.x - lo.x < 0.01;
                    float t = front ? (lo.x - p.x) / min(_SlonceKierunek.x, -1e-3) : (lo.z - p.z) / max(_SlonceKierunek.z, 1e-3);
                    float3 h = p + _SlonceKierunek * t, brzeg = min(h - lo, hi - h);
                    smuga = max(smuga, step(0.0, t) * smoothstep(0.0, 0.05, front ? min(brzeg.y, brzeg.z) : min(brzeg.x, brzeg.y)));
                }
                float4 sv = rzut(p); float d = sv.w, px = _RozmiarK.y * 0.0011 * (0.5 + los.w * los.w) / max(d, 0.1);
                // Mniejsze niż piksel: stały rozmiar i słabsza jasność; błysk przy obracaniu się drobiny
                o.a.x = smuga * smoothstep(0.25, 0.7, d) * smoothstep(5.0, 2.5, d) * min(1.0, px * px) * (0.35 + 0.65 * pow(0.5 + 0.5 * sin(_Czas * (0.6 + los.x) + los.y * 60.0), 3.0));
                if (o.a.x > 0.002) o.sv = punkt(sv, v.rog, px);
            #elif defined(_PYLKI)
                const float BOK = 14.0; float mucha = step(0.88, los.w); float3 p;
                if (mucha > 0.5) // rój: osiem punktów stałych w świecie, muszki krążą nerwowo wokół nich
                {
                    float r = floor(los.x * 8.0), t = _Czas * (1.1 + los.y * 1.6) + los.z * 60.0;
                    p = float3(-6.0 + 5.0 * r + 2.0 * sin(r * 5.1), 1.7 + 0.5 * sin(r * 2.3), lerp(-8.6, 5.0, step(4.0, fmod(r * 3.0, 8.0))) + sin(r * 7.7));
                    p += float3(sin(t * 1.3) + 0.4 * sin(t * 4.1), 0.6 * sin(t * 1.7 + 1.0) + 0.25 * sin(t * 5.3), cos(t * 1.1) + 0.4 * cos(t * 3.7)) * (0.2 + 0.35 * los.y);
                }
                else
                {
                    float3 q = los.xyz * BOK + float3(0.22, -0.02 - 0.03 * los.w, 0.09) * _Wiatr * _Czas * (0.6 + los.w) + 0.18 * float3(sin(_Czas * 0.7 + los.w * 40.0), sin(_Czas * 0.9 + los.x * 50.0), cos(_Czas * 0.6 + los.y * 45.0));
                    p = modulo(q - kamera, BOK) - BOK / 2.0 + kamera;
                }
                bool wDomu = all(p >= DOM_MIN) && all(p <= DOM_MAX);
                float4 sv = rzut(p); float d = sv.w, px = _RozmiarK.y * lerp(0.0016, 0.0022, mucha) * (0.6 + 0.8 * los.z) / max(d, 0.1);
                o.a.xy = float2((wDomu ? 0.0 : 1.0) * smoothstep(0.4, 1.0, d) * smoothstep(BOK / 2.0, 4.0, d * (1.0 - 0.5 * mucha)) * min(1.0, px * px) * lerp(0.55, 0.8, mucha), mucha);
                if (o.a.x > 0.004) o.sv = punkt(sv, v.rog, px);
            #elif defined(_DESZCZ)
                const float3 PUDLO = float3(16.0, 9.0, 16.0);
                float3 p = los.xyz * PUDLO; p.y -= _Czas * (7.5 + los.w * 1.5);
                p = modulo(p - kamera, PUDLO) - PUDLO * 0.5 + kamera;
                float d = length(p - kamera);
                bool dach = p.z < 0.25 && p.z > -7.6 && p.x > -0.35 && p.x < (p.z > -4.1 ? 7.5 : 5.2) && p.y < 4.2; // pod połaciami sucho
                float a = dach || d < 0.6 ? 0.0 : smoothstep(8.0, 4.0, d) * smoothstep(0.6, 2.0, d) * 0.26;
                // Kreska ma ok. piksela szerokości: rysuje się szersza, z miękkim brzegiem i odpowiednio słabsza, inaczej wychodzą schodki
                float pol = max(0.0008, d * 0.0005), miekka = max(pol, 2.4 * d / (abs(glstate_matrix_projection[1][1]) * _RozmiarK.y));
                o.a.x = a * min(1.0, 2.0 * pol / miekka);
                p += normalize(cross(p - kamera, float3(0, 1, 0))) * v.rog.x * miekka + float3(0.015, 0.26, 0.01) * (v.rog.y * 0.5 + 0.5);
                if (a > 0.0) o.sv = rzut(p);
                [branch] if (_LatarkaKolor.r > 0.0 && a > 0.0) { float3 u = naThree(p), l = _LatarkaMiejsce - u; o.a.y = snop(u, 0.0, 1) / (dot(l, l) + 0.05); }
                [branch] if (_AutoKolor.r > 0.0 && a > 0.0) { float3 u = naThree(p), kier; o.a.z = reflektory(u, 0.0, 0.0, 1, kier); }
            #else // piorun: kierunek od kamery, za wszystkim; rog.x w poprzek wstęgi, los.x jasność
                o.a.x = los.x;
                o.sv = rzut(kamera + v.poz * 200.0);
                o.sv.z = 0.0;
            #endif
                return o;
            }

            float4 f(P i) : SV_Target
            {
            #if defined(_KURZ)
                float a = i.a.x * smoothstep(0.5, 0.15, length(i.rog) * 0.5);
                return float4(_Slonce * 0.07 * a, min(1.0, 4.0 * a));
            #elif defined(_PYLKI)
                float a = i.a.x * smoothstep(0.5, 0.2, length(i.rog) * 0.5);
                return float4(_Barwa * lerp(1.0, 0.03, i.a.y) * a, a);
            #elif defined(_DESZCZ)
                return float4(_Horyzont * 1.25 + _LatarkaKolor * (0.12 * i.a.y) + _AutoKolor * (0.12 * i.a.z), i.a.x * (1.0 - abs(i.rog.x)));
            #else
                float x = abs(i.rog.x), rdzen = smoothstep(0.17, 0.09, x), luna = 0.05 * pow(1.0 - x, 3.0);
                return float4(_Barwa * i.a.x * (rdzen + luna), 0.9);
            #endif
            }
            ENDHLSL
        }
    }
}
