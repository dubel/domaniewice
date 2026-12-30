// Cień z nieba pod autem: wypalony obrazek mnoży to, co leży na ziemi
Shader "Domaniewice/CienPod"
{
    Properties { [NoScaleOffset] _Mapa ("Ile nieba widać", 2D) = "white" {} }
    SubShader
    {
        Tags { "RenderPipeline" = "Domaniewice" }
        Pass
        {
            Tags { "LightMode" = "Domaniewice" }
            Cull Off ZWrite Off Offset -2, -20
            Blend Zero SrcColor, Zero One
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex w
            #pragma fragment f
            #include "Wspolne.hlsl"
            Texture2D _Mapa; SamplerState sampler_Mapa;
            struct P { float4 sv : SV_Position; float2 uv : TEXCOORD0; };
            P w(float3 poz : POSITION, float2 uv : TEXCOORD0) { P o; o.sv = mul(unity_MatrixVP, float4(mul(unity_ObjectToWorld, float4(poz, 1.0)).xyz, 1.0)); o.uv = uv; return o; }
            float4 f(P i) : SV_Target
            {
                float2 b = min(i.uv, 1.0 - i.uv); float a = pow(_Mapa.Sample(sampler_Mapa, i.uv).r, 2.2); // potęga: sama widoczność nieba ginie na jasnym betonie i auto wygląda, jakby wisiało
                return float4(lerp(1.0, 0.04 + 0.96 * a, smoothstep(0.0, 0.06, min(b.x, b.y))).xxx, 1.0);
            }
            ENDHLSL
        }
    }
}
