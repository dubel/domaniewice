// Cząstki fabuły (Fabula/Czastki.cs): pył, drzazgi, dym i popiół oświetlone tym, co w izbie; z _SWIECI iskry i żar
Shader "Domaniewice/Czastki"
{
    Properties { _Ostrosc ("0 kłąb, 1 drobina", Float) = 0 [HideInInspector] _Cel ("", Float) = 10 }
    SubShader
    {
        Tags { "RenderPipeline" = "Domaniewice" }
        Pass
        {
            Tags { "LightMode" = "Domaniewice" }
            Cull Off
            ZWrite Off
            Blend One [_Cel], One OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex w
            #pragma fragment f
            #pragma shader_feature_local _SWIECI
            #include "Swiatlo.hlsl"
            float _Ostrosc;
            struct Wierzcholek { float3 poz : POSITION; float4 barwa : COLOR; float2 uv : TEXCOORD0; };
            struct Piksel { float4 sv : SV_Position; float4 k : TEXCOORD0; float3 uv : TEXCOORD1; };
            Piksel w(Wierzcholek i)
            {
                Piksel o; float3 s = mul(unity_ObjectToWorld, float4(i.poz, 1.0)).xyz, p = naThree(s);
                o.sv = mul(unity_MatrixVP, float4(s, 1.0));
                o.uv = float3(i.uv, i.barwa.r * 37.0 + i.barwa.g * 91.0);
            #if defined(_SWIECI)
                o.k = float4(i.barwa.rgb * i.barwa.rgb * i.barwa.a * _Jaskrawosc * 14.0, 0.0);
            #else
                float3 v = normalize(naThree(_WorldSpaceCameraPos) - p), n = normalize(v + float3(0, 0.6, 0));
                uint nr = ktoraIzba(p, v);
                float3 e = dro(swiatloSond(p, n) * przyciemnienieSieni(p)) + swiatloOgnia(p, n) + swiatloNafty(p, n) + swiatloTelewizora(p, n) + swiatloPiekla(p, n, nr) + swiatloPunktu(p, n) + odbicieLatarki(p, n, nr);
                if (_LatarkaKolor.r > 0.0) { float3 dl = naThree(_LatarkaMiejsce) - p; e += _LatarkaKolor * (0.6 / (dot(dl, dl) + 0.05)) * snop(s, 0.5, 1); }
                [branch] if (_AutoKolor.r > 0.0) { float3 kier; e += _AutoKolor * (0.6 * reflektory(s, 0.0, 0.5, 1, kier)); }
                o.k = float4(i.barwa.rgb * i.barwa.rgb * e / PI, 1.0) * i.barwa.a;
            #endif
                return o;
            }
            float4 f(Piksel i) : SV_Target
            {
                float2 q = i.uv.xy * 2.0 - 1.0; float r = dot(q, q);
                float klab = saturate(1.0 - r) * smoothstep(0.15, 0.75, szum(i.uv.xy * 3.0 + i.uv.z) * 0.65 + szum(i.uv.xy * 7.0 + i.uv.z) * 0.35 + 0.25 * (1.0 - r));
                return i.k * lerp(klab, smoothstep(1.0, 0.4, r), _Ostrosc);
            }
            ENDHLSL
        }
    }
}
