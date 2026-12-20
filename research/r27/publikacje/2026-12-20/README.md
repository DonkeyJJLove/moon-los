# MOON ŁOŚ — rekurencyjna inteligencja obserwacyjna: wyniki programu R27

**Sebastian Wieremiejczyk (donkeyJJLove) · 20 grudnia 2026 r. · 16.0.9 DEV**

**[Pełny raport badawczy PDF — 39 stron, 19 rozdziałów](MOON-LOS-R27-WRITEUP-2026-12-20.pdf)** · **[Źródło raportu w Markdown](MOON-LOS-R27-WRITEUP-2026-12-20.md)**

Niniejszy writeup jest przewodnikiem po pełnym raporcie i jego wynikach, nie odrębnym eksperymentem. Raport obejmuje odzyskane materiały R26.043–046, R27.001–002, integrację wydania 16.0.9 DEV, synchronizację ARENY z MOON oraz R27.003-P0. Stan badań odzwierciedla rewizję `fa2f7755b121326074674748bbcd16eeb5e774b8`.

## 1. Przedmiot badań: ekonomia poznania

Budujemy strukturę informacyjną, w której ograniczony obserwator może zwiększać swoje zdolności rozstrzygania nie przez ciągłe zwiększanie mocy modelu, lecz przez zachowywanie relacji, eliminowanie udowodnionej redundancji, kontrolę ważności dowodów i pozyskiwanie informacji rozstrzygających. Celem programu R27 jest sprawdzenie, czy słabszy model wspomagany taką strukturą może przewyższyć silniejszy model działający na standardowej reprezentacji przy porównywalnym budżecie. To cel eksperymentalny, a nie ogłoszony wynik.

Percepcja nie jest autoryzacją. Ranking hipotez nie jest równoznaczny z prawdą referencyjną, a zgodność modeli nie jest dowodem niezależności obserwacji. Rozdzieliliśmy poprawność rankingu, trafność semantyczną, koszt obliczeniowy i rozstrzygalność. Pełne sformułowanie problemu i roli niezmienników: PDF, rozdziały 1–2 (s. 4–6).

## 2. Odzyskane eksperymenty R26: co jest wartością relacji?

R26.043 w rzeczywistej telemetrii MOON wykazała relację między zdarzeniami systemowymi, której nie zachowywała agregacja w oknach. Na materiale historycznym poza zbiorem odkrycia reguła czasowa związana ze zmianą trybu usługi BITS odtworzyła 55/55 przypadków w jednym kierunku i 0/56 w kierunku odwrotnym. Nie zidentyfikowano inicjatora zmian. W osobnym zadaniu retrospektywnego odtwarzania luk w Loghub zredukowano liczbę ocen dla pojedynczej luki z 329 988 do 10 353, czyli o 96,86%, zachowując TOP-2 w badanym zbiorze. W próbie historycznej zmiana generacji bez unieważnienia starego indeksu doprowadziła do 509/1920 zmienionych rankingów. PDF, rozdziały 3–4 (s. 6–10).

R26.044 zastąpiła bezpośrednie uzależnienie od identyfikatorów obiektów ich rolami względnymi. W głównej próbie 960 luk liczba poprawnych rekonstrukcji wzrosła z 123 do 262, przy czterech błędach i 694 HOLD. Odtworzono 92/467 par różnych obiektów. W sześciu dodatkowych domenach nie odzyskano jednak żadnej z 387 takich par przy tej regule. R26.045 pokazała, że droższy model historii przejść po wspólnej kalibracji nie poprawił rozstrzygnięć względem prostszej częstości i pamięci. Wyniki ujemne określają zakres przydatności reprezentacji i chronią przed wzrostem kosztu bez uzasadnionej wartości. PDF, rozdziały 5–6 (s. 10–13).

R26.046 wykazała kolizję obserwacyjną: identyczny opis sześciu kolejnych cykli MOON odpowiadał dwóm przeciwnym etykietom fazy planera ARTEX, ustalonym na podstawie niezależnego zapisu. Jeżeli dwa różne stany mają tę samą reprezentację, funkcja oparta wyłącznie na tej reprezentacji nie może poprawnie rozróżnić obu. Rozbudowanie historii nie rozwiązało problemu; w badanej próbie doprowadziło do wstrzymania wszystkich rozstrzygnięć. Wniosek: należy badać informację, której brakuje, a nie zakładać, że problem rozwiąże większy model. PDF, rozdział 7 (s. 13–16).

## 3. R27.001–002: od odzyskania dowodów do dokładnego kernela

W R27.001 odzyskano cztery pakiety R26 i wykonano 24/24 kroków odtworzeniowych. R27.002 odzyskała 500 par numer–nazwa metaniezmienników i fragmenty warunków dziesięciu z nich, nie pełne formalne definicje. Znaleziono dwa kontrprzykłady wobec wcześniejszej implementacji faktoryzacji i skorygowano kontrakt arytmetyczny oraz rozstrzyganie remisów. Zachowano oryginał, poprawki i przypadki regresji.

Dla luk o szerokości jednej i dwóch pozycji wyprowadzono warunki eliminacji kandydatów przy zachowaniu dwóch najwyżej ocenionych ścieżek (TOP-2): skwantowany, całkowitoliczbowy wynik ścieżki, wspólne składniki niezależne od rozpatrywanych kandydatów, nieujemny przyrost wartości obserwowanej krawędzi i jednoznaczny porządek remisów. Dla każdej pominiętej ścieżki konstrukcja wskazuje wystarczających kandydatów dominujących w tym porządku. W walidacji wykonano 62 336 zapytań i 124 672 rankingów w dwóch wariantach funkcji celu bez rozbieżności względem pełnego wzorca w tej samej arytmetyce. Zakres twierdzenia nie obejmuje dowolnych długości ani nieskwantowanego rankingu float. PDF, rozdziały 8–11 (s. 16–23), zawierają formalizm, dowód, kontrprzykłady, testy kontraktu i koszt kontroli.

## 4. 16.0.9 DEV: faktoryzacja kosztu faktoryzacji

Następnie usunięto powtórne obliczenia niezmiennego podproblemu podczas jednej generacji modelu. Ranking środkowych krawędzi można obliczyć raz i wykorzystać wielokrotnie, ponieważ wspólna stała nie zmienia porządku całkowitoliczbowego. Liczba odwiedzin środkowych krawędzi spadła ze 173 376 do 2520, czyli o 98,55%. W osobnym benchmarku 1800 zapytań, 3600 rankingów i siedmiu rund pomiarowych mediana czasu CPU spadła ze 195,157 do 175,813 ms (9,91% mniej względem poprawionego R27.002). Mediana badanego pełnego wzorca z pamięcią podręczną wynosiła 1455,078 ms, czyli 8,28 razy więcej od nowego kernela. Wszystkie 3600 rankingów były zgodne. Redukcja licznika operacji nie jest automatycznie redukcją CPU o ten sam procent; pomiary nie obejmują całego systemu, akwizycji ani kosztu inferencji. PDF, rozdział 12 (s. 23–26).

Wydanie 16.0.9 DEV zachowuje wcześniejszy monitor i kontrolę operatora. Zrównano lokalną poprawkę ARENY potrzebną do współpracy z ARTEX z publicznym repozytorium (PR #5); nie wykonano w tym etapie pełnej próby ARTEX end-to-end. Rozbudowa laboratorium (PR #6) przeszła 19/19 testów dedykowanych, 377/377 pełnej regresji na MOON i 4/4 zadań CI. Nowy moduł pozostaje eksperymentalny, doradczy; bez jawnego wejścia badawczego domyślnie zwraca HOLD. PDF, rozdziały 12–13 i 18 (s. 23–27, 35–36).

## 5. R27.003-P0: algorytm wspomaga prowadzenie własnych badań

Na rzeczywistych lokalnych modelach Bielik i GPT-OSS wykonano próbę wykonalności pętli badawczej. Te same fakty przedstawiano w reprezentacji płaskiej i relacyjnej, a odpowiedzi rozstrzygał niezależny deterministyczny wzorzec. Uzyskano osiem odpowiedzi, siedem poprawnych. Bielik popełnił jedyny błąd w widoku relacyjnym, choć poprawnie odpowiedział w widoku płaskim; GPT-OSS uzyskał po 2/2 w obu widokach. Nie dowodzi to przewagi słabszego modelu ani przewagi struktury. Porażka jest zachowana jako kontrprzykład do następnej iteracji. Początkowy błąd transportu również został odtworzony i zamieniony na test regresji. PDF, rozdziały 14–15 (s. 27–31).

## 6. Program dalszego rozwoju i granice wyniku

Dalsze badania obejmują dynamikę klas równoważności przy dryfie, adaptacyjną akwizycję dowodów, porównanie pełnych budżetów poznawczych, niezależne znaczniki stanów aktora, rzeczywiste porównanie z OpenTelemetry na równoważnym zadaniu i rozstrzygającą próbę słabszej inteligencji wspomaganej strukturą. Program porządkuje 100 iteracji i osiem bramek kwalifikacyjnych. Materiał R26.047–071 pozostaje niekompletny, a pełne definicje MI001–MI500 nie zostały odzyskane. Nie wykazano jeszcze parametrów produkcyjnych FPR/FNR/BER, przewagi nad kompletnym systemem OpenTelemetry ani przewagi słabszego modelu przy równym łącznym budżecie. Wydanie zachowuje status DEV. PDF, rozdziały 16–19 (s. 31–37).

Najważniejszy dotychczasowy rezultat to konstrukcja, która pozwala dokładnie ograniczać pracę określonego algorytmu, zachowując jego wynik, a zarazem ujawnia granice wiedzy dostępnej w danej reprezentacji. W programie R27 te same zasady stają się metodą organizacji badań: hipoteza, niezależny wzorzec, pomiar, kontrprzykład, korekta, regresja, ponowna kwalifikacja.

## Materiały źródłowe i odtwarzalność

- [Raport PDF](MOON-LOS-R27-WRITEUP-2026-12-20.pdf) — formalizm, dane porównawcze, pełna bibliografia i instrukcja odtwarzania (s. 37–39).
- [Raport Markdown](MOON-LOS-R27-WRITEUP-2026-12-20.md) — tekst do dalszego przetwarzania przez systemy agentowe.
- [Kontrakt algorytmiczny i instrukcje uruchomienia](../../README.md), [wyniki](../../RESULTS.md), [program R27](../../PROGRAM.md), [protokół agentów](../../PROTOKOL-AGENTOW.md), [stan badań](../../STAN.md).
- [Rewizja źródłowa badania](https://github.com/DonkeyJJLove/moon-los/tree/fa2f7755b121326074674748bbcd16eeb5e774b8) · [PR #4](https://github.com/DonkeyJJLove/moon-los/pull/4) · [PR #5](https://github.com/DonkeyJJLove/moon-los/pull/5) · [PR #6](https://github.com/DonkeyJJLove/moon-los/pull/6).

SHA-256 raportu PDF: `da737ee6fb1d91bb9290a24b43b0062fc63c6b026402825e32c990655b790e3d`.

SHA-256 źródła Markdown: `ab7c2d738dc9abfc6978c607916c2a43aaff9029534ee996b9927a6668d6e2b6`.
