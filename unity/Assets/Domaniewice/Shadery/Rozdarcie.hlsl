// Kształt pęknięcia w ziemi na podwórku (Fabula/Rozdarcie.cs), wspólny dla czeluści, wału ziemi i trawy, która się w nią zapada. Układ three.
#ifndef DOMANIEWICE_ROZDARCIE
#define DOMANIEWICE_ROZDARCIE
float4 _RozdarcieSrodek; // x, z środka; kierunek długiej osi
float4 _RozdarcieWymiar; // pół długości, pół szerokości, otwarcie 0..1, czas

float szum1(float x, float z) { float i = floor(x), f = x - i; f = f * f * (3.0 - 2.0 * f); return lerp(los(float2(i, z)), los(float2(i + 1.0, z)), f); }
float2 wRozdarciu(float2 xz) { float2 q = xz - _RozdarcieSrodek.xy; return float2(dot(q, _RozdarcieSrodek.zw), dot(q, float2(-_RozdarcieSrodek.w, _RozdarcieSrodek.z))); }
float2 zRozdarcia(float2 uv) { return _RozdarcieSrodek.xy + _RozdarcieSrodek.zw * uv.x + float2(-_RozdarcieSrodek.w, _RozdarcieSrodek.z) * uv.y; }
float linia(float u) { return 1.3 * (szum1(u * 0.55 + 9.0, 3.0) - 0.5) + 0.7 * (szum1(u * 1.7, 5.0) - 0.5) + 0.22 * (szum1(u * 6.0, 7.0) - 0.5); }
// Połowa szerokości: pęka od środka, na końcach zwęża się do rysy
float brzeg(float u)
{
    float o = _RozdarcieWymiar.z, dl = _RozdarcieWymiar.x * saturate(o * 2.2), k = saturate(1.0 - abs(u) / max(dl, 0.01));
    return _RozdarcieWymiar.y * (0.06 * saturate(o * 6.0) + 0.94 * o * o) * pow(k, 0.7) * (0.55 + 0.9 * szum1(u * 1.3, 11.0)) + (k > 0.0 ? 0.05 * szum1(u * 9.0, 13.0) * saturate(k * 6.0) : 0.0);
}
// Ujemne w środku
float rozdarcie(float2 xz)
{
    if (_RozdarcieWymiar.z <= 0.0) return 9.0;
    float2 q = wRozdarciu(xz);
    return abs(q.x) > _RozdarcieWymiar.x ? 9.0 : abs(q.y - linia(q.x)) - brzeg(q.x);
}
#endif
