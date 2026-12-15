[MOON ŁOŚ](../README.md) / Architektura · wydanie 15

# Jak ŁOŚ oblicza wynik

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

Pakiet przechowuje skrypty w engine15, a historię w katalogach danych obok tego podkatalogu. Proces rozpoczęty przed aktualizacją zachowuje załadowany silnik do swojego zakończenia. Test formularza nie potwierdza wykrywania zagrożeń.

### Atrybucja wersji i manifest wydania 15

`build.ps1` zapisuje w dist/build-manifest.json numer wydania, SHA źródła, dirty,
czas UTC, skrót EXE, podręcznika, czytnika i każdego pliku engine15.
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

### Integralność kandydata 15
Manifest kompilacji schematu 2 obejmuje także assets (ikonę, events.ps1 i podręcznik). Manifest aktywacji musi być zapisany osobno dopiero po autoryzowanym przełączeniu: commit, skrót manifestu i EXE, czas, identyfikator procesu, próba oraz pierwszy poprawny pomiar. Nie odtwarzaj historycznej wersji monitora z danych projekcji. Rozróżnij brak pliku, brak rekordu, niezgodny schemat, błąd odczytu i konflikt wersji.

## Interfejs 15.1

WebObservation.cs uruchamia lokalny nasłuch w Studio.BeginLive i kończy
w Dispose. Jeden klient na raz, limit nagłówka 4096 bajtów, licznik połączeń
przed odczytem. Journal.Log zapisuje wyniki do rotowanego dziennika.
Nie łącz próbek WWW z czterema kanałami próby. Sprawdź WebObservation.Check
dla 200 i 404 oraz oznaczenie w historii. Nie otwieraj interfejsu sieciowego
poza loopback. Nie zapisuj danych klienta.

Coverage.cs wyznacza przodków ostatniego węzła i proponuje cele zachłannie
według przyrostu pokrycia na odczyt. To częściowy katalog i koszt nominalny.
Testuj CoveragePlan.Check, TraceResult i powtórzony czas w TestIntegrated.
Zachowaj limit 24 źródeł, zapisane wyłączenia i rozdzielenie próbki od reguły.
Wersję UI identyfikuje ui_version w manifeście i ui w diagnostyce.

## ARENA WWW 15.2

[Podręcznik eksperymentatora i pomiary](../docs/arena.md).
W jednym formularzu działa 19 sekcji. Arena utrzymuje odrębne źródło WWW
dla Alertów, Huntera i Mapy. Nie dodawaj jego wyników do mianownika próby Windows.
Zachowaj przy aktualizacji katalog arena-local i sprawdź sumy arena152 w manifeście.
