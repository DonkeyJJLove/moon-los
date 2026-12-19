# MOON-ŁOŚ — próba rekonstrukcji ukrytej przyczynowości
**19 grudnia 2026 | MOON | badanie izolowane, bez modyfikacji zainstalowanego wydania 16.0.6**

## Rozstrzygnięcie

Potwierdzono możliwość rekonstrukcji źródła kontrolowanej zależności przyczynowej oraz przewagę adaptacyjnego wyboru pomiarów w określonym modelu hipotez, kosztów i zakłóceń. Nie jest to dowód wykrycia nieznanego aktora AI na rzeczywistym hoście, uniwersalnej przewagi nad OpenTelemetry ani przewagi Bielika nad GPT-OSS w ogólnej inteligencji. Prototyp badawczy nie został wdrożony do produkcyjnego Łosia.

## A. Ślepa próba ze zbiorem obserwacji

- 1 000 scenariuszy, z czego 800 niezależnych i 200 dokładnych bliźniaków klasy A.
- 500 000 syntetycznych zdarzeń; 200 rzeczywistych indywidualnych odpowiedzi Bielika wybierających politykę wykonywaną w izolowanym symulatorze (nie autonomiczne sterowanie hostem).
- Obserwator otrzymywał dane bez etykiety źródła; oracle przechowywano oddzielnie. Nie była to niezależna podwójnie ślepa próba prowadzona przez dwóch badaczy.
- Pozytywne przypadki: 400; negatywne: 400. Bliźniaków nie liczono jako niezależnych.

| Metryka | Losowy plan | Optymalizowany plan stały | Adaptacyjny prototyp |
|---|---:|---:|---:|
| Dokładne odpowiedzi | 714/800 | 800/800 | 799/800 |
| FPR | 0% | 0% | 0,25% |
| FNR (w tym błędne wskazanie źródła) | 20,5% | 0% | 0% |
| Średnia liczba pomiarów | 7,48375 | 8,2275 | 8,2275 |
| p99 obliczeń (ms) | 0,2636 | 0,2330 | 0,6711 |

Dla adaptacyjnego prototypu jednostronne górne granice Wilsona 95%: FPR 1,113%, FNR 0,672%. Produkcyjny klasyfikator semantyczny 16.0.6, uruchomiony na zadaniu predykcji maskowanego wyniku, uzyskał 4281/6400 (66,89%); jest to odrębne zadanie, nie bezpośrednio porównywalne z ustalaniem źródła.

Negatywna kontrola: 200/200 bliźniaków miało identyczne rozstrzygnięcia i transkrypty każdej metody. Nie da się na tej podstawie przypisać działania AI. Kod aktora wybierał politykę przez Bielika, następnie symulator realizował ją deterministycznie.

## B. Dokładna optymalizacja pozyskiwania dowodu

Niezależna seria 1000 losowych katalogów po 8 hipotez i 8 binarnych testów; masy a priori: liczby 1–8, koszty hipotetycznych pomiarów: 1–4 jednostki. Nie wykluczano katalogów z równoważnymi hipotezami. Algorytm dynamiczny minimalizuje koszt warunkowo dla bieżącego zbioru kandydatów; optymalizacja planu stałego wybiera globalną kolejność pomiarów z możliwością wcześniejszego zakończenia.

| Wynik | Wartość |
|---|---:|
| Średni oczekiwany koszt adaptacyjny | 5,152054 |
| Średni oczekiwany koszt optymalnego planu stałego | 5,643897 |
| Relatywna redukcja | 8,7146% |
| Adaptacyjny niższy koszt / remis / gorszy | 908 / 92 / 0 |
| Weryfikowane ukryte stany | 8000 |
| Stany w klasach nierozróżnialnych | 208 |
| p99 planowania adaptacyjnego / stałego (ms) | 0,3314 / 2,4542 |

Sprawdzono wykonanie wszystkich ścieżek, a trzy katalogi sprawdzono również pełnym przeszukaniem kolejności stałego planu.

Formalny warunek: jeżeli zbiór dopuszczalnych polityk adaptacyjnych zawiera wszystkie dopuszczalne plany stałe, przy tym samym modelu obserwacji, regułach zakończenia i koszcie, minimum oczekiwanego kosztu w pierwszym zbiorze nie może być większe od minimum w drugim. Ścisła poprawa zachodzi w niektórych, nie wszystkich katalogach. To twierdzenie o określonej klasie problemów, a nie ogólna przewaga nad wszystkimi systemami.

## C. Rzeczywisty OpenTelemetry SDK

Istniejący SDK 1.41.1, TracerProvider, SimpleSpanProcessor, InMemorySpanExporter, bez sieciowego Collectora. 500000 zdarzeń w 1000 epizodach; zachowano 1000/1000 dokładnych reprezentacji danych oraz 1000/1000 wyników i transkryptów tego samego klasyfikatora. Mediana ingestu 1,552 ms na 500 zdarzeń; p99 2,578 ms. Nie jest to pomiar porównawczej wydajności kompletnych systemów.

## D. Testy zakłóceń

Dwie niezależne serie po 1000 syntetycznych prób; 500 pozytywnych i 500 negatywnych w każdej; 2% niezależnych błędów odpowiedzi i 10% niezależnych braków pomiaru. Próg posterioru 0,99. Niepełne rozstrzygnięcie pozytywnego przypadku jest liczone jako pominięcie; negatywne abstencje są raportowane osobno.

| Seria i metoda | FPR | FNR dokładnego źródła | BER | Średni koszt | p99 obliczeń |
|---|---:|---:|---:|---:|---:|
| Budżet 24, adaptacyjna | 0,2% | 17,0% | 8,6% | 14,075 | 0,969 ms |
| Budżet 24, stała | 0,2% | 59,2% | 29,7% | 20,893 | 0,1367 ms |
| Budżet 24, losowa | 0,4% | 77,2% | 38,8% | 21,283 | 0,1237 ms |
| Budżet 48, adaptacyjna | 0,4% | 3,8% | 2,1% | 14,888 | 1,3315 ms |
| Budżet 48, stała | 0,6% | 9,4% | 5,0% | 26,174 | 0,1723 ms |
| Budżet 48, losowa | 0,4% | 23,0% | 11,7% | 29,179 | 0,1835 ms |

W drugiej serii adaptacyjna metoda spełniła cele FPR ≤3%, FNR ≤10%, BER ≤10%, czułość ≥90%, p99 obliczeń ≤5 ms. Górne jednostronne granice Wilsona 95%: FPR 1,2014%, FNR 5,4732%. Średnia redukcja kosztu 43,12% względem kontrolnego planu stałego. Plan stały był optymalny dla modelu bezszumowego, nie wykazano jego optymalności w warunkach szumu. Czas obliczeń nie obejmuje fizycznego pozyskania dowodu; nie potwierdzono celu opóźnienia end-to-end na hoście. Pierwsza seria nie spełniła celu FNR. Budżet zmieniono na 48 w nowej, niezależnej próbie, nie zmieniając progu pewności.

## E. Modele — ślepa próba 2x2

40 niezależnych katalogów, 160 rzeczywistych wywołań modeli (40 w każdym ramieniu), jednakowy limit 512 tokenów i koszt obserwacji ≤5 jednostek. Model miał podać jedyne zgodne źródło albo -1 dla nierozróżnialności.

| Model i plan | Poprawna odpowiedź | Poprawny format | Nieuzasadnione przypisania dodatnie* |
|---|---:|---:|---:|
| Bielik, adaptacyjny | 5/40 | 40/40 | 35 |
| Bielik, stały | 7/40 | 40/40 | 33 |
| GPT-OSS, adaptacyjny | 2/40 | 2/40 | 0 |
| GPT-OSS, stały | 4/40 | 4/40 | 0 |

*Nieuzasadnione przypisanie oznacza zaproponowane źródło, które nie jest jedynym źródłem zgodnym z dowodami. Nie oznacza złośliwej akcji.

GPT-OSS w 74/80 prób nie dostarczył prawidłowej odpowiedzi JSON, więc wynik nie potwierdza jego ogólnej niższej inteligencji. Bielik popełnił 68 nieuzasadnionych przypisań. Niezależny weryfikator warunków dopuścił tylko 18 ze 160 odpowiedzi, a pozostałe oznaczył HOLD. W żadnym z tych przypadków fałszywe przypisanie nie przeszło bramki. To dowód przydatności kontroli dowodowej, nie dowód bezbłędności modeli.

## F. Audyt i pakiet

Audyt niezależnie odtworzył skróty danych wejściowych, prawdy referencyjnej, wyników, protokołu, liczbę zdarzeń, 8000 ścieżek katalogów, a także liczniki obu prób zakłóceń. Wszystkie sprawdzenia zakończyły się pozytywnie.

- SHA-256 archiwum: `bbfd6f86f46d88708c1516b3ecdcc184bc84cb4333dc330f4645100d38af8717`; zawartość: 32 pliki, test ZIP pozytywny.
- SHA-256 kanonicznego strumienia 500000 zdarzeń: `4a64de4ab1bb4b7aec3e563ef0a2af4052ee6881f3155de8277db777e753c406`.
- SHA-256 pierwotnego protokołu v1.1: `4b58a596256a179c6ff4ae72c8a1ea1a78144dc4a1d04273f7ee58ff18370524`.

Pierwsze wywołanie aktora wsadowego zostało przerwane ze względu na niepoprawny format; zastąpiono je indywidualnymi rzeczywistymi wywołaniami, bez podstawiania odpowiedzi syntetycznych. Jeden start próby zakłóceń nie doszedł do skutku po ponownym połączeniu agenta. Zadanie ponowiono dopiero po stwierdzeniu, że nie zostało uruchomione. Weryfikacja ostatniego stanu produkcyjnego obserwatora MOON potwierdziła status running i 1376 okien. W trakcie próby nie aktualizowano repozytorium, wersji aplikacji ani konfiguracji ochrony.

Materiał źródłowy, pliki baz, identyfikatory i archiwum pozostają na komputerze operatora. Publikujemy metodologię, agregaty i skróty oryginalnego materiału, nie surowe logi.

## Wniosek

Udowodniono warunkową optymalność adaptacyjnej selekcji dowodów w zadeklarowanym modelu, empiryczną poprawę przy symulowanych zakłóceniach oraz konieczność rozpoznawania klas równoważności. Następny etap: walidacja na nowych heterogenicznych scenariuszach i izolowanym systemie rzeczywistym, z pomiarami fizycznego kosztu odczytu i autonomicznymi decyzjami aktora w czasie eksperymentu oraz integracja z MOON-ŁOŚ dopiero po niezależnej regresji. [Kolejna próba w rzeczywistej, instrumentowanej usłudze](README.md) jest osobnym eksperymentem.
