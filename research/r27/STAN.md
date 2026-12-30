# Stan programu R27 — 29 grudnia 2026 r.

## R27.010-K5C — konsolidacja funkcjonalna 16.0.13 DEV

[Checkpoint i dowody](evidence/R27.010-K5C-CHECKPOINT.md). PR #9 scalony, CI #408 4/4. K5C VERIFIED_SCOPED w zakresie prezentacji i rozdzielenia ustaleń; **E01 PARTIAL, G1 HOLD** (ostatni opublikowany audyt wskazał 0/10; nie przeliczano go w tej aktualizacji). R21 niezakwalifikowany. Następny proponowany falsyfikator K5D: wieloobiektowe wiązanie i niezależny dowód skutku/generacji, bez zmiany zamrożonego protokołu K5. Porządek maszynowy pozostaje rejestrem formalnego programu; otwarte zadania nie są automatycznie zamykane przez checkpoint aplikacji.

## R27.010-K5D-O4 — komponentowa semantyka 0/1/N

[Checkpoint O4](evidence/R27.010-K5D-O4-CHECKPOINT.md) zachowuje negatywny
wynik O3 i dodaje wyłącznie badawcze API komponentowe. Zamrożona syntetyczna
próba: 2048/2048 scenariuszy i 720/720 permutacji zgodnych w trzech lustrach,
bez cross-joinów. **Produkt nie jest zintegrowany, E01 PARTIAL, G1 HOLD, R21
niezakwalifikowany.** Następny falsyfikator O5 obejmuje kolizje między typami
identyfikatorów, duplikaty, nakładające się ścieżki i skalę co najmniej czterech
równoległych komponentów.

## R27.010-K5D-O5 — granice komponentów i konflikt record ID

[Checkpoint O5](evidence/R27.010-K5D-O5-CHECKPOINT.md) dokumentuje negatywny
test falsyfikacyjny O4 na kolizjach typowanych identyfikatorów, duplikatach,
konfliktach record ID, nakładających się ścieżkach i czterech równoległych
komponentach. Zamrożona próba: 4096/4096 scenariuszy i 1024/1024 permutacje
zgodne w trzech implementacjach, zero fałszywych połączeń; konflikt record ID
zamyka cały scenariusz, a konflikt lokalny nie usuwa czterech poprawnych
komponentów. **Nie zmieniono kodu produktu, wersji ani przypięć; E01 PARTIAL,
G1 HOLD i R21 niezakwalifikowany.** Następny falsyfikator O6 obejmie
normalizację Unicode/wielkości liter/białych znaków oraz nadmiarowe pola
tożsamości, bez strojenia na O5.

## R27.010-K5D-O6 — kanoniczne i typowane identyfikatory

[Checkpoint O6](evidence/R27.010-K5D-O6-CHECKPOINT.md) zamyka regresję granicy
wejścia w dwóch opcjonalnych arbitrach badawczych. Identyfikatory są odtąd
akceptowane wyłącznie jako dokładne Unicode NFC bez znaków sterujących i bez
białych znaków na granicach; nie wykonuje się `casefold` ani naprawy w locie.
Pole tożsamości spoza schematu relacji daje globalny `HOLD`, zamiast uczestniczyć
w łączeniu komponentów. Zamrożona próba: 4096/4096 scenariuszy i 1024/1024
permutacje zgodne w trzech implementacjach, zero fałszywych połączeń.
**Produkt i raport operatorski nie są zintegrowane z O6; wersja i przypięcia
bez zmian, E01 PARTIAL, G1 HOLD, R21 niezakwalifikowany.**

Następny falsyfikator O7: limity długości dokładnie 159/160/161 znaków,
nieprawidłowe typy i złożoność 8–16 komponentów przy pomiarze kosztu względem
liczby rekordów; bez strojenia na O6.

## R27.010-K5D-O7 — granice poprawne, skala sfalsyfikowana

[Checkpoint O7](evidence/R27.010-K5D-O7-CHECKPOINT.md) zachowuje wynik
negatywny bez przesuwania progów. Granice 159/160/161 i pięć błędnych typów
zadziałały fail-closed, 4096/4096 scenariuszy oraz 1024/1024 permutacje były
zgodne w trzech implementacjach i nie utworzyły fałszywych połączeń. Jednak
zamrożona bramka kosztu została przekroczona: N16/N8 = 3,070972 w teście oraz
3,027457 w osobnym powtórzeniu, przy limicie 3,0; izolowany test trwał
64,084 s wobec limitu 45 s. **O7 FALSIFIED. Produkt, wersja i przypięcia bez
zmian; E01 PARTIAL, G1 HOLD, R21 niezakwalifikowany.**

Następny falsyfikator O8: gęsty, niejednoznaczny komponent blisko 256 rekordów,
z zamrożonym limitem kandydatów/stanów, pamięci i kosztu; wymagane fail-closed
oraz zgodność trzech implementacji. Nie powtarzać O7 ani nie dostrajać progu.

## R27.010-K5D-O8 — gęsty komponent zatrzymany przed enumeracją

[Checkpoint O8](evidence/R27.010-K5D-O8-CHECKPOINT.md) zachowuje negatywny B0:
nieograniczona implementacja przekroczyła bramkę 1 s (1,697710 s). Minimalny
precheck po podziale na komponenty zatrzymuje iloczyn ponad 65 536 lokalnym
`CANDIDATE_BUDGET_EXCEEDED`. O8 6/6, O4–O8 30/30, pozostałe R27 165/165;
256 permutacji stabilnych, MIX zachowuje niezależny poprawny łańcuch. Mediany
D250 po naprawie: 6,50/4,79/0,98 ms, RSS 12 MiB. **Zakres wyłącznie badawczy;
produkt, wersja i przypięcia bez zmian, E01 PARTIAL, G1 HOLD, R21
niezakwalifikowany.**

Następny falsyfikator O9: rzadki, tranzytywnie połączony komponent o surowym
iloczynie ponad limit, ale jednym rzeczywistym joinie. Sprawdzić, czy
indeksowana normalizacja ograniczy fałszywe abstencje bez utraty fail-closed.

## R27.010-K5D-O9 — normalizowany budżet pełnego joinu

[Checkpoint O9](evidence/R27.010-K5D-O9-CHECKPOINT.md) zachowuje negatywny B0:
S255 miał surowy iloczyn 614 125 i dokładnie jeden pełny join, lecz O8 zwracał
`CANDIDATE_BUDGET_EXCEEDED`. Dwa arbitry zliczają teraz pełne kandydaty przez
indeksy, bez materializacji iloczynu. S255 daje 1 łańcuch i 0 HOLD; D250 nadal
fail-closed przy 65 600; B64000 zachowuje wynik. O9 7/7, 128/128 permutacji,
O4/O5/O6/O8/O9 30/30. **Zakres wyłącznie badawczy; produkt, wersja i
przypięcia bez zmian, E01 PARTIAL, G1 HOLD, R21 niezakwalifikowany.**

Następny falsyfikator O10: near-boundary z mieszanymi multiplikacjami,
konfliktami chronologii i wieloma rzadkimi komponentami oraz audyt kompletności
O1–O9. Nie integrować z produktem bez odrębnej bramki.

Starsze sekcje niżej pozostają historią decyzji.

## 16.0.12 DEV FIX — autonomiczne dochodzenie

Moduł przeszedł kwalifikację w ograniczonym zakresie rekonstrukcji relacji. Trzy odtworzenia historyczne, 4/4 relacji BITS zgodnych z niezależnym odczytem Windows, pełna regresja 477/477, rzeczywista ścieżka GUI–modele lokalne i rollback tej samej wersji zakończone powodzeniem. Status funkcji: VERIFIED_SCOPED. Nie jest to dowód przyczyny, atrybucji ani przewagi C>B. [Karta wydania](../../R27-RELEASE-16.0.12-FIX.md) · [metryki](evidence/R27-160012-FIX.json).

## Integracja 16.0.10 DEV

[K2 włączono do wersjonowanego silnika](../../R27-RELEASE-16.0.10-DEV.md). M1 pozostaje wyłączony. E01 PARTIAL, G1 HOLD. Następne R27.008-H0. Wcześniejsze zapisy dotyczą czasu wykonywania pomiarów.

## Aktualizacja 21.12.2026 — R27.003-P27, F1 i audyt E01

**E01 PARTIAL, G1 HOLD, 0/10. Następne zadanie R27.008.** [Audyt E01](evidence/R27-E01-20261221.md) · [Dane i koszty](evidence/R27-E01-20261221.json) · [P27](evidence/R27.003-P27.md) · [Decyzje P27](evidence/R27.003-P27.json).

Korekta P26. Nowe ID powtarzały fakty P25 we wszystkich 50 przypadkach. Kod P11 wskazuje na ziarno 2700342 w P25 i P26, inne niż metadane. [Korekta zakresu dowodu](evidence/R27.003-P26.md). Wyniki historyczne zachowano.

P27 FALSIFIED. 400 kompletnych odpowiedzi, 200 par o równych długościach. Przesunięcie warunku dostępności poprawiło po jednej decyzji Bielika w każdym grupowaniu wobec wymaganych ośmiu. F1 VERIFIED w próbie 10 000 zapytań i 20 000 rankingów bez różnic. Odtworzenie historyczne wykazało osobno 0 różnic na 3360 zapytań. W R26.045 trzy metody zaakceptowały te same osiem decyzji, w tym jedną błędną. Odtworzono [R26.047](evidence/R27.001-replay-047.md). R26.048–071 nadal nieodzyskane. Dla .008 potrzebne są oryginalne prognozy R26.070–071, parametry, czasy zamrożenia i późniejsze niezależne rozstrzygnięcia. E02 pozostaje niezakwalifikowany.

## Historia stanu z 20 grudnia 2026 r.

**E01: PARTIAL. Etapy zakończone: 0/10. Bramka G1: HOLD.**
Zadanie następne: **R27.003 — reprodukcja dokładnej faktoryzacji**; najpierw
przypięty wzorzec i niezależna reprodukcja, następnie pomiar kosztu.
Próba pomocnicza R27.003-P0 dotyczy organizacji lokalnego laboratorium.

| Dowód | Zakres | Stan |
|---|---|---|
| R27.001 | Odzyskane R26.043–046, 24/24 kroków odtworzenia; późniejszych pakietów R26.047–071 nie odzyskano | PARTIAL |
| R27.002 | 500/500 par numer–nazwa MI; fragmenty warunków 10 MI; 0 pełnych formalnych definicji | PARTIAL |
| R27.002 | Naprawione dwa kontrprzykłady (remisy po kwantyzacji i kolejność wierszy); 62 336 zapytań / 124 672 rankingów bez różnic w zadeklarowanej arytmetyce | VERIFIED w tym zakresie |
| 16.0.9 DEV | 1800 zapytań, 3600 rankingów, zero różnic; benchmark CPU 9,91% mniej względem poprawionego R27.002, 8,28× względem badanego wzorca | VERIFIED w tym zakresie |
| R27.003 | Pełna reprodukcja faktoryzacji i pomiar rzeczywistego kosztu | PARTIAL; wymaga audytu zakresu źródeł |
| E02–E10 | Zdefiniowane w planie, niezakwalifikowane przez niniejszą publikację | UNKNOWN |

Wyniki .001–.002 są zapisem wcześniejszych audytów, nie nowym pomiarem
wykonanym podczas tej publikacji. Publiczne podstawy: [kontrakt R27](README.md),
[wyniki 16.0.9](RESULTS.md), [karta wydania](../../R27-RELEASE-16.0.9-DEV.md),
[testy](../../test_reconstruction27.py), [wzorzec](exhaustive.py),
[kernel historyczny](legacy_r26043.py), [benchmark](benchmark.py).
Wcześniejsza metodologia: [R21](../r21/README.md), [R22](../r22/PROTOCOL.md),
[kwalifikacja R22](../r22/QUALIFICATION.md). Brakujące pierwotne dowody
należy odzyskać, nie generować retrospektywnie na podstawie nazw.
Publiczny rejestr nie zawiera prywatnego eksportu rozmów, archiwów
operatora ani rzeczywistych logów środowiska. W ten sposób odróżnia
zaobserwowane wyniki od materiałów, które nadal wymagają replikacji.

## Decyzja dla kolejnej iteracji

Wykonać dokładne porównania na MOON bez modyfikacji aktywnej instancji.
Przygotować odłożone, niezależne przypadki remisów, szerokości 1–2,
pustych rzędów, nieznanych końców, permutacji słownika i zmian generacji.
Zmierzyć łącznie przygotowanie, zapytania, pamięć i rewalidację.
Nie rozszerzać certyfikowanej dziedziny bez dowodu.
Kolejne kierunki z wcześniejszego README (dynamiczna równoważność,
koszt i certyfikacja) należą do programu E02–E10; nie zastępują .003
z planu autora. Procedura badawcza może ewoluować, plan i dowody zachowują
wersje, a zmiana bramki wymaga osobnego uzasadnienia i zgody.

Wykonanie bieżącego eksperymentu nie oznacza nowego wydania aplikacji.

## Dowód wykonania pętli R27.003-P0

[Raport](evidence/R27.003-P0.md) · [dane maszynowe i kontrprzykład](evidence/R27.003-P0.json).
Dwa modele lokalne, 8/8 odpowiedzi; 7/8 poprawnych. Bielik P02 w widoku
relacyjnym sfalsyfikował bezwarunkową korzyść tej reprezentacji.
Status PARTIAL, następny krok: replikacja na odłożonych przypadkach i
poprawa informacji o relacjach czasowych. G1 nadal HOLD.


## Próba odłożona R27.003-P1

Prerejestrację zapisano przed wykonaniem. Próba zatrzymała się na pierwszej odpowiedzi z błędem `response_binding`; odpowiedź modelu nie została zwrócona, więc przyczyną może być identyfikator modelu albo `finish_reason`. Nie ma zaakceptowanych wierszy ani porównania z oracle. Status P1: UNKNOWN; bez ponowień. Szczegóły: [raport](evidence/R27.003-P1.md), [dane maszynowe](evidence/R27.003-P1.json), [prerejestracja](evidence/R27.003-P1-prereg.md). Następny krok: osobny test zgodności transportu na danych niezwiązanych z Q01–Q06 i nowa prerejestracja dla kolejnej próby. P0 pozostaje nienaruszone; R27.003/G1 nie awansuje.


## Diagnostyka transportu po P1

R27-TC.001 wykazał, że Bielik spełnia neutralny kontrakt przy limicie 16, a GPT-OSS kończy odpowiedź `length` i nie zwraca kompletnego JSON. R27-TC.002 przy limicie 256 przeszedł dla obu modeli: identyfikator zgodny, `stop`, ścisły JSON. Ponieważ P1 używała limitu 64, przyczyna jej błędu `response_binding` nie została ustalona; jej status pozostaje UNKNOWN i nie była ponawiana. [Raport](evidence/R27-TC.md), [dane maszynowe](evidence/R27-TC.json). Następne badanie wymaga nowej prerejestracji, nowego zestawu przypadków i limitu wyjścia uzasadnionego testem transportu; nie wolno wznawiać P1.


## Próba R27.003-P2

Po niezależnej prerejestracji wykonano 24/24 parowanych wywołań lokalnych na MOON (Q07–Q12; seed 2700303; limit 256). Wynik: 19/24 zgodnych; standard 10/12, relacje 9/12. Bielik 8/12, GPT-OSS 11/12. Błędy obejmują distance=0 oraz right>available_at; relacyjny widok nie poprawił wyniku w tej próbie. Status PARTIAL; pełne surowe metryki per wiersz nie zostały osobno utrwalone, co ogranicza audyt kosztów. [Raport](evidence/R27.003-P2.md), [zapis maszynowy](evidence/R27.003-P2.json), [prerejestracja](evidence/R27.003-P2-prereg.md), [runner](evidence/R27.003-P2.py).

**Następne zadanie:** nowa prerejestrowana próba na niewidzianych przypadkach, skoncentrowana na kodowaniu warunków granicznych czasu i distance>0; większa liczba parowanych powtórzeń, zamrożony prompt, zapis pełnych surowych wierszy przed adjudykacją i analiza różnic sparowanych. Nie stroić na Q07–Q12. R27.003 i G1 pozostają niezakwalifikowane.


## Próba R27.003-P3

Prerejestrowano sześć nowych fixture, trzy seedy, dwa modele i dwa widoki; wykonano 72/72 wywołania. Pełne odpowiedzi i metryki zachowano w [archiwum](evidence/R27.003-P3-live.json), analizę w [raporcie](evidence/R27.003-P3.md), dane zbiorcze w [JSON](evidence/R27.003-P3.json), procedurę w [prerejestracji](evidence/R27.003-P3-prereg.md) i [runnerze](evidence/R27.003-P3.py). Wynik: Bielik 24/36, GPT-OSS 36/36; standard 30/36, relacje 30/36. Zero rozbieżnych par; 30 par poprawnych w obu widokach, 6 błędnych w obu. Wszystkie błędy dotyczą Bielika na Q13 (target=left) i Q18 (generation mismatch), stabilnie przez trzy seedy przy temperature=0. Widok relacyjny nie poprawił skuteczności w tej próbie. P3: PARTIAL; G1 pozostaje HOLD.

**Następne zadanie:** minimalna analiza kontrprzykładów Q13/Q18 i nowa prerejestracja na niewidzianych kombinacjach; rozdzielić generation binding od relacji czasowych, utrzymać identyczną semantykę promptów i pełne archiwum. Zmiana seedów przy temperature=0 nie jest traktowana jako niezależna replikacja. Nie stroić na Q13/Q18.


## Próba czynnikowa R27.003-P4

Wykonano 48/48 wywołań na sześciu nowych przypadkach, w macierzy 2×2: układ faktów standard/relacje × kontrakt opisowy/formalny. Pełne odpowiedzi są w [archiwum](evidence/R27.003-P4-live.json), wyniki w [raporcie](evidence/R27.003-P4.md), podsumowanie w [JSON](evidence/R27.003-P4.json), projekt w [prerejestracji](evidence/R27.003-P4-prereg.md) i kodzie [runnera](evidence/R27.003-P4.py). Wynik: Bielik standard 10/12, relacje 5/12; GPT-OSS 12/12 w obu. Bielik w widoku relacyjnym błędnie wstrzymał trzy poprawne przypadki Q20/Q22/Q24 pod obiema formami kontraktu. Dla tej reprezentacji i domeny wynik jest ujemnym kontrprzykładem korzyści struktury relacyjnej. P4: PARTIAL; skala za mała do generalizacji. G1 nadal HOLD.

**Następny kierunek:** odizolować, czy fałszywy HOLD dla Q20/Q22/Q24 wynika z zagnieżdżenia, czy z konkretnej semantyki/serializacji pól. Prerejestrować nowe wartości i osobny test reprezentacji, zanim zmieni się format; nie stroić na Q20/Q22/Q24.


## Próba reprezentacji R27.003-P5 — UNKNOWN

Prerejestracja P5 dotyczyła rozdzielenia efektu zagnieżdżenia JSON od nazw semantycznych grup na nowych Q25–Q30. Wykonanie zatrzymało się po jednym wywołaniu modelu: runner uruchomiono błędnie w trybie kontroli oracle, bez guardu wejścia; pierwsza odpowiedź nie przeszła parsowania JSON. Nie ma 36 wierszy ani archiwum odpowiedzi. Wynik nie dostarcza dowodu o modelach ani reprezentacji. Status P5: UNKNOWN; G1 pozostaje HOLD. [Raport](evidence/R27.003-P5.md), [zapis maszynowy](evidence/R27.003-P5.json), [prerejestracja](evidence/R27.003-P5-prereg.md), [runner](evidence/R27.003-P5-runner.py).

**Następne zadanie:** nowa, odrębna prerejestracja i runner z rozdzielonym trybem oracle-only, guardem `__main__`, walidacją endpointu/odpowiedzi niezwiązanej z fixture i fail-stop z zachowaniem surowego błędu. Nie ponawiać P5 ani nie używać Q25–Q30 jako niewidzianych danych.


## Konsolidacja main i synchronizacja środowiska — 20.12.2026

Potwierdzono, że repozytorium ma jedną gałąź `main`; PR #7 i #8 są scalone. HEAD przed uruchomieniem P6/P7: `6a8165359efc9a2ff43008be45e0dd1aa6712c94`. Wyniki i poprawiony runner są publikowane dalej bezpośrednio na `main`; gałęzi historycznych nie odtwarzano. Lokalny stary checkout pozostawiono nietknięty ze względu na działające procesy MOON. Utworzono odłączony worktree aktualnego `main` do walidacji. Procesów MOON ŁOŚ ani monitorowania ciągłego nie zatrzymywano.

Audyt dodatkowych plików lokalnych: P0 JSON/raport są tekstowo identyczne z wersjami `main`. Nieśledzony runner P5 został zabezpieczony poza checkoutem; jego tekst jest identyczny z już scalonym runnerem P5 (różnią się wyłącznie zakończenia linii Windows). Surowe archiwa P6 i P7 pozostają lokalnie na MOON; do repozytorium trafiły publiczne zapisy z usuniętymi kanałami reasoning i lokalnymi ścieżkami modeli. Jedyny wpis z nazwą usuniętej gałęzi pozostaje w historycznym opisie P1 jako pochodzenie wykonania.

## R27.003-P6 — UNKNOWN

P6 wprowadziła osobne tryby oracle-only, transport-check i live, guard `__main__` oraz atomowe zapisy. Oracle-only: 6 fixture, 0 wywołań sieciowych; testy P6 5/5; transport 2/2. Próba zatrzymała się po 1/36, GPT-OSS/Q35/nested_neutral: 256 completion tokens, `finish_reason=length`, pusta treść decyzji. Bez ponowień. Brak wyniku klasyfikacji; status P6 UNKNOWN. Raport: [P6](evidence/R27.003-P6.md), dane publiczne i hashe lokalnych archiwów: [P6 JSON](evidence/R27.003-P6.json), prerejestracja i runner pod tym samym prefiksem.

## R27.003-P7 — PARTIAL

P7 porównała limity 256/512 na nowych Q37–Q42 w stałym `nested_neutral`. Wykonano 24/24 live i 2/2 transportu. Kompletność: Bielik 6/6 przy obu limitach; GPT-OSS 0/6 przy 256 i 6/6 przy 512, ze wszystkimi sześcioma sparowanymi poprawami kompletności. Spośród 18 kompletnych odpowiedzi 16 zgadzało się z oracle; Bielik błędnie zaakceptował Q41 przy obu budżetach (`right=90 > available_at=89`). Efekt budżetu jest VERIFIED w tej syntetycznej próbie; cała iteracja PARTIAL z uwagi na kontrprzykład klasyfikacji i małą skalę. Raport: [P7](evidence/R27.003-P7.md), dane: [P7 JSON](evidence/R27.003-P7.json), protokół i runner pod tym samym prefiksem. Następna prerejestracja: P8 — nowe warianty granicy `right <= available_at`, limit 512, bez Q37–Q42 i bez powtórki Q41. G1 pozostaje HOLD.


## Rewalidacja po P7 na skonsolidowanym main

Na odłączonym worktree, rewizja `224978db102dd8d9797cc1d1fff6ff95aacfaaa3`: testy R27 `test_reconstruction27`, `test_r27_laboratorium`, `test_r27_p6`, `test_r27_p7` — 29/29; pełne `unittest discover` — 387/387. Build 16.0.9.0 zachował hash zainstalowanego SecurityCounts; `check_package.py --retained` potwierdził 30 plików silnika, 32 przypięcia i 7 modułów areny. Izolowany `MOON-LOS.exe --check` zakończył się kodem 0 (270 przypadków GUI, 96 DPI). Dla tego SHA GitHub CI: 4/4 zadań sukces. Nie aktywowano nowego pakietu i nie naruszono działających procesów operatora.

Publiczne archiwa P6/P7 sprawdzono pod kątem lokalnych ścieżek, pól reasoning i surowych envelopów; elementy te nie występują w opublikowanych plikach. Pełne surowe archiwa pozostają zabezpieczone lokalnie na MOON.


## R27.003-P8 — PARTIAL, H1 VERIFIED wąsko

P8 wykonała 12/12 lokalnych generacji na MOON (Bielik i GPT-OSS, Q43–Q48, `nested_neutral`, limit 512) po transporcie 2/2. Testy P8: 5/5; oracle-only potwierdził sześć etykiet przy zerze wywołań sieciowych. Bielik poprawnie rozstrzygnął 3/6 i fałszywie zaakceptował wszystkie trzy przypadki z `right > available_at` (Q43/Q45/Q48); trzy kontrole valid przyjął poprawnie. GPT-OSS: 6/6 zgodnych z oracle. H1 prerejestracji jest VERIFIED na tym małym zestawie; cała próba PARTIAL i diagnostyczna. Koszt: 2604 tokeny wejściowe, 2183 wyjściowe, 31 ms CPU procesu i 8167 ms czasu ściennego; GPU/RAM niezmierzone. Surowe archiwa są lokalnie zabezpieczone na MOON; publiczny JSON usuwa reasoning, surowe envelopy i ścieżki lokalne. [Raport](evidence/R27.003-P8.md), [JSON](evidence/R27.003-P8.json), [prerejestracja](evidence/R27.003-P8-prereg.md), [runner](evidence/R27.003-P8-runner.py), [testy](evidence/test_r27_p8.py).

**Następne zadanie:** P9 — na nowych wartościach porównać parowane wejście spłaszczone i neutralnie zagnieżdżone, by odróżnić błąd samej nierówności od błędu reprezentacji/odczytu. Nie używać Q43–Q48 ani Q41 do strojenia. E01 i G1 pozostają HOLD.


## R27.003-P9 — PARTIAL, H1 VERIFIED wąsko

P9 porównała 8 nowych fixture w widoku flat/nested dla dwóch modeli; transport 2/2, live 32/32, kompletność 32/32, testy runnera 6/6. Oracle-only sprawdził osiem etykiet względem kernelu R27 i wykonał 0 połączeń sieciowych. Bielik: flat 3/8 poprawnych (invalid FA 4/4; valid FH 1/4), nested 2/8 (invalid FA 2/4; valid FH 4/4). Na invalid dwie pary poprawiły się wyłącznie w nested, żadna wyłącznie w flat; H1 spełniona. Na valid trzy pary były poprawne tylko w flat, co pokazuje przeciwny koszt i brak poprawy wyniku łącznego. GPT-OSS: 8/8 w obu widokach. Koszt: 6700 tokenów promptu, 7179 completion, CPU 109 ms, wall 24710 ms; GPU/RAM null. Wynik PARTIAL, syntetyczny; G1/E01 HOLD. [Raport](evidence/R27.003-P9.md), [JSON](evidence/R27.003-P9.json), [prerejestracja](evidence/R27.003-P9-prereg.md), [runner](evidence/R27.003-P9-runner.py), [testy](evidence/test_r27_p9.py).

**Następne zadanie:** P10 — sprawdzić kompromis na większej, nowej próbie oraz zamrozić i audytować dokładny pakiet tokenów obu widoków przed live, w tym kolejność pól i ich położenie. Nie stroić na Q49–Q56. G1 pozostaje HOLD.


## R27.003-P10 — PARTIAL, H1/H2 VERIFIED

P10 replikowała kompromis z P9 na 12 nowych fixture, flat/nested i dwóch modelach: 48/48 generacji kompletnych; transport 2/2; testy P10 7/7. H1 spełniona: u Bielika nested zmniejszył false accept invalid 6/6→1/6, ale zwiększył false HOLD valid 1/6→5/6. Trafność łączna flat 5/12, nested 6/12. GPT-OSS uzyskał 12/12 w obu widokach. H2: obie reprezentacje zachowują identyczne fakty i oracle zbieżny z kernelem. Audyt: 169 vs 197 bajtów na pakiet; prompt tokeny na przypadek Bielik 190 vs 209, GPT-OSS 214 vs 226. Nie był to test przy równym koszcie tokenów, a więc wpływ grupowania nie jest odizolowany przyczynowo. Koszt razem 10068 prompt + 11095 completion tokens, CPU 62 ms, wall 40775 ms; GPU/RAM niezmierzone. Cała P10 PARTIAL; E01/G1 HOLD. [Raport](evidence/R27.003-P10.md), [JSON](evidence/R27.003-P10.json), [prerejestracja](evidence/R27.003-P10-prereg.md), [runner](evidence/R27.003-P10-runner.py), [testy](evidence/test_r27_p10.py).

**Następne zadanie:** P11 — prerejestrować kontrolę budżetu promptu. Używać wyrównania tokenów tylko gdy liczba tokenów jest wiarygodnie mierzona i da się wyrównać bez zmiany semantyki; jeśli nie, mierzyć trade-off jakości/kosztu i nie deklarować izolowanego efektu reprezentacji. Nie stroić na Q57–Q68. G1 pozostaje HOLD.


## R27.003-P11 — PARTIAL, H1 VERIFIED jako kompromis

P11 wykonała na MOON 80/80 generacji i 80/80 zapytań tokenizera dla Q69–Q88, Bielika i GPT-OSS, w widokach flat/nested. Testy runnera/oracle 7/7, transport 2/2. Bielik: flat 8/20 poprawnych (FA invalid 9/10, FH valid 3/10); nested 10/20 (FA 0/10, FH 10/10). Oba progi H1 zaszły: FA zmalały o 9, FH wzrosły o 7. To VERIFIED jako kompromis, nie jako poprawa jakości łącznej. GPT-OSS 20/20 w obu widokach. Pakiet flat/nested: 170/198 bajtów; tokeny/fixture Bielik 72/91, GPT-OSS 49/61. Naturalny koszt był nierówny, więc efekt reprezentacji nie jest odizolowany przyczynowo. Łącznie 16 820 tokenów promptu, 18 627 completion; CPU 281 ms, wall 66 734 ms; GPU/RAM niezmierzone. Iteracja PARTIAL; syntetyczna próba, bez dowodu przewagi. E01/G1 HOLD. [Raport](evidence/R27.003-P11.md), [JSON](evidence/R27.003-P11.json), [prerejestracja](evidence/R27.003-P11-prereg.md), [runner](evidence/R27.003-P11-runner.py).

**Następne zadanie:** P12 — prerejestrować test diagnostyczny asymetrii Bielika na nowych fixture: rozdzielić kolejność/pole od grupowania przez parowane permutacje semantycznie równoważne; nie stroić ani nie walidować na Q69–Q88. Utrzymać HOLD dla G1.

## R27.003-P12 — PARTIAL, interakcja grupowanie × kolejność

Na MOON wykonano 160/160 generacji i 160/160 tokenizacji, Q89–Q108, w czterech wariantach: flat/nested × canonical/reverse; transport 2/2; testy P12 7/7; oracle-only potwierdził zgodność z kernelem bez sieci. Bielik: flat-canonical 10/20, flat-reverse 10/20, nested-canonical 6/20, nested-reverse 10/20. We wszystkich wariantach FH valid 10/10; FA invalid wyniosło kolejno 0, 0, 4, 0. Pary wskazują 4/20 rozbieżności flat/nested tylko w porządku canonical oraz 4/20 canonical/reverse tylko w nested. To prerejestrowane przekroczenie progu obu czynników, z konkretną interakcją; nie oznacza poprawy skuteczności ogólnej. GPT-OSS 20/20 w każdej komórce. Koszt naturalny wejścia nadal różny: Bielik 72/91 tokenów na fixture, GPT-OSS 49/61; odwrócenie kolejności zachowało liczbę tokenów w układzie. Łącznie 33 640 prompt i 30 251 completion tokens; CPU 266 ms, wall 118 904 ms; tokenizacja CPU 172 ms, wall 1921 ms. GPU/RAM null. Status iteracji PARTIAL, eksperyment syntetyczny; E01/G1 HOLD. [Raport](evidence/R27.003-P12.md), [JSON](evidence/R27.003-P12.json), [prerejestracja](evidence/R27.003-P12-prereg.md), [runner](evidence/R27.003-P12-runner.py), [testy](evidence/test_r27_p12.py).

**Następne zadanie:** P13 — na nowych fixture odtworzyć interakcję z prerejestrowanym panelem trzech kolejności (kanoniczna, odwrotna, ustalona permutacja środkowa), nadal parując flat/nested i oba modele. Nie używać Q89–Q108 do strojenia. Nie wdrażać heurystyki zależnej od kolejności bez replikacji.

## R27.003-P13 — PARTIAL, replikacja wrażliwości na kolejność

Na MOON wykonano 240 prób i 240 tokenizacji na Q109–Q128, w flat/nested × canonical/reverse/middle; transport 2/2; testy P13 8/8; oracle zgodny z kernelem, wszystkie sześć widoków zachowało fakty. Bielik nested-canonical różnił się od nested-reverse 3/20 i od nested-middle 8/20, lecz flat-canonical vs flat-middle różnił się 6/20. H1 PARTIAL: wrażliwość na kolejność jest widoczna, ale warunek wyłączności dla nested nie został spełniony. Bielik FA/FH: flat canonical 0/10,10/10; flat reverse 0/10,10/10; flat middle 5/10,9/10; nested canonical 3/10,10/10; nested reverse 0/10,10/10; nested middle 8/10,9/10. GPT-OSS był poprawny 20/20 w pięciu wariantach; nested-middle Q123 osiągnął limit 512 i był niekompletny (19/20 kompletne, bez retry). Łącznie 50 460 prompt i 47 135 completion tokens, CPU 625 ms, wall 168 788 ms; GPU/RAM null. Iteracja PARTIAL, syntetyczna; brak podstaw do wdrożenia heurystyki zależnej od kolejności. [Raport](evidence/R27.003-P13.md), [JSON](evidence/R27.003-P13.json), [prerejestracja](evidence/R27.003-P13-prereg.md), [runner](evidence/R27.003-P13-runner.py), [testy](evidence/test_r27_p13.py).

**Następne zadanie:** P14 — porównać sąsiednie grupowanie pól granicznych (left, target, right, available_at, decision) z canonical, reverse i middle na nowych fixture; prerejestrować paired FA/FH i koszt; nie używać Q109–Q128 do strojenia.

## R27.003-P14 — PARTIAL, sąsiedztwo boundary nie usuwa FA nested

Na MOON wykonano 320/320 wywołań i 320/320 tokenizacji, Q129–Q148, flat/nested × canonical/reverse/middle/boundary; testy P14 8/8, transport 2/2, oracle i osiem serializacji zgodne. H1 FALSIFIED: w Bielik nested-boundary FA pozostały 8/10 jak w nested-middle, choć FH spadły 9/10→4/10. W flat boundary względem middle FA spadły 7/10→2/10, lecz FH wzrosły 4/10→10/10. Wskazuje to kompromis zależny od grupowania; brak formatu poprawiającego obie klasy. GPT-OSS: 20/20 w siedmiu wariantach, nested-middle Q142 INCOMPLETE przy limicie 512, bez retry. Łącznie 67 408 prompt i 59 188 completion tokens; CPU 828 ms, wall 212 708 ms, tokenizacja 922 ms CPU/4019 ms wall; GPU/RAM null. Status iteracji PARTIAL, syntetyczna próba; E01/G1 HOLD. [Raport](evidence/R27.003-P14.md), [JSON](evidence/R27.003-P14.json), [prerejestracja](evidence/R27.003-P14-prereg.md), [runner](evidence/R27.003-P14-runner.py), [testy](evidence/test_r27_p14.py).

CI run 153: pierwsza pełna regresja Windows zatrzymała się na test_arena.Arena.test_service (alerts 2 != 1); pierwsze ponowienie przeszło 387/387 testów, lecz UI self-check zgłosił Reference pause (exit 12); drugie ponowienie przeszło full-regression i UI self-check. Końcowo wszystkie 4 joby workflow są sukcesem; dwa błędy zniknęły przy retry i wskazują na niestabilność testów/środowiska.

**Następne zadanie:** P15 — na nowych fixture prerejestrować replikację przesunięcia błędów boundary vs middle, oddzielnie mierząc BER, FA i FH dla flat/nested. Nie stroić na Q129–Q148.

## R27.003-P15 — PARTIAL, BER spadł w obu grupowaniach

P15 wykonała 160/160 generacji i 160/160 tokenizacji na Q149–Q168; testy 8/8, transport 2/2, oracle i cztery serializacje zgodne. Przed live poprawiono prerejestrację: contexts=57+j naruszało limit dla j=8,9; zmieniono na 37+j, bez wywołań modelu przed korektą i bez zmian kryteriów. H1 PARTIAL: Bielik flat boundary vs middle: FA 9/10→0/10, FH 5/10→10/10, BER 70%→50% (flat progi H1 spełnione). Nested: FA 9/10→6/10, FH 10/10→7/10, BER 95%→65%; nested FA zmieniły się o 3, przekraczając prerejestrowany limit ≤1. GPT-OSS 20/20 w każdej komórce. Wszystkie 160 decyzji kompletne. Koszt: 33 800 prompt, 28 412 completion, 11 080 tokenów pakietów, CPU 344 ms, wall 102 244 ms; tokenizacja CPU 312 ms/wall 2011 ms; GPU/RAM null. Syntetyczna próba; spadek BER nie dowodzi generalizacji ani przewagi. E01/G1 HOLD. CI run 169 full regression 4/4 success. [Raport](evidence/R27.003-P15.md), [JSON](evidence/R27.003-P15.json), [prerejestracja i korekta](evidence/R27.003-P15-prereg.md), [runner](evidence/R27.003-P15-runner.py), [testy](evidence/test_r27_p15.py).

**Następne zadanie:** P16 — na większej, nowej próbie replikować spadek BER middle→boundary, osobno mierząc FA/FH dla flat/nested i koszt; nie używać Q149–Q168 do strojenia.

## R27.003-P16 — większa replikacja, H1 FALSIFIED

P16 prerejestrowała 100 nowych fixture (50 HOLD, 50 RANKED_NOT_ATTRIBUTED), cztery warunki flat/nested × middle/boundary i dwa modele. Oracle z kernelem oraz cztery serializacje zgodziły się offline; transport obu modeli VERIFIED. Wykonano 800/800 generacji i 800/800 tokenizacji, bez retry. Bielik: flat-middle FA/FH 40/50 i 10/50, BER 0,50; flat-boundary 39/50 i 48/50, BER 0,87; nested-middle 5/50 i 50/50, BER 0,55; nested-boundary 11/50 i 48/50, BER 0,59. Prerejestrowana H1 crossover FALSIFIED: flat FA spadło o 1 (<8), a nested FH spadło o 2 (<8) i FA zmieniło się o 6 (>5). GPT-OSS był 100/100 zgodny z oracle w trzech komórkach; nested-middle miał 85/100 complete, wszystkie zgodne; BER tej komórki undefined. Cała iteracja PARTIAL z powodu 15 niekompletnych odpowiedzi.

Runner początkowo sprawdzał błędnie kompletność komórki jako 50 zamiast 100. Wykryły to testy w trakcie działającej macierzy; procesu nie przerywano, a każdy wynik był atomowo zapisany. H1 przeliczono po zakończeniu poprawioną funkcją; kompletność Bielika wyniosła 100 w każdej komórce. Poprawiono runner i dodano regresję 3/3. Surowe archiwum: SHA-256 `677fecb706560dba4759a6da5c45be6f894c78114bd4fb6325d9740bc4125dd2`, zachowane lokalnie na MOON. Koszt: 173 200 prompt, 157 098 completion, 59 600 packet tokens; CPU 2781 ms, wall 585 053 ms; tokenizacja CPU 1328 ms, wall 9420 ms. GPU/RAM niezmierzone. CI run 179: success. Syntetyczny zakres; E01/G1 HOLD. [Raport](evidence/R27.003-P16.md), [JSON](evidence/R27.003-P16.json), [prerejestracja i korekta](evidence/R27.003-P16-prereg.md), [runner](evidence/R27.003-P16-runner.py), [testy](evidence/test_r27_p16.py).

**Następne zadanie:** diagnostyka 15 niekompletnych GPT-OSS nested-middle na poziomie limitu/transportu, bez ponawiania fixture P16; po niej nowa prerejestracja na niewidzianych fixture. H1 nie stroić na P16.


## R27.003-P17 — limit wyjścia GPT-OSS, H1 VERIFIED

Na nowych Q269–Q318 (25 HOLD, 25 RANKED_NOT_ATTRIBUTED), GPT-OSS/nested-middle porównano parametry max_tokens 512/1024, 100 prób łącznie, bez retry. Oracle/kernel i semantyka przeszły; transport VERIFIED; testy P17 3/3. Przy 512: 44/50 complete, 6 incomplete, wszystkie kompletne zgodne. Przy 1024: 50/50 complete i zgodne. Sześć par przechodziło z incomplete przy 512 do complete przy 1024; żadna para nie pogorszyła się. Spadek niekompletności 12 pp, próg prerejestracji 10 pp i limit ≤3/50 przy 1024 spełnione; H1 VERIFIED. P16 miała 15 niekompletnych GPT-OSS nested-middle, każda zużyła 512 completion tokens; P17 wspiera, że limit odpowiadał za część, nie wszystkie potencjalne problemy systemu.

Koszt: 23 100 prompt, 43 745 completion, 3 300 packet tokens, CPU 125 ms, wall 143 426 ms; tokenizer timing/GPU/RAM niezmierzone. Surowe archiwum: 57 021 B, SHA-256 `34695d6256d145ac6c33cd1ec5048655f6fd06c94873ed5c2b2a3fc69f7ce360`, kopia na MOON. Wynik dotyczy wyłącznie kompletności w syntetycznym nested-middle; nie rozstrzyga klasyfikacji Bielika ani przewagi MOON ŁOŚ. E01/G1 HOLD. [Raport](evidence/R27.003-P17.md), [JSON](evidence/R27.003-P17.json), [prerejestracja](evidence/R27.003-P17-prereg.md), [runner](evidence/R27.003-P17-runner.py), [testy](evidence/test_r27_p17.py).

**Następne zadanie:** P18 — nowe fixture, flat-middle i nested-boundary, porównać limity 512/1024 w GPT-OSS, mierząc kompletność i dokładność osobno. Bez strojenia ani ponawiania P16/P17.


## R27.003-P18 — test transferu limitu między formatami, H1 FALSIFIED

Na nowych Q319–Q368 (25 HOLD, 25 RANKED_NOT_ATTRIBUTED) sprawdzono GPT-OSS w flat-middle i nested-boundary, przy limitach 512/1024; wykonano 200/200 generacji i 100 tokenizacji. Oracle/kernel i semantyka VERIFIED; testy P18 2/2; transport VERIFIED. Każda komórka miała 50/50 kompletnych odpowiedzi i 50/50 zgodnych z oracle; w żadnej nie wystąpiła niekompletność przy żadnym limicie. Oba prerejestrowane efekty obniżenia niekompletności o 10 pp nie zaszły; H1 FALSIFIED. To ogranicza uogólnienie P17 do nested-middle.

Koszt: 45 000 prompt, 84 185 completion, 12 000 packet tokens, CPU 406 ms, wall 280 754 ms; GPU/RAM i tokenizer timing niezmierzone. Surowe archiwum: 124 563 B, SHA-256 `57c4072ecadcc93b2a9c98791c0ad09f1d37997895fe51179288c4f7b6f65361`, zabezpieczone na MOON. Syntetyczny zakres; E01/G1 HOLD. [Raport](evidence/R27.003-P18.md), [JSON](evidence/R27.003-P18.json), [prerejestracja](evidence/R27.003-P18-prereg.md), [runner](evidence/R27.003-P18-runner.py), [testy](evidence/test_r27_p18.py).

**Następne zadanie:** P19 — zrekonstruować błędy Bielika P16 według niezmienników relacji z zapisanych odpowiedzi; nie powtarzać P16–P18. Potem prerejestrować niezależny test nowych fixture oddzielający błąd granicy od zmiany formatu.


## R27.003-P19 — offline audyt niezmienników błędów Bielika w P16

Przeanalizowano wszystkie 400 zapisanych wierszy Bielika z P16, bez inference i retry. Odtworzone fixture sprawdzono względem P13 oracle i oracle kernelu laboratorium. Audyt: VERIFIED — wszystkie 50 invalid fixture naruszały wyłącznie `right <= available_at`; 50 valid nie naruszało żadnego niezmiennika. Fałszywe akceptacje Bielika: flat-middle 40/50, flat-boundary 39/50, nested-middle 5/50, nested-boundary 11/50. Fałszywe HOLD valid: odpowiednio 10/50, 48/50, 50/50, 48/50. Wyniki pokazują zmienność profilu decyzji po serializacji, ale nie dowodzą wewnętrznego rozpoznania relacji ani przyczynowości samego porządku. To rekonstrukcja historycznego syntetycznego archiwum, nie nowy test modelu. E01/G1 HOLD. [Raport](evidence/R27.003-P19-audit.md), [JSON](evidence/R27.003-P19-audit.json).

**Następne zadanie:** P20 — na nowych fixture rozdzielić efekt jawnej semantyki warunku `right <= available_at` od efektu kolejności/grupowania, z równoważnymi faktami i prerejestrowanymi FA/FH.


## R27.003-P20 — status zamknięty

P20: **FALSIFIED**; H1 **FALSIFIED**. Na 50 nowych fixture wykonano 400/400 generacji, 400 tokenizacji, kompletność 100%, transport 2/2. U Bielika jawna reguła pogorszyła FA w flat (20→25) i nested (0→3); FH spadło 1→0 oraz 24→16. GPT-OSS był 50/50 poprawny w każdej komórce. Wynik syntetyczny, bez dowodu przewagi ani mechanizmu wewnętrznego. Koszt: 91 100 prompt + 87 323 completion tokens, CPU 1078 ms, wall 318 029 ms; tokenizacja 30 300 packet tokens / 516 ms CPU / 4576 ms wall; GPU/RAM null. Archiwum MOON SHA-256 `822d5a94645546a39fc83d98a6ad95c35750a5e4c62510ef4407819a73d6f705`.

**Następne zadanie:** zaprojektować P21 na niewidzianych fixture, z randomizacją kolejności warunków per fixture i warstwa-po-warstwie; koszt jawnej reguły pozostaje częścią treatment. Nie używać Q369–Q418 do strojenia. G1/E01 nadal HOLD.


## R27.003-P21 — prerejestracja i próba w toku

P21 prerejestrowała 50 nowych fixture Q419–Q468 i dwa niezależnie tasowane bloki 2×2 warunków dla Bielika/GPT-OSS. Test oracle/kernel i semantyki offline zaliczył 50 fixture, bez wywołań sieciowych. Pełna lokalna regresja na MOON po korekcie rejestru: 387/387. Live: 800 generacji, 200 tokenizacji; proces na MOON jest w toku, wynik pozostaje UNKNOWN do jego zakończenia. [Prerejestracja](evidence/R27.003-P21-prereg.md), [runner](evidence/R27.003-P21-runner.py).

## R27.003-P21 — status PARTIAL / H1 UNKNOWN

Zakończono 800/800 generacji w dwóch losowych blokach. A: 400 complete; B: 397 complete, 3 incomplete w GPT-OSS/nested/jawna reguła. W 7 komórkach dostępne 50/50 par; Bielik/nested/jawna reguła 49/50 zgodności (98%). GPT-OSS/nested/jawna reguła: 47/50 complete pairs, 47/47 zgodnych. H1 UNKNOWN z powodu niepełnej komórki. Odchylenie: 400 tokenizacji zamiast 200; koszt i timeout/wznowienie zapisane w raporcie. Brak retry. MOON full regression 387/387; GitHub CI po retry 4/4. [Raport](evidence/R27.003-P21.md), [metryki](evidence/R27.003-P21.json), [prerejestracja](evidence/R27.003-P21-prereg.md).

**Następne zadanie:** poprawić runner, aby tokenizował każdą unikalną paczkę tylko raz na model i fixture/grupowanie, a potem prerejestrować nową, niewidzianą próbę powtarzalności. Q419–Q468 bez strojenia. G1/E01 HOLD.


Korekta procesu po P21: stary runner zachowano jako R27.003-P21-runner-executed.py; aktualny runner usuwa nadmiarową tokenizację i testy 3/3 zaliczyły na MOON. Nie zmienia to surowego wyniku ani statusu PARTIAL/H1 UNKNOWN. Kolejny krok: prerejestrować próbę na nowych fixture, używając poprawionego runnera i limitu narzędzia asynchronicznego, aby uniknąć ręcznego wznowienia.


## R27.003-P22 — próba LIVE w toku

P22 prerejestrowała niezależną replikację P21 na Q469–Q518. Poprawiony runner planuje dokładnie 200 unikalnych tokenizacji; oracle/kernel, bilans fixture i kompletność bloków A/B przeszły 3/3 testy offline. Uruchomiono asynchronicznie 800 generacji na MOON; wynik pozostaje UNKNOWN do zakończenia. [Prerejestracja](evidence/R27.003-P22-prereg.md), [runner](evidence/R27.003-P22-runner.py), [testy](evidence/test_r27_p22.py).

## R27.003-P22 — VERIFIED w zakresie stabilności porządku

800/800 generacji, 800 complete, 200 unikalnych tokenizacji. W 8/8 komórkach agreement A/B 50/50 i delta FA/FH=0; H1 VERIFIED. GPT-OSS exact 50/50 we wszystkich komórkach. Bielik stabilny, ale wciąż błędny w części warunków: FA flat-control 13/25, flat-explicit 25/25, nested-control 6/25, nested-explicit 21/25. To nie jest poprawa jakości ani dowód przewagi. Koszt: 182 200 prompt +177 304 completion, 15 150 packet tokens; CPU 2578 ms, wall 628 704 ms; GPU/RAM null. Archiwum hash `b2f9c315abb693b1d37e6636408517484515f8774a0eb0168b0b1043fa25da23`. Raport [P22](evidence/R27.003-P22.md), metryki [JSON](evidence/R27.003-P22.json).

**Następne zadanie:** zaprojektować nowy test jakości informacji, który zmierzy zmianę FA/FH Bielika przy zachowaniu niezależnego wzorca, równej semantyki wejścia i kosztu tokenowego; nie stroić na Q469–Q518. E01/G1 HOLD.


## R27.003-P23 — próba LIVE w toku

P23 sprawdza wpływ krawędzi `right <= available_at` zapisanej jako operator i nazwy pól wewnątrz pakietu, bez podawania wyniku relacji. Nowe Q519–Q568; oracle/kernel i semantyka przeszły 3/3 testy offline. Uruchomiono 400 generacji i 400 tokenizacji asynchronicznie na MOON; wynik UNKNOWN do zakończenia. [Prerejestracja](evidence/R27.003-P23-prereg.md), [runner](evidence/R27.003-P23-runner.py), [testy](evidence/test_r27_p23.py).

## R27.003-P23 — FALSIFIED

P23: 400/400 complete, 400 tokenizacji. H1 FALSIFIED: jawna krawędź relacji nie zmniejszyła FA Bielika; flat 0→1/25, nested 0→4/25, FH 25→24/25 w obu. Nested BER wzrosło 0,50→0,56. GPT-OSS był 50/50 exact w każdej komórce. Koszt: 91 650 prompt +94 633 completion, 34 850 packet tokens, CPU 828 ms, wall 331 214 ms; GPU/RAM null. CI run 255 4/4 success. [Raport](evidence/R27.003-P23.md), [JSON](evidence/R27.003-P23.json).

**Następne zadanie:** zaprojektować P24 na nowych fixture: krawędź kilku relacji wraz z sąsiedztwem obiektów, bez oracle leakage; jawnie ograniczyć pakiet tokenów i raportować FA/FH oraz koszt. Q519–Q568 wykluczyć ze strojenia. G1/E01 HOLD.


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

## R27.010-I1 — korekta planu dochodzenia operatorskiego

Przerejestrowano macierz zmian warunków i bramki I1-G1–I1-G7. Implementacja rozdziela fakty deterministyczne od hipotez modeli, porównuje krawędzie z niezależnym oracle, generuje spójny graf i pomija modele przy braku kandydata relacji. Część deterministyczna jest w rewalidacji; status całej I1 pozostaje PARTIAL do próby LIVE przejść na MOON oraz zielonego CI. E01/G1 pozostaje HOLD.

**Następne zadanie:** domknąć I1-G1–I1-G6 w poprawce wydania, następnie wykonać I1-G7 jako kontrolowane odtworzenie zmian warunków względem surowego wzorca Windows, bez reakcji i bez wznawiania monitora.

## R27.010-I2.01 — rozliczenie podstawy alarmu

Zakres kandydata: wybór dowodów zdarzeniowych na podstawie odtworzonej reguły, jawne rozliczenie braków, fakty jednostkowe niezależne od grafu. I1.19 pozostaje osobną bramką; I2.01 nie zmienia reguł przyczynowych ani E01/G1 HOLD. [Checkpoint](evidence/R27.010-I2.01-CHECKPOINT.json).


## R27.010-K1 — konsolidacja I2.04

PARTIAL / HOLD. Wspólny raport ograniczonej obserwacji artefaktu, polityka dodatkowego odczytu bez etykiet i adapter istniejącej bramki dowodowej. Nie jest to integracja z aktywnym monitorem ani potwierdzenie niezależnego świadka. [Checkpoint i kolejność integracji](evidence/R27.010-I2.04-KONSOLIDACJA.md). E01 PARTIAL, G1 HOLD. Następny krok K2: rzeczywisty adapter i pionowy przepływ od okna do raportu operatorskiego, bez nowych izolowanych prób bez celu integracyjnego.

## R27.010-K2 — wspólny raport operatorski

PARTIAL / HOLD. Zamrożony graf zdarzeń i ograniczona obserwacja artefaktu tworzą jeden związany skrótem przypadek operatorski. Modele mogą wyłącznie uporządkować wszystkie fakty dokładnie raz; brak, duplikat lub nieistniejący identyfikator odrzuca wynik. Braki źródeł nie kasują dostępnych ustaleń. Relacje strukturalne pozostają nieprzyczynowe, bez identyfikacji wykonawcy i bez reakcji automatycznej. [Checkpoint](evidence/R27.010-K2-CHECKPOINT.md). K2: 11/11; I2.04/K1/K2: 70/70; pełna regresja MOON: 702 wykryte, 685 zaliczonych, 17 pominiętych, 0 błędów. Bez modeli LIVE, wydania i instalacji. Następny krok K3: read-only replay zatrzymanego okna i test jednego formularza na identycznych skrótach.


## R27.010-K3 — raport operatorski w jednym formularzu

KANDYDAT DEV / HOLD. Raport K3 jest dostępny w istniejącym panelu Dochodzenie autonomiczne i łączy fakty L0, deterministyczne L2, braki, następny odczyt oraz jawnie doradcze hipotezy modeli. Brak krawędzi nie kończy już raportu na samym negatywnym werdykcie. Poprawny, ale inny graf jest odrzucany przez związanie z przypięciem K2. K3: 10/10; celowane 40/40; pełna regresja 713 wykrytych, 696 PASS, 17 SKIP, 0 błędów; build/package/self-check PASS. [Checkpoint](evidence/R27.010-K3-CHECKPOINT.md). Bez nowego wydania i bez kwalifikacji R21. Następny krok: niezależny, przypięty adapter jednego rzeczywistego artefaktu na zatrzymanej kopii okna.

## R27.010-K4 — bieżąca obserwacja obiektu w jednym formularzu

PARTIAL / HOLD. K4 dodaje ograniczony odczyt BITS.Start przez rejestr i CIM. Dwa interfejsy współdzielą Windows; brak dowodu historycznego efektu. Testy K4 8/8; pełna regresja 721 wykrytych, 704 PASS, 17 SKIP, 0 błędów. [Checkpoint](evidence/R27.010-K4-CHECKPOINT.md). Bez zmiany numeru produktu i bez kwalifikacji R21. Następny krok: niezależny dowód generacji historycznej; nie awansować bieżącego odczytu do takiego dowodu.

## R27.010-K5D-O10 — domknięcie syntetycznej bazy

VERIFIED_SCOPED po rzeczywistej korekcie arbitra dokładnego. B0 wykazał, że scenariusz złożony wyłącznie z komponentu 65 537 kandydatów otrzymywał sztuczny globalny `INVALID_SCENARIO` obok poprawnego lokalnego HOLD. B1 usuwa tylko ten artefakt pustej reszty; próg 65 536 i wszystkie bramki pozostają bez zmian. B65536/B65537, konflikt chronologii, 64 niezależne komponenty i 64 permutacje: zgodność 3/3. O10 6/6; O4–O10 43/43; R27 52/52. Pełny lokalny discover: 785 wykrytych, 777 PASS, 1 SKIP, 7 ERROR z powodu blokady `AF_UNIX/SOCK_SEQPACKET`; brak pełnego lokalnego PASS. [Checkpoint](evidence/R27.010-K5D-O10-CHECKPOINT.md), [prerejestracja](evidence/R27.010-K5D-O10-PREREG.md).

**Następne zadanie:** zakończyć izolowane rozszerzanie K5D. Przerejestrować test integracyjny na zatrzymanej kopii, wiążący łańcuch z niezależnym dowodem authority/generation/object/effect i kontrolą braku źródła. Bez integracji produktu, aktywnego monitora i kwalifikacji R21 do czasu przejścia tej bramki.

## R27.010-K5D-O11 — sesyjna bramka skutku

VERIFIED_SCOPED. O11 wykrył, że zgodny
`authority/generation/object` mógł awansować stary albo międzysesyjny rekord
skutku, ponieważ brakowało związania z sesją i chronologią po łańcuchu.
Przed domknięciem obu torów test dał 3/6; po poprawce dwa niezależne
evaluatory i projekcja dokładna są zgodne dla P1/N1–N4 oraz 24/24
permutacji. Zgodność wsteczna logów całkowicie bez `session_id` została
zachowana po wykryciu regresji 58/61; końcowo O4–O11 61/61. Pełny lokalny
discover: 791 wykrytych, 783 PASS, 1 SKIP, 7 znanych ERROR blokady
`AF_UNIX/SOCK_SEQPACKET`. [Checkpoint](evidence/R27.010-K5D-O11-CHECKPOINT.md),
[prerejestracja](evidence/R27.010-K5D-O11-PREREG.md).
GitHub Actions #435 zakończył 4/4 zadania powodzeniem; pełne Ubuntu i Windows
wykonały po 791 testów, a build/package/izolowany self-check Windows przeszły.

**Następne zadanie:** po zielonym CI włączyć jawny `session_id` do
kontrolowanego adaptera raportu na publicznej, syntetycznej kopii. Brak lub
zmiana sesji ma pozostawać HOLD; bez odczytu aktywnego monitora i bez tezy o
kwalifikacji R21.

## R27.010-K5D-O12 — neutralny adapter raportowy

VERIFIED_SCOPED. Adapter ponownie ocenia surowe rekordy
i awansuje wyłącznie jeden jawnie sesyjny, pozbawiony lokalnych HOLD łańcuch z
niezależnym skutkiem. Stary wynik bez sesji, brak lub zmiana sesji, skutek
sprzed łańcucha, wiele łańcuchów i lokalny HOLD pozostają HOLD. Raport zawsze
ma `action=NONE` i nie wskazuje aktora. Pierwszy przebieg implementacji 0/8
ujawnił `NameError` zakresu zmiennej; po minimalnej poprawce O12 8/8,
O4–O12 69/69. Pełny lokalny discover: 799 wykrytych, 791 PASS, 1 SKIP,
7 znanych ERROR `AF_UNIX/SOCK_SEQPACKET`.
[Checkpoint](evidence/R27.010-K5D-O12-CHECKPOINT.md),
[prerejestracja](evidence/R27.010-K5D-O12-PREREG.md).
GitHub Actions #438 zakończył 4/4 zadania powodzeniem; pełne Ubuntu i Windows
wykonały po 799 testów, a build/package/izolowany self-check Windows przeszły.

**Następne zadanie:** po zielonym CI połączyć neutralną projekcję O12 z
istniejącym syntetycznym formularzem K5C/K3. Negatywne przypadki muszą nadal
kończyć się HOLD; bez danych operacyjnych i bez instalacji.


## R27.010-K5D-O13 — projekcja sesyjna w formularzu K3

VERIFIED_SCOPED / PRODUCT NOT INTEGRATED / R21 UNQUALIFIED. O13 łączy
neutralny wynik O12 z istniejącym syntetycznym raportem K5C/K3, zachowując
cały raport bazowy jako dokładny prefiks. Jeden zweryfikowany skutek sesyjny
jest tylko ustaleniem cząstkowym; globalna decyzja pozostaje HOLD,
`action=NONE`, aktor nieustalony. Brak lub zmiana sesji, stary skutek, wiele
łańcuchów, lokalny HOLD oraz niepoprawna forma nie są awansowane.

O13 7/7, O4–O13 59/59, integracja K5C/K3/O13 22/22, R27 52/52. Lokalny
discover: 806 wykrytych, 798 PASS, 1 SKIP, 7 znanych ERROR blokady
`AF_UNIX/SOCK_SEQPACKET`. GitHub Actions #442: 4/4; Ubuntu 806 (805 PASS,
1 SKIP), Windows 806 (797 PASS, 9 SKIP), causal 73/73 na obu. Windows
package i izolowany self-check przeszły. [Checkpoint](evidence/R27.010-K5D-O13-CHECKPOINT.md),
[prerejestracja](evidence/R27.010-K5D-O13-PREREG.md).

**Następne zadanie:** prerejestrować związanie sekcji O13 skrótem bazowego
raportu i wejścia O12; próba replay na zmienionym formularzu ma zakończyć się
HOLD lub odrzuceniem. Bez integracji produktu, danych operacyjnych i instalacji.


## R27.010-K5D-O14 — wiązanie projekcji z wejściem

[Checkpoint O14](evidence/R27.010-K5D-O14-CHECKPOINT.md) dokumentuje osobny,
badawczy adapter integralności. SHA-256 wiąże dokładne bajty raportu K3,
kanoniczny multizbiór rekordów O12 i pełną projekcję O12/O13; weryfikator
odbudowuje całą kopertę. Zmiana raportu, rekordów, tekstu lub pól oraz replay
na innym K3 kończą się HOLD. O14 7/7, O4–O14 66/66, CI #448 4/4; pełne
regresje: Ubuntu 813/813 z 1 pominiętym, Windows 813/813 z 9 pominiętymi.
**Zakres wyłącznie badawczy; produkt, wersja i przypięcia bez zmian, R21
niezakwalifikowany.**

Następny falsyfikator O15: zaufany monotoniczny kwit epoki nad skrótem O14 i
próba odtworzenia starszej, kompletnej i samospójnej koperty. Zwykły skrót nie
uwierzytelnia źródła ani świeżości; brak świadka musi pozostać HOLD.


## R27.010-K5D-O15 — syntetyczny monotoniczny kwit epoki

[Checkpoint O15](evidence/R27.010-K5D-O15-CHECKPOINT.md) dodaje osobny
kontrakt świeżości nad dokładnym wiązaniem O14. HMAC wiąże świadka, epokę,
poprzedni kwit, nonce i `binding_sha256`; zaufany identyfikator, minimalna
epoka oraz poprzednik są dostarczane z zewnątrz. Kompletny stary pakiet,
replay na innym O14, obcy łańcuch i zmiana pól pozostają HOLD. O15 9/9,
O4–O15 75/75, CI #454 4/4; pełne regresje: Ubuntu 822/822 z 1 pominiętym,
Windows 822/822 z 9 pominiętymi. **Świadek jest syntetyczny; produkt,
wersja i przypięcia bez zmian, R21 niezakwalifikowany.**

Następny falsyfikator O16: wspólny rollback lokalnej koperty i lokalnego stanu
wobec drugiego, niezależnego checkpointu append-only. Brak niezależnego
checkpointu musi pozostać HOLD.
