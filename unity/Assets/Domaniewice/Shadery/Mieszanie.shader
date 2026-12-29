// Stan światła = suma wariantów bake'u × wzmocnienie (port web/swiatlo.js). Liczy się tylko przy zmianie stanu.
Shader "Domaniewice/Mieszanie"
{
    SubShader
    {
        Tags { "RenderPipeline" = "Domaniewice" }
        Cull Off ZWrite Off ZTest Always
        HLSLINCLUDE
        #pragma target 4.5
        #pragma vertex w
        #pragma fragment f
        Texture2D _E0, _E1, _E2, _D0, _D1, _D2;
        SamplerState s_linear_clamp_sampler;
        float4 _G[3];
        struct P { float4 sv : SV_Position; float2 uv : TEXCOORD0; };
        P w(uint id : SV_VertexID)
        {
            P o; float2 q = float2((id << 1) & 2, id & 2);
            o.uv = q; o.sv = float4(q.x * 2.0 - 1.0, 1.0 - q.y * 2.0, 0.0, 1.0); return o;
        }
        ENDHLSL
        Pass
        {
            HLSLPROGRAM
            float4 f(P i) : SV_Target
            {
                int3 q = int3(i.sv.xy, 0);
                float3 s = _E0.Load(q).rgb * _G[0].rgb;
                if (_G[1].a > 0.0) s += _E1.Load(q).rgb * _G[1].rgb;
                if (_G[2].a > 0.0) s += _E2.Load(q).rgb * _G[2].rgb;
                // Losowe zaokrąglenie do kroku formatu 11-11-10: bez niego gładkie ściany dostają barwne pasy, a sprzętowe obcina w dół
                float3 r = frac(sin(float3(dot(i.sv.xy, float2(12.9898, 78.233)), dot(i.sv.xy, float2(39.346, 11.135)), dot(i.sv.xy, float2(73.156, 52.235)))) * 43758.5453);
                s = max(s, 1e-4);
                float3 krok = exp2(floor(log2(s)) - float3(6.0, 6.0, 5.0));
                return float4(floor(s / krok + r) * krok, 1.0);
            }
            ENDHLSL
        }
        Pass
        {
            HLSLPROGRAM
            // Kierunek i człon półlambertowski ważone jasnością: dokładnie to, co dałby jeden bake z wszystkimi światłami
            float4 f(P i) : SV_Target
            {
                const float3 L = float3(0.2126, 0.7152, 0.0722);
                int3 q = int3(i.sv.xy, 0);
                float k = dot(_E0.Load(q).rgb * _G[0].rgb, L) + 1e-9, w = k;
                float4 s = k * _D0.SampleLevel(s_linear_clamp_sampler, i.uv, 0);
                if (_G[1].a > 0.0) { k = dot(_E1.Load(q).rgb * _G[1].rgb, L); w += k; s += k * _D1.SampleLevel(s_linear_clamp_sampler, i.uv, 0); }
                if (_G[2].a > 0.0) { k = dot(_E2.Load(q).rgb * _G[2].rgb, L); w += k; s += k * _D2.SampleLevel(s_linear_clamp_sampler, i.uv, 0); }
                return s / w;
            }
            ENDHLSL
        }
    }
}
