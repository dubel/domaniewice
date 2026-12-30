# Tryb fabularny: „16:10”

Horror o domu, którego już nie ma. Wersja Unity, wybór „TRYB FABULARNY” w menu. Jedna noc trwa około 20 minut; śmierć cofa do 23:55.

## Pomysł

Bohaterowi gaśnie auto na podwórku starego domu. Jest 16:10. Zbiera części, a w domu trafia na zapiski kogoś, kto miał
dokładnie ten sam kłopot. Po zmroku dom zaczyna żyć własnym życiem, o północy podwórko pęka i wychodzą z niego oni.

**Twist.** Zapiski są jego własną ręką. Wszyscy, którzy łomoczą do drzwi, mają tę samą twarz, tę samą kurtkę i zegarek,
który stanął o 16:10. To on sam z poprzednich nocy: każdy, kto nie odjechał przed świtem, zostaje. Dom rozebrano lata temu
i istnieje tylko tak długo, jak ktoś do niego wraca. Oni nie chcą się włamać. Chcą wrócić do domu.

Dlatego wszyscy przeciwnicy to jeden model, a rękawy bohatera w pierwszej osobie są z tej samej kurtki.

## Czołówka

Około minuty w siedmiu ujęciach: przejazd kolejowy, droga między polami, kapliczka, stacja, wierzba, podjazd i podwórko. Spacja, Enter, E, Esc albo A na padzie
pomijają ją w każdej chwili. Bohater mówi z offu, po co jedzie: przyszedł list, że dom dziadków idzie do rozbiórki i do końca tygodnia można zabrać, co zostało.
Przy wierzbie auto zaczyna stukać, spod maski idzie dym, pod domem silnik gaśnie. Dopiero wtedy bohater patrzy na datę: list ma dwanaście lat, a dom stoi.
Kod: `Intro.cs`; położenie auta i kamery zależy tylko od czasu ujęcia, auto jedzie po `Swiat.trasa`.

## Okolica i mapa

Z prywatnym układem okolicy (docs/POTOK.md) świat jest ciągły: droga, tory, stacja, domy, kapliczka i wierzba stoją tam, gdzie naprawdę. Na stację można pójść pieszo albo
rozłożyć mapę samochodową (Tab, na padzie View) i wybrać cel. Pieszo zegar idzie poza podwórkiem wolniej (0,25 minuty gry na sekundę), a podróż z mapą zabiera czas zależny od odległości,
więc obie drogi kosztują podobnie. Od 22:40 mapa prowadzi już tylko do domu. Po 23:10, tak samo jak na skraju świata, każda droga kończy się na tym samym podwórku.
Mapa i miejsca działają też w zwykłym spacerze. Bez układu (wersja publiczna) na stację prowadzi brama i ściemnienie, a czołówki nie ma.

## Czas

Zegar gry płynie stale (ok. 0,6 minuty gry na sekundę), a cięższe prace i droga na stację zabierają go od razu.
Światło gaśnie płynnie od popołudnia do nocy.

| Godzina | Co się dzieje |
|---|---|
| 16:10 | auto gaśnie; szukanie narzędzi, części, desek, zapisków |
| 18:30 | szarzeje, pierwsze drobiazgi: skrzypnięcie, krok na strychu |
| 19:40 | kredens otwiera się sam |
| 20:15 | telewizor włącza się sam |
| 20:55 | zamykają się drzwi do pokoju |
| 21:30 | przygasa prąd |
| 22:10 | postać za płotem, znika w świetle latarki |
| 22:50 | wszystkie szafki naraz |
| 23:30 | cisza, mgła, psy milkną |
| 00:00 | podwórko pęka, gaśnie prąd, szturm |
| 04:40 | świt |

## Co się zbiera

| Rzecz | Gdzie | Po co |
|---|---|---|
| latarka | schowek auta | światło |
| klucz do świec | sień | naprawa |
| świece zapłonowe | kredens | naprawa |
| cewka zapłonowa | stacja kolejowa (droga kosztuje czas) | naprawa |
| łopata | sień | broń |
| młotek, gwoździe, deski | przy stodole | zabijanie okien i drzwi |
| krzyż | szafa | artefakt |
| zapiski (5) | szuflada, lodówka, szafa, stacja, auto | prawda i ukryte zakończenie |

Poza głównym wątkiem (`FabulaZnaleziska.cs`):

| Rzecz | Gdzie | Po co |
|---|---|---|
| linka z hakami | bagażnik auta | Q przy zamkniętych drzwiach na dwór: spięte biorą połowę ciosów; otwarcie ją odpina |
| kanister | bagażnik auta | Q przy tych samych drzwiach: benzyna za progiem zajmuje się od pierwszego, który w nią wejdzie, i płonie 26 s |
| śruby i haki | bagażnik auta | przybita deska wytrzymuje o 60% więcej |
| obce klucze | sień | jedne z drzwi w okolicy |
| apteczka | obcy dom | raz ratuje przed śmiercią |
| akumulator | otwarty garaż w okolicy | wymiana, gdy światła rozładują stary; bez prądu auto nie odpali |
| kiełbasa | lodówka | dla psa |
| papierosy, termos, gazeta | kuchnia, pokój | nic nie dają, są do użycia |

W wersji bez prywatnej okolicy nie ma obcych domów: akumulator leży przy stodole, apteczka w kuchni, kluczy nie ma.

**Światła auta** (H przy aucie albo E przy reflektorach) spowalniają tych, którzy idą w ich snopie, ale zjadają akumulator.

**Psy.** Po podwórku chodzą dwa bezpańskie. Boją się biegnącego, wołany podchodzi, nakarmiony zostaje przy człowieku i ostrzega szczekaniem.
Po północy tyle nienakarmionych psów, ile minęło dni, zmienia się w ogary: szybsze od zombie, skaczą do gardła, do domu wchodzą tylko przez
otwarte drzwi i wyłamane okna. Kładzie je łopata, krzyż i ogień, po ponad minucie wracają z rozdarcia.

**Latarnia** za podwórkiem świeci od zmroku do świtu, trzepocze i co jakiś czas gaśnie.

**Krzyż** pali ich światłem, ale tylko rozgrzany: ładuje się przy ogniu w piecu i przy lampie naftowej. Dlatego warto
napalić, zanim zgaśnie prąd, i dlatego obrona toczy się wokół kuchni.

**Drzwi i okna** mają wytrzymałość. Uderzane drżą, sypie się z nich pył, pękają deski, w końcu wypadają. Otwarte nie bronią
niczego. Zabicie deską kosztuje czas w dzień i sekundy w nocy. Dwie deski zasłaniają też światło krzyża: albo mur, albo ogień.
Ogień w piecu przygasa co półtorej minuty i trzeba go podsycać.

**Auto naprawione przed północą** daje się odpalić, ale droga zawodzi z powrotem na to samo podwórko. Wyjechać da się dopiero o świcie.

## Zakończenia

1. **Odjazd**: o świcie, naprawionym autem. W lusterku nie ma domu, jest łąka.
2. **Wpuść ich** (ukryte): wszystkie zapiski, obejrzana twarz i otwarte od środka drzwi. Nikt nie atakuje. Wracają do domu.

Kto dotrwa świtu i nie odjedzie, **zostaje**: plansza „DZIEŃ 2”, znowu 16:10 i dom cały. Zostają narzędzia, zapiski, klucze i pies, bagażnik jest znów pełny,
desek przybywa, akumulator słabnie, a noce są coraz trudniejsze (siła ciosów, liczba naraz, więcej ogarów). Początek każdego dnia się zapisuje;
w menu pojawia się „KONTYNUUJ: DZIEŃ N”.

## Muzyka

W dzień i wieczorem grają osobne utwory. Od północy muzyka składa się z czterech warstw o wspólnym tempie (dron, puls, smyki, szał), które wchodzą
i cichną z napięciem: ilu jest blisko, ilu w środku, ile zostało zdrowia (`MuzykaGry.cs`). Głośność i wyłącznik są w menu, w pozycji MUZYKA.

## Trudność

Stroi się ją na botach: `BOT=krzyz CZAS=200 narzedzia/unity.sh proby wywazenie` (boty `bierny`, `deski`, `lopata`, `krzyz`; kod w `Fabula/ProbyFabuly.cs`). Bot stoi w miejscu,
więc człowiek, który się rusza, powinien wypaść lepiej. Wyniki z 30.12.2026, godzina śmierci w kilku przebiegach:

| Bot | Wynik |
|---|---|
| siedzi w pokoju i nic nie robi | 0:45–1:00 |
| zabija okna i drzwi, nie walczy | ok. 1:30 |
| do tego łopata | ok. 1:25 |
| do tego krzyż i pilnowanie ognia | dożywa świtu, najmniej zdrowia 31 i 48 |

## Klawisze

| Klawisz | Działanie |
|---|---|
| E | użyj; dłuższe prace trzeba przytrzymać |
| Tab | mapa okolicy: wybór miejsca prowadzi do niego od razu |
| Q | przytrzymany zabija deską okno albo drzwi, przed którymi stoisz; przy drzwiach na dwór najpierw linka i benzyna |
| H | światła auta: mijania, drogowe, zgaszone |
| lewy / prawy przycisk myszy | łopata / krzyż |
| G | latarka |

## Kod i zasoby

Kod: `unity/Assets/Domaniewice/Fabula/`, shadery `Rozdarcie`, `Czastki` i `Ruchome`. Zasoby powstają poza repo:
`narzedzia/zombie/` (postać i ręce), `narzedzia/fabula_*.py` (przedmioty, kartki, dźwięki, głos), `narzedzia/thalia.py` (auto), `narzedzia/pies.py` (pies), `narzedzia/wnetrza.py` (izba i garaż), `narzedzia/gazeta.py`.
Próby: części `fabula`, `znaleziska`, `psy`, `dni`, `swiat`, `noc`, `konce`, `grunt` i `wycieki`.

### Zmiana głosu bohatera

Głos robi na miejscu Piper z modelem `pl_PL-mc_speech-medium`. Inny polski model z [piper-voices](https://huggingface.co/rhasspy/piper-voices): stała `MODEL` w `narzedzia/fabula_glos.py`, potem
`CZAS=1800 PAMIEC=8G narzedzia/lim.sh python narzedzia/fabula_glos.py [kwestia...]`. Własne nagranie: plik `build/fabula/glos/<id>.ogg` o nazwie kwestii z `Kwestie.json`. Na koniec
`narzedzia/unity.sh metoda Domaniewice.Dodatki.Same` i `narzedzia/unity.sh build`. Szepty zombie powstają z tych samych kwestii w `fabula_dzwieki.py`.
