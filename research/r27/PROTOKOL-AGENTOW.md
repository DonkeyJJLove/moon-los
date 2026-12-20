# R27 — Rekurencyjny system badawczy

## Zasada

System badawczy ma wykorzystywać tę samą organizację informacji, którą bada:
relacje między dowodem, obiektem, czasem, obserwatorem, generacją i
rozstrzygnięciem. Jego wynikiem nie ma być coraz dłuższa rozmowa z silnym
modelem, lecz kumulatywny, kontrolowany przyrost zdolności rozstrzygania.
Model jest źródłem kandydatów i kontrprzykładów, nie źródłem prawdy ani
uprawnienia. Nawet zgodność wszystkich modeli nie zastępuje niezależnego
wzorca. Rozpoznanie brakującego dowodu to wynik, nie awaria procesu.

## Punkt wejścia każdego systemu agentowego

1. Odczytaj [STAN.md](STAN.md), [plan](PROGRAM.md), [rejestr iteracji](porzadek.toml),
   kontrakt w [README.md](README.md), [wyniki](RESULTS.md), instrukcje AGENTS.md
   i przypięty kod. Nie odtwarzaj stanu wyłącznie z wcześniejszych rozmów.
2. Przypnij rewizję Git, wersję protokołu, identyfikator iteracji, rodzica,
   źródła, ograniczenia i poprzednie kontrprzykłady. Nie mieszaj wyników różnych
   wersji i nie zmieniaj etykiet po pomiarze. Brak źródła oznacz UNKNOWN lub HOLD.
3. Przed testem ustanów falsyfikowalną hipotezę i jej alternatywy, niezależny
   wzorzec, jednostkę obserwacji, zbiór uczący i odłożony, ziarna generatora,
   regułę przerwania, budżet i progi. Ustal, jaki koszt przypisać strukturze,
   a jaki modelowi. Zarejestruj również próbę kontrolną bez modelu.
4. Zbuduj minimalną wersjonowaną próbę i kontrprzykłady. Najpierw testy
   deterministyczne, następnie model lokalny, następnie niezależne ponowne
   wykonanie i regresja. Weryfikuj dane, nie tekst uzasadnienia modelu.
5. Zlecaj wykonanie na MOON w odrębnym katalogu, z limitem czasu, zasobów
   i liczbą zapytań. Nie uruchamiaj testu obciążeniowego podczas pracy operatora
   bez uzgodnienia okna. Nie przerywaj monitora, nie zmieniaj uprawnień, areny,
   instalacji, polityk ani ARTEX. Próby ARTEX wyłącznie w uzgodnionym,
   izolowanym laboratorium, z oddzielnym źródłem prawdy referencyjnej.
6. Rozstrzygaj w oparciu o niezależnie zweryfikowane dane. Traktuj wyjście
   modelu jako niezaufane; ścisły schemat, brak narzędzi wykonawczych,
   brak interpretowania poleceń z odpowiedzi. Niedopuszczalny wynik nie
   uruchamia żadnej akcji, a brak usługi nie powoduje przełączenia na SaaS.
7. Dodaj do rejestru wszystkie wyniki, także negatywne, brakujące i
   wstrzymane, z warunkami odtwarzalności. Każdy kontrprzykład zamień
   w minimalny przypadek regresyjny. Dopuść poprawkę dopiero po odtworzeniu
   błędu i ponownym przejściu wszystkich poprzednich bramek właściwych dla zmiany.
8. Wyznacz następną hipotezę na podstawie nierozstrzygniętych relacji, a nie
   na podstawie pewności deklarowanej przez model. Zachowuj historię
   odrzuconych kandydatów. Nie przesuwaj etapu po samej liczbie iteracji.

## Trzy lustra procesu

- Lustro A (propozycja): model lokalny generuje lub ocenia kandydatów na
  podstawie ograniczonego pakietu faktów. Bielik i GPT-OSS są kandydatami do
  kwalifikacji, a nie z góry przypisanymi klasami siły.
- Lustro B (falsyfikacja): różnicowy test, kontrprzykład, ślepa próba lub drugi
  obserwator sprawdza inną drogę do wyniku. Wspólne źródła błędu muszą być jawne.
- Lustro C (adjudykacja): niezależny wzorzec obliczeniowy, zamrożona prawda
  referencyjna lub uprawniony operator rozstrzyga wynik i jego granice.
  Wzorzec również podlega odrębnej rewalidacji.

Koordynator dobiera najmniejszą kolejną próbę o oczekiwanej wartości informacyjnej.
Preferowany porządek kosztu: kod deterministyczny → lokalny model → ponowne
sprawdzenie lokalne → model koordynujący Luna, gdy potrzebne jest planowanie
lub rozstrzygnięcie projektu testu. Silniejszy model tylko przy udokumentowanej
potrzebie. To ustalona preferencja kosztowa, nie zweryfikowana hierarchia
jakości modeli. Wzmocnienie strukturą mierzymy, nie zakładamy.

## Jednostka informacji i sprawozdanie

Każdy pakiet badawczy powinien być mały, samowystarczalny i wersjonowany.
Powiązania zapisuj jako dane, nie tylko narrację. W miarę możliwości używaj
następujących pól (identyfikatory są kontraktem wymiany):

- iteration, parent, revision, protocol, hypothesis, alternatives, domain;
- facts, object_id, observer_id, session_id, generation, timestamp,
  available_at, origin, dependencies, digest;
- fixture_ids, seed, oracle_revision, blind_split, criteria, budget;
- actual_cost (osobno czas ścienny, CPU, GPU, RAM, prompt_tokens,
  completion_tokens, akwizycja i utrzymanie struktury), coverage,
  abstention, missing, result;
- counterexamples, verified_scope, remaining_uncertainty, next_hypothesis,
  regression_refs, review.

Nieznany pomiar ma wartość null, nie zero. Skrót dokumentu świadczy o jego
tożsamości, nie autentyczności pochodzenia. Rejestr chroni identyfikator i
skrót przypadku, poprzedni wynik, nowy wynik oraz warunek zmiany; nie
nadpisuje historycznego rozstrzygnięcia. Dane referencyjne odłóż do
adjudykacji. Model nie otrzymuje oczekiwanej odpowiedzi w badanej próbie.

## Kryteria i realokacja

VERIFIED = spełniony wcześniej zadeklarowany warunek w ograniczonym zakresie;
FALSIFIED = konkretny kontrprzykład lub niespełnienie prerejestrowanego
kryterium; PARTIAL = tylko część kryteriów; UNKNOWN = brak podstaw do oceny.
HOLD to wstrzymanie decyzji w silniku, nie równoważnik sukcesu statystycznego.
Raportuj mianowniki, pokrycie, FPR, FNR, BER, czułość, p99 i koszt
w odpowiednich domenach, z niepewnością i odrębnym udziałem HOLD.
Nie wpuszczaj wyników symulacji do statystyk LIVE.

W głównej próbie E10 porównaj cztery komórki: słabszy i silniejszy model,
każdy w widoku standardowym i relacyjnym. Oba widoki otrzymują te same
informacje; dodatkowe źródła, klasyfikator, podpowiedzi i koszt ich uzyskania
muszą być identyczne lub jawnie odrębnie rozliczone. Siłę modelu ustala
niezależny test bazowy, nie liczba parametrów. Wyrównaj budżet, kontroluj
kolejność, powtórzenia, dryf, przeciek i generalizację, porównuj dane sparowane.
Hipoteza C > B zostaje potwierdzona tylko w zadeklarowanej domenie po
niezależnej replikacji, nie na podstawie pojedynczego wyniku.
Odzyskane zasoby można przeznaczyć na kolejne świadectwa i falsyfikację
obserwatora, dopiero po zmierzeniu realnej oszczędności.

## Pierwsze narzędzie wykonawcze

Z katalogu głównego repozytorium:

```powershell
python -B -m unittest -v test_reconstruction27 test_r27_laboratorium
python -B research/r27/laboratorium.py
python -B research/r27/laboratorium.py --modele-lokalne --przypadki 2
python -B -m unittest discover
```

Tryb domyślny nie wykonuje żadnej inferencji. Włączony jawnie tryb lokalny
wykonuje próbę syntetyczną R27.003-P0 przez dwa interfejsy loopback
(porty 18772 i 8772). Dziedzina: dopuszczalność ramki retrospektywnej R27,
nie wykrywanie realnego włamania. Dwa przypadki × dwa widoki × dwa modele
to najwyżej 8 wywołań generacji (opcjonalne cztery przypadki: 16).
Pojedyncze żądanie ma limit odpowiedzi 256 tokenów i timeout gniazda 20 s;
zlecenie zewnętrzne ma własny limit ścienny. Nie ma ponawiania ani dostępu
do sieci zewnętrznej. Ziarno i instrukcja są wspólne, kolejność widoków
naprzemienna, wszystkie fakty syntetyczne. Wynik zwraca JSON, którego pola
rows i feedback nadają się do dalszej automatycznej analizy; błędy
transportu i schematu pozostają UNKNOWN. Odpowiedzi modeli są tylko
doradcze, nie wpływają na GuardedKernel. Wzorzec warunków jest sprawdzany
w testach względem rzeczywistej implementacji. Próba P0 kwalifikuje
mechanizm wykonawczy i generuje pierwsze kontrprzykłady; nie zamyka .003,
nie jest E10 ani dowodem przewagi.

Po wykonaniu zapisz wynik w odrębnym katalogu roboczym i odnotuj identyfikator
dowodu. Do publicznego repozytorium trafiają kod, syntetyczny protokół,
zagadnienia oraz pozbawione danych prywatnych wyniki. Rzeczywista
telemetria, konfiguracja hosta, ścieżki, klucze i surowy materiał operatora
pozostają lokalne. Agent nie dostaje uprawnień publikacji przez sam fakt
wystąpienia wyniku VERIFIED. Każda zmiana kodu i publikacja podlega kontroli.
