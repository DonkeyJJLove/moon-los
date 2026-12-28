[MOON ŁOŚ](../README.md) / Architektura · 16.0.13 DEV / K5C

# Jak ŁOŚ oblicza wynik

## Aktualna ścieżka dochodzenia operatorskiego

Pomiar (monitor3) zapisuje okno; UI na żądanie wiąże jego migawkę i podstawę alarmu w WindowAnalysis/1. Odczyt 60/300/900 s dostarcza fakty L0, grupy czasowe L1 i kandydatów deterministycznych. Niezależny algorytm sprawdza kandydatów; bramka kompletności i jakości decyduje o L2. Lokalna tożsamość BITS może pozostać poza L2; planer L3 wybiera hipotezę i kontrolę, bez wykonywania poleceń. K4 odczytuje bieżącą konfigurację tylko w dopuszczonym kontekście. Synteza K5C zachowuje osobno te klasy, status pierwotnego pomiaru, późniejszego filtra i koszt AI. Wynik HOLD nie usuwa faktów ani nie nadaje uprawnień. UI i monitor są odrębnymi procesami. [Szczegółowy kontrakt](../research/r27/evidence/R27.010-K5C-CHECKPOINT.md) · [Mapa kodu](../agents/README.md).

Poniższe sekcje zachowują historyczne kontrakty pomiaru i warstw.

W analizie jednego okna warto rozdzielić trzy pytania. Czy odczyt był pełny? Który sygnał ma pierwszeństwo? Jak modele poradziły sobie z tym samym porównaniem? Jeden numer priorytetu nie odpowie na wszystkie trzy.

## Od źródła do historii

```mermaid
flowchart TD
    E["events.ps1 · grupy zdarzeń"] --> M["monitor3.py · cykl pomiaru"]
    M --> R["Reguła priorytetu"]
    M --> L["Porównania liczbowe"]
    L --> B["Bielik"]
    L --> G["GPT-OSS"]
    B --> V["Ocena odpowiedzi"]
    G --> V
    R --> V
    V --> D["Historia próby"]
    M --> D
    D --> A["alarm12.py · wskazania"]
    D --> H["health10.py · diagnostyka"]
    A --> U["Alert.cs · obsługa spraw"]
    U --> C["diagnostics/cases"]
```

Schemat pokazuje zależności danych. [Los.cs](../Los.cs) i [Navigation.cs](../Navigation.cs) zarządzają wspólnym oknem. [events.ps1](../events.ps1) i [monitor3.py](../monitor3.py) odpowiadają za pomiar. [alarm12.py](../alarm12.py) analizuje zapisaną historię w trybie odczytu. Operator dodaje ustalenia oddzielnie od pomiarów.

## Kompletność i priorytet

Funkcja `complete(c)` wymaga jednocześnie `ok`, braku flagi `gap` i braku zaległości `more`. Liczba zdarzeń może wynosić zero. Funkcja `signals(batch)` sygnalizuje lukę całego okna, jeżeli choć jeden z czterech kanałów jest niepełny.

W [monitor3.py](../monitor3.py) funkcja `priority(x)` zwraca kod pierwszego spełnionego warunku w kolejności z tabeli. Są to kody porównania z modelami. Kolejność alertów w interfejsie określa osobna analiza.

| Kolejność | Warunek | Kod |
| --- | --- | ---: |
| 1 | W kanale Defender występuje ID 1116 | 3 |
| 2 | Występuje zdarzenie poziomu 1 | 2 |
| 3 | Występuje zdarzenie poziomu 2 | 1 |
| 4 | Co najmniej jeden kanał ma niepełny odczyt | −1 |
| 5 | Żaden z powyższych warunków nie zachodzi | 0 |

**Przykład mieszany.** System zgłasza jeden błąd poziomu 2, Security ma lukę, pozostałe kanały są pełne i nie ma silniejszego sygnału. Wynik to `priority = 1` przy `gap = True`. Raport oparty wyłącznie na liczbie wyników −1 pominąłby tę lukę.

## Kiedy powstaje wskazanie historyczne

**Wzrost liczby zdarzeń.** ŁOŚ bierze od 5 do 20 poprzednich pełnych odczytów badanego kanału. Bieżące okno musi osiągnąć oba progi, czyli co najmniej 100 zdarzeń i co najmniej osiem razy większą z wartości 1 oraz mediana historii. Dla wcześniejszych liczebności 12, 14, 15, 16, 20 mediana wynosi 15. Próg wynosi 120. Przy 119 zdarzeniach reguła jeszcze nie zadziała, przy 120 już tak. Niepełny odczyt czyści historię tego kanału.

**Nowe pary ID i poziomu.** Analiza porównuje pary z poprzednimi 20 pełnymi oknami. Szuka nowości w przynajmniej dwóch kanałach w tym samym oknie. Luka zeruje wspólną bazę. W trakcie jej odbudowy brak wskazania ma ograniczoną wartość poznawczą.

**Powrót kanału.** Funkcja `recovery(samples)` szuka trzech pełnych odczytów o kolejnych numerach i rosnących czasach, oddalonych od siebie najwyżej o 90 sekund. Późniejsze próbki uzupełniają opis luki. Nie zmieniają pierwotnego priorytetu. [Przykład z granicą 91 sekund](operator.md#ćwiczenie-z-luką-w-security) pokazuje reset serii.

## Jak czytać porównanie modeli

W **F8 → Ewolucja** wybierz ten sam okres dla obu modeli. Najpierw porównaj liczbę zakończonych ocen i udział pełnych okien. Następnie sprawdź zgodność z regułą oddzielnie dla okien pełnych i niepełnych. Na koniec porównaj P95 czasu odpowiedzi. Ta miara obejmuje próby z zapisanym czasem. Sprawdź również braki odpowiedzi, bo sam percentyl ich nie opisuje.

Modele mogą zgodnie wskazać błędny priorytet. Mogą też wiernie odtworzyć regułę, choć przyczyna wzrostu aktywności jest rutynowa. Szczegóły metody zawiera [Ewolucja](../EVOLUTION.md).

## Co zmienia symulacja

```mermaid
flowchart TD
    O["Zapisane okna"] --> S["Symulacja zakresu do 120 okien"]
    P["Projekt ustawień"] --> S
    S --> K{"Decyzja operatora"}
    K -->|Pozostaw| A["Obecny zakres"]
    K -->|Wdróż| N["Nowa wersja zakresu"]
    N --> R["Możliwość przywrócenia poprzedniej wersji"]
```

[scope3.py](../scope3.py) przechowuje wersje polityk i powiązania z oknami. [gate3.py](../gate3.py) obsługuje decyzje dotyczące wpisów aplikacji. Osobno w **Mapie** możesz prześledzić wynik reguły logicznej. Turkus oznacza spełnienie warunku, czerwony naruszenie, a bursztyn brak danych. Po zmianie projektu porównaj ostatni węzeł z wersją bazową.

## Gdzie szukać danych lokalnych

| Ścieżka w instalacji | Zawartość |
| --- | --- |
| `runs/` | Dane próby obserwacyjnej |
| `model-local/` | Dodatkowe pomiary i wersje modeli |
| `diagnostics/health.sqlite` | Diagnostyka oraz historia podsumowań w tabeli `evolution` |
| `diagnostics/app.jsonl` | Operacje aplikacji |
| `diagnostics/cases/` | Jawne wpisy operatora rozdzielone według spraw |

Do odtworzenia przykładu w publicznym zgłoszeniu użyj syntetycznych liczników i względnych odstępów czasu. Zachowaj lokalnie oryginalne bazy, dzienniki i notatki.

[Przewodnik operatora](operator.md) · [Budowanie i testy](../README.md#budowanie)

## Nawigacja po danych w wydaniu 13

[Architektura dla agentów](../agents/README.md) opisuje zależności między oknem, decyzją i kartą sprawy. Inspector.cs wiąże tabele Tray, Studio i Care z jednym panelem szczegółów. Alert.cs prowadzi osobny obieg spraw w tym samym formularzu.


## Hunter w wydaniu 15

[Hunter.cs](../Hunter.cs) korzysta ze wspólnej projekcji [alarm12.py](../alarm12.py). [Diagram R1](../agents/README.md#hunter) pokazuje połączenie sygnałów bez dublowania kart. Zwykła ocena okna opisuje poziom błędów i dostępność źródeł. R1 ocenia współwystępowanie. Te pytania mogą mieć różne odpowiedzi.

Rozliczaj oddzielnie odpowiedź całkowitą z dozwolonego zakresu, zgodność z regułą, obecność obu oczekiwanych identyfikatorów oraz syntetyczną próbę. Wartość logiczna nie jest liczbą oceny. Nieustalona wersja zasad wymaga weryfikacji. Zapis decyzji nie odtwarza uprawnień z przeszłości.

Pakiet przechowuje skrypty w engine16, a historię w katalogach danych obok tego podkatalogu. Proces rozpoczęty przed aktualizacją zachowuje załadowany silnik do swojego zakończenia. Test formularza nie potwierdza wykrywania zagrożeń.

### Atrybucja wersji i manifest wydania 16 DEV

`build.ps1` zapisuje w dist/build-manifest.json numer wydania, SHA źródła, dirty,
czas UTC, skrót EXE, podręcznika, czytnika i każdego pliku engine16.
Kompilacja z dirty=true nie identyfikuje dokładnej treści przez sam commit. Plik
jest lokalny; nie publikuj go jako dowodu aktywacji. `reader_sha256` to przypięty
skrót, a `reader_binary_sha256` dotyczy skompilowanego pliku w dist. W trybie
`retain-installed` zachowaj istniejący czytnik; nie zastępuj go nowym plikiem
z dist. Monitor nie jest identyfikowany
na podstawie daty pliku, sumy EXE ani numeru projekcji.

Hunter pobiera zapis `evolution` z lokalnej health.sqlite dla konkretnej próby i
numeru okna (tylko odczyt). Brak lub konflikt rekordów pozostaje nieustalony.
Wynik opisuje wersję **projekcji diagnostycznej**, nie wersję procesu pomiarowego.
Nie przenoś wartości na sąsiednie okna.

Po osobno autoryzowanym przełączeniu zachowaj oddzielny, lokalny, dopisywany
manifest aktywacji (JSONL, jeden rekord na potwierdzony zakres) o polach:
`schema`, `release`, `source_commit`, `dirty`, `exe_sha256`, `engine`,
`build_utc`, `activation_utc`, `run`, `first_window`, `last_window`,
`source` (dowód procesu i pierwszego/ostatniego poprawnego pomiaru).
Źródło odczytuj z potwierdzonego manifestu kompilacji, a aktywację z faktycznego
procesu; nie zapisuj aktywacji przy samym kopiowaniu EXE. Nie ustalaj przyszłych
numerów okna z zegara. Kolejne potwierdzenie dopisz jako nowy rekord; zachowaj
pierwotny zapis. Brak manifestu nie jest podstawą do przypisania wersji.

Wycofanie: przywróć poprzedni komplet EXE, manifestu kompilacji, podręcznika i
przypiętego silnika. Nie modyfikuj historii aktywacji, runs, diagnostics, cases,
model-local ani szkiców. Wydanie 15 nie migruje bazy próby.

### Integralność kandydata 16 DEV
Manifest kompilacji schematu 2 obejmuje także assets (ikonę, events.ps1 i podręcznik). Manifest aktywacji musi być zapisany osobno dopiero po autoryzowanym przełączeniu: commit, skrót manifestu i EXE, czas, identyfikator procesu, próba oraz pierwszy poprawny pomiar. Nie odtwarzaj historycznej wersji monitora z danych projekcji. Rozróżnij brak pliku, brak rekordu, niezgodny schemat, błąd odczytu i konflikt wersji.

## Interfejs 15.1

WebObservation.cs udostępnia osobny ręczny start i kończy pracę
w Dispose. Jeden klient na raz, limit nagłówka 4096 bajtów, licznik połączeń
przed odczytem. Journal.Log zapisuje wyniki do rotowanego dziennika.
Nie łącz próbek WWW z czterema kanałami próby. Sprawdź WebObservation.Check
dla 200 i 404 oraz oznaczenie w historii. Nie otwieraj interfejsu sieciowego
poza loopback. Nie zapisuj danych klienta.

Coverage.cs wyznacza przodków wyniku. JointPlan sprawdza wszystkie dopuszczalne kombinacje do 16 kandydatów. Dla większej puli wybiera zachłannie pojedyncze źródła lub pary. Wspólny cel ma wartość dopiero po uzyskaniu obu dowodów. Plan uwzględnia limit odczytów i dostępne miejsca. Koszt wymaga pomiaru.
Testuj CoveragePlan.Check, TraceResult i powtórzony czas w TestIntegrated.
Zachowaj limit 24 źródeł, zapisane wyłączenia i rozdzielenie próbki od reguły.
Wersję UI identyfikuje ui_version w manifeście i ui w diagnostyce.

## ARENA WWW 15.2

[Podręcznik eksperymentatora i pomiary](../docs/arena.md).
W jednym formularzu działa 18 sekcji. Arena utrzymuje odrębne źródło WWW
dla Alertów, Huntera i Mapy. Nie dodawaj jego wyników do mianownika próby Windows.
Zachowaj przy aktualizacji katalog arena-local i sprawdź sumy arena152 w manifeście.

## Granice odtworzenia w 16.0.3 DEV

```mermaid
flowchart TD
    A["Próba i numer okna"] --> B["Pomiar podstawowy"]
    A --> C["Przedziały dodatkowe"]
    B --> D{"Pełne wymagane wejścia?"}
    C --> E["Świeża próbka i część wewnętrzna"]
    D -->|Tak| F["Wynik reguły z pamięcią"]
    D -->|Nie| G["Brak wspólnego dowodu"]
    E --> F
    F --> H["Karta i ślad wyniku"]
    G --> H
    B --> I["Historia par R1"]
    I --> J["Przyjęte okna bez wskazania"]
    J --> K["H2 i H3 na żądanie"]
    K --> L["Porównanie z kontrolą"]
    I --> H
    H --> M{"Dokładny klucz?"}
    M -->|Tak| N["Wpis operatora"]
    M -->|Nie| O["Jawny wybór"]
    O --> M
```

| Właściciel | Wejście i wynik | Zachowanie w razie braku |
|---|---|---|
| monitor3 i Bound | Blokada, stan, STOP oraz dwa czasy decydują o pracy. Obiekt observer przenosi sesję, skrót monitora i dane zgodnego manifestu. | Brak wiarygodnej wersji zostaje jawny. Po błędzie wznowienia monitor próbuje zachować STOP. |
| Live i observe5 | Osobne kursory źródeł. Zapis partii poprzedza publikację kursorów. Zapis zawiera próbę, sesję, znaczniki odczytu i dostępności oraz czas wykonania. | Przy błędzie pozostaje dotychczasowy kursor. Nowy odczyt nigdy nie potwierdza wstecz przerwy. |
| evidence.interval | Przedział po lewym do prawego pomiaru. Rozdziela ostatnią próbkę, dodatni dowód całkowicie wewnętrzny i próbkę przecinającą brzeg. | Nieciągłość, błędny licznik, zmiana sesji lub kolejka ograniczają wynik. Stary format ma słabsze pochodzenie. Czas available oznacza gotowość odczytu przed zapisem. |
| Studio i Logic.Engine | RequiredHistory wylicza pamięć po zależnościach. Z jednego zapytania pobierane są hidden i rows. Tylko rows trafia do mianowników. | Nieobecny przypięty numer daje pusty wybór. Widok Pokrycie i plan nie przechodzi wtedy do najnowszego okna. |
| scope3 i gate3 | Zapis weryfikuje tożsamość próby i oczekiwaną rewizję. Zmiany dotyczą dziennika aplikacji. | Nieaktualna podstawa wymaga ponownego odczytu i symulacji. |
| alarm12, Hunter i Alert | R1, epizod i wspólny rejestr. H2 działa wyłącznie w odtworzeniu na żądanie. | Przy wielu wynikach numer nie wystarcza do zapisu. Brak danych o wykonawcy blokuje atrybucję. |
| Care, Design i Navigation | Wspólne polecenia, stan nawigacji, kontekst F1 i odróżnienie czasu widoku od pomiaru. | Zmiana motywu zachowuje kontrolki. Stan szkiców należy sprawdzić przed wyjściem. |

Znacznik sesji ogranicza łączenie nowszych danych. Brak historycznego znacznika nie dowodzi wspólnej sesji. Zapis i odczyt dokumentują spójność plików w chwili kontroli. Nie gwarantują odporności na zmianę przez właściciela plików.

## Walidacja w izolacji

W interfejsie 16.0.3 wszystkie tabele szczegółowe korzystają z DetailTable. Ostatnia kolumna wypełnia wolne miejsce w nagłówku i zachowuje minimalną szerokość. Po usunięciu wierszy tabela czeka na aktualizację położenia listy, zanim zmieni szerokość kolumn. Karty korzystają z klasy SheetTabs i natywnego pomiaru podpisów. Kontrola formularza obejmuje 18 sekcji, 5 szerokości oraz 3 motywy.

Użyj oddzielnego drzewa Git z własnym katalogiem dist. Nigdy nie zastępuj historii operacyjnej danymi demonstracyjnymi. Skrypt demonstracyjny odmawia zapisu przy istniejących runs lub STOP. Po zbudowaniu zgodnie z README uruchom w katalogu źródłowym poniższy test wyłącznie w pustej kopii testowej.

```powershell
python -B demo_fixture.py
if ($LASTEXITCODE) {throw 'Brak świeżej próby demonstracyjnej'}
$env:MOON_CHECK_PYTHON = (Get-Command python.exe).Source
$env:MOON_CHECK_VIEWS = '1'
$proc = Start-Process .\dist\MOON-LOS.exe -ArgumentList '--check' -PassThru -Wait
if ($proc.ExitCode -ne 0) {throw "Błąd testu $($proc.ExitCode)"}
Get-Content .\dist\validation\layout.txt
```

Test zapisuje lokalne pliki diagnostyczne, czyta pojedynczy rekord systemowy i sprawdza subskrypcję. Testowanie osobnych usług jest domyślnie wyłączone. Zrzuty przedstawiają formularz z syntetycznym wejściem. Licznik układów mierzy osiągalność stron i wymiary, a nie fizyczne użycie ani poprawność wszystkich napisów. Testy przy większym DPI, z Narratorem i użytkownikiem wymagają odrębnego stanowiska. Nie przenoś katalogów validation, runs, diagnostics, model-local ani kompilacji do Git.

## Kontrakt 16.0.3 DEV

Pole [14] wiersza zawiera dla źródła ostatni licznik, wiek, odstęp, uzasadnienie i potwierdzenie dostępności dla bieżącej próby. Pole [15] zawiera informację o granicach i jakości odcinka. Brak piątej wartości w próbce oznacza niepotwierdzone pochodzenie. Okno krótsze od pełnego interwału może zawierać poprawną ostatnią próbkę. Wnioski o sumie wymagają osobnego sprawdzenia granic.

W sprawach odczytaj pliki bez wersji przed wpisami schematu 1. Każdy nowy wpis ma rewizję, skrót poprzednika, identyfikator operacji i skrót treści. Zamknięcie wiąże wpis z prezentowanymi danymi sprawy, bez kopiowania treści dziennika do notatki. Wykrycie uszkodzenia zatrzymuje zapis. Starszy program nie sprawdza tego łańcucha. Zablokuj powrót do zapisu w takim programie, dopóki nie zweryfikujesz zgodności. Nie przywracaj wcześniejszych danych w miejsce aktualnej historii.

Opis protokołu, przypadków granicznych i wymagań dla odtworzenia znajduje się w [walidacji](walidacja.md).


## Własność i potwierdzanie stanu w DEV

| Granica | Zapis i odczyt kontrolny | Niepowodzenie |
|---|---|---|
| monitor3 → gate3 → semantics | Cykl przed odpowiedzią trafia do pending. Po odpowiedzi bramka sprawdza role, sygnały i przypisaną wersję. Badawczy tryb U1 używa drugiego połączenia tylko do odczytu i nowej transakcji po każdym zatwierdzeniu. | Nieuzgodniony wpis nie potwierdza użycia ocen. U1 opisuje lokalny wpis Łosia. |
| Live → evidence → observe5 i health10 | Ponowne otwarcie pliku i potwierdzenie partii poprzedza przeniesienie kursora. Identyczną dostawę licz raz, konflikt oznacz jako brak wiarygodnego dowodu. | Nie wypełniaj luki zerem. Stara próbka pozostaje rekonstrukcją. |
| Care i PublicationTrack | W sesji kontrolnej porównuj licznik producenta z odczytem zatwierdzonych bajtów w zakresie jednej próby i sesji. | Nie przenoś stanu przez restart. Wcześniejsze pominięcie u producenta wymaga innego dowodu. |
| Alert, CaseJournal i Los | Szkic należy do sprawy oraz wersji. Obejmuje stan, treść i powiązanie z dowodem. | Konflikt i błąd zapisu pozostawiają szkic. Zamknięcie wymaga rozliczenia zmian. |
| Hunter i ReferenceJournal | Zatwierdzenie ręcznego porównania 20 okien, pauza, wznowienie i powrót tworzą rewizje w diagnostics/references. Wczytuj z właściwej próby i sprawdzaj ciągłość. | Niezgodność historii blokuje zapis. Porównanie wymaga zgodnych danych w zakresie. Nie służy do ponownego trenowania wzorca. |

Testy formularza uruchamia Join.cs. test_release16.py obejmuje bramkę, publikację, ocenę i historię. study_loss.py i study_release16.py służą wyłącznie do odtworzeń w izolacji.

## Analiza okna w 16.0.3 DEV

```mermaid
flowchart TD
  A["Alerty i Hunter"] --> K["Próba, indeks, UTC, sprawa i podstawa"]
  W["Okna obserwacji"] --> K
  K --> D["Krótka migawka SQLite tylko do odczytu"]
  D --> H["Historia do wybranej próbki"]
  D --> P["Późniejsze potwierdzenia"]
  H --> R["Reguły alarm12 i rejestr"]
  R --> C["Rdzeń WindowAnalysis/1 i SHA-256"]
  H --> E["Bieżąca definicja Engine"]
  E --> V["Rozszerzenia przypisane do rdzenia"]
  P --> V
  C --> V
  V --> I["Szczegóły okna w Tray"]
  I --> S["Jawne dołączenie do szkicu sprawy"]
  I --> B["Porównanie wariantu w pamięci"]
  I --> Q["Na żądanie w archiwum"]
  Q --> M["Dwie hipotezy i kontrola twierdzeń"]
  M --> I
```

WindowRoute przechowuje cel i generację nawigacji. WindowInspector odrzuca spóźnione odpowiedzi. WindowAnalysis.Read uruchamia pojedynczy proces pomocniczy po weryfikacji sum, przesyła żądanie lokalnym potokiem i wiąże odpowiedź Engine z odciskiem wejść. Historia operacyjna jest otwarta tylko w krótkiej transakcji. Kopia wybranych kolumn pozostaje w pamięci procesu. Limit pamięci podręcznej to osiem rekordów i 32 MiB według szacunku rozmiaru, bez gwarancji limitu całego procesu. Wybór nie aktualizuje zasad, historii porównań ani pomiarów Windows. Szczegóły korzystają z istniejącej sekcji 2. Alerty i Hunter mają indeksy 14 i 17. Nadal istnieje 18 sekcji.


## Sygnał operatora w 16.0.4 DEV

Monitor buduje deterministyczny control_signal/1 na podstawie ostatniego zapisanego okna. Sygnał oddziela niekompletność kanałów, priorytet reguły, niedostępność lub rozbieżność ocen modeli oraz pełny odczyt bez wskazania. W każdym przypadku pozostawia jawne ograniczenie: to nie jest ustalenie aktora ani przyczyny. Następna czynność jest zaleceniem dla człowieka, a nie działaniem systemowym.

Tryb ciągły zapisuje pauzę, wznowienie i konwersję starego terminu w tabeli trial_events. Brak terminu w raporcie oznacza tryb ciągły; brakujące okna pozostają luką. Kadencja pozostaje stała i nie jest jeszcze sterowana wynikami R20.


## Diagnostyka czasu próby 16.0.5 DEV

Próba bez terminu końcowego nie ma sensownego procentu ukończenia. Silnik zwraca `duration_mode=continuous` i `progress=None`; warstwa prezentacji pokazuje więc „Czas próby: ciągła, bez terminu końcowego”. Nadal raportuje faktyczną liczbę okien, oczekiwaną liczbę dla stałej kadencji 60 s, przerwy oraz szacowaną stratę. Dla próby ograniczonej czasowo format procentowy pozostaje. Wskaźnik jest informacyjny i nie zmienia kadencji, nie zapisuje decyzji ani nie steruje obserwatorem.

## Rozszerzenie R21 w 16.0.7 DEV

[Architektura dowodowa R21](r21-architecture.md) opisuje osobną ścieżkę klasyfikacji epizodu, cztery kanały dowodowe, manifest integralności, planowanie obserwacji i granice zaufania. Powyższy opis pomiaru Windows pozostaje podstawą historyczną. R21 nie zastępuje reguły priorytetu, bramki notatek ani kadencji monitora.
