// Jeden kolor bez światła: świecące drobiazgi (żaróweczka w lodówce)
Shader "Domaniewice/Jednolity"
{
    Properties { _Kolor ("Kolor (liniowy, bez ekspozycji)", Vector) = (0,0,0,1) }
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
            cbuffer UnityPerMaterial { float4 _Kolor; };
            float4 w(float3 poz : POSITION) : SV_Position { return mul(unity_MatrixVP, float4(mul(unity_ObjectToWorld, float4(poz, 1.0)).xyz, 1.0)); }
            float4 f() : SV_Target { return float4(_Kolor.rgb, 1.0); }
            ENDHLSL
        }
    }
}
