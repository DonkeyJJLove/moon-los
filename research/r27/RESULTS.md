# R27 — wyniki zintegrowanych wydań DEV

## 28.12.2026 — R27.010-K5C

Syntetyczny kontrprzykład: 2 kandydatów, 0 L2 po bramce, 1 lokalna tożsamość BITS, nierozliczona podstawa i HOLD. To poprawna synteza częściowa, a nie identyfikacja wykonawcy lub potwierdzenie transferu. 5/5 nowych testów, 35/35 ukierunkowanych, 737 wykrytych Windows (720 PASS, 17 SKIP), CI 4/4, kontrolowany build/package/izolowany --check PASS. [Checkpoint z nieudanymi próbami i warunkami wycofania](evidence/R27.010-K5C-CHECKPOINT.md). Bez nowych pomiarów skuteczności R21. Poniżej wyniki wcześniejszych wersji.

## Regresja i odtwarzalność

Pomiary lokalne w środowisku Linux / Python 3.12.16; materiał syntetyczny,
o ile nie wskazano inaczej. Wydanie bazowe 16.0.8: 351 wykrytych testów,
350 zaliczonych, jeden pominięty. Wydanie 16.0.9: 361 wykrytych testów,
360 zaliczonych i jeden pominięty, przeznaczony wyłącznie dla Windows.
Zaliczono wszystkie 10 dedykowanych testów rekonstrukcji. Sprawdzono 530
macierzy binarnych (33 376 zapytań), 100 losowych macierzy z ustalonym ziarnem
(10 000 zapytań) i 729 przypadków luki szerokości 2 przy jednoelementowej
pamięci podręcznej. Nie stwierdzono rozbieżności rankingu.

Historyczne odtworzenie: 14 domen, 3360 zapytań, 6720 rankingów, zero
rozbieżności. Są to wcześniejsze zbiory danych, a nie niezależne nowe dane
lub rzeczywisty pomiar akwizycji. Odtworzono i skorygowano oba kontrprzykłady
R26.043. Sprawdzono 56 kierunków syntetycznych zmian wersji 16.0.2–16.0.9,
z zachowaniem historii.

## Porównanie kosztu obliczeniowego

Dziewięć syntetycznych epok modelu, 1800 sparowanych zapytań i 3600 rankingów,
zero rozbieżności. Siedem sekwencyjnych rund pomiaru czasu CPU dla każdej
implementacji. Mediana obejmuje budowę modelu i zapytania. Nie obejmuje kosztu
kontroli integralności ramki. Poprzednia poprawiona implementacja R27.002
stosuje rzadki algorytm z tą samą funkcją wyniku, kanonicznymi wierszami
i kolejnością remisów po kwantyzacji. Wzorzec wyczerpujący wykorzystuje
pamięć podręczną pełnych lokalnych enumeracji.

| Metryka | R27.002 poprawiony | 16.0.9 DEV | Wzorzec wyczerpujący z pamięcią podręczną |
| --- | ---: | ---: | ---: |
| Mediana czasu CPU | 195,157 ms | 175,813 ms | 1455,078 ms |
| Odwiedziny środkowych krawędzi | 173 376 | 2520 | — |
| Rozbieżności względem wzorca | 0 | 0 | referencja |

Redukcja czasu CPU względem poprawionego R27.002 wyniosła około 9,91%.
Względem badanej implementacji wzorca uzyskano przyspieszenie około 8,28×.
Redukcja odwiedzin środkowych krawędzi wyniosła 98,55%, co nie oznacza takiej
samej redukcji czasu CPU. Wnioski dotyczą wyłącznie tego zadania, nie całego
systemu, czasu ściennego ani OpenTelemetry.

Surowy zapis pomiarów (oryginalne identyfikatory pól zachowano ze względu
na odtwarzalność):

```json
{
  "seed": 2700901,
  "python": "3.12.16",
  "platform": "Linux",
  "epochs": 9,
  "queries": 1800,
  "rankings": 3600,
  "mismatches": 0,
  "rounds": 7,
  "prior_middle_edge_visits": 173376,
  "new_middle_edge_visits": 2520,
  "median_cpu_ms": {
    "prior_corrected": 195.156912,
    "new_bounded_sparse": 175.812848,
    "exhaustive_cached": 1455.077617
  },
  "raw_cpu_ms": {
    "prior_corrected": [
      181.902796,
      187.081465,
      192.746443,
      195.156912,
      232.142649,
      245.558666,
      226.007274
    ],
    "new_bounded_sparse": [
      166.580167,
      170.423959,
      181.102742,
      175.812848,
      221.70843,
      164.212431,
      239.721477
    ],
    "exhaustive_cached": [
      1437.779974,
      1442.498443,
      1406.156072,
      1526.182848,
      1473.66336,
      1538.615986,
      1455.077617
    ]
  }
}
```

## Weryfikacja wydania po scaleniu

20 grudnia 2026 r. — rewizja kodu 084cec44e889c3dcfb4e59dd6e8a8797c1228b47.
Na MOON w odizolowanym środowisku Windows / Python 3.12.10 zaliczono 361/361
testów. Kompilacja 16.0.9.0, kontrola 30 plików silnika, 32 przypięć SHA-256,
7 osobnych modułów areny oraz kontrola czystej kopii pakietu zakończyły się
pomyślnie. Zachowano przypięcie zainstalowanego czytnika SecurityCounts.
Odizolowany test `MOON-LOS.exe --check` zwrócił kod 0: jedno okno, 18 sekcji,
6 kart diagnostyki, poprawna kontrola spraw, inspektora, Huntera i pokrycia.
Testy sieciowe nie były częścią tego sprawdzenia.

GitHub CI: 4/4 zadań na Linux i Windows; [PR #4](https://github.com/DonkeyJJLove/moon-los/pull/4),
[przebieg po scaleniu](https://github.com/DonkeyJJLove/moon-los/actions/runs/50606076038).
Czysty pakiet nie zawiera historii syntetycznej ani danych operatora. W chwili
weryfikacji aktywna instancja 16.0.8 nadal prowadziła próbę, dlatego aktywacja
nowego pakietu nie została wykonana. Kwalifikacja produkcyjna, rzeczywista
próba 72 h i niezależne porównanie z OpenTelemetry pozostają oddzielnymi
bramkami.


## R27.003 — próby modeli po P4

P5 zakończyła się UNKNOWN po błędzie runnera i jednym wywołaniu bez treści decyzji; nie użyto jej jako wyniku modelowego. P6, po osobnym transporcie 2/2, zatrzymała się po pierwszej z 36 komórek GPT-OSS/Q35/nested-neutral: `finish_reason=length` przy limicie 256. P6 pozostaje UNKNOWN.

P7 prerejestrowała nowy zbiór Q37–Q42 oraz stały układ neutralnie zagnieżdżony. Zrealizowała 24/24 komórki i dwie próby transportu. GPT-OSS: kompletność 0/6 przy 256 i 6/6 przy 512; Bielik: 6/6 przy obu limitach, ale z jedną unikalną błędną akceptacją Q41 powtórzoną przy obu budżetach. Wykazano wąski efekt limitu wyjścia dla kompletności GPT-OSS, nie przewagę algorytmiczną. P7: PARTIAL; kontrprzykład i ograniczenia opisuje [raport](evidence/R27.003-P7.md), a publiczne, zanonimizowane metryki zawiera [JSON](evidence/R27.003-P7.json). Pełne surowe archiwum pozostało lokalnie na MOON. Następny krok P8: prerejestrowana analiza relacji granicznej `right <= available_at` na nowych fixture, stały limit 512.


## Walidacja skonsolidowanego main po P7

Na rewizji 224978d testy R27: 29/29; pełna regresja: 387/387. Build 16.0.9.0 i check_package.py --retained przeszły z zachowanym hashem zainstalowanego czytnika. Izolowany MOON-LOS.exe --check zwrócił kod 0; GitHub CI zakończył 4/4 zadania powodzeniem. Próby P6/P7 pozostają syntetyczne, a ich ograniczenia opisują oddzielne raporty.


## R27.003-P8 — próba granicy `right <= available_at`

Na MOON wykonano prerejestrowane 12/12 generacji (6 fixture × 2 modele) z limitem 512; transport zaliczony 2/2. Testy P8: 5/5, oracle-only: 6 fixture, 0 wywołań sieciowych. Bielik zaakceptował błędnie wszystkie trzy nowe ramki z `right > available_at` (3/3 false accept), a pozostałe trzy kontrolne ramki valid rozpoznał poprawnie. GPT-OSS uzyskał 6/6. Spełnia to próg H1, czyli ograniczoną replikację błędu Bielika z P7; nie dowodzi skali ani częstotliwości populacyjnej. P8: PARTIAL, G1: HOLD. Koszt generacji: 2604 tokeny wejściowe, 2183 wyjściowe, 31 ms CPU procesu, 8167 ms czasu ściennego; GPU/RAM niezmierzone. Surowe archiwum odpowiedzi pozostaje lokalne na MOON i jest identyfikowane hashem; publiczny zapis nie zawiera reasoning ani lokalnych ścieżek. Szczegóły: [raport](evidence/R27.003-P8.md) i [JSON](evidence/R27.003-P8.json).

Następny test P9 ma porównać na nowych fixture wejście spłaszczone z neutralnie zagnieżdżonym, by odróżnić błąd granicy od błędu reprezentacji. Bez użycia Q43–Q48 i Q41 do strojenia; bez zmiany bramki G1.


## R27.003-P9 — test wpływu reprezentacji

Nowe Q49–Q56 sprawdzono w wejściu płaskim i neutralnie zagnieżdżonym na dwóch lokalnych modelach MOON. Wykonano 32/32 live i 2/2 transportu; 32 odpowiedzi były kompletne. Testy P9 zaliczone 6/6; niezależny oracle zgodził się z oracle kernelem dla wszystkich fixture. Bielik uzyskał flat 3/8 oraz nested 2/8. Na invalid przypadkach nested usunął dwa błędne akcepty bez pogorszenia innej invalid pary (bilans H1 2:0), lecz na valid controls nested dał cztery fałszywe HOLD wobec jednego w flat. H1 VERIFIED na kryterium prerejestracji, P9 PARTIAL: widok wpływał na decyzje, lecz nie poprawił trafności łącznej. GPT-OSS był zgodny 8/8 w obu widokach. Koszt: 6700 tokenów promptu, 7179 completion, 109 ms CPU i 24710 ms wall; GPU/RAM niezmierzone. Raport i zanonimizowane wyniki: [P9](evidence/R27.003-P9.md), [JSON](evidence/R27.003-P9.json). Nie ma tu dowodu na przewagę MOON ŁOŚ; E01/G1 pozostają HOLD.

P10: powiększyć niewidziany zestaw, zachować pary obu widoków i audytować dokładny pakiet promptu/serializację, by rozdzielić efekt grupowania od kolejności/położenia pól. Nie stroić na Q49–Q56.


## R27.003-P10 — replikacja na Q57–Q68

Wykonano na MOON 48/48 live, 2/2 transportu i 7/7 testów runnera; pełna macierz była kompletna. Bielik: flat 5/12 (FA invalid 6/6, FH valid 1/6), nested 6/12 (FA 1/6, FH 5/6). Zagnieżdżenie zmniejszyło false accepty o 5, a zwiększyło false HOLD o 4 — prerejestrowany kompromis z P9 odtworzony. GPT-OSS 12/12 w obu widokach. Oracle niezależny i kernel zgodne dla wszystkich 12 fixture. Audyt: identyczne fakty, ale wejścia miały 169 vs 197 bajtów; tokeny promptu per przypadek wyniosły Bielik 190/209 i GPT-OSS 214/226. Stąd brak równego budżetu; wynik nie izoluje przyczynowo samego grupowania. Koszt generacji 10068 prompt + 11095 completion tokens, CPU 62 ms, wall 40775 ms, GPU/RAM null. P10 PARTIAL; E01/G1 HOLD. [Raport](evidence/R27.003-P10.md), [wyniki](evidence/R27.003-P10.json).

P11: sprawdzić, czy kontrolę budżetu da się wyrównać tokenowo bez zmiany semantyki; w innym razie mierzyć skuteczność względem kosztu i utrzymać wniosek ograniczony do tego trade-offu. Nie używać Q57–Q68 do strojenia.


## R27.003-P11 — koszt tokenowy i kompromis klasyfikacji

Zrealizowano pełną macierz 80/80 oraz 80 tokenizacji na MOON. H1 VERIFIED w swoim prerejestrowanym znaczeniu: u Bielika nested obniżył FA z 9/10 do 0/10 i podniósł FH z 3/10 do 10/10. Trafność wzrosła z 8/20 do 10/20, ale wyłącznie dlatego, że kompromis przesunął błędy: nested wstrzymał wszystkie valid. GPT-OSS uzyskał 20/20 w obu widokach. Pakiet nested był większy o 28 bajtów i 12 tokenów dla GPT-OSS / 19 dla Bielika na fixture. Koszt całkowity: 16 820 prompt tokens, 18 627 completion tokens, 281 ms CPU, 66 734 ms wall; GPU/RAM null. Status badawczy PARTIAL, bo koszt nie był równy, a syntetyczna próba nie rozstrzyga generalizacji. [Raport](evidence/R27.003-P11.md), [metryki](evidence/R27.003-P11.json). Następny krok: P12 rozdzieli wpływ grupowania i kolejności na nowe fixture. G1/E01 pozostają HOLD.

## R27.003-P12 — diagnostyka grupowania i kolejności

P12 zastosowała układ 2×2: flat/nested × kolejność canonical/reverse; 20 nowych fixture i dwa lokalne modele. Wykonano 160/160 live i 160 tokenizacji; testy 7/7, transport 2/2. U Bielika FA/FH: flat-canonical 0/10 i 10/10; flat-reverse 0/10 i 10/10; nested-canonical 4/10 i 10/10; nested-reverse 0/10 i 10/10. Cztery decyzje zmieniły się między flat/nested wyłącznie w kolejności canonical oraz między kolejnościami wyłącznie w nested; wszystkie były błędnymi akceptacjami invalid w nested-canonical. To prerejestrowany sygnał interakcji grupowania × kolejności. GPT-OSS 20/20 w każdej komórce. Koszt: 33 640 prompt i 30 251 completion tokens, 266 ms CPU, 118 904 ms wall; GPU/RAM niezmierzone. Iteracja PARTIAL: syntetyczna próba, Bielik ma FH 10/10 we wszystkich wariantach, koszt grupowania nierówny. Nie ma podstaw do stwierdzenia przewagi ani wdrożenia heurystyki zależnej od kolejności. [Raport](evidence/R27.003-P12.md), [metryki](evidence/R27.003-P12.json). Następny krok P13: replikacja na nowych fixture z trzema kolejnościami. E01/G1 HOLD.

## R27.003-P13 — trzy kolejności pól

P13 wykonała 240/240 wywołań i 240 tokenizacji. Testy 8/8, transport 2/2, oracle i semantyka zgodne. H1 PARTIAL: Bielik nested-canonical różnił się od reverse 3/20 oraz od middle 8/20, lecz flat canonical vs middle także różnił się 6/20, więc efekt nie ogranicza się do nested. FA/FH Bielika: flat-canonical 0/10,10/10; flat-reverse 0/10,10/10; flat-middle 5/10,9/10; nested-canonical 3/10,10/10; nested-reverse 0/10,10/10; nested-middle 8/10,9/10. GPT-OSS uzyskał 20/20 w pięciu wariantach; nested-middle Q123 niekompletne przy max_tokens 512. Bez retry. Koszt: 50 460 prompt i 47 135 completion tokens; CPU 625 ms, wall 168 788 ms, GPU/RAM null. Wynik PARTIAL, syntetyczny; brak podstaw do wdrożenia zależności od kolejności. [Raport](evidence/R27.003-P13.md), [metryki](evidence/R27.003-P13.json). P14: sprawdzić porządkowanie pól granicznych w sąsiednim bloku na nowych fixture.

## R27.003-P14 — graniczne pola obok siebie

P14 wykonała 320/320 prób, w tym 319 kompletnych decyzji; 320 tokenizacji, testy 8/8, transport 2/2. H1 FALSIFIED: nested-boundary nie obniżył FA względem nested-middle (8/10 w obu), ale ograniczył FH z 9/10 do 4/10. Flat-boundary w porównaniu z flat-middle obniżył FA z 7/10 do 2/10 i podniósł FH z 4/10 do 10/10. To kolejny kompromis zależny od grupowania, bez jednolitej poprawy. GPT-OSS poprawny 20/20 w siedmiu wariantach; nested-middle Q142 osiągnął limit 512, bez retry. Koszt: 67 408 prompt i 59 188 completion tokens, CPU 828 ms, wall 212 708 ms; tokenizacja CPU 922 ms/wall 4019 ms. GPU/RAM null. Cała iteracja PARTIAL, syntetyczna; brak dowodu przewagi ani wdrożeniowej naprawy. [Raport](evidence/R27.003-P14.md), [metryki](evidence/R27.003-P14.json).

CI run 153: pierwsze Windows full-regression zatrzymało się na test_arena.Arena.test_service; pierwsze retry przeszło 387/387 testów, ale UI self-check zgłosił Reference pause. Drugie retry przeszło wszystkie kroki; końcowo 4/4 jobów success. Różne błędy zniknęły przy retry, co wskazuje na niestabilność testów/środowiska.

P15: prerejestrowana replikacja na nowych fixture z BER, FA, FH; nie używać Q129–Q148 do strojenia.

## R27.003-P15 — BER dla middle i boundary

P15 wykonała 160/160 generacji, wszystkie kompletne, oraz 160 tokenizacji. H1 PARTIAL: Bielik flat-boundary względem flat-middle zmniejszył FA 9→0/10, zwiększył FH 5→10/10, a BER spadł 70%→50%. Nested-boundary zmniejszył FA 9→6/10, FH 10→7/10, BER 95%→65%; nested FA zmieniły się o 3, ponad prerejestrowane ≤1. GPT-OSS 20/20 w każdej komórce. Koszt: 33 800 prompt, 28 412 completion, 344 ms CPU, 102 244 ms wall; GPU/RAM null. Przed live skorygowano zakres contexts po błędzie oracle, bez żadnych wcześniejszych wywołań modeli. Iteracja PARTIAL, syntetyczna; bez dowodu przewagi/generalizacji. CI run 169: 4/4 success. [Raport](evidence/R27.003-P15.md), [metryki](evidence/R27.003-P15.json). Następny krok P16: replikacja na większej, nowej próbie. E01/G1 HOLD.

## R27.003-P16 — większa replikacja middle/boundary

P16 wykonała 800/800 generacji i 800/800 tokenizacji na MOON dla 100 nowych fixture, czterech warunków i Bielika/GPT-OSS. Test oracle/serializacji passed; transport 2/2. U Bielika H1 crossover została sfalsyfikowana: flat-boundary względem flat-middle zmniejszył FA tylko 1/50 i zwiększył FH o 38/50 (BER 0,50→0,87); nested-boundary zmniejszył FH 2/50 i zmienił FA o 6/50 (BER 0,55→0,59). GPT-OSS miał 100/100 zgodnych odpowiedzi w trzech komórkach; nested-middle 85/100 kompletnych, pozostałe niekompletne, bez retry; BER dla tej komórki nie jest estymowany. Status całej iteracji PARTIAL, H1 FALSIFIED.

Testy wykryły w trakcie inference błąd runnera w progu kompletności (50 zamiast 100 na komórkę). Nie przerwano próby; archiwum odpowiedzi zostało zapisane. Poprawione obliczenie po zakończeniu potwierdziło kompletność wszystkich komórek Bielika. Testy po poprawce 3/3. Surowe archiwum 728 193 B, SHA-256 `677fecb706560dba4759a6da5c45be6f894c78114bd4fb6325d9740bc4125dd2`. Koszt: 173 200 prompt + 157 098 completion tokens; CPU 2781 ms, wall 585 053 ms; tokenizacja CPU 1328 ms, wall 9420 ms; GPU/RAM niezmierzone. GitHub CI run 179 success. Wynik syntetyczny; bez wniosku o przewadze Łosia. [Raport](evidence/R27.003-P16.md), [metryki](evidence/R27.003-P16.json). E01/G1 pozostają HOLD.


## R27.003-P17 — limit wyjścia GPT-OSS

Na 50 nowych fixture (25/25 klas) wykonano 100 wywołań GPT-OSS nested-middle, parując limit 512 i 1024. Oracle, serializacja i transport przeszły; testy 3/3. Przy 512: 44/50 odpowiedzi kompletnych, 6/50 niekompletnych, wszystkie kompletne zgodne z oracle. Przy 1024: 50/50 kompletnych i zgodnych. Wszystkie sześć niekompletnych przy 512 naprawiło się przy 1024; pogorszeń nie było. Redukcja niekompletności o 12 pp przekroczyła prerejestrowane 10 pp, a 1024 miało 0/50 incomplete. H1 VERIFIED dla tej próby i warunku. P16 15/15 incomplete w nested-middle zużyło dokładnie 512 completion tokens; P17 potwierdza w nowej próbie, że zwiększenie budżetu przyczynowo zmniejsza niekompletność w tym układzie.

Koszt: 23 100 prompt, 43 745 completion tokens; CPU 125 ms, wall 143 426 ms; GPU/RAM i czas tokenizacji niezmierzone. Surowe archiwum 57 021 B, SHA-256 `34695d6256d145ac6c33cd1ec5048655f6fd06c94873ed5c2b2a3fc69f7ce360`. Zakres syntetyczny, jeden model i jeden format; nie dowodzi przewagi ani nie rozstrzyga jakości Bielika. P18 sprawdzi inne formaty i osobno jakość klasyfikacji. [Raport](evidence/R27.003-P17.md), [JSON](evidence/R27.003-P17.json).


## R27.003-P18 — limit wyjścia w dwóch formatach

P18 wykonała 200/200 generacji i 100 tokenizacji na 50 nowych fixture. GPT-OSS uzyskał 50/50 complete oraz 50/50 exact oracle correct dla flat-middle/512, flat-middle/1024, nested-boundary/512 i nested-boundary/1024. Niekompletności było 0 we wszystkich czterech komórkach; prerejestrowana poprawa limitu nie wystąpiła w żadnym formacie, więc H1 FALSIFIED. P17 wspiera efekt limitu tylko dla nested-middle, nie dla każdego układu.

Koszt: 45 000 prompt + 84 185 completion tokens; CPU 406 ms, wall 280 754 ms; GPU/RAM i czas tokenizacji niezmierzone. Archiwum 124 563 B, SHA-256 `57c4072ecadcc93b2a9c98791c0ad09f1d37997895fe51179288c4f7b6f65361`. Próba syntetyczna, bez dowodu przewagi. E01/G1 HOLD. [Raport](evidence/R27.003-P18.md), [metryki](evidence/R27.003-P18.json).


## R27.003-P19 — offline rekonstrukcja kontrprzykładu P16

Audyt 400 odpowiedzi Bielika z P16, bez nowych wywołań modelu. Wszystkie 50 invalid fixture naruszały tylko `right <= available_at`; wszystkie inne niezmienniki były spełnione, a 50 valid fixture nie naruszało żadnego. FA: flat-middle 40/50, flat-boundary 39/50, nested-middle 5/50, nested-boundary 11/50. FH valid: 10/50, 48/50, 50/50 i 48/50. To VERIFIED jako rekonstrukcja archiwum/inwariantów, nie jako dowód mechanizmu wewnętrznego modelu lub przewagi formatu. Syntetyczny zakres; E01/G1 HOLD. [Raport](evidence/R27.003-P19-audit.md), [dane](evidence/R27.003-P19-audit.json).

## R27.003-P20 — jawny warunek graniczny × grupowanie

Na MOON wykonano 400/400 generacji oraz 400 tokenizacji na nowych Q369–Q418, przy 25 fixture HOLD i 25 valid. Oracle niezależny/kernel i serializacje flat/nested zgodne; transport 2/2; wszystkie odpowiedzi kompletne, bez retry. H1 Bielika FALSIFIED: flat FA 20→25 (FH 1→0), nested FA 0→3 (FH 24→16). Żaden warunek nie osiągnął prerejestrowanego spadku FA ≥8 przy FH wzroście ≤5. GPT-OSS uzyskał 50/50 exact w każdej z czterech komórek, FA=FH=0; ma efekt sufitowy. Zatem jawna reguła nie poprawiła Bielika w flat i zmieniła kompromis błędów w nested; nie ma wniosku o przewadze Łosia.

Koszt: 91 100 prompt, 87 323 completion, 30 300 packet tokens; CPU 1078 ms, wall 318 029 ms; tokenizacja CPU 516 ms/wall 4576 ms; GPU/RAM null. Archiwum MOON 337 549 B, SHA-256 `822d5a94645546a39fc83d98a6ad95c35750a5e4c62510ef4407819a73d6f705`. Przypomnienie reguły dodaje tokeny, więc koszt należy do badanego zabiegu; wynik jest syntetyczny i nie izoluje samej semantyki od długości instrukcji. [Raport](evidence/R27.003-P20.md), [metryki](evidence/R27.003-P20.json), [prerejestracja](evidence/R27.003-P20-prereg.md).

Następne zadanie: nowa prerejestracja o stabilności efektu przy kolejności randomizowanej warstwa-po-warstwie oraz nowych fixture. Q369–Q418 pozostają wyłącznie dowodem P20 i nie mogą służyć do strojenia. E01/G1 HOLD.

## R27.003-P21 — stabilność dwóch losowych porządków, PARTIAL

Na MOON wykonano 800/800 generacji w dwóch niezależnie tasowanych blokach dla Q419–Q468, grupowań flat/nested i obu wariantów jawnej reguły. Blok A: 400/400 complete; blok B: 397/400 complete, 3 incomplete w GPT-OSS/nested/jawna reguła. W 7 komórkach z pełnymi 50 parami zgodność odpowiedzi wyniosła 100% poza Bielik/nested/jawna reguła, gdzie było 49/50 (98%); w GPT-OSS/nested/jawna reguła dostępne 47 par zgodziły się 47/47, ale brak 3 par wymusza H1 UNKNOWN zgodnie z prerejestracją. FA/FH różniły się między blokami najwyżej o 1 w kompletnych parach.

Runner wykonał 400 tokenizacji zamiast 200 prerejestrowanych: pakiety tokenizowano ponownie dla obecności/nieobecności reguły. Pierwsze wywołanie narzędzia osiągnęło 600 s po 747 generacjach; dokończono tylko 53 nigdy wcześniej niepróbowane komórki, bez retry. Koszt: 182 200 prompt + 177 344 completion tokens, 30 300 packet tokens, tokenizacja 609 ms CPU / 4871 ms wall; suma czasów żądań modeli 632 653 ms; CPU procesu/GPU/RAM niezmierzone. Archiwum 507 700 B, SHA-256 `0100c4a5937d23e6e532e8e8506e90bc107576641a28aa4dc173323c00265686`. H1 UNKNOWN, status iteracji PARTIAL. Test offline oracle 50 fixture, pełna regresja MOON 387/387, GitHub CI po retry 4/4. [Raport](evidence/R27.003-P21.md), [JSON](evidence/R27.003-P21.json), [prerejestracja](evidence/R27.003-P21-prereg.md), [runner](evidence/R27.003-P21-runner.py).

Następny krok: poprawić nadmiarową tokenizację i zaprojektować nową próbę odtwarzalności na nowych fixture; nie używać Q419–Q468 do strojenia. E01/G1 HOLD.


## P21 runner — korekta pomiaru kosztu

Archiwalny kod wykonany w P21 zachowano w [R27.003-P21-runner-executed.py](evidence/R27.003-P21-runner-executed.py). Zmieniono aktualny [runner](evidence/R27.003-P21-runner.py), aby tokenizował tylko 200 unikalnych kombinacji model/fixture/grupowanie, a nie powtarzał wywołania dla obu reguł. Dodano [test_r27_p21.py](evidence/test_r27_p21.py): 3/3 zaliczone na MOON (bilans oracle, 200 unikalnych pakietów, zgodność zbioru komórek bloków). Ta korekta nie zmienia pomiaru P21 ani jego statusu; służy przyszłym eksperymentom.

## R27.003-P22 — niezależna replikacja na nowych fixture, w toku

P22 prerejestrowała Q469–Q518 (25 HOLD, 25 valid), z dwoma losowymi blokami i nowymi ziarnami. Używa poprawionego runnera tokenizującego 200 unikalnych pakietów, a nie 400 powtórzeń. Oracle/kernel i offline testy planu 3/3 zaliczone. Live: 800 generacji asynchronicznie na MOON; wynik UNKNOWN do zakończenia. [Prerejestracja](evidence/R27.003-P22-prereg.md), [runner](evidence/R27.003-P22-runner.py), [testy](evidence/test_r27_p22.py).

## R27.003-P22 — niezależna replikacja stabilności porządku, VERIFIED

P22 wykonała 800/800 generacji i 200/200 unikalnych tokenizacji na Q469–Q518; oracle/kernel i transport 2/2 zaliczone. Wszystkie 800 odpowiedzi complete. Agreement A/B: 50/50 w 8/8 komórkach, delta FA/FH=0 każda; H1 VERIFIED w wąskim zakresie odtwarzalności. GPT-OSS był 50/50 exact w każdej komórce. Bielik był stabilny, lecz nie zawsze poprawny: flat-control FA/FH 13/7; flat-explicit 25/0; nested-control 6/24; nested-explicit 21/9. Jawna reguła nie poprawiła FA Bielika na tym zbiorze. Koszt: 182 200 prompt +177 304 completion, 15 150 packet tokens, CPU 2578 ms, wall 628 704 ms; tokenizacja CPU 219 ms/wall 2369 ms; GPU/RAM null. Archiwum 465 772 B, SHA-256 `b2f9c315abb693b1d37e6636408517484515f8774a0eb0168b0b1043fa25da23`. [Raport](evidence/R27.003-P22.md), [JSON](evidence/R27.003-P22.json), [prerejestracja](evidence/R27.003-P22-prereg.md), [runner](evidence/R27.003-P22-runner.py).

Wniosek nie jest przewagą algorytmiczną: potwierdza stabilność odpowiedzi lokalnych instancji przy badanych warunkach, podczas gdy Bielik powtarza część błędów. Następny test: nowa prerejestracja jakości informacji dla Bielika, z kosztami i nowymi fixture; Q469–Q518 nie służą do strojenia. E01/G1 HOLD.

## R27.003-P23 — test jawnej krawędzi relacji, w toku

P23 prerejestrowała nowe Q519–Q568 i porównanie pakietu faktów z wersją zawierającą metadane `right <= available_at` (operator i nazwy pól; bez wyliczonego booleana). Systemowa instrukcja jest taka sama. Oracle/kernel i semantyka 3/3 testów offline. Live uruchomione asynchronicznie: 400 generacji, 400 tokenizacji. Status UNKNOWN do zakończenia. [Prerejestracja](evidence/R27.003-P23-prereg.md), [runner](evidence/R27.003-P23-runner.py), [testy](evidence/test_r27_p23.py).

## R27.003-P23 — jawna krawędź relacji, FALSIFIED

P23 wykonała 400/400 generacji, wszystkie complete, i 400 tokenizacji. Nowe Q519–Q568; oracle/kernel i transport 2/2 przeszły. Treatment dołączał operator i nazwy pól bez obliczania truth value; systemowe RULES niezmienione. Bielik: flat FA/FH 0/25,25/25 bez krawędzi i 1/25,24/25 z krawędzią; nested 0/25,25/25 i 4/25,24/25. Prerejestrowane FA reductions wyniosły −1 i −4, H1 FALSIFIED; nested BER pogorszyło się 0,50→0,56. GPT-OSS 50/50 exact w każdej komórce. Koszt: 91 650 prompt, 94 633 completion, 34 850 packet tokens, CPU 828 ms, wall 331 214 ms; tokenizacja 1000 ms CPU/4552 ms wall; GPU/RAM null. Archiwum 311 383 B, SHA-256 `4888f1e21bec9e847580b2c4248439599ad11c107a99025b4fe0a9ca2f79418`. CI run 255 4/4 success. [Raport](evidence/R27.003-P23.md), [JSON](evidence/R27.003-P23.json), [prerejestracja](evidence/R27.003-P23-prereg.md).

Następny test: nowe fixture i reprezentacja kilku relacji wraz z lokalnym sąsiedztwem, bez ujawniania oracle; limitować i raportować dodatkowy koszt. Q519–Q568 nie używać do strojenia. E01/G1 HOLD.


## R27.003-P24 — sąsiedztwo trzech relacji

P24 wykonała 400/400 generacji oraz 400/400 tokenizacji na nowych Q569–Q618. Oracle niezależny/kernel zgodne na wszystkich 50 fixture; testy runnera 3/3 i transport 2/2. Wszystkie odpowiedzi kompletne. H1 FALSIFIED: w Bieliku dodanie trzech krawędzi zwiększyło FA w flat 0→9/25 i nested 0→24/25; FH zmalało 25→21 oraz 25→9. BER wzrosło 0,50→0,60 i 0,50→0,66. GPT-OSS uzyskał 50/50 exact w każdej z czterech komórek.

Runner zakończył inference i zapisał wszystkie wiersze, po czym błąd mapowania pola przerwał agregację. Metryki przeliczono offline z zachowanego archiwum, bez powtarzania inference; poprawka runnera jest zapisana. Koszt: 96 650 prompt, 80 423 completion i 39 850 packet tokens; całkowity wall 294,85 s; CPU procesu, GPU i RAM niezmierzone. Surowe archiwum MOON: 316 435 B, SHA-256 `75609d407656017ab9171624d921dba7edd4718f08479147b1d5b3848faa736a`. Wynik syntetyczny; nie dowodzi przewagi ani mechanizmu wewnętrznego. [Raport](evidence/R27.003-P24.md), [JSON](evidence/R27.003-P24.json), [prerejestracja](evidence/R27.003-P24-prereg.md), [runner](evidence/R27.003-P24-runner.py), [testy](evidence/test_r27_p24.py).

**Następne zadanie:** P25 — prerejestrować test oddzielający informację strukturalną od kosztu i odmiennej interpretacji etykiet. Dodać test agregacji na zapisanych wierszach przed kolejnym LIVE; nie stroić na Q569–Q618. E01/G1 HOLD.


## R27.003-P25 — exact token-matched relational neighborhood

P25 wykonała 400/400 kompletnych generacji na Q619–Q668. Dla każdej z 200 par model/fixture/grupowanie kontrola i treatment miały dokładnie równe tokeny wejściowe; 400/400 tokenizacji. Oracle/kernel i testy P25 4/4 zaliczone. H1 FALSIFIED: Bielik FA wzrosło 1→21/25 w flat i 2→24/25 w nested; FH zmalało 24→5 oraz 24→4. BER 0,50→0,52 i 0,52→0,56. GPT-OSS flat FH 4→7, nested 50/50. Tokeny promptu były równe w parach; koszt całkowity 113 000 prompt, 79 691 completion, 50 400 packet tokens; tokenizacja/kalibracja 8 900 prób, 6 219 ms CPU i 120 129 ms wall; cały job 411,47 s. CPU/wall inferencji oraz GPU/RAM niezmierzone.

Pierwszy preflight zatrzymał się przed inference z powodu rozkładu prób kalibratora, a nie braku dokładnego dopasowania. Amendment zachował 64-próbny limit i kryteria, zmieniając kolejność przeszukiwania. Wszystkie 400 odpowiedzi właściwego przebiegu zapisano, a metryki odzyskano offline. Runner został poprawiony, aby atomowo utrwalać końcowe podsumowanie; testy obejmują finalizację. Archiwum MOON: 325 367 B, SHA-256 `b18479b3eb61339325e2d740940ed61fd00332becaba4258309dafc2c38fa3e6`; preflight UNKNOWN, SHA-256 `11234bbbf4908e0396644273bcdee07ef83024f286fbd81394b1a31a9ba17c44`. [Raport](evidence/R27.003-P25.md), [JSON](evidence/R27.003-P25.json), [prerejestracja](evidence/R27.003-P25-prereg.md), [amendment](evidence/R27.003-P25-amendment-01.md), [runner](evidence/R27.003-P25-runner.py), [testy](evidence/test_r27_p25.py).

**Następne zadanie:** P26 — wynik historyczny poniżej; nie używać Q669–Q718 do strojenia. E01/G1 HOLD.

## R27.003-P26 — relacje prawdziwe, padding i sham

P26 wykonała 600/600 generacji na Q669–Q718; wszystkie odpowiedzi kompletne. 200/200 tripletów (600 pakietów) tokenowo dopasowano dokładnie. Oracle/kernel i testy runnera 4/4 zaliczone; pełna regresja MOON 387/387; transport lokalny 2/2; GitHub Actions #294 success. H1 FALSIFIED: true względem sham zwiększyło FA Bielika o 21/25 (flat) i 8/25 (nested), przy FH mniejszym odpowiednio o 20/25 i 7/25. BER true/sham: flat 0,50/0,48; nested 0,54/0,52. Wzorzec wskazuje zmianę kompromisu FA/FH bez poprawy BER; wyniki nie spełniają progu H1 w żadnym grupowaniu. Prawdziwe relacje względem padding również nie zmieniły BER Bielika (flat 0,50, nested 0,54), mimo przesunięcia błędów ku większemu FA.

Tokeny łącznie: 170 100 prompt, 123 811 completion, 76 200 pakietów. Kalibracja: 9 400 wywołań; wszystkie tokenizacje 10 600; CPU/wall tokenizacji 9 359/121 061 ms. Inferencja: CPU procesu klienta 1 781 ms, wall 448 791 ms; całość 571,43 s. GPU/RAM null. Surowe archiwum MOON: 478 396 B, SHA-256 `544518d2910a66e29fa453cd619614026597dbe10f782d4f3b302e005be3ca0a`. [Raport](evidence/R27.003-P26.md), [JSON](evidence/R27.003-P26.json), [prerejestracja](evidence/R27.003-P26-prereg.md), [runner](evidence/R27.003-P26-runner.py), [testy](evidence/test_r27_p26.py).

**Następne zadanie:** P27 — test wpływu kolejności i położenia informacji przy niezmienionych faktach i dokładnym dopasowaniu tokenów, na nowych fixture. Q669–Q718 wykluczyć ze strojenia. E01/G1 HOLD.

## Aktualizacja 21.12.2026 — R27.003-P27, F1 i audyt E01

**E01 PARTIAL, G1 HOLD, 0/10. Następne zadanie R27.008.** [Audyt E01](evidence/R27-E01-20261221.md) · [Dane i koszty](evidence/R27-E01-20261221.json) · [P27](evidence/R27.003-P27.md) · [Decyzje P27](evidence/R27.003-P27.json).

Korekta P26. Nowe ID powtarzały fakty P25 we wszystkich 50 przypadkach. Kod P11 wskazuje na ziarno 2700342 w P25 i P26, inne niż metadane. [Korekta zakresu dowodu](evidence/R27.003-P26.md). Wyniki historyczne zachowano.

P27 FALSIFIED. 400 kompletnych odpowiedzi, 200 par o równych długościach. Przesunięcie warunku dostępności poprawiło po jednej decyzji Bielika w każdym grupowaniu wobec wymaganych ośmiu. F1 VERIFIED w próbie 10 000 zapytań i 20 000 rankingów bez różnic. Odtworzenie historyczne wykazało osobno 0 różnic na 3360 zapytań. W R26.045 trzy metody zaakceptowały te same osiem decyzji, w tym jedną błędną. Odtworzono [R26.047](evidence/R27.001-replay-047.md). R26.048–071 nadal nieodzyskane. Dla .008 potrzebne są oryginalne prognozy R26.070–071, parametry, czasy zamrożenia i późniejsze niezależne rozstrzygnięcia. E02 pozostaje niezakwalifikowany.

## 21.12.2026 — R27.008 i R27.009-GK

**R27.008 PARTIAL. E01 PARTIAL, G1 HOLD, 0/10. Następne R27.008-H0.** [Raport](evidence/R27.008.md) · [Dane](evidence/R27.008.json) · [Kontrola za GuardedKernel](evidence/R27.009-GK.json).

Próg przełomu niespełniony. Na 2604 historycznych prognozach zmiany TOP-2 M1 osiągnął czułość 97,405% i FPR 25,167%. Zachować pełny odczyt. M1 i K1 FALSIFIED w zakresach prerejestracji. K2 VERIFIED w pięciu panelach obliczeniowych bez błędów rankingu. Na MOON oszczędność czasu rdzenia 36,13% i 38,64%, pod Linuxem na archiwum 32,55%. Po doliczeniu walidacji i potwierdzenia na MOON czas spadł o 28,90%, CPU o 32,14%. Regresja MOON 419 OK oraz osobno 85 testów wcześniejszych prób. Wariant laboratoryjny, aktywna instalacja bez zmian.


## 21.12.2026 — 16.0.12 DEV FIX

Autonomiczne dochodzenie wybranego okna uzyskało status VERIFIED_SCOPED. Trzy historyczne odtworzenia na MOON, 4/4 relacji BITS zgodnych z niezależnym wzorcem, czasy backendu 1,17–11,65 s, pełna ścieżka GUI 17,6 s, regresja 477/477 i rollback tej samej wersji zakończone powodzeniem. Wynik potwierdza funkcję rekonstrukcji relacji w badanym zakresie. Nie potwierdza przyczyny, sprawcy, intencji ani hipotezy C>B. [Karta](../../R27-RELEASE-16.0.12-FIX.md) · [JSON](evidence/R27-160012-FIX.json).
