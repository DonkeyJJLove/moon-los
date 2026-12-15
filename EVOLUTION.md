# Ewolucja • wersja 10

Wersja 9 prezentowała ostatnie 20 ocen i historię całości. Przerwy powodują, że 20 obserwacji może obejmować bardzo różny czas. Wersja 10 zachowuje te miary i dodaje zakresy czasowe, podział zgodności według kompletności źródeł i rozkład czasu odpowiedzi. Definicje operatora są w PODRECZNIK.txt.

## Walidacja

Uruchom `python -B -m unittest discover`. Testy syntetyczne obejmują brak danych, zero zdarzeń, pustą historię analityczną, cofnięcie czasu, granicę przedziału, nieprawidłowy typ odpowiedzi, wspólny błąd modeli, percentyle najbliższej rangi i powtórzenie zapisu. Na Windows z historią użyj `MOON-LOS.exe --check`. Test przechodzi przez zakładki i sprawdza liczbę wierszy projekcji. Odczyt źródłowej bazy pracuje w jednej transakcji tylko do odczytu. Nowa tabela w bazie diagnostycznej nie zmienia schematu próby.

## Granice wnioskowania

Do porównania wersji zachowaj numer okna, czas wdrożenia i wersję. Sprawdź zgodność z niezależnym przeliczeniem liczników, błędy interfejsu i koszt diagnostyki na tym samym zbiorze. Brakuje niezależnych etykiet incydentów do estymacji FPR, FNR i BER. Rezultaty laboratoryjne nie zastępują etykiet hosta. Przewaga cyklometru wymaga osobnego porównania na tych samych wejściach. Zmiana wersji prezentacji nie zmienia decydenta, progu ani uprawnień.
