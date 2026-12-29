using System.Collections;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Domaniewice
{
    /// <summary>
    /// Chodzenie z pierwszej osoby, parametry z web/walk.js: WASD i mysz albo pad, Shift bieg, C kucanie,
    /// T pora dnia, P pogoda, L lampa w izbie, Esc puszcza mysz, drugi Esc zamyka.
    /// Próba bez klawiatury: -idz "sekundy;kierunek;plik.png" idzie prosto, wypisuje drogę i zapisuje okno.
    /// </summary>
    [RequireComponent(typeof(CharacterController))]
    public class Spacer : MonoBehaviour
    {
        const float OKO = 1.65f, NISKO = 0.95f, CHOD = 1.5f, BIEG = 3.5f, MYSZ = 0.08f;
        public Camera kamera;
        public Swiatlo swiatlo;
        CharacterController cialo;
        float oko = OKO, wysokosc, spadek, obrot, pochyl;
        bool kucanie;

        void OnEnable()
        {
            cialo = GetComponent<CharacterController>();
            obrot = transform.eulerAngles.y;
            wysokosc = transform.position.y;
            QualitySettings.vSyncCount = 1;
            if (Flagi.Jest("idz")) StartCoroutine(Proba(Flagi.Tekst("idz").Split(';')));
            else Mysz(true);
        }

        static void Mysz(bool zlap) { Cursor.lockState = zlap ? CursorLockMode.Locked : CursorLockMode.None; Cursor.visible = !zlap; }

        void Update()
        {
            if (Flagi.Jest("idz")) return;
            Keyboard k = Keyboard.current; Mouse m = Mouse.current; Gamepad p = Gamepad.current;
            Vector2 ruch = Vector2.zero; bool bieg = false;
            if (k != null)
            {
                float O(Key a, Key b) => k[a].isPressed || k[b].isPressed ? 1 : 0;
                ruch = new Vector2(O(Key.D, Key.RightArrow) - O(Key.A, Key.LeftArrow), O(Key.W, Key.UpArrow) - O(Key.S, Key.DownArrow));
                bieg = k.shiftKey.isPressed;
                if (k.cKey.wasPressedThisFrame) kucanie = !kucanie;
                if (k.escapeKey.wasPressedThisFrame) { if (Cursor.lockState == CursorLockMode.Locked) Mysz(false); else Application.Quit(); }
                if (swiatlo.gotowe)
                {
                    if (k.tKey.wasPressedThisFrame) { swiatlo.pora = Nastepna(Swiatlo.PORY, swiatlo.pora); StartCoroutine(swiatlo.Ustaw()); }
                    else if (k.pKey.wasPressedThisFrame) { swiatlo.pogoda = Nastepna(Swiatlo.POGODY, swiatlo.pogoda); StartCoroutine(swiatlo.Ustaw()); }
                    else if (k.lKey.wasPressedThisFrame && Wejscie.Izba(transform.position) is string izba) { if (!swiatlo.lampy.Remove(izba)) swiatlo.lampy.Add(izba); StartCoroutine(swiatlo.Ustaw()); }
                }
            }
            if (m != null)
            {
                if (m.leftButton.wasPressedThisFrame) Mysz(true);
                if (Cursor.lockState == CursorLockMode.Locked) { var d = m.delta.ReadValue(); obrot += d.x * MYSZ; pochyl -= d.y * MYSZ; }
            }
            if (p != null)
            {
                ruch += p.leftStick.ReadValue();
                var d = p.rightStick.ReadValue() * Time.deltaTime * Mathf.Rad2Deg;
                obrot += d.x * 2.5f; pochyl -= d.y * 1.7f;
                bieg |= p.leftStickButton.isPressed || p.leftTrigger.isPressed;
                if (p.buttonEast.wasPressedThisFrame) kucanie = !kucanie;
            }
            Krok(ruch, bieg, Time.deltaTime);
        }

        void Krok(Vector2 ruch, bool bieg, float dt)
        {
            // Wstaje tylko tam, gdzie nad głową jest wolne
            float cel = kucanie || oko < OKO - 0.01f && Physics.SphereCast(transform.position + Vector3.up * (oko - 0.25f), 0.2f, Vector3.up, out _, OKO - oko + 0.05f) ? Mathf.Min(oko, kucanie ? NISKO : oko) : OKO;
            oko = Mathf.Lerp(oko, cel, 1 - Mathf.Exp(-dt * 9));
            cialo.height = oko - 0.12f; // drzwi mają 1,71 m; strona też sprawdza przeszkody do 10 cm poniżej oczu
            cialo.center = Vector3.up * cialo.height / 2;
            float nisko = (OKO - oko) / (OKO - NISKO);
            var v = Quaternion.Euler(0, obrot, 0) * Vector3.ClampMagnitude(new Vector3(ruch.x, 0, ruch.y), 1) * (bieg && nisko < 0.3f ? BIEG : CHOD * (1 - 0.5f * nisko));
            spadek = cialo.isGrounded ? -2 : spadek - 9.8f * dt;
            cialo.Move((v + Vector3.up * spadek) * dt);
            pochyl = Mathf.Clamp(pochyl, -88, 88);
            var poz = transform.position;
            wysokosc = Mathf.Lerp(wysokosc, poz.y, 1 - Mathf.Exp(-dt * 14)); // na stopień się wchodzi, nie przeskakuje
            kamera.transform.SetPositionAndRotation(new Vector3(poz.x, wysokosc + oko, poz.z), Quaternion.Euler(pochyl, obrot, 0));
            var (wnetrze, noc) = Wejscie.Miejsce(poz, swiatlo);
            Obraz.wnetrze = Mathf.Lerp(Obraz.wnetrze, wnetrze, 1 - Mathf.Exp(-dt * 3));
            Obraz.noc = Mathf.Lerp(Obraz.noc, noc, 1 - Mathf.Exp(-dt * 2));
        }

        static string Nastepna(string[] l, string x) => l[(System.Array.IndexOf(l, x) + 1) % l.Length];

        IEnumerator Proba(string[] o)
        {
            while (!swiatlo.gotowe) yield return null;
            obrot = float.Parse(o[1], System.Globalization.CultureInfo.InvariantCulture);
            int klatek = (int)(float.Parse(o[0], System.Globalization.CultureInfo.InvariantCulture) * 60);
            for (int i = 0; i <= klatek; i++)
            {
                Krok(i == 0 ? Vector2.zero : Vector2.up, false, 1 / 60f);
                if (i % 60 == 0) Debug.Log($"[dom] {i / 60} s {transform.position:F2} oko {kamera.transform.position.y:F2} wewnątrz {Obraz.wnetrze:F1}");
                yield return null;
            }
            for (int i = 0; i < 90; i++) yield return null;
            ScreenCapture.CaptureScreenshot(o[2]);
            for (int i = 0; i < 10; i++) yield return null;
            Application.Quit();
        }
    }
}
