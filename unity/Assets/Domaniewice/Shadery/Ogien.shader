// Ogień w piecu (żar, płomienie, szczeliny między fajerkami) i płomień lampy naftowej (port web/ogien.js i web/lampki.js).
// Siatki robi Spacer/Ogien.cs; wierzchołki są w układzie three. Alfa celu to znacznik ruchu dla TAA.
Shader "Domaniewice/Ogien"
{
    Properties
    {
        [HideInInspector] _Zrodlo_ ("", Float) = 1
        [HideInInspector] _Cel_ ("", Float) = 1
        [HideInInspector] _CelA_ ("", Float) = 10
        [HideInInspector] _ZapisGlebi ("", Float) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline" = "Domaniewice" }
        Pass
        {
            Tags { "LightMode" = "Domaniewice" }
            Cull Off ZWrite [_ZapisGlebi]
            Blend [_Zrodlo_] [_Cel_], One [_CelA_]
            Offset -1, -4
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex w
            #pragma fragment f
            #pragma multi_compile_local _ZAR _PLOMIEN _FAJERKI _NAFTA
            #include "Wspolne.hlsl"
            float _Czas, _Moc, _Jasnosc, _Chwianie;
            float4 _Szczeliny; // promienie szczelin między kręgami [m]

            struct W { float3 poz : POSITION; float2 rog : TEXCOORD0; float4 dane : TEXCOORD1; };
            struct P { float4 sv : SV_Position; float3 a : TEXCOORD0; float3 b : TEXCOORD1; float c : TEXCOORD2; };
            float4 rzut(float3 p) { return mul(unity_MatrixVP, float4(naThree(p), 1.0)); }

            P w(W v)
            {
                P o = (P)0; float3 kamera = naThree(_WorldSpaceCameraPos), p = v.poz;
            #if defined(_ZAR) // dane.x: pionowa składowa normalnej
                o.a = p; o.c = v.dane.x;
            #elif defined(_FAJERKI) // rog: miejsce na płycie [m], dane.x: siła
                o.a = float3(v.rog.x, 0.0, v.rog.y); p += o.a; o.b = kamera - p; o.c = v.dane.x;
            #else // tafla obrócona do widza tylko wokół pionu; dane: faza, szerokość, wysokość
                float3 k = kamera - p; float2 b = normalize(float2(k.z, -k.x));
                o.a = float3(v.rog.x * 2.0, v.rog.y, v.dane.x);
              #if defined(_NAFTA)
                float wys = 1.0; o.c = lerp(0.55, 1.0, abs(b.x)); // z boku płaskiego knota płomień jest węższy
              #else
                float wys = 0.35 + 0.65 * _Moc;
              #endif
                p += float3(b.x, 0.0, b.y) * v.rog.x * v.dane.y + float3(0.0, v.rog.y * v.dane.z * wys, 0.0);
            #endif
                o.sv = rzut(p);
                return o;
            }

            float4 f(P i) : SV_Target
            {
            #if defined(_ZAR)
                float n = szum3(i.a * 95.0) * 0.6 + szum3(i.a * 210.0) * 0.4, tchnienie = szum3(float3(i.a.xz * 16.0, _Czas * 0.55));
                float g = smoothstep(0.30, 0.85, n + 0.55 * (tchnienie - 0.5) + 0.15 * i.c) * _Moc; // spękana skorupa popiołu nad żarem
                return float4(0.0006 + lerp(float3(0.75, 0.05, 0.004), float3(3.4, 0.95, 0.16), g) * g * _Jasnosc * 0.21, 1.0);
            #elif defined(_PLOMIEN)
                float vZ = i.a.z, t = _Czas * (1.0 + 0.25 * frac(vZ * 3.7)), y = i.a.y;
                float x = i.a.x + (szum3(float3(i.a.x * 1.2, y * 2.2 - t * 2.1, vZ)) - 0.5) * 1.5 * y; // języki wiją się ku górze
                float n = szum3(float3(x * 2.6, y * 3.0 - t * 3.1, vZ + t * 0.35)) * 0.65 + szum3(float3(x * 6.0, y * 6.5 - t * 5.2, vZ + 9.0)) * 0.35;
                float ksztalt = (1.0 - pow(abs(x), 1.6) * (1.0 + 2.2 * y)) * (1.0 - y);
                float a = smoothstep(0.30, 0.95, ksztalt * 0.95 + (n - 0.42) * 1.15) * smoothstep(0.0, 0.10, y) * smoothstep(1.0, 0.75, abs(i.a.x)) * _Moc;
                float3 c = lerp(float3(0.95, 0.10, 0.006), float3(3.2, 1.30, 0.22), smoothstep(0.10, 0.75, a)) * a;
                return float4(c * _Jasnosc * 0.24, min(1.0, a * 3.0));
            #elif defined(_FAJERKI)
                float r = length(i.a.xz), px = max(length(fwidth(i.a.xz)), 1e-5), swiatlo = 0.0, aureola = 0.0;
                float3 k = float3(i.a.xz / max(r, 1e-4) * 1.6, i.c * 9.0);
                for (int j = 0; j < 4; j++) // żar przesuwa się pod kręgami, każda szczelina świeci nierówno
                {
                    float d = abs(r - _Szczeliny[j]), n = szum3(k + float3(0.0, 0.0, _Czas * 0.7 + j * 3.0)), m = szum3(k * 2.7 + float3(_Czas * 1.9, j * 5.0, -_Czas * 1.3));
                    float z = (0.12 + 1.15 * smoothstep(0.28, 0.78, n * 0.6 + m * 0.4 + 0.06)) * (1.0 - 0.18 * j);
                    swiatlo += z * saturate((0.0016 - d) / px + 0.5) * min(1.0, 0.0032 / px);
                    aureola += z * exp(-d / 0.007);
                }
                float2 q = abs(i.a.xz) - float2(0.0030, 0.0115); // rowek na pogrzebacz
                swiatlo += 0.8 * saturate(0.5 - max(q.x, q.y) / px) * min(1.0, 0.006 / px);
                float skos = lerp(0.35, 1.0, normalize(i.b).y); // pod małym kątem widać ściankę kręgu, a nie żar
                float3 c = lerp(float3(1.0, 0.09, 0.006), float3(3.0, 0.85, 0.12), saturate(swiatlo)) * swiatlo * skos + float3(0.36, 0.030, 0.003) * aureola;
                float a = i.c * _Moc * smoothstep(0.0, 0.012, _Szczeliny.w + 0.03 - r);
                return float4(c * a * _Jasnosc, min(1.0, 2.0 * swiatlo * a));
            #else
                float y = i.a.y;
                float wys = (0.30 + 0.42 * _Moc) * (1.0 + 0.10 * (szum3(float3(_Czas * 1.3, 2.0, 5.0)) - 0.5) + _Chwianie * 0.55 * (szum3(float3(_Czas * 9.0, 7.0, 1.0)) - 0.5)); // wysokość oddycha, w podmuchu skacze
                float h = y / wys, x = (i.a.x + (szum3(float3(_Czas * 1.1, y * 1.5 - _Czas * 0.8, 3.0)) - 0.5) * (0.16 + 1.6 * _Chwianie) * h * h) / i.c; // czubek pływa, podstawa siedzi na knocie
                float brzeg = 0.62 * pow(saturate(h + 0.08), 0.16) * pow(saturate(1.0 - h), 0.42) * (1.0 + 0.16 * sin(h * 3.1)); // liść: szeroki dół, zaokrąglony wierzch
                brzeg *= 1.0 - 0.10 * szum3(float3(x * 3.0, _Czas * 2.0, h * 2.0));
                float w_ = smoothstep(brzeg, brzeg * 0.55 - 0.04, abs(x)) * step(h, 1.0) * smoothstep(0.0, 0.05, y);
                float zolty = smoothstep(0.10, 0.42, h) * (0.75 + 0.25 * smoothstep(1.0, 0.6, h)), srodek = 1.0 - smoothstep(0.0, 0.7, abs(x) / max(brzeg, 0.01));
                float3 c = lerp(float3(0.05, 0.10, 0.42) * (0.35 + 0.65 * (1.0 - srodek)), lerp(float3(2.4, 0.72, 0.07), float3(3.9, 1.75, 0.30), srodek * smoothstep(0.15, 0.6, h)), zolty);
                return float4(c * w_ * _Jasnosc * smoothstep(0.0, 0.25, _Moc), min(1.0, w_ * 2.0) * step(0.001, _Moc));
            #endif
            }
            ENDHLSL
        }
    }
}
