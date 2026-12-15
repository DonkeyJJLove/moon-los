[MOON ŁOŚ](../README.md) / Operator · wydanie 13

# Od pierwszego odczytu do zamknięcia sprawy

![ŁOŚ w słuchawkach obserwuje przebiegi na dwóch ekranach](los-dyzur.png)

## Pierwsze minuty

Uruchom `dist\MOON-LOS.exe` zgodnie z [instrukcją budowania](../README.md#budowanie). Kolejne uruchomienie przywoła otwarte okno. Na pulpicie sprawdź czas ostatniego pomiaru. Po 125 sekundach bez świeżych danych panel oznacza wynik jako nieaktualny. Odśwież widok klawiszem **F5** i porównaj ostatnie okno z ostatnimi 20 oraz całą próbą.

W **Kanały 72 h** wybierz źródło. Dla Security sprawdź dostępność opcjonalnego czytnika i zgodę UAC. Samo połączenie z czytnikiem potwierdza jego gotowość. O ciągłości świadczą dopiero kolejne pomiary. Po restarcie monitora włącz liczniki Security ponownie.

## Ćwiczenie z luką w Security

Poniższe dane są przykładowe. Załóżmy, że operator szuka przyczyny przerwy widocznej w oknie #174. W **Alertach** wybiera filtr **Luki** i wpisuje `#174`. Znak # wymusza dokładne dopasowanie numeru. Bez niego wyszukiwarka szuka również fragmentów danych.

| Okno | Czas UTC | Odczyt Security | Co wiadomo po tym oknie |
| --- | --- | --- | --- |
| #174 | 10:00:00 | Brak danych | Liczba zdarzeń jest nieznana |
| #175 | 10:01:00 | Pełny, 0 zdarzeń | 1 z 3 |
| #176 | 10:02:00 | Pełny, 4 zdarzenia | 2 z 3 |
| #177 | 10:03:31 | Pełny, 0 zdarzeń | Po 91 s seria zaczyna się od 1 |
| #178 | 10:04:31 | Pełny, 2 zdarzenia | 2 z 3 |
| #179 | 10:05:31 | Pełny, 0 zdarzeń | Potwierdzony powrót w #177–179 |

```mermaid
flowchart TD
    A["Kolejne okno badanego kanału"] --> B{"Pełny odczyt?"}
    B -->|Nie| C["Wyzeruj licznik pełnych odczytów"]
    B -->|Tak| D{"Kolejny numer i odstęp powyżej 0 do 90 s?"}
    D -->|Nie| E["Zacznij od 1"]
    D -->|Tak| F["Dodaj 1 do licznika"]
    F --> G{"Trzy pełne odczyty?"}
    G -->|Tak| H["Zapisz zakres potwierdzenia w analizie"]
    G -->|Nie| I["Czekaj na następne okno"]
    C --> I
    E --> I
```

Dla każdego kanału ŁOŚ liczy serię osobno. Jeśli w #174 zabrakło również odczytu System, sprawdź jego wiersz niezależnie. Potwierdzenie w #179 opisuje konkretny moment w historii. Aktualną dostępność sprawdź na pulpicie.

## Co zapisać w sprawie

W zakładce **Analiza** sprawdź powód wskazania i zalecenie historyczne. W **Danych okna** porównaj grupy ID i poziomów, oceny modeli oraz stan rejestru. Bieżące mitygacje odnoszą się do ostatniego stanu. Jeśli potrzebujesz treści zdarzenia, użyj Podglądu zdarzeń Windows zgodnie z uprawnieniami konta.

Dwuklik lub **Obsłuż** otwiera edytor. Wybierz stan i użyj **Zapisz wpis**. Poniżej znajduje się przykładowa notatka do tego ćwiczenia.

> Security, #174, 10:00 UTC. Brak odczytu. Między #176 i #177 upłynęło 91 s. Powrót potwierdzony w #177–179. Przyczyna przerwy pozostaje nieustalona. Do sprawdzenia historia pracy czytnika.

Każde wskazanie w tym samym oknie ma własną historię. Eskalacja jest lokalna, więc powiadomienie zespołu wymaga osobnego działania. Po zmianie stanu wyczyść filtr, jeśli sprawa zniknęła z widoku. Dla starszych przypadków rozszerz zakres do **4320 okien**.

## Co zrobić, gdy wynik budzi wątpliwości

| Objaw | Następna czynność |
| --- | --- |
| Widać liczniki, ale brakuje opisów | Sprawdź dostęp do treści w Podglądzie Windows. Czytnik liczników i podgląd treści mają różne funkcje. |
| Model nie odpowiedział | W Agenci AI otwórz odpowiedź dwuklikiem. Porównaj port i identyfikator z [konfiguracją](../README.md#modele-lokalne-i-zakres-decyzji). |
| Dodatkowy kanał często zmienia tempo | Otwórz F8 → Adaptacja. Porównaj symulację 3 i 4 spokojnych próbek przed zmianą ustawień. |
| Pojawił się skok aktywności | Sprawdź, czy w tej minucie wykonywano czynności administracyjne. Sam monitor może generować zdarzenia PowerShell. |

## Koniec pracy

Krzyżyk ukrywa okno w zasobniku. **Zamknij tylko ikonę** kończy interfejs i pomiar dodatkowy, pozostawiając monitor oraz aktywne liczniki Security. **Wstrzymaj** pozwala wznowić pracę do pierwotnego terminu. **Zakończ wszystko** zatrzymuje monitor i interfejs.

Przed wyjściem zapisz szkice i wersję modelu. Wpisy w `diagnostics/cases` są jawne. Pomijaj sekrety i dane identyfikujące użytkowników. Zachowaj lokalnie katalogi próby przy aktualizacji.

[Jak ŁOŚ oblicza wynik](architektura.md) · [Pełny podręcznik](../PODRECZNIK.txt)

## Nawigacja po danych w wydaniu 13

Kliknij wiersz lub wybierz go strzałkami. Enter pokazuje szczegóły, a w Alertach przenosi do obsługi sprawy. Esc zwija panel szczegółów. Po odświeżeniu kliknij ponownie, by zaktualizować podgląd. Z grupy zdarzeń przejdź do ostatniego wystąpienia, następnie do mapy lub powiązanego alertu. Gdy numer jest poza zakresem, poszerz okres.
