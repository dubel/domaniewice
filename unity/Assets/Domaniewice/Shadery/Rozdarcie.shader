// Ognista czeluść pod podwórkiem (Fabula/Rozdarcie.cs). Dziura nie wycina gruntu: siatka leży tuż nad nim, a wnętrze liczy się promieniem w pikselu.
// Trzy odmiany: czeluść, wał wypchniętej ziemi (_WAL) i zasłona płomieni nad szczeliną (_PLOMIEN). Te same płomienie palą się na benzynie za progiem: _Ognisko to ich siła, a siatka leży wtedy w świecie.
Shader "Domaniewice/Rozdarcie"
{
    Properties
    {
        [NoScaleOffset] _Mapa ("Ziemia", 2D) = "gray" {}
        [HideInInspector] _Ognisko ("", Float) = 0
        [HideInInspector] _Zapis ("", Float) = 1
        [HideInInspector] _Zr ("", Float) = 1
        [HideInInspector] _Cel ("", Float) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline" = "Domaniewice" }
        Pass
        {
            Tags { "LightMode" = "Domaniewice" }
            Cull Off
            ZWrite [_Zapis]
            Blend [_Zr] [_Cel], One OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex w
            #pragma fragment f
            #pragma shader_feature_local _ _WAL _PLOMIEN
            #include "Swiatlo.hlsl"
            #include "Rozdarcie.hlsl"
            Texture2D _Mapa; SamplerState sampler_Mapa; float _Klatka, _Ognisko;
            #define CZAS _RozdarcieWymiar.w

            // POSITION: u wzdłuż, wysokość gruntu, v w poprzek (−1..1); wał: v ze znakiem strony, TEXCOORD0.x od brzegu na zewnątrz
            struct Wierzcholek { float3 poz : POSITION; float2 uv : TEXCOORD0; };
            struct Piksel { float4 sv : SV_Position; float3 p : TEXCOORD0; float2 uv : TEXCOORD1; };

            float3 wal(float u, float strona, float k, float grunt)
            {
                float b = brzeg(u), o = saturate(b / max(_RozdarcieWymiar.y, 0.01) * 1.6), s = strona * 7.0;
                float v = linia(u) + strona * (b - 0.05 + k * 0.85);
                float gora = smoothstep(0.0, 0.22, k) * smoothstep(1.0, 0.30, k) * (0.12 + 0.34 * szum1(u * 2.3 + s, 17.0) + 0.16 * szum1(u * 8.0 + s, 19.0) * (1.0 - k));
                return float3(zRozdarcia(float2(u, v)), grunt + 0.035 + o * gora - 0.16 * step(k, 0.001)).xzy;
            }

            Piksel w(Wierzcholek i)
            {
                Piksel o; float3 p;
            #if defined(_WAL)
                p = wal(i.poz.x, i.poz.z, i.uv.x, i.poz.y);
            #elif defined(_PLOMIEN)
                float faluje = 0.25 * i.uv.y * sin(i.poz.x * 2.1 + CZAS * 1.7);
                p = float3(zRozdarcia(float2(i.poz.x, linia(i.poz.x) + i.poz.z * brzeg(i.poz.x) + faluje)), i.poz.y + i.uv.y * (1.1 + 1.5 * _RozdarcieWymiar.z)).xzy;
                if (_Ognisko > 0.0) p = naThree(i.poz) + float3(0.3 * faluje, i.uv.y * (0.45 + 0.65 * _Ognisko), 0.2 * faluje);
            #else
                p = float3(zRozdarcia(float2(i.poz.x, linia(i.poz.x) + i.poz.z * (brzeg(i.poz.x) + 0.08))), i.poz.y + 0.03).xzy;
            #endif
                o.sv = mul(unity_MatrixVP, float4(naThree(p), 1.0));
                o.p = p; o.uv = float2(_Ognisko > 0.0 ? i.uv.x : i.poz.x, i.uv.y);
                return o;
            }

            // Krwista czerwień, w najgorętszych miejscach pomarańcz
            float3 zarzace(float t) { return float3(1.0, 0.13, 0.018) * t + float3(2.6, 1.05, 0.16) * pow(t, 4.0) ; }
            float3 lawa(float2 q)
            {
                float t = CZAS * 0.22; float2 znos = float2(szum(q * 1.1 + t), szum(q * 1.1 + float2(5.2, 1.3) - t));
                float a = szum(q * 1.6 + znos * 2.2 + t * 0.6) * 0.6 + szum(q * 4.3 - znos * 1.4 - t) * 0.4, skorupa = smoothstep(0.30, 0.62, a);
                return zarzace(0.10 + 1.15 * skorupa * skorupa) * (0.8 + 0.2 * sin(CZAS * 2.3 + q.x));
            }

            float sciana(float3 r, float gl) { return rozdarcie(r.xz) + 0.26 * (szum3(r * 3.3) - 0.45) * min(1.0, gl * 3.0) + gl * 0.10; }

            float4 f(Piksel i) : SV_Target
            {
                float moc = _Jaskrawosc * 9.0 * saturate(_RozdarcieWymiar.z * 3.0);
                float3 p = i.p, v = normalize(naThree(_WorldSpaceCameraPos) - p);
            #if defined(_PLOMIEN)
                float u = i.uv.x, h = i.uv.y, szer = saturate(brzeg(u) / max(_RozdarcieWymiar.y, 0.01) * 2.0);
                if (_Ognisko > 0.0) { szer = smoothstep(1.0, 0.45, abs(u)); moc = _Jaskrawosc * 9.0 * _Ognisko; u += p.z * 7.0; }
                float2 q = float2(u * 1.9, h * 1.5 - CZAS * 1.25);
                float n = szum(q + 0.6 * szum(q * 2.3 + CZAS * 0.4)) * 0.62 + szum(q * float2(3.1, 2.2) - float2(0.0, CZAS * 0.9)) * 0.38;
                float t = saturate(n * 1.5 - 0.42 - h * 0.85) * szer * smoothstep(0.0, 0.10, h);
                float blask = 0.05 * szer * pow(1.0 - h, 3.0);
                return float4((zarzace(t * 0.95) * t + float3(1.0, 0.12, 0.02) * blask) * moc * 0.55, 0.0);
            #elif defined(_WAL)
                float3 q0 = ddx(p), q1 = ddy(p), n = normalize(cross(q1, q0)); if (dot(n, v) < 0.0) n = -n;
                float3 k = _Mapa.SampleBias(sampler_Mapa, p.xz * 0.9 + p.y * 0.8, _MipBias).rgb;
                float gr = szum3(p * 17.0) * 0.6 + szum3(p * 43.0) * 0.4; n = normalize(n + 0.75 * (float3(szum3(p * 31.0), szum3(p * 31.0 + 5.0), szum3(p * 31.0 + 9.0)) - 0.5));
                Material_ mat; mat.barwa = k * float3(0.62, 0.50, 0.42) * (0.45 + 0.8 * gr); mat.metal = 0.0; mat.szorstkosc = 0.95; mat.ziarno = ziarnoPiksela(i.sv.xy, _Klatka); mat.cienLatarki = 1.0;
                float3 irr = swiatloSond(p + n * 0.1, n), rozproszone, polysk;
                oswietl(mat, p, n, v, irr, rozproszone, polysk);
                float brz = smoothstep(0.16, -0.06, rozdarcie(p.xz)); // krawędź przepalona od spodu
                return float4(rozproszone + polysk + zarzace(brz * (0.35 + 0.65 * gr)) * brz * moc * 0.5, 1.0);
            #else
                float s0 = rozdarcie(p.xz); clip(-s0);
                float3 d = -v; float t = 0.0, krok = 0.045, dno = 1.7, y0 = p.y; float3 q = p; bool lawowe = false;
                for (int j = 0; j < 32; ++j)
                {
                    float3 r = p + d * (t + krok); float gl = y0 - r.y;
                    if (gl > dno) { q = p + d * ((dno + (y0 - p.y)) / max(-d.y, 0.02)); lawowe = true; break; }
                    float s = sciana(r, gl);
                    if (s > 0.0) { float lo = t, hi = t + krok; // połowienie: bez niego widać na ścianie warstwy kroków
                        for (int m = 0; m < 6; ++m) { float sr = 0.5 * (lo + hi); float3 c = p + d * sr; if (sciana(c, y0 - c.y) > 0.0) hi = sr; else lo = sr; }
                        q = p + d * lo; break;
                    }
                    t += krok; krok *= 1.08; q = r;
                }
                float gl = saturate((y0 - q.y) / dno);
                if (lawowe) return float4(lawa(q.xz) * moc, 1.0);
                float3 k = _Mapa.SampleLevel(sampler_Mapa, q.xy * 0.7 + q.z * 0.7, 1.0).rgb * float3(0.6, 0.45, 0.38);
                float gr = szum3(q * 9.0) * 0.6 + szum3(q * 27.0) * 0.4, zyla = smoothstep(0.56, 0.62, szum3(q * float3(4.0, 1.6, 4.0) + 3.0)) * smoothstep(0.80, 0.66, szum3(q * float3(4.0, 1.6, 4.0) + 3.0));
                float3 e = swiatloSond(p, float3(0, 1, 0)) * exp(-gl * 5.0) / PI; // z góry wpada resztka nocy
                return float4(k * gr * e + (zarzace(gl * gl * 0.85) * (0.25 + 0.9 * gr) * gl + zarzace(0.8) * zyla * gl * 0.8) * moc * 0.6, 1.0);
            #endif
            }
            ENDHLSL
        }
    }
}
