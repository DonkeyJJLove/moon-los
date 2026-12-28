# 16.0.13 DEV — kandydat aktualizacji R27.010-I1

## Aktualizacja karty — 28.12.2026 (K5C)

Status: skonsolidowany hotfix funkcjonalny tej samej wersji DEV, nie kwalifikacja R21. Pierwotny opis I1 poniżej zachowuje zakres historyczny. Kod: `7b98a084f576388efc01d492724be8e6bc9397b1`, main po [PR #9](https://github.com/DonkeyJJLove/moon-los/pull/9): `77ede0d6a35bf0019318a37ffd8b63681306e305`. [Pełny checkpoint K5C](research/r27/evidence/R27.010-K5C-CHECKPOINT.md).

Raport operatorski K3/K4 zawiera sekcję K5C i nie wymaga osobnego przycisku. K5A zachowuje lokalną tożsamość zadania mimo globalnego HOLD, K5B rozdziela pierwotny pomiar i rekonstrukcję, K5C rozróżnia kandydatów i zaakceptowane krawędzie oraz wskazuje brak rozliczenia podstawy alarmu. Zmiana nie rozszerza uprawnień ani nie włącza automatycznej reakcji. Walidacja: 35/35 celowanych; Windows 737 wykrytych (720 PASS, 17 SKIP, 0 błędów); build retain-installed, check_package i izolowany --check PASS; [CI #408](https://github.com/DonkeyJJLove/moon-los/actions/runs/52294375308) 4/4. Odbiór i wycofanie według checkpointu. Nie utożsamiać stanu pakietu, UI i procesu pomiarowego; po aktualizacji dokumentacji nie powstaje automatycznie nowy pakiet.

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
