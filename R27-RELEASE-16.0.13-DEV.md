# 16.0.13 DEV — kandydat aktualizacji R27.010-I1

**Zakres:** wersjonowany kandydat rozwojowy, nie aktywacja produkcyjna.

## Funkcja

Alerty → Analizuj okno → Rozwiń analizę → Dochodzenie autonomiczne → „Eksperyment I1: kandydaci / Bielik native”. Wybierz dokładną sprawę i podstawę. Jawny tryb R27 I1 wymaga zgodnego SHA-256 migawki przed i po dochodzeniu. Bieżące tryby są zachowane bez automatycznego opt-in.

Wszystkie trzy odczyty (60, 300, 900 s) poprzedzają zapytania do modeli. Bez relacji kandydackiej brak zapytań; luki i niespójność powodują HOLD. Modele otrzymują ograniczone pakiety kandydackie; obie tożsamości muszą być gotowe. Bielik używa jawnego adaptera native z tym samym ścisłym schematem. Graf i konsensus wymagają niezależnej kontroli. Raport pozostaje doradczy, nie zmienia spraw ani Windows.

## Dowody przed wersjonowaniem

R27.010-I1.11: rzeczywisty alert bez relacji, 0 GET/POST, trzy zgodne okna. I1.12: rzeczywisty alert z relacją, zgodność 1/1 krawędzi i 2/2 odpowiedzi modeli, trzy niezależne świeże odczyty; CI poprzedniego kandydata 4/4. [Dowód I1.12](research/r27/evidence/R27.010-I1.12-positive-entry.md).

## Wersjonowanie i wycofanie

Nowy pakiet używa wyłącznie engine16.0.13. Pięć modułów rozpoznaje nową lokalizację współdzielonego katalogu danych. Weryfikacja pakietu wymaga dokładnego commitu, wersji binariów, pełnych przypięć i sum plików. Tryby źródłowe, polityki, uprawnienia, kadencja i schematy danych nie są zmieniane.

Aktualizator akceptuje 16.0.12 z hotfixem i sprzed hotfixu, zachowuje stare i nowe wersjonowane silniki, sprawdza pakiety i nie kopiuje historii użytkownika. Próba aktualizacji następuje na kopiach pakietów, z syntetyczną historią, najpierw dry-run, następnie 16.0.12 → 16.0.13 → 16.0.12 → 16.0.13. Nie uruchamia się monitora i nie nadpisuje działającej instalacji. Wymaga odrębnej decyzji operatora przed aktywacją produkcyjną.

Nie kwalifikuje fizycznej utraty źródła, fizycznego kliknięcia w aktywnym GUI ani przewagi C>B.
