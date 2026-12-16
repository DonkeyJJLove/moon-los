# Dodatkowe doświadczenia rozwojowe

Plan zapisano po poznaniu S1 i H4. Nie koryguje ich wyniku ani progu i nie stanowi walidacji końcowej.

## S2 · co tracimy, używając najczęstszej grupy jako celu?

Na każdym pełnym oknie oceniaj wszystkie grupy poznane w maksymalnie 60 poprzednich oknach przyjętych przez ten sam filtr co w S1. Wymagaj 20. Nie zaliczaj nieznanych grup do trafień. Podaj ich liczbę. Dla każdej znanej grupy zasłoń wszystkie jej wystąpienia, łącznie z wpływem na sumy. Oddziel kontekst zdarzenia od przyczyny.

Porównaj na tych samych etykietach 5 modeli. F używa częstości grupy. K używa obecności innych grup w tym samym kanale. G używa obecności pojedynczej innej grupy. X dopuszcza wyłącznie grupę z innego kanału. P porównuje także koniunkcje spośród czterech najlepszych innych grup. Rozdziel chronologicznie dopasowanie i wybór w proporcji 2 do 1. Wymagaj co najmniej trzech przykładów w liściu i wygładzaj częstości o ½. Zostaw F przy remisie walidacyjnym. Próg powyżej 0,50. Obok czterech pól macierzy obecności grup pokaż błąd Briera i średnią precyzję AP ze wspólnym traktowaniem remisów. Wykonaj kontrolę z deterministycznym przesunięciem obserwowanych przesłanek na poprzednie dopuszczone okno, przy tej samej etykiecie. Podaj wspólne pomyłki i kierunki niezgodności wobec K. Nie dodawaj nowej produkcyjnej reguły.

## U1 · co zmienia rejestracja użycia?

Użyj wcześniej zapisanych ocen obu modeli i kontroli odbioru z pierwszego eksperymentu J1. W pamięci uruchom bramkę osobno przy oryginalnym wejściu, bez każdego z głosów po kolei, z odjętym zakresem zapisu i z błędną tożsamością. Priorytet Windows jest ten sam. Porównaj skutek przewidywany wyłącznie z priorytetu ze skutkiem przewidzianym na podstawie relacji. Sprawdź stan po zatwierdzeniu rzeczywistej transakcji SQLite. Rozlicz osobno przewidywanie efektu i zgodność śladu. Dla niezmienionych danych zmierz CPU i czas ścienny w czterech seriach z odwracaniem kolejności U1 i wejścia kontrolnego. Policz odczyty i zmiany w bazie oraz p99 i przekroczenia 5 ms. Koszt samej bramki nie zastępuje kosztu pełnego kroku pomiarowego z odczytem i modelami. Brak danych o pełnym cyklu oznacz jawnie.


## Wspólne źródło dowodów i koszt

study_release16.py ponownie wybiera przesłanki po usunięciu całej składowej połączonych grup dopasowanej na przeszłości. Porównaj to z ukryciem jednej grupy i z pozostawieniem tylko innych kanałów. Rozlicz osobno przewidywanie obecnego braku i prognozę na następny zapis. Prognozę zamróź przed odczytem celu. Ujawnij przerwy, brak prognozy i brak etykiety.

disk_study używa nowego tymczasowego pliku SQLite dla każdego wariantu. W sześciu parach zmieniaj kolejność. Zapisz CPU, czas całkowity, p99, maksimum, liczbę przekroczeń i odczyt zwrotny. Oddziel koszt otwierania pliku dla każdego wpisu od kosztu stałego połączenia z krótką transakcją. Dane modeli w odtworzeniu zastępują inferencję.
