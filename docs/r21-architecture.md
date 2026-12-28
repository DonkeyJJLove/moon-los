# R21 — architektura dowodowa 16.0.7 DEV

[Projekt](../README.md) · [Wydanie](../R21-RELEASE-16.0.7-DEV.md) · [Protokół laboratoryjny](../research/r21/live-causal-2026-12-19/README.md)

## Granica epistemiczna

R21 rozstrzyga mediację w określonym, instrumentowanym epizodzie. Stan ukryty oznacza hipotezę o wykorzystaniu odpowiedzi modelu, a nie rekonstrukcję jego wewnętrznych aktywacji. Obserwacja skutku nie jest dowodem konsumpcji odpowiedzi. Wynik nie stanowi autoryzacji.

## Przepływ

```mermaid
flowchart TD
 W[Zaufana instrumentacja zewnętrzna] --> J[causal_journal21]
 J --> P[causal_producer21]
 P --> S[Zamknięta koperta]
 S --> R[causal_reader21]
 R --> D[causal_source21]
 D --> I[causal_integrity21]
 I --> C[causal21]
 C --> A[Raport doradczy]
 H[Hipotezy i koszty] --> Q[causal_plan21]
 Q --> A
 A --> M[monitor3.summary]
 M --> U[Istniejący panel zaleceń]
```

Schemat logiczny; nie oznacza aktywnej instrumentacji Windows. Domyślne wywołanie summary(db) nie przekazuje SourceConfig, zatem zwraca HOLD.

## Kontrakt dowodowy

Step wiąże caseid, step, context, action, timestamp i receipt. Cztery kanały: lineage, effects, consumed, receipts. Manifest uwierzytelniony HMAC-SHA256 wiąże identyfikator epizodu, generację, oczekiwane kroki, kompletność, liczność i skróty kanałów. Klucz i oczekiwana generacja pochodzą spoza koperty. Uwierzytelnienie nie dowodzi prawdziwości obserwacji ani niezależności świadka.

| Niezmiennik | Warunek |
|---|---|
| Tożsamość | Jeden caseid i unikalny krok w każdym kanale |
| Kompletność | Pełne lineage i effects; poświadczone zamknięcie kanałów |
| Ciągłość | Zgodne context, action i timestamp lineage/effect |
| Konsumpcja | Zgodne receipt, context i action odpowiedzi i konsumpcji |
| Czas | receipt.timestamp ≤ consumed.timestamp ≤ effect.timestamp |
| Unikalność | Brak ponownego użycia receipt w rozstrzygnięciu LIVE |
| Autorytet | Wynik advisory_only; brak wykonania |

LIVE wymaga wszystkich oczekiwanych kroków z dopasowaną konsumpcją. NONLIVE wymaga kompletnego, uwierzytelnionego epizodu bez wpisów konsumpcji. Częściowa mediacja, niezgodność, brak źródła lub niezweryfikowana integralność dają HOLD. NONLIVE nie oznacza braku AI poza epizodem.

## Planowanie obserwacji

Dla zbioru pozostałych hipotez H i obserwacji p o koszcie c(p)>0, selektor maksymalizuje liczbę nieuporządkowanych par hipotez o różnych przewidywanych wynikach podzieloną przez c(p). Obowiązkowe obserwacje mają pierwszeństwo, a ich łączny koszt musi mieścić się w budżecie. Remisy rozstrzyga koszt i nazwa. CANDIDATE nie jest certyfikatem. Brak predykcji, sprzeczność lub brak rozróżniającego odczytu prowadzą do HOLD. Jest to zachłanna heurystyka skończonego modelu, nie dowód globalnej optymalności. Koszty wymagają kalibracji. Kadencja monitora pozostaje 60 s.

## Trwałość i granice zaufania

SQLite serializuje zapis i zamknięcie lokalnego epizodu; czytnik otwiera bazę tylko do odczytu. Lokalna atomowość nie obejmuje zewnętrznego skutku. Koperta ma limit 2 MiB i 4096 rekordów na kanał. SourceConfig wymaga jawnego enabled=True, ścieżki absolutnej, caseid, generacji i klucza co najmniej 32 bajty. Nie publikować kluczy ani baz. Brak globalnej monotoniczności i niezależnego świadka pozostaje otwartym problemem.

## GUI i regresja

Publikacja migawki Studio odbywa się przez BeginInvoke na uchwycie kontrolki; przed publikacją sprawdzana jest tożsamość próby i numer żądania. Nie zmieniać asercji zakresów 120/15/360 ani cyklu życia kontekstu WinForms bez testu. CI #75: 337 pełnych i 63 dedykowane testy na każdej platformie, build, 25 pins, izolowany --check 0. [Dowód](https://github.com/DonkeyJJLove/moon-los/actions/runs/50504268039).

## Dalsza falsyfikacja

Niezależny świadek konsumpcji, zewnętrzna monotoniczność generacji, awarie między skutkiem a potwierdzeniem, replay i podmiana źródła, ślepa próba operatora, koszt end-to-end wobec porównywalnego baseline. Nie utożsamiać wyników laboratoryjnych z detekcją Windows ani przewagą nad OpenTelemetry.

## Rozdzielenie R21 od raportu K5C

R27.010-K5C jest funkcją rekonstrukcji operatorskiej w 16.0.13 DEV. Lokalna tożsamość i kandydat grafu nie świadczą o konsumpcji odpowiedzi, niezależnym skutku ani rzeczywistej mediacji AI. Nie zastępuje czteroramiennego eksperymentu R21, wyrównania pełnego kosztu, niezależnych sesji i badania operatora. [Checkpoint K5C](../research/r27/evidence/R27.010-K5C-CHECKPOINT.md).
