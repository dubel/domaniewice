// Stare lustro w pokoju (port web/lustro.js); odbicie rysuje Potok/Lustro.cs
Shader "Domaniewice/Lustro"
{
    SubShader
    {
        Tags { "RenderPipeline" = "Domaniewice" }
        Pass
        {
            Tags { "LightMode" = "Domaniewice" }
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex w
            #pragma fragment f
            #include "Wspolne.hlsl"
            Texture2D _Odbicie; SamplerState s_linear_clamp_sampler;
            float3 _LustroSrodek, _LustroPrawo, _LustroGora; // układ Unity
            float2 _LustroPol, _LustroSkala; // połowa rozmiaru [m]; zajęta część bufora
            struct P { float4 sv : SV_Position; float2 uv : TEXCOORD0; };
            P w(float3 poz : POSITION)
            {
                P o; float3 s = mul(unity_ObjectToWorld, float4(poz, 1.0)).xyz, d = s - _LustroSrodek;
                o.uv = float2(dot(d, _LustroPrawo), dot(d, _LustroGora)) / _LustroPol * 0.5 + 0.5;
                o.sv = mul(unity_MatrixVP, float4(s, 1.0));
                return o;
            }
            float3 obraz(float2 p) { return _Odbicie.SampleLevel(s_linear_clamp_sampler, float2(1.0 - p.x, p.y) * _LustroSkala, 0).rgb; } // kamera zza tafli ma prawo i lewo zamienione
            float4 f(P i) : SV_Target
            {
                // Stare szkło: lekko faluje, po brzegach poczerniałe srebro, na całości kurz
                float2 m = i.uv * float2(0.45, 1.24), fala = float2(szum(m * 9.0), szum(m * 9.0 + 7.0)) - 0.5;
                float3 c = obraz(clamp(i.uv + fala * 0.004, 0.002, 0.998));
                float2 b = min(i.uv, 1.0 - i.uv) * float2(0.45, 1.24);
                float brzeg = min(b.x, b.y), plamy = szum(m * 60.0) * 0.6 + szum(m * 160.0) * 0.4;
                float czarne = smoothstep(0.012 + 0.030 * plamy, 0.0, brzeg) * 0.85 + 0.5 * smoothstep(0.80, 0.90, plamy) * smoothstep(0.10, 0.0, brzeg);
                float3 kurz = 0.35 * (obraz(float2(0.5, 0.35)) + obraz(float2(0.3, 0.7)));
                c = lerp(c * float3(0.80, 0.83, 0.77), kurz, 0.035 + 0.05 * szum(m * 5.0));
                return float4(c * (1.0 - min(czarne, 0.9)), 0.94); // alfa < 1: TAA cofa się wzdłuż tafli, a odbicie rusza się inaczej
            }
            ENDHLSL
        }
    }
}
