// Obróbka obrazu (port web/post.js): mgła, TAA z rekonstrukcją rozdzielczości, pomiar i adaptacja, poświata, ekspozycja, krzywa Neutral, film.
// Tekstury mają wiersz 0 na dole obrazu, więc uv i NDC są takie same jak w WebGL.
Shader "Domaniewice/Obraz"
{
    SubShader
    {
        Tags { "RenderPipeline" = "Domaniewice" }
        Cull Off ZWrite Off ZTest Always
        HLSLINCLUDE
        #pragma target 4.5
        #pragma fragment f
        #define LUM float3(0.2126, 0.7152, 0.0722)
        SamplerState s_linear_clamp_sampler, s_trilinear_clamp_sampler;
        Texture2D _Zrodlo, _Adaptacja;
        float2 _Rozmiar, _RozmiarK; // wynik, klatka
        float _Klucz;
        float _NaEkran; // 1: bufor okna, który ma wiersz 0 u góry
        struct P { float4 sv : SV_Position; float2 uv : TEXCOORD0; };
        P w(uint id : SV_VertexID)
        {
            P o; float2 q = float2((id << 1) & 2, id & 2);
            o.uv = q; o.sv = float4(q.x * 2.0 - 1.0, 1.0 - q.y * 2.0, 0.0, 1.0); return o;
        }
        float4 T(Texture2D t, float2 uv) { return t.SampleLevel(s_linear_clamp_sampler, uv, 0); }
        ENDHLSL

        Pass // 0: mgła
        {
            Name "Mgla"
            HLSLPROGRAM
            #pragma vertex w
            Texture2D<float> _Glebia; float4x4 _Odwrotna; float4 _Mgla; float3 _Oko, _LatarniaKolor, _LatarniaMiejsce;
            float odcinek(float3 o, float3 d, float3 lo, float3 hi) // jaka część odcinka o..o+d leży w pudle (układ Unity)
            {
                d = abs(d) < 1e-5 ? 1e-5 : d;
                float3 a = (lo - o) / d, b = (hi - o) / d, m = min(a, b), n = max(a, b);
                return max(min(min(n.x, n.y), min(n.z, 1.0)) - max(max(m.x, m.y), max(m.z, 0.0)), 0.0);
            }
            float4 f(P i) : SV_Target
            {
                int3 q = int3(i.sv.xy, 0); float4 c = _Zrodlo.Load(q), s = mul(_Odwrotna, float4(i.uv * 2.0 - 1.0, _Glebia.Load(q), 1.0));
                if (_Oko.y < -20.0) return c; // obce wnętrza
                float3 d = s.xyz / s.w - _Oko; float dl = length(d);
                // W domu i przybudówce mgły nie ma: odcinek promienia pod dachem się nie liczy
                float pod = odcinek(_Oko, d, float3(0.0, -0.4, 0.0), float3(4.6, 2.3, 7.45)) + odcinek(_Oko, d, float3(4.6, -0.4, 0.0), float3(7.3, 2.3, 2.75));
                c.rgb = lerp(_Mgla.rgb * 0.9, c.rgb, exp(-_Mgla.a * max(dl * (1.0 - pod) - 4.0, 0.0)));
                [branch] if (_LatarniaKolor.r > 0.0) // poświata latarni: światło rozproszone na całej długości promienia
                {
                    float3 k = d / dl, l = float3(_LatarniaMiejsce.xy, -_LatarniaMiejsce.z) - _Oko; float t = dot(l, k), h = sqrt(max(dot(l, l) - t * t, 0.09));
                    c.rgb += _LatarniaKolor * (_Mgla.a * 0.10 * (1.0 - pod) * (atan((dl - t) / h) + atan(t / h)) / h);
                }
                return c;
            }
            ENDHLSL
        }
        HLSLINCLUDE
        // TAA: każdy piksel klatki to próbka w znanym miejscu, waga maleje z odległością od środka piksela wyniku.
        // Mieszanie i przycinanie w skali jasności zbliżonej do ekranu (skala = przybliżona ekspozycja), w YCoCg.
        static float skala;
        void ustawSkale() { skala = _Klucz / max(_Adaptacja.Load(int3(0, 0, 0)).r, 1e-4); }
        float3 doYC(float3 c) { c /= 1.0 + skala * dot(c, LUM); return float3(dot(c, float3(0.25, 0.5, 0.25)), dot(c, float3(0.5, 0.0, -0.5)), dot(c, float3(-0.25, 0.5, -0.25))); }
        float3 zYC(float3 y) { float t = y.x - y.z; float3 c = max(float3(t + y.y, y.x + y.z, t - y.y), 0.0); return c / max(1.0 - skala * dot(c, LUM), 1e-3); }
        ENDHLSL
        Pass // 1: sąsiedztwo 3×3 każdego piksela klatki: średnia, odchylenie i najbliższa głębia. Klatka jest mniejsza od wyniku, więc taniej policzyć to raz tutaj
        {
            Name "Sasiedztwo"
            HLSLPROGRAM
            #pragma vertex w
            Texture2D<float> _Glebia; Texture2D<float2> _RuchRoslin;
            struct Wy { float4 srednia : SV_Target0; float4 sigma : SV_Target1; float4 ruch : SV_Target2; };
            Wy f(P i)
            {
                ustawSkale();
                int2 px = int2(i.sv.xy), kres = int2(_RozmiarK) - 1;
                float3 m1 = 0.0, m2 = 0.0;
                for (int y = -1; y <= 1; ++y) for (int x = -1; x <= 1; ++x) { float3 s = doYC(_Zrodlo.Load(int3(clamp(px + int2(x, y), 0, kres), 0)).rgb); m1 += s; m2 += s * s; }
                m1 /= 9.0;
                // Ruch z najbliższego sąsiada, żeby krawędź gałązki szła razem z gałązką; głębia odwrócona, bliżej = więcej
                float d = _Glebia.Load(int3(px, 0)); int2 najblizszy = px;
                for (int j = 0; j < 4; ++j) { int2 q = clamp(px + int2((j & 1) * 2 - 1, (j & 2) - 1), 0, kres); float dq = _Glebia.Load(int3(q, 0)); if (dq > d) { d = dq; najblizszy = q; } }
                Wy o; o.ruch = float4(_RuchRoslin.Load(int3(najblizszy, 0)), 0.0, 1.0); o.srednia = float4(m1, d); o.sigma = float4(sqrt(max(m2 / 9.0 - m1 * m1, 0.0)), 1.0);
                return o;
            }
            ENDHLSL
        }
        Pass // 2: TAA z rekonstrukcją rozdzielczości; waga historii w osobnej teksturze
        {
            Name "TAA"
            HLSLPROGRAM
            #pragma vertex w
            Texture2D _Historia, _Srednia, _Sigma; Texture2D<float> _Wagi; Texture2D<float2> _RuchBliski; float4x4 _Powrot; float2 _Drganie; float _OdNowa, _Klatka;
            static const float WAGA_MAX = 14.0, OSTROSC = 3.0;
            float3 ostro(float2 uv) // Catmull-Rom w 5 odczytach
            {
                float2 p = uv * _Rozmiar, s = floor(p - 0.5) + 0.5, f = p - s;
                float2 w0 = f * (-0.5 + f * (1.0 - 0.5 * f)), w1 = 1.0 + f * f * (-2.5 + 1.5 * f), w2 = f * (0.5 + f * (2.0 - 1.5 * f)), w3 = f * f * (-0.5 + 0.5 * f);
                float2 w12 = w1 + w2, a = (s - 1.0) / _Rozmiar, b = (s + w2 / w12) / _Rozmiar, c = (s + 2.0) / _Rozmiar;
                float4 r = float4(T(_Historia, b).rgb, 1.0) * w12.x * w12.y
                    + float4(T(_Historia, float2(b.x, a.y)).rgb, 1.0) * w12.x * w0.y + float4(T(_Historia, float2(b.x, c.y)).rgb, 1.0) * w12.x * w3.y
                    + float4(T(_Historia, float2(a.x, b.y)).rgb, 1.0) * w0.x * w12.y + float4(T(_Historia, float2(c.x, b.y)).rgb, 1.0) * w3.x * w12.y;
                return max(r.rgb / r.a, 0.0);
            }
            struct Wy { float4 obraz : SV_Target0; float waga : SV_Target1; };
            Wy f(P i)
            {
                ustawSkale();
                float2 p = i.uv * _RozmiarK - _Drganie; // gdzie w drgającej klatce leży środek tego piksela
                int2 kres = int2(_RozmiarK) - 1, px = clamp(int2(floor(p)), 0, kres);
                float2 odl = px + 0.5 - p;
                float4 srednia = _Srednia.Load(int3(px, 0)), q = mul(_Powrot, float4(i.uv * 2.0 - 1.0, srednia.a, 1.0));
                float2 uv = q.xy / q.w * 0.5 + 0.5 + _RuchBliski.Load(int3(px, 0));
                bool nowe = _OdNowa > 0.5 || q.w <= 0.0 || any(uv < 0.0) || any(uv > 1.0);
                float stare = nowe ? 0.0 : _Wagi.SampleLevel(s_linear_clamp_sampler, uv, 0) * WAGA_MAX;
                float gesto = _Rozmiar.x / _RozmiarK.x, waska = OSTROSC * gesto * gesto;
                float4 srodek = _Zrodlo.Load(int3(px, 0));
                float3 c = doYC(srodek.rgb);
                [branch] if (stare < 1.0 || waska < 6.0) // gdy historia jest pełna, a klatka rzadka, sąsiednie próbki ważą poniżej 0,3% i można je pominąć
                {
                    float spadek = lerp(OSTROSC, waska, min(stare, 1.0)), suma = exp(-spadek * dot(odl, odl));
                    c *= suma;
                    for (int y = -1; y <= 1; ++y) for (int x = -1; x <= 1; ++x) if (x != 0 || y != 0)
                    {
                        float2 o = odl + float2(x, y); float w = exp(-spadek * dot(o, o));
                        c += doYC(_Zrodlo.Load(int3(clamp(px + int2(x, y), 0, kres), 0)).rgb) * w; suma += w;
                    }
                    c /= suma;
                }
                float waga = exp(-waska * dot(odl, odl)) + 1e-3;
                [branch] if (!nowe)
                {
                    float ruch = length((uv - i.uv) * _Rozmiar);
                    float3 sigma = _Sigma.Load(int3(px, 0)).rgb * lerp(1.75, 1.1, smoothstep(0.0, 1.5, ruch)) + 1e-4;
                    float3 h = doYC(ostro(uv)), o = h - srednia.rgb, k = abs(o / sigma);
                    h = srednia.rgb + o / max(max(k.x, max(k.y, k.z)), 1.0);
                    stare = lerp(stare, 0.1 * waga, smoothstep(0.0, 0.12, 1.0 - srodek.a)); // krople, kurz, płomień: prawie sama bieżąca klatka
                    c = lerp(h, c, waga / (stare + waga));
                }
                // Losowe zaokrąglenie do kroku 11-11-10: sprzętowe obcina w dół, a strata zbierałaby się w historii (ciemniej i bez błękitu)
                float3 los = frac(sin(dot(i.sv.xy + _Klatka, float2(12.9898, 78.233)) + float3(0.0, 2.1, 4.2)) * 43758.5453);
                c = zYC(c);
                float3 krok = exp2(max(floor(log2(max(c, 1e-9))), -14.0) - float3(6.0, 6.0, 5.0)); // poniżej 2^-14 krok jest już stały
                Wy wy; wy.obraz = float4(floor(c / krok + los) * krok, 1.0); wy.waga = min(stare + waga, WAGA_MAX) / WAGA_MAX;
                return wy;
            }
            ENDHLSL
        }
        Pass // 3: logarytm i jasność do uśrednienia mipmapami
        {
            Name "Pomiar"
            HLSLPROGRAM
            #pragma vertex w
            float4 f(P i) : SV_Target { float l = min(dot(T(_Zrodlo, i.uv).rgb, LUM), 1e3); return float4(log(max(l, 1e-4)), l, 0.0, 1.0); }
            ENDHLSL
        }
        Pass // 4: adaptacja 1×1; pomiar między średnią logarytmiczną (0,75) a zwykłą
        {
            Name "Adaptacja"
            HLSLPROGRAM
            #pragma vertex w
            float2 _Tempo; // w ciemne, w jasne
            float4 f(P i) : SV_Target
            {
                float2 m = _Zrodlo.SampleLevel(s_linear_clamp_sampler, 0.5, 8).rg;
                float teraz = exp(0.75 * m.r + 0.25 * log(max(m.g, 1e-4))), przed = _Adaptacja.Load(int3(0, 0, 0)).r;
                float t = teraz > przed ? _Tempo.y : _Tempo.x;
                return float4(_Tempo.x >= 1.0 ? teraz : lerp(przed, teraz, t), 0.0, 0.0, 1.0); // po cięciu poprzednia wartość może być śmieciem
            }
            ENDHLSL
        }
        HLSLINCLUDE
        float _Limit, _Kompensacja, _Adapt0, _AdaptJasne, _Odniesienie, _Wnetrze, _Noc; float3 _BlyskE;
        float3 ekspozycja()
        {
            const float PROG_JASNY = 0.12;
            float srednia = max(_Adaptacja.Load(int3(0, 0, 0)).r, 1e-4), ciemny = min(srednia, PROG_JASNY);
            float pomiar = pow(ciemny, _Adapt0) * pow(max(_Odniesienie, 1e-4), 1.0 - _Adapt0) * pow(srednia / ciemny, _AdaptJasne);
            return clamp(_Klucz / pomiar, 0.25, _Limit) * _Kompensacja * (1.0 + _BlyskE);
        }
        float3 naswietl(float3 c, float3 e)
        {
            const float PROG = 0.42, RAMIE = 0.085;
            c *= e;
            float l = dot(c, LUM);
            if (l > PROG) // w izbie: logarytmiczne ramię powyżej bieli, żeby za oknem zostały drzewa i niebo
            {
                float k = PROG + RAMIE * log(1.0 + (l - PROG) / RAMIE);
                float3 st = c * (k / l);
                c = lerp(c, lerp(st, k, 0.55 * smoothstep(PROG, 5.0 * PROG, l)), _Wnetrze);
            }
            return lerp(c, l * float3(0.72, 0.95, 1.35), 0.8 * _Noc * (1.0 - smoothstep(0.06, 0.30, l)) / (1.0 + _BlyskE.g)); // nocą oko widzi prawie bez barw
        }
        struct PE { float4 sv : SV_Position; float2 uv : TEXCOORD0; nointerpolation float3 e : TEXCOORD1; };
        PE wE(uint id : SV_VertexID)
        {
            PE o; P b = w(id); o.uv = b.uv; o.e = ekspozycja(); o.sv = b.sv;
            if (_NaEkran > 0.5) o.sv.y = -o.sv.y;
            return o;
        }
        ENDHLSL
        Pass // 5: naświetlony obraz w połowie rozmiaru, od razu z progiem poświaty
        {
            Name "DoPoswiaty"
            HLSLPROGRAM
            #pragma vertex wE
            float4 f(PE i) : SV_Target
            {
                float3 c = naswietl(T(_Zrodlo, i.uv).rgb, i.e); float l = dot(c, LUM);
                return float4(c * smoothstep(2.5, 2.51, l), 1.0);
            }
            ENDHLSL
        }
        Pass // 6: rozmycie Gaussa w jednym kierunku; pary próbek łączy filtr dwuliniowy
        {
            Name "Rozmycie"
            HLSLPROGRAM
            #pragma vertex w
            float2 _Kierunek; float _Srodek; int _Par; float4 _Pary[11]; // x przesunięcie, y waga
            float4 f(P i) : SV_Target
            {
                float3 s = T(_Zrodlo, i.uv).rgb * _Srodek;
                for (int k = 0; k < _Par; k++) { float2 o = _Kierunek * _Pary[k].x; s += (T(_Zrodlo, i.uv + o).rgb + T(_Zrodlo, i.uv - o).rgb) * _Pary[k].y; }
                return float4(s, 1.0);
            }
            ENDHLSL
        }
        Pass // 7: ostatnie przejście: poświata, ekspozycja, krzywa, film
        {
            Name "Wynik"
            HLSLPROGRAM
            #pragma vertex wE
            Texture2D _Poswiata; float _Film, _Klatka;
            float3 neutral(float3 c)
            {
                const float START = 0.76, ODBARW = 0.15;
                float x = min(c.r, min(c.g, c.b)); c -= x < 0.08 ? x - 6.25 * x * x : 0.04;
                float szczyt = max(c.r, max(c.g, c.b));
                if (szczyt < START) return c;
                float d = 1.0 - START, nowy = 1.0 - d * d / (szczyt + d - START);
                return lerp(c * (nowy / szczyt), nowy, 1.0 - 1.0 / (ODBARW * (szczyt - nowy) + 1.0));
            }
            float3 los3(float2 p) { float3 q = frac(p.xyx * float3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yxz + 33.33); return frac((q.xxy + q.yzz) * q.zyx); }
            float3 doSRGB(float3 c) { c = saturate(c); return c <= 0.0031308 ? c * 12.92 : 1.055 * pow(c, 1.0 / 2.4) - 0.055; }
            float3 zSRGB(float3 c) { c = saturate(c); return c <= 0.04045 ? c / 12.92 : pow((c + 0.055) / 1.055, 2.4); }
            float4 f(PE i) : SV_Target
            {
                float2 d = i.uv - 0.5, b = d * float2(_Rozmiar.x / _Rozmiar.y, 1.0), rog = 0.5 * _Rozmiar / _Rozmiar.y;
                float r2 = dot(b, b) / dot(rog, rog); // 1 w rogu kadru
                float3 c = T(_Zrodlo, i.uv).rgb;
                if (_Film > 0.0)
                {
                    float2 o = d * r2 * 0.0022 * _Film; // rozszczepienie barw rośnie ku brzegom
                    c.r = T(_Zrodlo, i.uv - o).r; c.b = T(_Zrodlo, i.uv + o).b;
                }
                c = naswietl(c, i.e) + T(_Poswiata, i.uv).rgb;
                float w = 1.0 + 0.17 * _Film * r2; c /= w * w; // spadek jasności jak cos^4 obiektywu
                c = doSRGB(neutral(c + 0.004)); // czernie kamery nie schodzą do zera
                float2 px = i.uv * _Rozmiar, k = floor(px / max(1.0, floor(_Rozmiar.y / 900.0)));
                float3 n = los3(k + _Klatka * float2(37.0, 17.0)) + los3(k + _Klatka * float2(23.0, 41.0) + 311.0) - 1.0;
                float l = dot(c, LUM), sila = lerp(0.002, (0.020 + 0.022 * _Noc) * smoothstep(-0.05, 0.18, l) * (1.0 - 0.75 * l), _Film);
                return float4(zSRGB(c + (0.65 * n.g + 0.35 * n) * sila), 1.0); // cel jest sRGB i koduje sam
            }
            ENDHLSL
        }
        Pass // 8: suma stopni poświaty
        {
            Name "Skladanie"
            HLSLPROGRAM
            #pragma vertex w
            Texture2D _P0, _P1, _P2, _P3, _P4; float4 _Stopnie[5];
            float4 f(P i) : SV_Target
            {
                return float4(T(_P0, i.uv).rgb * _Stopnie[0].rgb + T(_P1, i.uv).rgb * _Stopnie[1].rgb + T(_P2, i.uv).rgb * _Stopnie[2].rgb
                    + T(_P3, i.uv).rgb * _Stopnie[3].rgb + T(_P4, i.uv).rgb * _Stopnie[4].rgb, 1.0);
            }
            ENDHLSL
        }
        // Kamera z 2013 (port web/kamera2013.js): naświetlenie, obiektyw z matrycą, kodek; zastępuje przejście 7
        Pass // 9: naświetlony obraz z poświatą w rozmiarze klatki
        {
            Name "Naswietlenie"
            HLSLPROGRAM
            #pragma vertex wE
            Texture2D _Poswiata;
            float4 f(PE i) : SV_Target { return float4(naswietl(T(_Zrodlo, i.uv).rgb, i.e) + T(_Poswiata, i.uv).rgb, 1.0); }
            ENDHLSL
        }
        Pass // 10: ostrzenie, balans bieli, twarda krzywa z przepalonymi oknami, szum w cieniach; wynik w gamma sRGB
        {
            Name "Optyka"
            HLSLPROGRAM
            #pragma vertex w
            float3 _Aparat; float _Klatka; // rozmycie [px], wzmocnienie R i B względem G
            float3 los3(float2 p) { float3 q = frac(p.xyx * float3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yxz + 33.33); return frac((q.xxy + q.yzz) * q.zyx); }
            float4 f(P i) : SV_Target
            {
                float3 c = T(_Zrodlo, i.uv).rgb;
                [branch] if (_Aparat.x > 0.4) // krążek rozproszenia: spirala o równej gęstości
                {
                    float o = los3(i.sv.xy).x * 6.2832;
                    c = min(c, 4.0);
                    for (int k = 1; k < 20; k++) { float a = k * 2.39996 + o; c += min(T(_Zrodlo, i.uv + sqrt(k / 20.0) * _Aparat.x * float2(cos(a), sin(a)) / _RozmiarK).rgb, 4.0); }
                    c /= 20.0;
                }
                float2 d = (i.uv - 0.5) * float2(_RozmiarK.x / _RozmiarK.y, 1.0);
                c *= float3(_Aparat.y, 1.0, _Aparat.z) * (1.0 - 0.22 * dot(d, d));
                c = max(lerp(dot(c, LUM), c, 0.92), 0.0);  // tania matryca: barwy słabsze niż w naturze
                c = pow(min(c * 1.02, 1.0), 1.0 / 2.2);    // bez ramienia: powyżej bieli wszystko jest białe
                c = lerp(c, c * c * (3.0 - 2.0 * c), 0.78);
                float2 k = floor(i.sv.xy / max(1.0, _RozmiarK.y / 720.0));
                float3 n = los3(k + _Klatka * float2(37.0, 17.0)) - 0.5;
                c += (0.75 * n.g + 0.45 * n) * (0.034 + 0.05 * _Noc) * (1.0 - smoothstep(0.05, 0.75, dot(c, float3(0.3, 0.6, 0.1))));
                return float4(c + 0.004, 1.0);
            }
            ENDHLSL
        }
        Pass // 11: barwa w połowie rozdzielczości, wyostrzanie z obwódkami, szczegóły kwantowane w blokach 8×8 (mipmapa 3), mocniej w ruchu
        {
            Name "Kodek"
            HLSLPROGRAM
            #pragma vertex wE
            float _Ruch;
            #define Y float3(0.299, 0.587, 0.114)
            float3 zSRGB(float3 c) { return c <= 0.04045 ? c / 12.92 : pow((c + 0.055) / 1.055, 2.4); }
            float4 f(PE i) : SV_Target
            {
                float2 s = 1.4 / _RozmiarK * max(1.0, _RozmiarK.y / 1080.0);
                float y = dot(T(_Zrodlo, i.uv).rgb, Y);
                float obok = 0.25 * dot(T(_Zrodlo, i.uv + float2(s.x, 0.0)).rgb + T(_Zrodlo, i.uv - float2(s.x, 0.0)).rgb + T(_Zrodlo, i.uv + float2(0.0, s.y)).rgb + T(_Zrodlo, i.uv - float2(0.0, s.y)).rgb, Y);
                y += clamp(0.75 * (y - obok), -0.09, 0.09);
                float3 mala = _Zrodlo.SampleLevel(s_trilinear_clamp_sampler, i.uv, 1.6).rgb; // 4:2:0
                float3 blok = _Zrodlo.Load(int3(int2(i.uv * _RozmiarK) >> 3, 3)).rgb, gladko = _Zrodlo.SampleLevel(s_linear_clamp_sampler, i.uv, 3.0).rgb;
                float ciemno = 1.0 - smoothstep(0.1, 0.55, y);
                float baza = dot(lerp(gladko, blok, 0.10 + 0.35 * _Ruch), Y), krok = lerp(0.010, 0.022, ciemno) + 0.055 * _Ruch, r = y - baza;
                y = baza + sign(r) * krok * floor(abs(r) / krok + 0.42); // drobny szczegół poniżej progu znika, reszta skacze o krok
                float3 b = lerp(mala, lerp(gladko, blok, 0.5), 0.35 * _Ruch); b -= dot(b, Y);
                return float4(zSRGB(saturate(y + b)), 1.0); // cel jest sRGB i koduje sam
            }
            ENDHLSL
        }
        Pass // snop latarki w kurzu, mgle i deszczu: światło rozproszone po drodze do oka, dodane do klatki
        {
            Name "Snop"
            Blend One One, Zero One
            HLSLPROGRAM
            #pragma vertex w
            #include "Latarka.hlsl"
            Texture2D<float> _Glebia; float4x4 _Odwrotna; float3 _Oko; float _Klatka, _SnopGestosc;
            float4 f(P i) : SV_Target
            {
                const int KROKI = 12; const float ZASIEG = 14.0;
                float4 s = mul(_Odwrotna, float4(i.uv * 2.0 - 1.0, _Glebia.Load(int3(i.sv.xy, 0)), 1.0));
                float3 d = s.xyz / s.w - _Oko; float dl = length(d), do_ = min(dl, ZASIEG), ziarno = ziarnoPiksela(i.sv.xy, _Klatka), suma = 0.0; d /= dl;
                for (int k = 0; k < KROKI; ++k)
                {
                    float x = (k + ziarno) / KROKI, t = do_ * x * x; // gęściej przy oku, gdzie snop jest jasny i wąski
                    float3 u = _Oko + d * t, o = _LatarkaMiejsce - u;
                    suma += snop(u, ziarno, 1) / (dot(o, o) + 0.10) * 2.0 * x * do_ / KROKI;
                }
                return float4(_LatarkaKolor * (suma * _SnopGestosc / (4.0 * 3.14159265)), 0.0);
            }
            ENDHLSL
        }
        Pass // to samo dla reflektorów auta: próbki tylko tam, gdzie promień oka przechodzi przez pudło wiązki
        {
            Name "SnopAuta"
            Blend One One, Zero One
            HLSLPROGRAM
            #pragma vertex w
            #include "Latarka.hlsl"
            Texture2D<float> _Glebia; float4x4 _Odwrotna; float3 _Oko; float _Klatka, _AutoGestosc;
            float4 f(P i) : SV_Target
            {
                const int KROKI = 14; const float3 LO = float3(-9.0, -1.2, 0.0), HI = float3(9.0, 3.6, 26.0);
                float4 s = mul(_Odwrotna, float4(i.uv * 2.0 - 1.0, _Glebia.Load(int3(i.sv.xy, 0)), 1.0));
                float3 d = s.xyz / s.w - _Oko, o = _Oko - 0.5 * (_AutoLampy[0].xyz + _AutoLampy[1].xyz); float dl = length(d), ziarno = ziarnoPiksela(i.sv.xy, _Klatka), suma = 0.0; d /= dl;
                float3x3 A = float3x3(_AutoOsie[0].xyz, _AutoOsie[1].xyz, _AutoOsie[2].xyz);
                float3 oA = mul(A, o), dA = mul(A, d), a = (LO - oA) / dA, b = (HI - oA) / dA, m = min(a, b), n = max(a, b);
                float od = max(max(m.x, m.y), max(m.z, 0.0)), doo = min(min(n.x, n.y), min(n.z, dl));
                if (doo <= od) return 0.0;
                for (int k = 0; k < KROKI; ++k)
                {
                    float3 x; float t = lerp(od, doo, (k + ziarno) / KROKI);
                    suma += reflektory(_Oko + d * t, 0.0, ziarno, 1, x);
                }
                return float4(_AutoKolor * (suma * (doo - od) / KROKI * _AutoGestosc / (4.0 * 3.14159265)), 0.0);
            }
            ENDHLSL
        }
    }
}
