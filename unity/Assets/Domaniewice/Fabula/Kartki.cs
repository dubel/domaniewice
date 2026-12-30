namespace Domaniewice
{
    /// <summary>Zapiski w kolejności znajdowania: kto je pisał, wychodzi na jaw dopiero na końcu (docs/FABULA.md)</summary>
    public static class Kartki
    {
        public const int ILE = 5;
        static readonly string[] TRESC =
        {
            "Zgasł o 16:10, na środku podwórka. Kręci, ale nie ma iskry.\n\nCewka i świece. Klucz do świec jest w sieni, świece widziałem w kredensie.\nCewkę ma kolejarz na stacji.\n\nZostanę na noc. Co mi szkodzi.",
            "Nie otwierać po północy.\nChoćby prosili.\n\nDrzwi od sieni trzymają najdłużej. Okna pozabijać. Deski leżą koło stodoły, młotek też tam zostawiłem.\n\nPrąd i tak padnie. Napalić wcześniej.",
            "Krzyż jest w szafie.\nZimny to tylko kawałek drewna. Musi się nagrzać przy ogniu, wtedy świeci i oni tego nie znoszą.\n\nŁopatą przewrócisz, ale wstaną.\nPalić, póki leżą.",
            "Naprawiłem. Odjechałem.\nI wjechałem na to samo podwórko.\n\nDo rana nie ma stąd żadnej drogi. Dopiero jak zaszarzeje.\n\nKtóry to już raz? {0}",
            "Obejrzałem jednego z bliska.\nKurtka. Zegarek. Szesnasta dziesięć.\n\nOni nie chcą się włamać. Ktoś ich kiedyś zostawił na dworze.\n\nJeżeli to czytasz, to znowu nie zdążyłem.\nOtwórz nam.",
        };

        public static string Tresc(int numer, int noc) => string.Format(TRESC[numer], Kreski(noc + 3));

        static string Kreski(int n) { var s = ""; for (int i = 1; i <= n && i <= 25; i++) s += i % 5 == 0 ? "/  " : "|"; return s; }
    }
}
