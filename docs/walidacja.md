# Walidacja MOON ŁOŚ — aktualizacja 16.0.13 DEV / K5C

## Najnowszy checkpoint funkcjonalny — 28.12.2026

Kod `7b98a084f576388efc01d492724be8e6bc9397b1` (merge `77ede0d6a35bf0019318a37ffd8b63681306e305`), CI #408: 4/4 zielone na Windows i Ubuntu, Windows 737 wykrytych (720 PASS, 17 SKIP, 0 niepowodzeń), 35/35 celowanych. Kontrolowany build retain-installed, check_package (32 engine, 34 pins, 7 Arena, 3 zasoby), izolowany --check kod 0. Red test i ujawnioną regresję K4 odnotowano w [checkpoint K5C](../research/r27/evidence/R27.010-K5C-CHECKPOINT.md). Testowanie przejścia kodu i odrębna kwalifikacja badań to dwa różne wyniki. Nie wykonano nowej kwalifikacji R21. Poniżej historyczne walidacje z konkretnych rewizji.

19 grudnia 2026: [CI #75](https://github.com/DonkeyJJLove/moon-los/actions/runs/50504268039) dla ad7582aeb484e11ab0807b0dc1844c756ca3019a: 337 pełnych i 63 dedykowane testy na Windows oraz Ubuntu, 800 wykonań z powtórzeniami, wszystkie pozytywne. Windows build i check_package.py: 23 pliki engine16.0.7, 25 przypięć, 3 zasoby, 7 osobnych plików. EXE SHA256 A2FF84DDB32333D12B417A7BC338459CC5EFB3D7B1FAA02388874D7A92163F36; manifest 4CA0CF53BFA8570AB69FC9162D95650870F0D8125481A69516F4452CD2546312. Izolowany --check: kod 0. [PR #2](https://github.com/DonkeyJJLove/moon-los/pull/2) scalony jako b60795d11abe633662f143bb7836cc3dc0d4d05e. Skróty dotyczą testowanego pakietu, nie aktualnej instalacji.

## Macierz falsyfikacji i odbioru

| Scenariusz | Oczekiwany wynik |
|---|---|
| Kompletne zgodne dowody wszystkich kroków | LIVE |
| Kompletny uwierzytelniony epizod bez konsumpcji | NONLIVE |
| Częściowa konsumpcja | HOLD |
| Niezweryfikowana integralność, obca generacja, duplikat kroku, niezgodny czas | HOLD |
| Brak jawnej konfiguracji źródła | HOLD |
| Plan wskazuje jedną hipotezę bez certyfikacji | CANDIDATE, nie LIVE |
| Nieprawidłowy schemat raportu w GUI | HOLD |
| Szybka zmiana zakresu i przypięte okno | Ostatnie żądanie, zachowana tożsamość |

Macierz określa oczekiwania, nie osobny raport wykonania każdego wiersza. Testy Python obejmują klasyfikator, integralność, planowanie, adapter, źródło, producenta, dziennik, czytnik i konfigurację. Ogólny --check potwierdza regresję GUI, nie osobny test wszystkich projekcji CausalAdvice. Odbiór operatora: trzy ślepe scenariusze z podręcznika, poprawne określenie zakresu i brak nieuprawnionej eskalacji; wynik zapisać osobno. Test ten pozostaje otwarty.

## Rozdzielenie wyników

R21-LIVE: 200/200 poprawnych rozstrzygnięć w zaufanym kompletnym torze, 29% fałszywych przypisań bez dowodu konsumpcji wobec 0% z dowodem, 32/32 par interwencji, 24,10% mniej zapytań. [Protokół](../research/r21/live-causal-2026-12-19/README.md). Nie są to wskaźniki produkcyjne Windows ani dowód przewagi nad OpenTelemetry.

Otwarte bramki: niezależny świadek i generacja, test awarii między skutkiem i potwierdzeniem, koszt end-to-end, osobna kwalifikacja aktualnego main, odbiór operatora, rzeczywista próba ciągła, lokalne usługi, aktualizacja skrótu i rollback na MOON. Nie instalować syntetycznej historii.

---

# Walidacja 16.0.6 DEV

Źródła 16.0.6: pełne unittest discover w Linux: 274 testy, 273 zaliczone, 1 pominięty. Zmiana S2-G sprawdzona względem niezmienionej referencji na 1200 syntetycznych profilach, z zachowaniem odrębnych kluczy grup. Test 20 uporządkowanych par wersji 16.0.2–16.0.6 zachowuje historię i silniki. Windows, 18 grudnia 2026 (czas lokalny): Python 3.12.10, pełne unittest discover **274/274** (16,74 s), czysty build z commitu `d5537cc54f9fb1078b2f22016936e26c5ac846bf`, wersja EXE 16.0.6.0, tryb retain-installed. check_package.py: 13 plików engine16.0.6, 15 przypięć, 7 osobnych plików Areny, 3 zasoby. SHA256 EXE `7EADB1E2885086D724FF8195B8466D0FDBF69E765EADA93CC6871A4067FBFA91`; manifest `C15E8EF6C6D87A9E53AAAC871BCF6C781D40B5FAFC73C2D8212C0D34DC1B40DC`. `MOON-LOS.exe --check` kod 0 na syntetycznej wstrzymanej próbie; 270 kombinacji układu, 96 DPI, 4002 ms, 86 056 960 B working set, 395 uchwytów. Pierwsze uruchomienie skryptu przerwało się przed testami z powodu braku python.exe w PATH konta usługowego; powtórzenie użyło istniejącego bezwzględnego interpretera, bez instalowania zależności. Nie przełączono aktywnego pakietu, nie zmieniono logów, modeli, czytnika ani pomiaru. Dokumentacja tego wyniku ma osobny commit; skompilowany EXE jest związany z wyżej wskazaną, wcześniejszą rewizją kodu. Nie oznacza kwalifikacji R21. [Roadmap](../research/r21/ROADMAP-16.0.6.md).

# Walidacja 16.0.5 DEV

## Kontrole techniczne 16.0.5

17 grudnia 2026 r. pełne `python -B -m unittest discover` na odizolowanym drzewie Windows zakończyło się wynikiem **271 testów, 271 zaliczonych**. Zestaw obejmuje regresję formatowania trybu ciągłego, zgodność wersji próbki oraz przejścia i rollback między silnikami 16.0.2–16.0.5. Czysty build Windows utworzył `MOON-LOS.exe` 16.0.5.0 w trybie `retain-installed`, zachowując istniejący czytnik o SHA-256 `DC878D5E96103B74A0E478812767278078B46BD237F43DF14DFA0BC89E33D47E`. `python -B check_package.py --retained` zakończył się kodem 0; kontrola potwierdziła 13 plików silnika, 15 przypięć oraz 7 plików Areny, osobno związanych skrótami. `MOON-LOS.exe --check` zakończył się kodem 0 na syntetycznej, wstrzymanej próbie. Kontrola układu objęła 270 kombinacji przy 96 DPI i zapisała 42 zrzuty dla trzech motywów, dwóch szerokości oraz siedmiu widoków; `layout.txt` zanotował 2655 ms czasu całej kontroli, 86 437 888 bajtów working set i 400 uchwytów. Próbka nie uruchamiała czytników ani pomiaru dzienników MOON. Wyniki potwierdzają kompilację i tę techniczną ścieżkę, nie detekcję zero-day, przewagę systemową ani zrozumiałość operatora.

16.0.5 naprawia formatter w `health10.py`: próba bez terminu końcowego nie próbuje już formatować `None` jako procentu. Zmienione sumy `Pins3.cs`, `Care.cs`, `Alert.cs` i `Studio.cs` wiążą dokładnie testowane pliki. Aktualizacja zachowuje starsze katalogi silników i nie modyfikuje dzienników próby.

R21 pozostaje planem. [Protokół prerejestracji R21](https://github.com/DonkeyJJLove/writeups/blob/master/badania/predictive-observability/R21-protokol.md) definiuje porównanie przy równym koszcie całej ścieżki; nie podaje wyników eksperymentu.

---


Kandydat służy do sprawdzania sposobu obserwacji. Nie ma potwierdzenia, że same liczniki pozwalają zidentyfikować człowieka, agenta albo przyczynę incydentu.

## Stan wydania DEV

### Kontrole techniczne 16.0.4

17 grudnia 2026 r. pełne `python -B -m unittest discover` na Windows zakończyło się wynikiem **267 testów, 267 zaliczonych**. Czysta kompilacja utworzyła `MOON-LOS.exe` 16.0.4.0; `check_package.py` zakończył się kodem 0, a `MOON-LOS.exe --check` zwrócił kod 0 na wyłącznie syntetycznej, wstrzymanej próbie. Kontrola interfejsu potwierdziła jedno okno, 18 sekcji oraz sześć kart diagnostycznych. `--check` działał w izolowanym katalogu budowania, bez czytników ani aktywnego pomiaru dzienników MOON. To potwierdza kompilację i ścieżkę techniczną, nie ocenę zrozumiałości przez operatora, skuteczność detekcji ani wynik próby ciągłej. Odbiór operatora i próba w rzeczywistej pracy pozostają otwarte.

## Wnioski badawcze dla 16.0.4

R20F wykazał 46,87% mniej CPU planowania niż silny grupowany planista przy identycznych decyzjach i śladach w określonym syntetycznym teście. Jakość decyzji nie wzrosła względem referencji, a duża część przypadków pozostała nierozstrzygnięta. Osobna próba przez OpenTelemetry Collector Contrib v0.167.0 wykazała 3,15% mniej CPU i 2,97% krótszy czas całego przebiegu. R20 nie jest kwalifikowaną detekcją Windows ani przewagą całego systemu, dlatego nie jest integrowany jako automatyczna decyzja. [Pełny zakres wyników i dalsza falsyfikacja](https://github.com/DonkeyJJLove/writeups/blob/master/badania/predictive-observability/R20-wyniki-i-koncepcja-kontroli-czlowieka.md).

Wariant 16.0.4 dodaje jawny sygnał operatora oraz ciągły zapis próby. Ocena zrozumiałości przez człowieka nadal wymaga badania; sygnał nie rozpoznaje aktora ani przyczyny i nie wykonuje napraw.


### Walidacja 16.0.3 — zapis historyczny

16 grudnia 2026 r. · [Sprawdzony zestaw plików](https://github.com/DonkeyJJLove/moon-los/tree/4696e7c26a781ae2274483449f39f4607247af25) · [Przykład analizy okna](https://github.com/DonkeyJJLove/writeups/blob/6aa64144911dbd9f4137e67bf0a5edaaf8ccc875/badania/predictive-observability/MOON-LOS-16.0.3-DEV.md).

W badaniu technicznym na Windows przeszło 261 z 261 testów z `python -B -m unittest discover`. Cztery kontrole `MOON-LOS.exe --check` zakończyły się kodem 0. Automat sprawdził 270 kombinacji układu przy 96 DPI. Na odłączonej historii syntetycznej po przejściu 16.0.2 → 16.0.3 → 16.0.2 starszy czytnik odczytał obie notatki tej samej sprawy i drugą rewizję wzorca. Skrót zamkniętej bazy pozostał taki sam.

### Czas otwierania szczegółów

Każda wartość to p95 w milisekundach ze 100 otwarć danego wariantu na Windows. Dane obejmowały 4320 syntetycznych okien. Liczba reguł określa rozmiar wejścia do testu.

| Liczba reguł | W0 dawny panel, pierwsze | W1 analiza, pierwsze | W1 ponowne | W1 graf |
|---:|---:|---:|---:|---:|
| 18 | 3,79 | 362,13 | 19,26 | 379,06 |
| 50 | 3,83 | 359,73 | 18,74 | 371,04 |

W0 korzystał z załadowanej tabeli. Pierwsze otwarcie W1 obejmowało 100 ms oczekiwania i uruchomienie procesu pomocniczego. Nie opróżniano pamięci podręcznej Windows. Rozbudowane szczegóły otwierały się wolniej od dawnego panelu. Oba rozmiary W1 zmieściły się w budżetach p95 wynoszących odpowiednio 1500 ms, 400 ms i 4000 ms. Współdzielone stanowisko nie pozwala z tego pomiaru wyznaczyć wpływu na monitor ani czasu pracy człowieka.

### Otwarte warunki odbioru

- **F17 · operator.** Sprawdź z człowiekiem Narratora, klawiaturę, przewijanie, najechanie myszą i skale 125%, 150% oraz 200%. Zapisz błędne wybory sprawy, utracone szkice i poprawność wyjaśnień.
- **F20 · hipotezy AI.** Na zatwierdzonym, zatrzymanym archiwum porównaj te same przypadki bez podpowiedzi i z ocenami Bielika oraz GPT-OSS. Oceń niezależnie poprawność uzasadnień, wstrzymanie przy braku dowodu i czas pracy. Testy weryfikatora odpowiedzi nie mierzą użyteczności modeli.
- **T15 · ciągłość.** Prowadź próbę bez automatycznego terminu. Zapisuj rozpoczęcie, pauzę, wznowienie, wersję procesu, kadencję, pokrycie i każdą przerwę. Nie uzupełniaj luk wstecz i nie zaliczaj odtworzenia 4320 okien jako czasu rzeczywistej pracy.

Do czasu uzyskania tych wyników wydanie zachowuje status DEV.

## Próbki i odtworzenie

Zapisz w prywatnym katalogu granicę UTC, skrót kodu, wersję procesu i próbę. Oceniaj pełny prefiks do tej granicy. Użyj danych, których dostępność da się potwierdzić. Ostatnie okno nie uczy własnego wzorca. Zachowaj osobno wskaźnik pochodzenia, liczbę odczytów, ciszę, błędy i opóźnienia.

Każda nowa partia ma wspólny identyfikator oraz co najwyżej 24 różne źródła z jednej sesji i próby. Po utrwaleniu danych nadawca wystawia pokwitowanie z czasem i skrótem SHA-256 wierszy UTF-8 połączonych LF, bez końcowego separatora. Publikacja wymaga przeczytania tego pokwitowania. Czas dokumentuje utrwalenie danych, nie potwierdza jeszcze odczytu przez decydenta. Przy sumowaniu odrzuć osierocone, uszkodzone i niepełne partie. Nie rekonstruuj z nich poprawnych zer. Wykrycie sprzecznej próby albo rewizji ma zatrzymać zapis.

## Porównanie w Hunterze

Przy zatrzymanym monitorze wybierz Zbadaj zależności, potem Wzorzec. Model H2 korzysta z ostatnich 60 dopuszczonych okien. Odrzuca niepełne pomiary, wpisy bez ALLOW i summary oraz okna ze wskazaniami. Zmiana sesji, wersji monitora lub deklarowanych modeli, cofnięcie czasu i przerwa ponad 90 sekund zaczynają nowy odcinek. Starsza próba może nie zawierać tych identyfikatorów. H2 potrzebuje co najmniej 20 przyjętych okien i 5 zaobserwowanych przejść z ostatniego stanu. Próba porównawcza dziedziczy te warunki i ograniczenia selekcji.

H3 szacuje dodatni licznik w każdym kanale osobno. Porównuje częstość z zależnością od tego kanału sprzed 1–12 okien, z rozkładem Beta(½,½) dla każdej częstości. Wymaga pięciu obserwacji w obu grupach i ciągłości całego badanego opóźnienia. Dla każdej długości porównuje modele na tym samym zbiorze par. Waga częstości wynosi 1, każda pozostała waga jest ilorazem wiarygodności brzegowych podzielonym przez 12. To heurystyka łączenia prognoz. Próg aktywności jest ściśle większy od 0,5. Brak podanej wiarygodności nie jest prognozą ciszy.

Na tych samych ocenialnych oknach policz dokładną zgodność wektora, trafienia w aktywnych oknach i błędne wskazania aktywności w ciszy. Porównaj stałe zero, poprzedni stan i modę ostatnich 20 dopuszczonych okien. Remis wygrywa pierwszy zaobserwowany stan. Brier i stratę logarytmiczną licz na kanał, z osobną kontrolą wygładzonej częstości. Wykonaj niezależną walidację po zamrożeniu metody. Nie aktywuj kandydata na podstawie samego dopasowania w historii.

## T09. Czy znamy wykonawcę?

Narzędzie qualify_actor.py działa poza aplikacją. Przyjmuje pseudonimy operacji i potwierdzenia z już zweryfikowanego, odrębnego źródła. Nie uwierzytelnia dostawcy. Wiarygodność źródła, podpisy, synchronizację zegarów oraz rozdzielenie arbitra od obserwatora udokumentuj osobno. Jeśli tego brakuje, pozostaw wynik nierozstrzygnięty. Używaj list JSON w prywatnym katalogu poza repozytorium.

| Zbiór | Wymagane pola |
|---|---|
| Populacja ustalona przed oceną | run, operation, group, object, effect, at, deadline |
| Potwierdzenia gotowe do analizy | run, operation, object, effect, producer, available, actor, verified |
| Niezależne oznaczenia | run, operation, actor, judge |

Zastosuj jedną skalę sekund UTC. Termin ma przypadać od 0 do 300 sekund po czynności. Tożsamość wiersza tworzą run i operation. Identyfikator group oznacza niezależną serię, a pole verified wymaga wartości logicznej. Cztery klasy to person, script, agent i mixed. Mixed oznacza udokumentowany współudział osoby i agenta korzystającego z modelu. Obecność odpowiedzi oceniającego modelu nie kwalifikuje czynności jako agent ani mixed.

1. Przed ujawnieniem etykiet zarejestruj poza narzędziem skrót listy populacji według audit_validation.digest oraz ustaloną nazwę producenta. Nie dołączaj etykiet do populacji. Populacja obejmuje także czynności bez odpowiedzi.
2. Uruchom tryb lock z plikiem populacji, plikiem potwierdzeń, zarejestrowanym skrótem i nazwą producenta. Przechowaj wyjście JSON prywatnie. Przekaż sam skrót do niezależnego rejestru przed odsłonięciem etykiet. Wynik opiera się wyłącznie na jednoznacznym potwierdzeniu zgodności obiektu i efektu przed terminem.
3. Uruchom tryb score z zamrożonym wynikiem, niezależnie przechowanym skrótem, plikiem etykiet i nazwą arbitra. Sprawdź macierz person, script, agent, mixed z dodatkową kolumną odmowy oraz macierz udziału AI w kolejności TP, TN, FP, FN, brak dodatni, brak ujemny. Poza zakresem potwierdzeń narzędzie nie przypisuje autorstwa. Opóźnienie dotyczy dostępności pokwitowania. Czas do widocznego wyniku w UI wymaga osobnego pomiaru.
4. Użyj flagi --independent tylko przy potwierdzonych niezależnych jednostkach. Ustal --family przed walidacją, uwzględniając ponowienia oraz wszystkie porównania. Domyślne 2 obejmuje wyłącznie dwa błędy binarne. Przy brakującej etykiecie, powtórzeniu grupy albo nieobecnej klasie granice są niedostępne. Jednostronne granice dwumianowe 95% uwzględniają korektę Bonferroniego oraz odmowy jako błędy. Dla zależnych sesji potrzebny jest odrębny plan i analiza całych grup.

## Gotowość

Uruchom testy z [architektury](architektura.md#walidacja-w-izolacji) i sprawdź stan STOP przed i po. Przejdź prawdziwą nawigację myszą, klawiaturą i Narratorem. Powtórz przy skalowaniu ekranu 100%, 125%, 150% oraz 200%. Sprawdź czas całej drogi, utratę potwierdzenia, konflikt, powrót ze szkicem, osobną historię archiwalną i odwracalność programu przy zachowaniu późniejszych danych. Zapisz wyniki negatywne. Do wydania wymagane są walidacja na niezależnym materiale, pełna próba trwałości oraz odrębna decyzja operatora.

## Kontrola pakietu

W izolowanym formularzu 16.0.3 sprawdź dwanaście podpisów ARENY, przejście do Alertów i brak przycisku demonstracji. CheckTablePainting odtwarza ruch nad wybranym i niewybranym wierszem, samodzielny komunikat rysowania, zmianę szerokości i oba tryby skrócenia przewiniętej listy. Włącz MOON_CHECK_VIEWS w teście z krótką historią syntetyczną. Obejrzyj zrzuty widoków 8 i 15, zwłaszcza końcówkę paska nagłówka i drugi rząd kart. Powtórz gesty na rzeczywistym pulpicie. Numer wydania interfejsu nie rozstrzyga o zakończeniu testu długotrwałego.

Uruchom python -B check_package.py w czystej kopii po kompilacji ze świeżym czytnikiem. Kontrola odczytuje HEAD, stan drzewa, manifest, sumy źródeł, silnika, zasobów, osobnego eksperymentu, EXE i czytnika. Nie poświadcza działania procesu ani zainstalowanego czytnika. Funkcja rollback_allowed opisuje wyłącznie warunek zgodności wersji dziennika. Test odmowy dla wersji 15 po utworzeniu spraw w schemacie 1 nie zastępuje odwracalnej próby pełnej instalacji. Nie buduj programu w używanym katalogu.

## Pomiar obciążenia formularza

Zbuduj drugą czystą kopię. Wyłącznie w tej kopii uruchom python -B demo_fixture.py --scale. Ustaw MOON_CHECK_PYTHON jak w instrukcji kompilacji, MOON_CHECK_VIEWS na 0 i MOON_CHECK_BENCH na 1. Uruchom MOON-LOS.exe --check i odczytaj validation/benchmark.txt. Ten pomiar wykorzystuje 4320 syntetycznych okien. Liczba ta nie określa oczekiwanego pokrycia żadnej rzeczywistej próby. Zmierz koszt odtworzenia oddzielnie od 20 powtórzeń wyświetlenia tabeli i osi czasu.


## Odbiór wariantu DEV w izolacji

1. Zweryfikuj czystą kompilację trybu new-reader poleceniem python -B check_package.py. W osobnej kopii z zachowaniem wcześniej sprawdzonego czytnika użyj parametru -InstalledReaderHash kompilacji i python -B check_package.py --retained. Weryfikuj osobno przypięty czytnik z instalacji, plik w pakiecie oraz wygenerowany ReaderPin.cs. Nie włączaj czytnika podczas weryfikacji.
2. Do kontroli znanych przeszkód użyj argumentu --check-return-to-15 ze ścieżką wyłącznie do zamkniętej izolowanej historii. Kontrola odmawia inspekcji przy plikach WAL, SHM lub dzienniku wycofania. Zachowaj te pliki. Nigdy nie usuwaj ich dla uzyskania wyniku. Tryb immutable dotyczy tylko odłączonej kopii bez dzienników z porównaniem pliku przed i po. Nie stosuj go do aktywnego pomiaru. Sprawdź schemat spraw, porównań i obecność usage_v1. W przypadku odmowy zachowaj wszystkie dane. Pusta lista przeszkód nie dowodzi odwracalności. Osobno sprawdź przełączenie na stanowisku testowym oraz tożsamość każdego rekordu i szkicu.
3. MOON_OBSERVER_CHECK=1 w procesie testowym włącza kontrolę dziennika sesji. MOON_USAGE_RESEARCH=1 jest opcją dla nowej, osobno autoryzowanej próby. Bez tej opcji nowe próby pomijają U1. Trwająca próba zachowuje tryb powiązany z bazą. Nie zmieniaj konfiguracji aktywnej instalacji.
4. Odseparuj dobór parametrów od zaślepionej walidacji. Zapisz wyniki negatywne, brak etykiet, odmowy i liczbę niezależnych sesji. Wymagaj potwierdzenia kosztu CPU do 110% kontroli w sparowanym badaniu całej ścieżki i p99 jądra do 5 ms. Wynik w pamięci nie wystarcza do oceny zapisu na dysk.

### Kontrola pilota

Przejdź [instrukcję testu z dokumentem](pilot.md) po aktualizacji w osobnym środowisku. Ocenę człowieka wykonaj w działającym pilocie; czas kalendarzowy nie kończy automatycznie próby. Wyniki automatu, pomiar z konta operatora i ocenę niezależną raportuj osobno. study_recurrence.py bada tylko prefiksy. Nie dobiera rytmu ani źródeł w działającej aplikacji.

## Próby szczegółów i aktualizacji

Wykonaj test_window_analysis, test_layers, test_hypotheses_v2 i test_upgrade16 wraz z regresją. W odizolowanym --check formularz wykonuje CheckSelectedWindow i CheckWindowAnalysis. Wariant MOON_CHECK_VIEWS=1 obejmuje również stronę 2. Wariant MOON_CHECK_BENCH=1 wymaga osobnego syntetycznego zbioru 4320. Plik validation/analysis.txt zawiera pomiary w ms dla 100 pierwszych i 100 ponownych otwarć na rozmiar grafu. W0 mierzy dawny panel przy załadowanej tabeli. W1 obejmuje odtworzenie, oczekiwanie i rysowanie. Nowy proces pomocniczy nie oznacza opróżnienia pamięci dyskowej systemu. Porównuj p95 do 1500 ms i 400 ms, pełny graf do 4000 ms, pracę synchroniczną do 100 ms i zwolnienie po anulowaniu do 1000 ms.

Oddziel test Windows, próbę operatora, odtworzenie archiwum, próbę modeli na dopuszczonym stanowisku i próbę ciągłą. Żaden wynik automatyczny nie mierzy czasu rozumowania człowieka. Utrata notatki, błędny klucz, akceptacja zmyślonego dowodu lub wykorzystanie przyszłości blokuje odbiór. Sprawdź instalację w obu kierunkach z wpisem sprzed zmiany i po niej, skrótem zamkniętej bazy, porównaniem R1 i wersją czytnika.

## Walidacja 16.0.9 DEV
[Wyniki R27](../research/r27/RESULTS.md) · [Karta gotowości](../R27-RELEASE-16.0.9-DEV.md). Próba laboratoryjna i kwalifikacja LIVE pozostają odrębnymi bramkami.

## Walidacja 16.0.10 DEV
[Porównanie K2 z bazą 16.0.9](../R27-RELEASE-16.0.10-DEV.md). Wymagaj zerowej różnicy obu rankingów i potwierdzeń oraz HOLD po wymianie generacji. Sprawdź aktualizację i powrót z zachowaniem STOP, wcześniejszych silników oraz danych.
