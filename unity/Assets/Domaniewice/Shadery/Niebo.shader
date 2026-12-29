// Kopuła nieba: ten sam rozkład jasności co w bakerze plus chmury, tarcza słońca i gwiazdy (port web/niebo.js)
Shader "Domaniewice/Niebo"
{
    SubShader
    {
        Tags { "RenderPipeline" = "Domaniewice" }
        Pass
        {
            Cull Off ZWrite Off ZTest LEqual
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex w
            #pragma fragment f
            #include "Wspolne.hlsl"
            float4x4 _KierunekNieba; // z NDC do kierunku w układzie Unity
            float3 _Zenit, _Horyzont, _SlonceKierunek, _Slonce, _Blysk, _BlyskKierunek;
            float _Chmury, _Gwiazdy, _NiebNoc, _Burza;
            struct P { float4 sv : SV_Position; float3 kier : TEXCOORD0; };
            P w(uint id : SV_VertexID)
            {
                P o; float2 q = float2((id << 1) & 2, id & 2) * 2.0 - 1.0;
                float4 k = mul(_KierunekNieba, float4(q, 0.5, 1.0));
                o.kier = naThree(k.xyz / k.w);
                o.sv = float4(q.x, -q.y, 0.0, 1.0); // cel jest teksturą: wiersz 0 to dół obrazu
                return o;
            }
            Texture2D _SzumChmur; SamplerState s_linear_clamp_sampler;
            float4 f(P i) : SV_Target
            {
                float3 d = normalize(i.kier);
                float y = max(d.y, 0.0), jasnosc = dot(_Horyzont, 0.3333);
                float3 c = lerp(_Horyzont, _Zenit, sqrt(y));
                float3 k = float3(d.x, y, d.z); k /= abs(k.x) + k.y + abs(k.z); // półkula na kwadrat (oktaedr obrócony o 45°)
                float a = _SzumChmur.SampleLevel(s_linear_clamp_sampler, float2(k.x + k.z, k.x - k.z) * 0.5 + 0.5, 0).r, g = smoothstep(0.52, 0.82, a) * smoothstep(0.02, 0.25, y), cosS = max(dot(d, _SlonceKierunek), 0.0);
                float3 oblok = jasnosc * 1.35 + _Slonce * 0.10 * (0.6 + pow(cosS, 4.0));
                c = lerp(lerp(c, oblok, g * 0.75 * (1.0 - 0.8 * _NiebNoc)), c * lerp(0.86 + 0.28 * a, 0.35 + 1.25 * smoothstep(0.25, 0.8, a), _Burza), _Chmury);
                if (_Blysk.g > 0.0) // chmury podświetlone od środka wokół wyładowania
                {
                    float b = max(dot(d, _BlyskKierunek), 0.0);
                    c += _Blysk * (0.10 + 0.5 * pow(b, 6.0) + 1.3 * pow(b, 40.0)) * (0.3 + 1.4 * a);
                }
                c += _Slonce * ((1.0 - _Chmury) * (pow(cosS, 900.0) * 6.0 + pow(cosS, 60.0) * 0.25 + pow(cosS, 6.0) * 0.05));
                if (_Gwiazdy > 0.0)
                {
                    float2 q = float2(atan2(d.z, d.x) * 90.0, asin(d.y) * 90.0), kr = floor(q);
                    float s = los(kr), r = length(frac(q) - 0.5 - 0.3 * (float2(los(kr + 9.0), los(kr + 17.0)) - 0.5));
                    c += _Gwiazdy * float3(0.9, 0.95, 1.0) * step(0.985, s) * smoothstep(0.16, 0.0, r) * (0.3 + 60.0 * (s - 0.985)) * smoothstep(0.03, 0.3, d.y);
                }
                return float4(c, 1.0);
            }
            ENDHLSL
        }
        Pass // szum chmur całej półkuli, raz na uruchomienie
        {
            Cull Off ZWrite Off ZTest Always
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex w
            #pragma fragment f
            #include "Wspolne.hlsl"
            struct P { float4 sv : SV_Position; float2 uv : TEXCOORD0; };
            P w(uint id : SV_VertexID) { P o; float2 q = float2((id << 1) & 2, id & 2); o.uv = q; o.sv = float4(q.x * 2.0 - 1.0, 1.0 - q.y * 2.0, 0.0, 1.0); return o; }
            float fbm(float2 p)
            {
                float s = 0.0, a = 0.5;
                for (int i = 0; i < 5; i++) { s += a * szum(p); p = float2(1.6 * p.x - 1.2 * p.y, 1.2 * p.x + 1.6 * p.y); a *= 0.5; }
                return s;
            }
            float4 f(P i) : SV_Target
            {
                float2 q = i.uv * 2.0 - 1.0; float3 k = float3((q.x + q.y) * 0.5, 0.0, (q.x - q.y) * 0.5); k.y = max(1.0 - abs(k.x) - abs(k.z), 0.0);
                k = normalize(k);
                return float4(fbm(k.xz / (k.y + 0.18) * 1.3 + 7.0), 0.0, 0.0, 1.0);
            }
            ENDHLSL
        }
    }
}
