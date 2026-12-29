// Zacieki na tapecie: przyciemniają to, co pod spodem, same nie mają światła
Shader "Domaniewice/Plamy"
{
    Properties { [NoScaleOffset] _Mapa ("Kolor", 2D) = "white" {} }
    SubShader
    {
        Tags { "RenderPipeline" = "Domaniewice" "Queue" = "Transparent" }
        Pass
        {
            Tags { "LightMode" = "Domaniewice" }
            Cull Off ZWrite Off
            Blend Zero SrcColor, Zero One
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex w
            #pragma fragment f
            #include "Wspolne.hlsl"
            Texture2D _Mapa; SamplerState sampler_Mapa;
            cbuffer UnityPerMaterial { float4 _Mapa_TexelSize; };
            struct P { float4 sv : SV_Position; float2 uv : TEXCOORD0; };
            P w(float3 poz : POSITION, float2 uv : TEXCOORD0)
            {
                P o; o.sv = mul(unity_MatrixVP, float4(mul(unity_ObjectToWorld, float4(poz, 1.0)).xyz, 1.0)); o.uv = float2(uv.x, 1.0 - uv.y); return o;
            }
            float4 f(P i) : SV_Target { float4 c = _Mapa.Sample(sampler_Mapa, i.uv); return float4(lerp(1.0, min(c.rgb * 6.0, 1.0), c.a), 1.0); }
            ENDHLSL
        }
    }
}
