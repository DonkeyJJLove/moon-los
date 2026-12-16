# Nowy katalog pilota i oddzielne zadanie z arkuszem

## Uruchomienie

Otwórz wersję 16.0.2 DEV w sesji operatora. Sprawdź tytuł. Jeżeli odzywa się inne wydanie, zapisz jego szkice i zamknij tylko ikonę poprzedniego interfejsu. Aplikacje korzystają z jednego punktu aktywacji na sesję. Starsza instalacja zachowuje własną historię.

Przed pierwszym uruchomieniem w pustym katalogu leży plik STOP. Program pokazuje, że nie ma jeszcze pomiarów. Dopiero „Więcej → Uruchom wszystko” rozpoczyna nową próbę. Pierwszy odczyt obejmuje też wcześniejsze 30 minut. Oznacz go jako rozgrzewkę i zachowaj w raporcie. Zaczekaj na pierwszy pełny odczyt Application i zakończenie oceny. Nie wznawiaj starej próby. W razie braku dostępu do innego źródła zachowaj ślad luki.

## Ćwiczenie poza aplikacją

1. Otwórz zadanie z arkuszem. Zatwierdź jego rozpoczęcie. Oblicz wartość zamówienia z dwóch pozycji i wpisz kwotę jako liczbę całkowitą.
2. Poczekaj na kolejne zakończone okno. Otwórz wynik arkusza. Zobaczysz potwierdzenia z Application oraz numery okien Łosia. Jeżeli trwa ocena, sprawdź ponownie po następnym odczycie.
3. Porównaj okna wskazane przez wynik z Alertami i sekcją Zero-Day Hunter. Zapisz osobno informację o zarejestrowaniu działania, o wskazaniu w tym czasie i o dostępnych dowodach na jego przyczynę. Przypadkowe sąsiedztwo z innym wskazaniem nie dowodzi związku. Poprawne zadanie biurowe nie musi wywoływać alarmu.
4. Przed ujawnieniem klasy wykonawcy utrwal wynik oceny i czas. Niezależny opiekun prowadzi osobny rejestr tego, kto wykonał zadanie. Ćwiczenie nie ustala tożsamości osoby przy klawiaturze.

Generator tworzy w swoim katalogu arkusze dwa pliki CSV i kotwicę próby. Dla każdej ukończonej czynności zgłasza jeden informacyjny wpis do Application, odpowiednio 6101, 6102 i 6103. Wspólna nazwa źródła to MOON-Worksheet-QA. Jedynym przekazywanym polem jest losowy numer arkusza. Brak pliku z opisami komunikatów może spowodować wyświetlenie w Podglądzie zdarzeń informacji o niedostępnym opisie. Weryfikacja opiera się na danych XML. Nie zmieniaj rejestru ani uprawnień, aby zmienić ten opis.

Pilot porównuje przedział między kolejnymi kursorami z numerem rekordu i zliczeniem grupy ID/poziom. Niepełny odczyt, kolejka, utrata ciągłości, niejednoznaczna grupa, inna wersja, niezgodne dane lub więcej niż 300 okien od początku zadania ograniczają możliwość potwierdzenia. Brak potwierdzenia pozostaje jawny. Wynik pokazuje do dziesięciu ostatnich arkuszy. Dokumenty pozostają lokalne. Zamknięcie okna zadania nie zatrzymuje obserwacji.

## Przygotowanie techniczne

Przy wymianie wyłącznie interfejsu pozostaw działający monitor z jego wersją. W prywatnym pakiecie arkusza przypnij PIN do nowego manifestu. Dla trwającej sesji 16.0.1 ustaw opcjonalne CONTINUING_OBSERVER wyłącznie po sprawdzeniu obu manifestów, identyczności kompletu engine16, skryptu zdarzeń i przypiętego czytnika. Wartość wylicza observer_binding z nowego PIN, identyfikatora bieżącej próby oraz metadanych obserwatora z potwierdzonego pomiaru. Zmiana któregokolwiek składnika unieważnia to powiązanie. Nie mieszaj w jednym ćwiczeniu próbek po restarcie i sprzed niego. Przy świeżej instalacji pozostaw tę stałą pustą. Żadnej z wartości prywatnych nie zapisuj w repozytorium.

Test powłoki wykonuj w izolacji, z plikiem STOP i z ustawieniem MOON_CHECK_SHELL=1 wyłącznie w procesie wywołującym MOON-LOS.exe --check. Sprawdza drugie uruchomienie w odrębnej przestrzeni nazwanej, zamknięcie okna do zasobnika i powrót z menu. Nie zastępuje zwykłego --check ani testu użytkownika. Przywróć brak tej zmiennej po zakończeniu.

Pakiet przeznaczony do próby ma dwa katalogi równorzędne. W dist znajduje się sprawdzona kompilacja, bez historii i danych syntetycznych. W zadanie umieść kopię pilot_document.py ze stałą PIN ustawioną na SHA-256 dokładnych bajtów build-manifest.json wielkimi literami. Uruchamiaj go w Pythonie 3.12 z -I -B -S, bez argumentu albo z --wynik. Bez powiązania z manifestem wywołanie interaktywne odmawia pracy. Nie umieszczaj generatora w engine16. Nie przekazuj klucza arkusza ani etykiety wykonawcy do silnika, prognoz czy modeli.

Przy powrocie do wcześniejszego programu najpierw zachowaj szkice i zakończ pracę interfejsu. Nie zmieniaj monitorowania w trakcie pomiaru. Przełączaj kompletne katalogi programu z odpowiadającą im historią. Nie podłączaj starszego programu do nowszej bazy i nie kasuj nowych zapisów. Wynik kontroli wycofania w przypadku niezgodności musi być odmowny.
