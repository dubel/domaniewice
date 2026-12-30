using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using Unity.Collections;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;
using UnityEngine.UIElements;

namespace Domaniewice
{
    /// <summary>
    /// Ujęcia do trailerów: -czesc film -opis ujecia.json [-ujecia a,b] [-rozmiar 1920x1080] [-kl 30] [-probka 12].
    /// Czas gry idzie klatka po klatce, więc obraz jest płynny bez względu na szybkość karty, a dźwięk pochodzi z tej samej chwili (AudioRenderer).
    /// Wynik: NAZWA.mp4 bez dźwięku i NAZWA.f32 (stereo, próbkowanie w NAZWA.txt); -probka N zapisuje tylko N zrzutów na ujęcie. Montaż: narzedzia/trailer_gry.py
    /// </summary>
    public partial class Proby
    {
        [Serializable] class Kadr { public float t, pole; public float[] pos, na; }
        [Serializable] class Ruch { public float t; public float[] gdzie, na; public string patrz = ""; public bool bieg, kuca; }
        [Serializable] class Chwila { public float t; public string co; }
        [Serializable] class UjecieF
        {
            public string nazwa, opcje = "";
            public float minuta = 970, czas = 5, przed = 2, pole = 60, przewin;
            public int intro; // od 1: ujęcie z czołówki, od chwili „przewin”
            public bool ekran;
            public Kadr[] kamera; public Ruch[] gracz; public Chwila[] dzieje;
        }
        [Serializable] class FilmF { public UjecieF[] ujecia; }

        static Vector3 V(float[] a) => new(a[0], a[1], a[2]);
        static float L(string s) => float.Parse(s, CultureInfo.InvariantCulture);

        IEnumerator Film_()
        {
            var r = Flagi.Tekst("rozmiar", "1920x1080").Split('x').Select(int.Parse).ToArray(); int kl = (int)Flagi.Liczba("kl", 30), probka = (int)Flagi.Liczba("probka", 0);
            var wybrane = Flagi.Tekst("ujecia")?.Split(',');
            float muzyka = Opcje.Muzyka, pole = Opcje.Pole; Opcje.Muzyka = 0; // muzykę dokłada montaż
            QualitySettings.vSyncCount = 0; Application.targetFrameRate = -1; Obraz.skala = 1;
            yield return Zacznij();
            f.narrator.niemy = true;
            var obraz = new RenderTexture(r[0], r[1], GraphicsFormat.R8G8B8A8_SRGB, GraphicsFormat.None); dom.kamera.targetTexture = obraz;
            var nakladka = new RenderTexture(r[0], r[1], 24, GraphicsFormat.R8G8B8A8_SRGB);
            foreach (var ps in FindObjectsByType<UIDocument>(FindObjectsInactive.Include, FindObjectsSortMode.None).Select(d => d.panelSettings).Distinct()) (ps.targetTexture, ps.clearColor, ps.colorClearValue) = (nakladka, true, Color.clear);
            Time.captureFramerate = kl;
            AudioRenderer.Start();
            var klatka = new byte[r[0] * r[1] * 4]; Process ff = null; FileStream dz = null; Texture2D zrzut = new(r[0], r[1], GraphicsFormat.R8G8B8A8_SRGB, TextureCreationFlags.None);

            foreach (var u in JsonUtility.FromJson<FilmF>(File.ReadAllText(Flagi.Tekst("opis"))).ujecia)
            {
                if (wybrane != null && !wybrane.Contains(u.nazwa)) continue;
                // Stan na początku ujęcia
                UnityEngine.Random.InitState(7);
                f.trzyma = () => (false, false);
                f.Zacznij(u.intro > 0);
                bool cios = false; float krzyzDo = -1, eDo = -1, qDo = -1, teraz = -u.przed;
                f.bohater.sterowanie = () => (cios, teraz < krzyzDo); f.trzyma = () => (teraz < eDo, teraz < qDo);
                Vector3 oczy = u.kamera?.Length > 0 ? V(u.kamera[0].pos) : u.gracz?.Length > 0 ? Ziemia(u.gracz[0].gdzie[0], u.gracz[0].gdzie[^1]) + Vector3.up * Spacer.OKO : Vector3.up;
                var wzrok = Vector3.forward; Vector2 pr = default;
                if (u.intro > 0) f.Czolowka.Przewin(u.intro - 1, Mathf.Max(0, u.przewin - u.przed));
                else
                {
                    spacer.tempo = 1; spacer.stoi = false; f.st.latarka = true; f.st.maskaOgladana = true;
                    foreach (var o in Slowa(u.opcje)) Opcja(o);
                    f.Przestaw(u.minuta);
                    foreach (var o in Slowa(u.opcje)) Postac(o, oczy);
                    dom.efekty.latarka.wl = Slowa(u.opcje).Any(o => o[0] == "latarka"); dom.efekty.latarka.skok = true;
                    if (u.gracz?.Length > 0)
                    {
                        var g = u.gracz[0]; spacer.Postaw(g.gdzie.Length > 2 ? V(g.gdzie) : Ziemia(g.gdzie[0], g.gdzie[1]), Cel(g)); oczy = spacer.transform.position + Vector3.up * Spacer.OKO; wzrok = (Cel(g) - oczy).normalized;
                    }
                    else spacer.transform.position = new Vector3(oczy.x, oczy.y - Spacer.OKO, oczy.z);
                    yield return Swiatlo_();
                }
                f.ekran.Pokaz(u.ekran); if (u.kamera?.Length > 0) oczy = V(u.kamera[0].pos);
                (Obraz.wnetrze, Obraz.noc) = Wejscie.Miejsce(oczy, dom.efekty); Obraz.ciecie = true; float tempo = Obraz.tempo; Obraz.tempo = 1000;
                int nr = 0, klatek = 0; var dzieje = (u.dzieje ?? new Chwila[0]).OrderBy(d => d.t).ToArray();

                Vector3 Cel(Ruch g)
                {
                    var s = g.patrz.Split(':');
                    switch (s[0])
                    {
                        case "wrog": { IWrog naj = null; float d = 12; foreach (var w in f.szturm.wrogowie) if (w.Napastnik && (w.Piers - oczy).magnitude is var q && q < d) (naj, d) = (w, q); if (naj != null) return naj.Piers + Vector3.up * 0.1f; break; }
                        case "pies": return f.szturm.psy[int.Parse(s[1])].Piers;
                        case "auto": return f.auto.transform.position + Vector3.up * 0.8f;
                    }
                    return g.na?.Length > 0 ? V(g.na) : oczy + wzrok * 5;
                }

                for (teraz = -u.przed; teraz < u.czas; teraz += 1f / kl)
                {
                    if (teraz >= -u.przed * 0.4f) Obraz.tempo = tempo;
                    cios = false;
                    for (; nr < dzieje.Length && dzieje[nr].t <= teraz; nr++)
                        foreach (var o in Slowa(dzieje[nr].co))
                            switch (o[0])
                            {
                                case "E": dom.Uzyj(); eDo = teraz + (o.Length > 1 ? L(o[1]) : 0.1f); break;
                                case "Q": qDo = teraz + L(o[1]); break;
                                case "cios": cios = true; break;
                                case "krzyz!": krzyzDo = teraz + L(o[1]); break;
                                case "przemien": f.szturm.psy[int.Parse(o[1])].Przemien(); break;
                                case "wolno": Time.timeScale = L(o[1]); break;
                                default: Opcja(o); Postac(o, oczy); break;
                            }
                    var kam = dom.kamera; kam.fieldOfView = u.pole;
                    if (u.intro == 0 && u.kamera?.Length > 0)
                    {
                        // Tor przez kolejne kadry, z łagodnym startem i końcem każdego odcinka
                        int i = 0; while (i < u.kamera.Length - 2 && u.kamera[i + 1].t <= teraz) i++;
                        Kadr a = u.kamera[i], b = u.kamera[Mathf.Min(i + 1, u.kamera.Length - 1)]; float k = b.t > a.t ? Mathf.Clamp01((teraz - a.t) / (b.t - a.t)) : 0; if (u.kamera.Length > 2) k = Mathf.SmoothStep(0, 1, k);
                        Vector3 p = Vector3.Lerp(V(a.pos), V(b.pos), k), na = Vector3.Lerp(V(a.na), V(b.na), k);
                        na += new Vector3(Mathf.Sin(teraz * 0.9f) * 0.010f, Mathf.Sin(teraz * 1.3f + 1) * 0.008f, 0) * (na - p).magnitude * 0.3f;
                        kam.transform.SetPositionAndRotation(p, Quaternion.LookRotation(na - p) * Wstrzas.Obrot(1f / kl)); oczy = p;
                        if (a.pole > 0) kam.fieldOfView = Mathf.Lerp(a.pole, b.pole > 0 ? b.pole : a.pole, k);
                    }
                    else if (u.intro == 0)
                    {
                        var g = u.gracz.Last(x => x.t <= Mathf.Max(teraz, u.gracz[0].t)); float dt = Time.deltaTime;
                        oczy = spacer.transform.position + Vector3.up * Spacer.OKO;
                        var d = Cel(g) - oczy; float yaw = Mathf.Atan2(wzrok.x, wzrok.z) * Mathf.Rad2Deg, pit = Mathf.Asin(wzrok.y) * Mathf.Rad2Deg;
                        yaw = Mathf.SmoothDampAngle(yaw, Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg, ref pr.x, 0.20f, 400, Mathf.Max(dt, 1e-4f)); pit = Mathf.SmoothDampAngle(pit, Mathf.Asin(d.normalized.y) * Mathf.Rad2Deg, ref pr.y, 0.20f, 400, Mathf.Max(dt, 1e-4f));
                        wzrok = Quaternion.Euler(-pit, yaw, 0) * Vector3.forward;
                        spacer.kucanie = g.kuca; spacer.Patrz(spacer.kamera.transform.position - spacer.kolysze + wzrok * 50);
                        var dokad = new Vector3(g.gdzie[0], 0, g.gdzie[^1]) - Droga.Plasko(spacer.transform.position);
                        var ruch = dokad.magnitude < 0.12f || spacer.stoi ? Vector3.zero : Quaternion.Euler(0, -yaw, 0) * dokad.normalized * Mathf.Clamp01(dokad.magnitude / 0.4f);
                        spacer.Krok(new Vector2(ruch.x, ruch.z), g.bieg, dt);
                        kam.fieldOfView = u.pole;
                        var c = u.ekran && !f.ekran.Czyta ? dom.Cel() : null; menu.Podpowiedz(c == null ? null : "E  " + c.opis);
                    }
                    yield return new WaitForEndOfFrame();

                    // Dźwięk i obraz tej klatki
                    using var probki = new NativeArray<float>(AudioRenderer.GetSampleCountForCaptureFrame() * 2, Allocator.TempJob); AudioRenderer.Render(probki);
                    if (teraz < 0) continue;
                    bool teraz_ = probka == 0 || klatek % Mathf.Max(1, (int)(u.czas * kl / probka)) == 0;
                    if (probka > 0)
                    {
                        if (teraz_)
                        {
                            RenderTexture.active = obraz; zrzut.ReadPixels(new Rect(0, 0, r[0], r[1]), 0, 0);
                            var dol = zrzut.GetPixels32(); if (u.ekran) { RenderTexture.active = nakladka; zrzut.ReadPixels(new Rect(0, 0, r[0], r[1]), 0, 0); var gora = zrzut.GetPixels32(); for (int i = 0; i < dol.Length; i++) { int n = 255 - gora[i].a; dol[i] = new Color32((byte)Mathf.Min(255, gora[i].r + dol[i].r * n / 255), (byte)Mathf.Min(255, gora[i].g + dol[i].g * n / 255), (byte)Mathf.Min(255, gora[i].b + dol[i].b * n / 255), 255); } }
                            RenderTexture.active = null; zrzut.SetPixels32(dol); File.WriteAllBytes(Path.Combine(katalog, $"{u.nazwa}_{klatek:D4}.jpg"), zrzut.EncodeToJPG(88));
                        }
                    }
                    else
                    {
                        if (ff == null)
                        {
                            // Obraz i ekran gry idą jeden pod drugim w jednej klatce; skleja je ffmpeg
                            string filtr = u.ekran ? $"split[a][b];[a]crop={r[0]}:{r[1]}:0:0,vflip,format=gbrp[o];[b]crop={r[0]}:{r[1]}:0:{r[1]},vflip,format=gbrap[e];[o][e]overlay=alpha=premultiplied:format=gbrp,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" : "vflip,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p";
                            ff = Process.Start(new ProcessStartInfo("ffmpeg", $"-v error -y -f rawvideo -pix_fmt rgba -s {r[0]}x{r[1] * (u.ekran ? 2 : 1)} -r {kl} -i - -filter_complex \"{filtr}\" -c:v libx264 -preset veryfast -crf 12 -color_primaries bt709 -color_trc bt709 -colorspace bt709 \"{Path.Combine(katalog, u.nazwa + ".mp4")}\"") { UseShellExecute = false, RedirectStandardInput = true });
                            dz = File.Create(Path.Combine(katalog, u.nazwa + ".f32"));
                        }
                        void Wyslij(RenderTexture rt) { var q = AsyncGPUReadback.Request(rt, 0); q.WaitForCompletion(); q.GetData<byte>().CopyTo(klatka); ff.StandardInput.BaseStream.Write(klatka, 0, klatka.Length); }
                        Wyslij(obraz); if (u.ekran) Wyslij(nakladka);
                        dz.Write(System.Runtime.InteropServices.MemoryMarshal.AsBytes(probki.AsReadOnlySpan()));
                    }
                    klatek++;
                }
                Time.timeScale = 1; Obraz.tempo = tempo;
                if (ff != null) { ff.StandardInput.Close(); ff.WaitForExit(); Proba($"ujęcie {u.nazwa}", ff.ExitCode == 0, $"{klatek} klatek"); ff = null; dz.Dispose(); dz = null; }
                File.WriteAllText(Path.Combine(katalog, u.nazwa + ".txt"), $"{AudioSettings.outputSampleRate}");
            }
            AudioRenderer.Stop(); Time.captureFramerate = 0;
            (Opcje.Muzyka, Opcje.Pole) = (muzyka, pole);
        }
    }
}
