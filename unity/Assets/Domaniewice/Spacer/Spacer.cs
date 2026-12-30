using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;

namespace Domaniewice
{
    /// <summary>
    /// Chodzenie z pierwszej osoby i sterowanie (parametry z web/walk.js, klawisze jak na stronie).
    /// WASD i mysz, Shift bieg, C kucanie, E użyj, L żarówka w izbie, G latarka, H światła auta, T pora dnia, P pogoda, M dźwięk, Tab mapa (Mapa.cs), Esc menu.
    /// Pad: gałki, LT albo L3 bieg, B kucanie, A użyj, X żarówka, Y pora, RB pogoda, LB dźwięk, krzyżak w dół latarka, w lewo światła auta, View mapa, Menu.
    /// </summary>
    [RequireComponent(typeof(CharacterController))]
    public class Spacer : MonoBehaviour
    {
        public enum Chod { Chod, Bieg, Kucanie }
        public const float OKO = 1.65f, NISKO = 0.95f;
        const float PREDKOSC = 1.5f, BIEG = 3.5f, MYSZ = 0.08f, MARTWA = 0.14f;
        public Camera kamera;
        public Swiatlo swiatlo;
        public Dom dom;
        public Menu menu;
        CharacterController cialo;
        float wysokosc, spadek, kolysanie, czas, celOd;
        int zamknietoMenu;

        [System.NonSerialized] public float obrot, pochyl, oko = OKO;
        [System.NonSerialized] public bool kucanie;
        /// <summary>Fabuła: pory i pogody nie da się przełączać, Esc woła pauzę, latarkę trzeba najpierw znaleźć</summary>
        [System.NonSerialized] public bool fabula, maLatarke, stoi;
        [System.NonSerialized] public float tempo = 1;
        public event System.Action pauza;
        /// <summary>Doszedł do końca świata i dalej nie idzie</summary>
        public event System.Action granica;
        /// <summary>Faza chodu: π na krok</summary>
        public float faza { get; private set; }
        public Chod chod { get; private set; }
        /// <summary>Ostatnio używany był pad</summary>
        public bool pad { get; private set; }
        /// <summary>Przesunięcie kamery od kołysania [m]</summary>
        public Vector3 kolysze { get; private set; }

        void Awake()
        {
            cialo = GetComponent<CharacterController>();
            gameObject.layer = Skrzydla.GRACZ;
            cialo.excludeLayers = ~Skrzydla.CHODZENIE;
            obrot = transform.eulerAngles.y;
            wysokosc = transform.position.y;
            dom.komunikat += menu.Komunikat;
            menu.przelaczone += () => { zamknietoMenu = Time.frameCount; Cursor.lockState = menu.Otwarte ? CursorLockMode.None : CursorLockMode.Locked; Cursor.visible = menu.Otwarte; };
        }

        /// <summary>Stawia na podłodze w tym miejscu, patrząc w stronę celu</summary>
        public void Postaw(Vector3 gdzie, Vector3 cel)
        {
            cialo.enabled = false;
            if (Physics.Raycast(gdzie + Vector3.up * 0.2f, Vector3.down, out var h, 50, Skrzydla.CHODZENIE)) gdzie.y = h.point.y;
            transform.position = gdzie + Vector3.up * 0.03f;
            cialo.enabled = true;
            wysokosc = gdzie.y; spadek = 0;
            Patrz(cel);
            Krok(Vector2.zero, false, 0);
        }

        /// <summary>Obraca wzrok na punkt</summary>
        public void Patrz(Vector3 cel)
        {
            var d = cel - new Vector3(transform.position.x, transform.position.y + oko, transform.position.z);
            (obrot, pochyl) = (Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg, -Mathf.Atan2(d.y, new Vector2(d.x, d.z).magnitude) * Mathf.Rad2Deg);
        }

        // Martwa strefa kołowa, żeby po skosie nie było progu na każdej osi z osobna
        static Vector2 Galka(StickControl g, float potega = 1)
        {
            var v = g.ReadUnprocessedValue(); float r = v.magnitude;
            return r < MARTWA ? Vector2.zero : v / r * Mathf.Pow(Mathf.Min(1, (r - MARTWA) / (1 - MARTWA)), potega);
        }

        void Update()
        {
            Keyboard k = Keyboard.current; Mouse m = Mouse.current; Gamepad p = Gamepad.current;
            Vector2 ruch = Vector2.zero; bool bieg = false, przelaczMenu = false;
            // Przycisk, który zamknął menu, nie używa od razu drzwi za nim
            bool chodzi = !menu.Otwarte && Time.frameCount > zamknietoMenu + 1;
            if (k != null)
            {
                float O(Key a, Key b) => k[a].isPressed || k[b].isPressed ? 1 : 0;
                przelaczMenu = k.escapeKey.wasPressedThisFrame;
                if (k.anyKey.wasPressedThisFrame) pad = false;
                if (chodzi)
                {
                    ruch = new Vector2(O(Key.D, Key.RightArrow) - O(Key.A, Key.LeftArrow), O(Key.W, Key.UpArrow) - O(Key.S, Key.DownArrow));
                    bieg = k.shiftKey.isPressed;
                    if (k.cKey.wasPressedThisFrame) kucanie = !kucanie;
                    if (k.eKey.wasPressedThisFrame) dom.Uzyj();
                    if (k.lKey.wasPressedThisFrame) dom.PrzelaczLampe();
                    if (k.hKey.wasPressedThisFrame) dom.PrzelaczAuto();
                    if (k.mKey.wasPressedThisFrame) dom.PrzelaczDzwiek();
                    if (k.gKey.wasPressedThisFrame && (!fabula || maLatarke)) dom.efekty.PrzelaczLatarke();
                    if (!fabula)
                    {
                        if (k.tKey.wasPressedThisFrame) dom.NastepnaPora();
                        if (k.pKey.wasPressedThisFrame) dom.NastepnaPogoda();
                        if (k.fKey.wasPressedThisFrame) dom.PrzelaczFilm();
                        if (k.kKey.wasPressedThisFrame) dom.PrzelaczAparat();
                    }
                }
            }
            if (m != null && chodzi)
            {
                var d = m.delta.ReadValue();
                if (d != Vector2.zero) pad = false;
                obrot += d.x * MYSZ * Opcje.Mysz; pochyl -= d.y * MYSZ * Opcje.Mysz;
            }
            if (p != null)
            {
                przelaczMenu |= p.startButton.wasPressedThisFrame;
                Vector2 l = Galka(p.leftStick), r = Galka(p.rightStick, 1.8f);
                foreach (var b in p.allControls) if (b is ButtonControl { wasPressedThisFrame: true, synthetic: false }) pad = true;
                if (l != Vector2.zero || r != Vector2.zero) pad = true;
                if (chodzi)
                {
                    ruch += l;
                    r *= Mathf.Min(Time.deltaTime, 0.1f) * Mathf.Rad2Deg * Opcje.Mysz;
                    obrot += r.x * 2.5f; pochyl -= r.y * 1.7f;
                    bieg |= p.leftStickButton.isPressed || p.leftTrigger.isPressed;
                    if (p.buttonEast.wasPressedThisFrame) kucanie = !kucanie;
                    if (p.buttonSouth.wasPressedThisFrame) dom.Uzyj();
                    if (p.buttonWest.wasPressedThisFrame) dom.PrzelaczLampe();
                    if (p.dpad.down.wasPressedThisFrame && (!fabula || maLatarke)) dom.efekty.PrzelaczLatarke();
                    if (p.dpad.left.wasPressedThisFrame) dom.PrzelaczAuto();
                    if (!fabula) // w fabule barki i spusty należą do łopaty i krzyża
                    {
                        if (p.buttonNorth.wasPressedThisFrame) dom.NastepnaPora();
                        if (p.rightShoulder.wasPressedThisFrame) dom.NastepnaPogoda();
                        if (p.leftShoulder.wasPressedThisFrame) dom.PrzelaczDzwiek();
                        if (p.dpad.up.wasPressedThisFrame) dom.PrzelaczFilm();
                    }
                }
            }
            if (przelaczMenu) { if (fabula) pauza?.Invoke(); else menu.Otwarte = !menu.Otwarte; }
            if (stoi) ruch = Vector2.zero;
            if (!Obraz.aparat) kamera.fieldOfView = Opcje.Pole;
            Krok(ruch, bieg, Mathf.Min(Time.deltaTime, 0.1f));
            if (Time.time - celOd > 0.09f)
            {
                celOd = Time.time;
                var c = menu.Otwarte ? null : dom.Cel();
                menu.Podpowiedz(c == null ? null : $"{(pad ? "A" : "E")}  {c.opis}");
            }
        }

        /// <summary>Jeden krok ruchu; próby wołają go same, wiele razy w klatce</summary>
        public void Krok(Vector2 ruch, bool bieg, float dt)
        {
            // Wstaje tylko tam, gdzie nad głową jest wolne
            float cel = kucanie ? NISKO : OKO;
            if (cel > oko + 1e-3f && Physics.SphereCast(transform.position + Vector3.up * (oko - 0.25f), 0.2f, Vector3.up, out _, OKO - oko + 0.05f, Skrzydla.CHODZENIE)) cel = oko;
            oko = Mathf.Lerp(oko, cel, 1 - Mathf.Exp(-dt * 9));
            cialo.height = oko - 0.12f; // drzwi mają 1,71 m; strona też sprawdza przeszkody do 10 cm poniżej oczu
            cialo.center = Vector3.up * cialo.height / 2;
            float nisko = (OKO - oko) / (OKO - NISKO);
            bieg &= nisko < 0.3f;
            chod = bieg ? Chod.Bieg : nisko > 0.5f ? Chod.Kucanie : Chod.Chod;
            var przed = transform.position;
            if (dt > 0)
            {
                var v = Quaternion.Euler(0, obrot, 0) * Vector3.ClampMagnitude(new Vector3(ruch.x, 0, ruch.y), 1) * (tempo * (bieg ? BIEG : PREDKOSC * (1 - 0.5f * nisko)));
                if (Swiat.Jest && Swiat.WGranicach(Swiat.Plasko(przed)) && !Swiat.WGranicach(Swiat.Plasko(przed + v * dt))) { v = Vector3.zero; granica?.Invoke(); }
                spadek = cialo.isGrounded ? -2 : spadek - 9.8f * dt;
                cialo.Move((v + Vector3.up * spadek) * dt);
            }
            pochyl = Mathf.Clamp(pochyl, -88, 88);
            var poz = transform.position;
            wysokosc = Mathf.Lerp(wysokosc, poz.y, 1 - Mathf.Exp(-dt * 14)); // na stopień się wchodzi, nie przeskakuje

            // Chód: lekkie kołysanie w takt przebytej drogi, w bezruchu oddech i powolny dryf wzroku o setne stopnia
            float droga = new Vector2(poz.x - przed.x, poz.z - przed.z).magnitude;
            bool idzie = droga > 0.1f * PREDKOSC * dt;
            faza += droga / (bieg ? 1.05f : 0.68f - 0.2f * nisko) * Mathf.PI;
            kolysanie = Mathf.Lerp(kolysanie, idzie ? 1 : 0, 1 - Mathf.Exp(-dt * (idzie ? 5 : 7)));
            czas += dt;
            float a = kolysanie * (bieg ? 1.5f : 1), stoi = 1 - kolysanie;
            var glowa = Quaternion.Euler(0, obrot, 0);
            kolysze = glowa * Vector3.right * (0.0085f * a * Mathf.Sin(faza)) + Vector3.up * (-0.013f * a * (0.5f + 0.5f * Mathf.Cos(2 * faza)) + 0.0022f * stoi * Mathf.Sin(1.5f * czas));
            float przechyl = 0.0016f * a * Mathf.Sin(faza) + 0.0009f * stoi * Mathf.Sin(0.43f * czas + 1), kiwniecie = 0.0011f * stoi * (Mathf.Sin(1.5f * czas + 0.6f) + 0.6f * Mathf.Sin(0.67f * czas));
            kamera.transform.SetPositionAndRotation(new Vector3(poz.x, wysokosc + oko, poz.z) + kolysze, Quaternion.Euler(pochyl - kiwniecie * Mathf.Rad2Deg, obrot, przechyl * Mathf.Rad2Deg) * Wstrzas.Obrot(dt));

            var (wnetrze, noc) = Wejscie.Miejsce(poz, dom.efekty);
            Obraz.wnetrze = Mathf.Lerp(Obraz.wnetrze, wnetrze, 1 - Mathf.Exp(-dt * 3));
            Obraz.noc = Mathf.Lerp(Obraz.noc, noc, 1 - Mathf.Exp(-dt * 2));
        }
    }
}
