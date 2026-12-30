# R27 — Odzyskiwanie dowodów i konsolidacja algorytmiczna

**28.12.2026: 16.0.13 DEV / K5C** — [skonsolidowany checkpoint](evidence/R27.010-K5C-CHECKPOINT.md), [obsługa operatorska](../../docs/operator.md). E01 PARTIAL, G1 HOLD; pracę nad wiązaniem wieloobiektowym planuje K5D. Bez kwalifikacji R21. Poniżej zachowane wcześniejsze wyniki.

[16.0.10 DEV](../../R27-RELEASE-16.0.10-DEV.md) zawiera K2. Porównania K1, K2 i GK korzystają z odrębnej implementacji rdzenia 16.0.9. [Stan kwalifikacji](STAN.md).

Wydanie bazowe: 16.0.8 DEV, gałąź main 3cc44822c6b94fef6b1c661c63a024c20c3b7289.
W iteracjach R27.001–002 odzyskano archiwa źródłowe R26.043–046 oraz pary
numer–nazwa MI001–MI500 z indeksowanych podsumowań badań. Odzyskano fragmenty
warunków dotyczących dziesięciu metaniezmienników; nie zakwalifikowano żadnej
pełnej definicji formalnej. Nie scalono żadnych metaniezmienników na podstawie
nazwy ani nie stwierdzono ich równoważności. W tym audycie nie odzyskano
pakietów R26.047–071. Są to ograniczenia pochodzenia materiału badawczego,
a nie obserwacje brakujących zdarzeń.

## Kontrakt algorytmiczny

Wyłącznie rekonstrukcja retrospektywna: chwila badanego zdarzenia poprzedza
obserwowany prawy koniec przedziału i chwilę decyzji. Każdy kontekst zawiera
identyfikator obiektu, identyfikatory lewego i prawego zdarzenia, odległość,
czasy obu zdarzeń oraz chwilę dostępności danych. Ich znaczenie i pochodzenie
muszą zostać ustalone przez podmiot przekazujący kontekst. Moduł weryfikuje
strukturę, generację, skrót modelu, obserwatora, sesję i losowy identyfikator
epoki procesu. Nie uwierzytelnia źródła, ciągłości obiektu ani czasu globalnego
i nie zapewnia trwałej ochrony przed ponownym użyciem danych. Nieobsługiwana
szerokość luki, niekompletny lub nieaktualny kontekst oznacza HOLD. Ranking
nie daje uprawnień do wykonania działania i nie dowodzi wykorzystania AI.

Dla n kolejnych identyfikatorów zdarzeń wartość krawędzi stanowi zaokrąglony
iloczyn 10^12 i logarytmu naturalnego z (liczność+0,5)/(suma wiersza+0,5(n+1)).
Nieznane końce przedziału przyjmują indeks n. Oba warianty funkcji celu
odejmują wartość przejścia bezpośredniego, a drugi wariant dodatkowo
uwzględnia skwantowany logarytm odległości. Kolejność kandydatów ma znaczenie
przy rozstrzyganiu remisów.

Dla szerokości 1 suma zbiorów obserwowanych sąsiadów wychodzących i
obserwowanych poprzedników końca przedziału, uzupełniona o dwóch najlepszych
pozostałych kandydatów domyślnych w kolejności po kwantyzacji, zawiera dwie
najwyżej oceniane ścieżki (TOP-2). Dla szerokości 2 zbiór możliwych ostatnich
elementów ścieżki obejmuje dwa najlepsze wiersze domyślne, dwa najlepsze
kandydaty krawędzi środkowej przy domyślnych przejściach pierwszym i ostatnim,
następniki obserwowanych pierwszych krawędzi oraz obserwowane poprzedniki
prawego końca przedziału. Każda pominięta ścieżka jest zdominowana przez dwie
dopuszczone ścieżki w tym samym porządku całkowitoliczbowej funkcji celu
(przyrost wartości obserwowanej krawędzi jest nieujemny). Dla każdego
ostatniego elementu wystarczą dwa najlepsze prefiksy. Domyślna wartość
pierwszej krawędzi jest wspólna dla porównywanych kandydatów, nawet jeśli
różni się między zdarzeniami początkowymi. Porządek krawędzi środkowych można
więc obliczyć raz na generację. Nie stwierdzono równoważności z nieskwantowaną
arytmetyką zmiennoprzecinkową ani dla dowolnej długości trajektorii.
Usunięcie wpisu z pamięci podręcznej LRU powoduje wyłącznie ponowne obliczenie.

Limit słownika (512), sumy wiersza (10^15), liczby kontekstów (64) i pamięci
podręcznej (domyślnie 4096, maksymalnie 8192) to ograniczenia inżynierskie,
nie empiryczne progi bezpieczeństwa. Przekroczenie limitów na granicy
kontrolowanego interfejsu skutkuje odrzuceniem danych.

## Odtworzenie badań

W katalogu głównym repozytorium wykonaj:
- `python -B -m unittest -v test_reconstruction27`;
- `python -B research/r27/benchmark.py`;
- pełną regresję: `python -B -m unittest discover`.

Niezależny wzorzec wyczerpujący i pierwotny historyczny kernel służą do
porównań syntetycznych; nie wchodzą w skład zainstalowanego silnika.
Poprzednia poprawiona implementacja bazowa stosuje kanoniczne wiersze
i rozstrzyganie remisów po kwantyzacji. W repozytorium nie umieszczono
danych klientów, prywatnych fragmentów kontekstu, kluczy ani zapisów
operacyjnych.

Adapter raportowy K5D-O12 odtwarza się poleceniem
`python -B -m unittest -v test_k5d_o12_report_adapter`. Jest to syntetyczna
projekcja badawcza: `VERIFIED_EFFECT` wymaga jednej jawnej sesji i niezależnego,
późniejszego skutku; brak sesji, konflikt, wiele komponentów lub lokalny HOLD
nie są naprawiane ani wybierane heurystycznie. Adapter nie wykonuje działania
i nie przypisuje aktora.

## Nowe kierunki badań — R27.003 i kolejne

1. Dynamiczna równoważność ilorazowa podczas dryfu: rozdrobnienie podziału,
   odrzucanie nieaktualnych certyfikatów, koszt rozdzielania i scalania klas
   oraz porównanie z pełnym modelem.
2. Kalibracja rzeczywistego kosztu: niezależny pomiar akwizycji, utrzymania
   certyfikatów, opóźnień, zużycia pamięci i kosztu alternatywnego przy
   prerejestrowanych budżetach oraz sparowanych zbiorach odłożonych.
3. Dowody czasowe i przyczynowe: niezależny świadek konsumpcji odpowiedzi,
   trwała monotoniczna epoka, poświadczenie tożsamości obiektu, atomowość
   publikacji i falsyfikacja obserwatora. Cisza nie dowodzi braku zdarzenia.
4. Odwzorowanie semantyki Windows: wersjonowany słownik, rzeczywisty adapter
   i równoległa obserwacja tylko do odczytu. Niepełne źródła pozostają HOLD.
5. Porównanie z OpenTelemetry na równoważnym zadaniu: to samo źródło surowych
   danych, czas i budżet, rzeczywisty OpenTelemetry Collector oraz jawnie
   zdefiniowana warstwa rekonstrukcji. Oddzielić przepustowość zbierania
   danych od kosztu wnioskowania i pozyskiwania dowodów.
6. Niezależne etykiety rzeczywistych przypadków z udziałem aktora AI i bez
   niego, ślepa próba operatorska, rzeczywista próba 72 h, dryf, precyzja,
   czułość, FPR/FNR/BER i opóźnienie p99. Wstrzymane rozstrzygnięcia liczyć
   oddzielnie. Obecne dowody nie kwalifikują systemu do produkcji.

## Rekurencyjny program badawczy

- [Cały program R27 — 100 iteracji i osiem bramek](PROGRAM.md)
- [Protokół prowadzenia badań przez systemy agentowe](PROTOKOL-AGENTOW.md)
- [Stan dowodów i kolejna iteracja](STAN.md) · [rejestr maszynowy TOML](porzadek.toml)
- [Wykonywalna próba lokalna Bielik/GPT-OSS](laboratorium.py) · [testy kontraktu](../../test_r27_laboratorium.py)

## Publikacje naukowo-techniczne

- [MOON ŁOŚ — rekurencyjna inteligencja obserwacyjna: wyniki programu R27](publikacje/2026-12-20/README.md) (20.12.2026) · [pełny raport PDF](publikacje/2026-12-20/MOON-LOS-R27-WRITEUP-2026-12-20.pdf) · [źródło Markdown](publikacje/2026-12-20/MOON-LOS-R27-WRITEUP-2026-12-20.md). Synteza badań, nie nowa kwalifikacja.


## O13 — odtworzenie projekcji sesyjnej do K3

```bash
python -B -m unittest -v test_k5d_o13_k3_projection
python -B -m unittest -v test_k5c_synthesis test_k3_operator_report test_k5d_o13_k3_projection
```

O13 działa wyłącznie na publicznym materiale syntetycznym. Gotowy raport
K5C/K3 jest zachowywany jako dokładny prefiks, a wynik O12 trafia do osobnej
sekcji sesyjnej. Nawet przy lokalnym `VERIFIED_EFFECT` globalny wynik
pozostaje `HOLD`, działanie `NONE`, aktor nieustalony. Brak lub zmiana
sesji, stary skutek, wiele łańcuchów, lokalny HOLD oraz nierozpoznawalna forma
nie są naprawiane. [Checkpoint O13](evidence/R27.010-K5D-O13-CHECKPOINT.md) ·
[prerejestracja](evidence/R27.010-K5D-O13-PREREG.md).
