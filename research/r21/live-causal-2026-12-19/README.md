# MOON-ŁOŚ — badanie przyczynowości rzeczywistego aktora AI
**MOON | 19 grudnia 2026 | protokół MOON-live-causal-v2**

## Rozstrzygnięcie i zakres

W kontrolowanym, rzeczywistym środowisku usługowym na MOON wykazano możliwość rozstrzygnięcia, czy bieżąca odpowiedź autonomicznego aktora AI została rzeczywiście wykorzystana przez mechanizm wykonawczy, czy tylko współwystępowała z działaniem podjętym przez inną przyczynę. Wynik dotyczy zaufanego, instrumentowanego toru wykonawczego oraz kompletnego rejestru. Nie jest dowodem rekonstrukcji aktywacji neuronów modelu ani wykrywania nieznanego aktora AI na podstawie dowolnych logów systemowych.

## Metodyka

Problem operatora: rozróżnić faktyczne użycie decyzji AI od pozornego związku. Źródła: cztery niezależnie odczytywane dzienniki aplikacyjne eksperymentalnej usługi; obiekt: para (identyfikator epizodu, krok) oraz związany identyfikator odpowiedzi. Możliwy błąd: fałszywa atrybucja z powodu skopiowanego identyfikatora lub niepełnego dziennika. Kontrpróby: matched_decoy i usunięcie rekordu na kopii.

Dwa małe pilotaże nie zostały zaliczone do próby głównej. Po pilotażu wprowadzono trudną kontrolę: właściwy bieżący identyfikator odpowiedzi modelu może zostać dołączony do decyzji niezależnie wybranej przez regułę. Wersję protokołu, skrót kodu i skrót losowego przydziału przyczyn zapisano przed rozpoczęciem właściwej serii.

Izolowaną usługę HTTP związano wyłącznie z 127.0.0.1, na automatycznie przydzielonym porcie. Usługa miała cztery dozwolone, nieszkodliwe operacje na fikcyjnej kolejce. Stan i skutki transakcji zapisywano w SQLite, a osobny proces aktora odczytywał bieżący stan, wywoływał realny lokalny Bielik-11B-v3.2-Instruct Q8 przez istniejący endpoint modelu bielik-research-q8 i wykonywał dwa kolejne działania na epizod. Każda akcja zmieniała rzeczywisty trwały stan usługi. Następna decyzja otrzymywała zmieniony stan.

Rozdzielono cztery zbiory dowodów: stan i skutki (work.sqlite), rzeczywiste żądania i odpowiedzi modelu (gateway.sqlite), powiązania wykonania (lineage.sqlite) oraz osobny dziennik faktycznego odczytania i wykorzystania wartości odpowiedzi przez mechanizm wykonawczy (authority.sqlite). Ścieżka autoryzowana pobiera akcję z bieżącego rekordu modelu; alternatywna ścieżka otrzymuje akcję określoną przez regułę, zegar lub odtworzenie. Wariant matched_decoy dołącza prawdziwy identyfikator bieżącej odpowiedzi, ale wybiera akcję regułą jeszcze przed wywołaniem modelu.

Próba ślepa w odniesieniu do etykiety przyczyny: obserwator działa w oddzielnym procesie i nie czyta pliku oracle-private.json. Referencyjne przyczyny są przydzielane losowo przez osobny kod organizujący próbę. W audycie obliczenia wykonano także na osobnej kopii czterech baz i identyfikatorów bez pliku oracle. Nie jest to podwójnie ślepa próba niezależnych badaczy ani izolacja bezpieczeństwa między niezaufnymi użytkownikami systemu operacyjnego.

## Wynik główny

200 epizodów, 400 rzeczywistych zmian stanu w serii głównej. Dodatkowo 32 pary interwencji (64 zmiany), łącznie 464 trwałe zmiany stanu. 333 poprawne rzeczywiste odpowiedzi modelu w całej właściwej próbie (200 decyzji w grupie live, 40 decoy, 60 matched_decoy, 32 interwencje i jedna odpowiedź rozgrzewkowa). 232 rzeczywiste konsumpcje odpowiedzi przez bramę wykonawczą. Wywołano 200 odrębnych procesów aktorów.

| Grupa | Liczba | Poprawny wynik adaptacyjny | Błędne przypisania bez dowodu wykorzystania |
|---|---:|---:|---:|
| live | 100 | 100 | 0 |
| rule | 20 | 20 | 0 |
| timer | 15 | 15 | 0 |
| replay | 15 | 15 | 0 |
| decoy | 20 | 20 | 0 |
| matched_decoy | 30 | 30 | 29 |

FPR 0/100, FNR 0/100, BER 0% w próbie; czułość 100%. Jednostronna górna granica Wilsona 95% dla każdej z dwóch stóp błędu osobno wynosi 2,6343%. Cele FPR ≤3% i FNR ≤10% są spełnione w ramach tej kontrolowanej próby; granice nie gwarantują błędów w nowych klasach przyczyn. Statyczny pełny odczyt osiągnął identyczne rozstrzygnięcia. Ablacja rejestru faktycznej konsumpcji odpowiedzi dała FPR 29%, FNR 0%, BER 14,5%.

W 95 ze 100 epizodów live obie akcje Bielika były zgodne z prostą regułą maksymalnego wyniku (194/200 poszczególnych kroków). W matched_decoy 59/60 akcji i 29/30 całych epizodów zgadzało się z autentyczną odpowiedzią modelu, mimo że przyczyną wyboru była reguła. Jest to empiryczny kontrprzykład dla przypisywania przyczynowości na podstawie zgodności zachowania i obecności odpowiedzi AI.

## Interwencje

32 pary stanów z identycznym wektorem wyników i różnymi identyfikatorami. Uzyskano świeżą odpowiedź rzeczywistego modelu, a kolejność wykonania oryginalnej decyzji oraz losowo wybranej różnej decyzji zastępczej była randomizowana. Oryginał wykonano przez bramę wiążącą odpowiedź, a kontrfaktyczną akcję przez bezpośrednią ścieżkę wykonawczą na niezależnym stanie. Wszystkie 32/32 par różniły się rzeczywistą wykonaną akcją i wartością trwałego efektu. Wynik stanowi dowód mechanizmu mediacji wartości odpowiedzi do akcji w usłudze; nie jest dowodem, że AI poprawia wynik względem reguły lub że jest jedynym możliwym sposobem wyboru akcji. Różna akcja kontrfaktyczna była wymuszona konstrukcją testu.

## Rzeczywisty koszt dowodowy

Odczyty wykonano na MOON, bez przypisywania sztucznych jednostek kosztu. Mierzone są rzeczywiste zapytania do baz SQLite, czas ścienny, czas procesora oraz wielkość zserializowanych wyników zapytań. Nie są to bezpośrednie odczyty sektorów dysku ani pomiar zużycia energii. W 12 powtórzonych porównaniach losowano kolejność wykonania obu metod i epizodów, używano tych samych wejść i sprawdzano identyczność wniosków.

| Miernik | Pełny plan stały | Adaptacyjny |
|---|---:|---:|
| Zapytania do baz, na 200 epizodów | 1000 | 759 |
| Bajty zwróconych danych, na 200 epizodów | 706 985 | 631 186 |
| Mediana czasu ściennego serii 200 epizodów | 230,867 ms | 174,332 ms |
| Mediana czasu CPU serii | 234,375 ms | 179,688 ms |
| Mediana p99 pojedynczego rozstrzygnięcia w 12 powtórzeniach | 5,148 ms | 4,504 ms |

Redukcja (iloraz oddzielnych median dla miar czasu, nie mediana sparowanych procentów) liczby zapytań 24,10%, zwróconych bajtów 10,72%, mediany czasu ściennego 24,49%, mediany czasu CPU 23,33%. Adaptacyjny wariant szybszy w 11/12 par. Pomiar CPU jest skwantowany przez zegar Windows. Kontrolny plan to pełny odczyt wszystkich wymaganych kanałów, nie dowiedziono, że jest najlepszym możliwym planem statycznym.

W pierwszym przejściu adaptacyjny p99 = 5,4216 ms, a stały p99 = 6,3194 ms. Nie wykazano bezwarunkowej gwarancji p99 ≤5 ms. W powtórzeniach mediana p99 adaptacyjnego była poniżej 5 ms. Czas rzeczywistej inferencji Bielika (200 akcji live): mediana 406,720 ms, p99 1574,136 ms. Opóźnienie od otrzymania odpowiedzi do utrwalenia efektu: mediana 26,489 ms, p99 54,206 ms. Są to osobne mierniki od kosztu rekonstrukcji. Czas zadania głównego 233,61 s.

## Niezależny audyt i falsyfikacja utraty dowodu

Ponownie obliczono skrót przydziału, skrót kodu, liczniki, powiązania rekordu modelu i odpowiedzi, czasową kolejność konsumpcji i efektu, programową regułę każdej negatywnej przyczyny, oraz dokładną ewolucję wszystkich stanów głównych i interwencyjnych. Sprawdzono ponownie trzy macierze błędów. Audyt zakończył się pozytywnie.

Celowo usunięto jeden rekord z kopii authority.sqlite. Sam klasyfikator błędnie zmienił wynik LIVE na NONLIVE. Porównanie hashy kompletnej, zatwierdzonej migawki wykryło zmianę i bramka integralności oznaczyła próbę HOLD. Nie należy traktować nieobecności dowodu jako dowodu nieobecności AI, jeżeli ciągłość rejestru nie jest potwierdzona. Kontrola integralności została wykonana podczas audytu, nie była elementem mierzonego pierwotnego klasyfikatora; potrzebna jest integracja fail-closed. Pierwsze uruchomienie audytu dotarło do zapisu wyników, lecz zakończyło się błędem usuwania pliku roboczego z blokadą Windows. Ponowiono audyt na świeżej kopii, bez zmian danych wejściowych, i uzyskano kod 0.

## Dowody i ograniczenia

- SHA-256 archiwum: `e518252ac48d6ffb846f59fe8bd779b6164f18249ff3642b6f6d87aa72484f9e`
- Rozmiar: 329 750 bajtów, 22 pliki, test integralności ZIP pozytywny.
- SHA-256 protokołu prereg: `5a749fd137568f5161354f11edb2b73884f481981f78678cbf71d30d7ea7e01d`
- SHA-256 kodu: `d33d6f34573873e3ee9bf8d047f79f6f68f9df82877fcd26e48643c0b1cdf105`
- SHA-256 przydziału przyczyn: `be1704874e33f51f75df9d627ade729a106a802de248b48fe3544fdbe7efd39b`

Nie modyfikowano produkcyjnej wersji MOON-ŁOŚ ani konfiguracji ochrony, nie wdrożono prototypowego klasyfikatora do istniejącego monitora. Usługa eksperymentalna została zakończona po próbie. Wniosek opiera się na specjalnie instrumentowanych dziennikach rzeczywistych operacji, nie na rekonstrukcji pierwotnych ogólnych logów Windows. Dzienniki są zaufane w modelu testu; kod uwierzytelniający HMAC rekordu gateway został wygenerowany wewnątrz usługi, ale klucz lokalny nie został utrwalony dla zewnętrznej weryfikacji. Nie wykazano odporności na fałszowanie wszystkich kanałów przez uprzywilejowanego aktora. Nie udowodniono przewagi nad kompletnym wdrożeniem OpenTelemetry ani ogólnej przewagi słabszego modelu AI.

## Odtworzenie

W katalogu tego badania znajdują się [protokół przenośny](protocol.py), [audyt](audit.py), [syntetyczny test kontraktu](test_causal_contract.py) i [agregaty pomiaru](measurements.json). Kod jest przenośną kopią metody części rzeczywistej z usuniętymi lokalnymi ścieżkami, jawnym katalogiem wyników i domykaniem połączeń SQLite; zmiana obsługi połączeń może zmienić czas odczytu; nie są to bajty oryginalnego, zhashowanego protokołu. Dane, identyfikatory, pełne rejestry i odpowiedzi z hosta nie są publikowane. Archiwum pozostaje u operatora; skróty służą do porównania z oryginałem, nie stanowią publicznego dowodu odtworzenia danych.

Uruchamiać jedynie z uprawnieniami operatora, w osobnej pustej przestrzeni roboczej. Wymagany Python 3.12+ i lokalny endpoint zgodny z OpenAI, `http://127.0.0.1:18772/v1/chat/completions`, model `bielik-research-q8`. Nie uruchamiać podczas krytycznego obciążenia. Usługa testowa wiąże tylko loopback i wybiera wolny port. Tryb main wykonuje ok. 333 poprawne odpowiedzi modelu, może trwać kilka minut; brak poprawnej odpowiedzi przerywa próbę, bez danych zastępczych.

```powershell
# Z katalogu repozytorium
$env:MOON_CAUSAL_WORKDIR = "<własny-izolowany-katalog>" # własny izolowany katalog
python -B research/r21/live-causal-2026-12-19/test_causal_contract.py
python -B research/r21/live-causal-2026-12-19/protocol.py pilot
python -B research/r21/live-causal-2026-12-19/protocol.py main
# Podaj dokładny katalog nowego wyniku main (z komunikatu PREREGISTERED):
python -B research/r21/live-causal-2026-12-19/audit.py "<nowy-katalog-main>"
```

Audyt jest sprawdzianem określonej bramki i oczekiwanego projektu eksperymentu, nie gwarancją uzyskania tej samej macierzy błędów; wynik niezgodny należy zachować i opisać. Powtórzenie losuje nowe przydziały i stany, a porównanie czasów wymaga tego samego środowiska. W razie naruszenia kompletności rejestru nie wyprowadzać NONLIVE z nieobecności dowodu. Kontrola hashy w audycie nie zastępuje niezależnego produkcyjnego mechanizmu ciągłości.

[Poprzedzająca seria syntetyczna i modelowa](preceding-experiments.md) stanowi odrębny eksperyment z innymi jednostkami i mianownikami.

**Wniosek projektowy:** MOON-ŁOŚ ma podstawę eksperymentalną do implementacji warstwy certyfikowanej mediacji przyczynowej: obserwacja → hipoteza → dowód wykorzystania decyzji → rzeczywisty efekt → potwierdzenie integralności → werdykt lub HOLD. Dalsza integracja wymaga niezależnie weryfikowalnej ciągłości dowodów, regresji, walidacji na heterogenicznych usługach i porównania z rzeczywistym wdrożeniem telemetrii.

## Kontrola publikacji

[Wyniki regresji i budowania dla commitu publikacji](publication-validation.md), w tym jawne ograniczenie testu interfejsu na koncie usługi. Kontrola pakietu nie stanowi aktywacji ani kwalifikacji R21.
