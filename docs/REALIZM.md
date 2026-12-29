# Pomysły na większy realizm (27.12.2026)

Do decyzji, nic z tego nie jest zaczęte. Zysk, koszt GPU i nakład pracy to szacunki bez pomiarów. Źródła przejrzane głównie z wyników wyszukiwania. Zapas: klatka trwa ok. 9–10 ms z 16,7 ms (Radeon 860M, 1600×900).

Wniosek: najwięcej dadzą geometria, roślinność i zużycie powierzchni, nie ray tracing. Światło rozproszone już pochodzi z path tracingu, tylko wypalonego.

## Co zrobić

| # | Co | Zysk | Koszt GPU | Praca |
| --- | --- | --- | --- | --- |
| 1 | Pole i trawa: teraz jednolita, neonowa zieleń. Kępy, zmienny kolor, przeświecanie | duży | 0,5–1,5 ms | średnia |
| 2 | Drzewa i pędy: gałęzie to gładkie rurki, pędy mają jeden kolor. Kora, drobne gałązki, różne odcienie | duży | 0,3–1 ms | średnia |
| 3 | Zużycie: fazowane krawędzie, kurz na poziomych płaszczyznach, wytarcia przy klamkach, zmienna szorstkość | duży | ok. 0 | średnia + bake |
| 4 | Izby: sfalowana tapeta, brud w narożnikach, zacieki, krzywe listwy | duży | ok. 0 | średnia + bake |
| 5 | Kwiaty na tapecie: na kadrach z trailera zbyt białe, jakby świeciły | średni | 0 | mała |
| 6 | „Kamera z 2013”: dynamika, balans bieli, ostrzenie i kompresja dobrane do nagrań, włączane klawiszem | średni | ok. 0,3 ms | mała |
| 7 | Pyłki i owady na dworze pod słońce, kilka dużych, nieostrych drobin blisko kamery (kurz w smugach w izbach już jest) | średni | ok. 0,1 ms | mała |
| 8 | Kałuże i krople na szybach w deszczu | średni | 0,3–0,8 ms | średnia |
| 9 | Głębia ostrości, tylko w trailerze i trybie zdjęcia | średni | 0 w spacerze | mała |

Opcjonalnie tryb zdjęcia: w bezruchu obraz dolicza się path tracingiem przez kilkadziesiąt sekund ([three-gpu-pathtracer](https://github.com/gkjohnson/three-gpu-pathtracer), WebGL 2). Wymaga przeniesienia naszych materiałów.

Zdjęć z bliska nic z tego nie zastąpi (docs/RAPORT.md, punkt 7).

## Kolejność

1. Bez bake'u: 1, 2, 5, 7.
2. Z jednym wspólnym bake'iem (ok. 50 min): 3 i 4.
3. Na koniec 6, potem ewentualnie 8 i tryb zdjęcia z 9.

## Czego nie robić

- **Ray tracing na żywo:** w WebGPU to nadal [propozycje](https://www.w3.org/groups/wg/gpu/activity/2026/). Zyskałyby głównie odbicia, cienie od ognia i reakcja światła na zamykane drzwi.
- **Rybie oko i kołysanie jak w grach bodycam:** nie pasuje do nastroju, a gracze skarżą się na [mdłości od kołysania](https://forums.ea.com/discussions/battlefield-6-general-discussion-en/head-bobbing-and-camera-shake-causing-nausea/12760421). Realizm Unrecord prasa tłumaczy głównie [ekspozycją](https://www.pcgamer.com/unrecord-announcemen/) i [artefaktami kompresji](https://www.digitaltrends.com/computing/unrecord-took-internet-by-storm/), stąd punkt 6.
- **Gaussian splatting całego domu:** [działa w three.js](https://github.com/sparkjsdev/spark), ale światło jest wtopione, więc odpadają pory dnia, burza i żarówka. Rozmycie z ręki to [osobny problem](https://arxiv.org/pdf/2403.13327).
- **SSGI:** liczyłby drugi raz światło, które jest wypalone dokładniej.
- **Filtr AI na obraz:** metoda Intela potrzebowała ok. [0,5 s na klatkę na RTX 3090](https://www.techspot.com/news/89671-intel-applied-machine-learning-gta-v-looks-real.html).
- **Wyostrzanie tekstur AI:** [Real-ESRGAN](https://github.com/xinntao/real-esrgan) działa lokalnie, ale dorysowuje szczegóły. Dopuszczalne na korze, nie na pamiątkowych przedmiotach.

Za punktami 3–4 przemawia też [raport TU Wien](https://www.cg.tuwien.ac.at/research/publications/2007/TR-186-2-07-09/TR-186-2-07-09-TR.pdf): modele komputerowe są zwykle zbyt idealne, by uchodzić za prawdziwe.

## Wersja Unity (29.12.2026)

Gotowce Unity (HDRP, Surface Cache GI, STP, ray tracing) nic tu nie dają: światło jest wypalone dokładniej, a ray tracingu Unity na Linuksie nie wystawia, choć karta go ma. Zysk dają ruch i mikrogeometria, we własnym potoku.

| # | Co | Stan |
| --- | --- | --- |
| 1 | Wiatr w drzewach, pnączach i trawie | zrobiony |
| 2 | Relief (teselacja albo parallax) na korze, deskach, cegle i ziemi; trzeba dorobić mapy wysokości | do decyzji |
| 3 | Gęstsza trawa i zboże, źdźbła instancjonowane na GPU | do decyzji |
| 4 | GTAO i cienie kontaktowe | do decyzji |

### Wiatr

- **Sprężyny zamiast fali.** Pierwsza wersja wychylała rośliny sinusem zależnym od miejsca i wyglądały jak pod wodą: cała korona falowała wolno i zgodnie. Teraz pnie, konary, grubsze gałęzie i płaty pnączy (6068 sztuk) są tłumionymi sprężynami (`Wiatr.cs`). Podmuch odgina je szybko, a potem wracają i dogasają, każda we własnym tempie (0,3–3,4 Hz, im dłuższa, tym wolniej).
- **Podmuchy** to szum niesiony przez podwórko z prędkością wiatru, z ciszami między nimi. Tak samo kładzie się trawa. Siła: mgła 0,3, zwykły dzień 1, deszcz 1,4, burza 2,4. Szum wiatru w głośnikach idzie za podmuchem na podwórku.
- **Drobne gałązki i karty z liśćmi** drżą w 2–6 Hz, każda z własną fazą i kierunkiem. Mocniejszy wiatr daje szerszy ruch, a nie szybszy.
- **Hierarchię gałęzi odtwarza import** (`WagiWiatru.cs`) z siatek: gałąź to osobna rurka i zaczyna się na osi tej, z której wyrasta. Bake zostaje bez zmian. Pnącza ruszają się tym mocniej, im dalej wiszą od ściany.
- **TAA dostaje wektory ruchu roślin.** Bez nich ruchome pędy się rozpadały.
- **Koszt w 2880×1920:** karta 0,4–0,9 ms, procesor 0,3–0,8 ms.
- **Ograniczenia:** wypalone cienie gałęzi stoją w miejscu. Liście na jednej karcie ruszają się razem. Pole za pasem zboża i daleki las stoją.
- `-wiatr 0` wyłącza ruch, a zrzuty mają go wyłączonego, żeby dały się porównywać ze stroną. `-zrzuty katalog -klatki 240` zapisuje film klatka po klatce, bo ruchu nie da się ocenić z jednego kadru.
