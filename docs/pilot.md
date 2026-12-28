# Nowy katalog pilota i oddzielne zadanie z arkuszem

## Uruchomienie

Otwórz zweryfikowaną wersję 16.0.13 DEV w sesji operatora. Sprawdź tytuł. Jeżeli odzywa się inne wydanie, zapisz jego szkice i zamknij tylko ikonę poprzedniego interfejsu. Aplikacje korzystają z jednego punktu aktywacji na sesję. Starsza instalacja zachowuje własną historię.

Przed pierwszym uruchomieniem w pustym katalogu leży plik STOP. „Więcej → Uruchom wszystko” rozpoczyna nową próbę ciągłą. Jeżeli istnieje zatrzymana, nieukończona próba, wznowienie zachowuje jej historię; wersja 16.0.5 zapisuje przejście na tryb ciągły i nie uzupełnia luk. Ukończona próba pozostaje archiwum, a start tworzy nową. Pierwszy odczyt może obejmować wcześniejsze 30 minut; oznacz go jako rozgrzewkę. Zaczekaj na pierwszy pełny odczyt Application i zakończenie oceny.

## Ćwiczenie poza aplikacją

1. Otwórz zadanie z arkuszem. Zatwierdź jego rozpoczęcie. Oblicz wartość zamówienia z dwóch pozycji i wpisz kwotę jako liczbę całkowitą.
2. Poczekaj na kolejne zakończone okno. Otwórz wynik arkusza. Zobaczysz potwierdzenia z Application oraz numery okien Łosia. Jeżeli trwa ocena, sprawdź ponownie po następnym odczycie.
3. Porównaj okna wskazane przez wynik z Alertami i sekcją Zero-Day Hunter. Zapisz osobno informację o zarejestrowaniu działania, o wskazaniu w tym czasie i o dostępnych dowodach na jego przyczynę. Przypadkowe sąsiedztwo z innym wskazaniem nie dowodzi związku. Poprawne zadanie biurowe nie musi wywoływać alarmu.
4. Przed ujawnieniem klasy wykonawcy utrwal wynik oceny i czas. Niezależny opiekun prowadzi osobny rejestr tego, kto wykonał zadanie. Ćwiczenie nie ustala tożsamości osoby przy klawiaturze.

Generator tworzy w swoim katalogu arkusze dwa pliki CSV i kotwicę próby. Dla każdej ukończonej czynności zgłasza jeden informacyjny wpis do Application, odpowiednio 6101, 6102 i 6103. Wspólna nazwa źródła to MOON-Worksheet-QA. Jedynym przekazywanym polem jest losowy numer arkusza. Brak pliku z opisami komunikatów może spowodować wyświetlenie w Podglądzie zdarzeń informacji o niedostępnym opisie. Weryfikacja opiera się na danych XML. Nie zmieniaj rejestru ani uprawnień, aby zmienić ten opis.

Pilot porównuje przedział między kolejnymi kursorami z numerem rekordu i zliczeniem grupy ID/poziom. Niepełny odczyt, kolejka, utrata ciągłości, niejednoznaczna grupa, inna wersja, niezgodne dane lub więcej niż 300 okien od początku zadania ograniczają możliwość potwierdzenia. Brak potwierdzenia pozostaje jawny. Wynik pokazuje do dziesięciu ostatnich arkuszy. Dokumenty pozostają lokalne. Zamknięcie okna zadania nie zatrzymuje obserwacji.

## Przygotowanie techniczne

Przed aktualizacją zapisz szkice. Nie podmieniaj silnika działającego procesu. Po zatwierdzonej pauzie nowy interfejs wznowi tę samą próbę, zachowa jej odczyty i zapisze lukę. Przy wymianie wyłącznie interfejsu pozostaw działający monitor z jego wersją. W prywatnym pakiecie arkusza przypnij PIN do nowego manifestu. Dla trwającej sesji 16.0.1 ustaw opcjonalne CONTINUING_OBSERVER wyłącznie po sprawdzeniu obu manifestów, identyczności kompletu engine16, skryptu zdarzeń i przypiętego czytnika. Wartość wylicza observer_binding z nowego PIN, identyfikatora bieżącej próby oraz metadanych obserwatora z potwierdzonego pomiaru. Zmiana któregokolwiek składnika unieważnia to powiązanie. Nie mieszaj w jednym ćwiczeniu próbek po restarcie i sprzed niego. Przy świeżej instalacji pozostaw tę stałą pustą. Żadnej z wartości prywatnych nie zapisuj w repozytorium.

Test powłoki wykonuj w izolacji, z plikiem STOP i z ustawieniem MOON_CHECK_SHELL=1 wyłącznie w procesie wywołującym MOON-LOS.exe --check. Sprawdza drugie uruchomienie w odrębnej przestrzeni nazwanej, zamknięcie okna do zasobnika i powrót z menu. Nie zastępuje zwykłego --check ani testu użytkownika. Przywróć brak tej zmiennej po zakończeniu.

Pakiet przeznaczony do próby ma dwa katalogi równorzędne. W dist znajduje się sprawdzona kompilacja, bez historii i danych syntetycznych. W zadanie umieść kopię pilot_document.py ze stałą PIN ustawioną na SHA-256 dokładnych bajtów build-manifest.json wielkimi literami. Uruchamiaj go w Pythonie 3.12 z -I -B -S, bez argumentu albo z --wynik. Bez powiązania z manifestem wywołanie interaktywne odmawia pracy. Nie umieszczaj generatora w engine16. Nie przekazuj klucza arkusza ani etykiety wykonawcy do silnika, prognoz czy modeli.

## Aktualizacja w miejscu

Dla przejść 16.0.2 ↔ 16.0.3 ↔ 16.0.4 ↔ 16.0.5 ↔ 16.0.6 użyj sprawdzonego pakietu retain-installed i narzędzia upgrade16.py z czystego drzewa. Najpierw wykonaj check_package.py --retained. Wskaż --target jako rzeczywisty katalog skrótu, --incoming jako osobny katalog pakietu, --backup jako nowy katalog poza obydwoma. Podaj niezależnie zweryfikowane odciski SHA-256 manifestów przez --current-pin i --incoming-pin. Bez --apply polecenie tylko sprawdza. Sprawdź plan przed autoryzowanym przełączeniem. Jeżeli wystąpiła blokada pliku, sprawdź sumy po wycofaniu i zachowaj kopię.

Program tworzy i weryfikuje pełną kopię kodu i zasobów. Stary silnik pozostaje w engine16. Nowy interfejs 16.0.6 korzysta z engine16.0.6; zachowaj engine16.0.5, engine16.0.4 i starsze silniki do odczytu oraz wycofania, a przy świeżej instalacji z engine16. Weryfikuj przez check_package.py --retained --installed z katalogiem instalacji. Aktywny monitor zachowuje swój numer i zgodę. Po zabezpieczeniu szkiców użyj przy ikonie polecenia **Zamknij tylko ikonę** i tego samego skrótu. Potwierdź wersję procesu i nowy pomiar. Samo X chowa okno.

Powrót do 16.0.2 wymaga zgodności schematów. Użyj zweryfikowanej kopii jako --incoming, zamień odciski i wskaż nowy katalog kopii. Zachowaj wszystkie późniejsze sprawy i porównania. Narzędzie nie podmienia runs, diagnostics, model-local, arena-local, STOP ani systemowego czytnika. Nie używaj tej ścieżki do obniżenia wersji do 15. Dla arkusza testowego 16.0.6 wymagaj odrębnie przypisanego zgodnego obserwatora i świeżo przypiętego manifestu. Starsza sesja z innym skrótem monitora nie spełnia tego warunku.


### Odzysk lokalnego pakietu 16.0.8 z poprawką ARENY

Jeżeli stary manifest ma dirty=true, zwykła aktualizacja nadal odmawia.
Wyłącznie dla udokumentowanej lokalnej poprawki ARTEX z wcześniejszej
publicznej rewizji R22 użyj jawnej opcji `--recover-local-arena` po
zweryfikowaniu niezależnej kopii poprzedniego pakietu i obu sum manifestów.
Procedura domaga się dokładnej sumy modułu ARENY oraz czystej 16.0.9
z identycznym modułem. Wstrzymaj pomiar i zamknij interfejs po zabezpieczeniu
szkiców, wykonaj próbę bez `--apply`, sprawdź plan i dopiero przełącz.
Kopia zachowuje lokalną kompilację bez fałszywego oznaczania jej jako czystej.
Nie modyfikuj historii, modeli, STOP ani czytnika systemowego.

## Aktualizacja 16.0.9 → 16.0.10 DEV

Użyj czystych pakietów z tym samym czytnikiem. Weryfikacja dotyczy obu katalogów engine16.0.9 i engine16.0.10. Zachowaj stan STOP. Przed aktywacją zamknij interfejs po zapisaniu szkiców. Starszy silnik pozostaje na dysku. [Karta i testy K2](../R27-RELEASE-16.0.10-DEV.md).

## Aktualizacja w obrębie 16.0.13 DEV — K5C

Numer UI nie przesądza o rewizji: porównaj source_commit manifestu i skróty. Przerwij przygotowanie, jeżeli pomiar trwa, istnieją niezapisane szkice lub pakiet nie przeszedł kontroli. Nie zatrzymuj monitora ani nie zmieniaj STOP. W osobnym katalogu sprawdź czysty build, check_package i izolowany --check, zachowaj czytnik, stare silniki oraz kopię poprzedniego pakietu. Dane, konfiguracja, modele, historia i uprawnienia pozostają nienaruszone; wycofanie dotyczy tylko pakietu. Nie wymuszaj aktywacji nowej wersji. [Karta wydania](../R27-RELEASE-16.0.13-DEV.md) · [checkpoint](../research/r27/evidence/R27.010-K5C-CHECKPOINT.md).
