// Obraz czarno-białego kineskopu „Lazuryt 102” (port KINESKOP z web/telewizor.js): emisja dodana do szyby, więc odbicia pokoju zostają na ekranie
#ifndef DOMANIEWICE_KINESKOP
#define DOMANIEWICE_KINESKOP
Texture2D _TvObraz; // film po konwersji sRGB na liniowe
float4 _TvStan;   // czas, moc, wysokość i szerokość pola
float4 _TvObraz_; // śnieg, zerwana synchronizacja, plamka po wyłączeniu, jasność

float tvLos(float2 p) { float3 q = frac(p.xyx * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
float tvProbka(float2 p)
{
    float c = _TvObraz.SampleLevel(s_linear_clamp_sampler, float2(p.x, frac(p.y)), 0).r;
    return c <= 0.0031308 ? c * 12.92 : 1.055 * pow(c, 1.0 / 2.4) - 0.055;
}
float3 kineskop(float2 ekran)
{
    float czas = _TvStan.x, zryw = _TvObraz_.y;
    float2 u = ekran - 0.5, p = u / _TvStan.wz, px = fwidth(ekran);
    float pole = smoothstep(0.5, 0.485, abs(p.x)) * smoothstep(0.5, 0.485, abs(p.y));
    p.x -= 0.0012 * sin(p.y * 9.0 + czas * 2.3) + zryw * (0.10 * sin(p.y * 5.0 + czas * 31.0) + 0.05 * (tvLos(float2(floor(p.y * 90.0), floor(czas * 25.0))) - 0.5)); // zerwana synchronizacja przy przełączaniu
    p = p * 0.97 + 0.5; // ramka kadru zasłania brzegi, jak w każdym telewizorze
    p.y += zryw * frac(czas * 1.7);
    // Pasmo ok. 5 MHz: obraz miękki w poziomie, z cieniem za konturem i słabym odbiciem fali („duchem”)
    float v = 0.38 * tvProbka(p) + 0.24 * (tvProbka(p - float2(0.0028, 0.0)) + tvProbka(p + float2(0.0028, 0.0))) + 0.20 * tvProbka(p - float2(0.0062, 0.0)) - 0.10 * tvProbka(p - float2(0.0115, 0.0)) + 0.04 * tvProbka(p - float2(0.031, 0.0));
    float szum = tvLos(floor(ekran * float2(330.0, 288.0)) + floor(czas * 25.0) * float2(17.0, 59.0));
    float gesto = max(px.x * 330.0, px.y * 288.0); // z daleka ziarno się uśrednia
    szum = lerp(szum, 0.5, smoothstep(0.7, 2.5, gesto) * 0.8);
    v = lerp(v + 0.10 * (szum - 0.5), szum * szum * 1.1, _TvObraz_.x);
    v = pow(clamp(0.03 + 0.97 * v, 0.0, 1.1), 2.3);
    float linie = 1.0 - 0.42 * (0.5 + 0.5 * cos(6.2831853 * ekran.y * 288.0)) * smoothstep(0.55, 0.25, px.y * 288.0);
    float prad = 1.0 + 0.045 * sin(6.2831853 * (ekran.y * 0.8 - czas * 0.23)); // przydźwięk sieci: szeroki pas wędrujący w górę
    float jasno = v * linie * prad * (1.0 - 0.75 * dot(u, u)) * pole * _TvStan.y / max(_TvStan.z * _TvStan.w, 0.05);
    float plama = _TvObraz_.z * exp(-dot(u * float2(1.28, 1.0), u * float2(1.28, 1.0)) / 0.00035);
    return (float3(0.84, 0.97, 1.16) * min(jasno, 6.0) + float3(0.95, 1.0, 1.05) * plama) * _TvObraz_.w; // luminofor P4, chłodna biel
}
#endif
