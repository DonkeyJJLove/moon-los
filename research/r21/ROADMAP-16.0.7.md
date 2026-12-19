# Roadmap R22–R25 — od dowodu epizodu do przewagi obserwacyjnej

Status: propozycja programu badawczego po integracji 16.0.7 DEV, nie wyniki ani prerejestracja zakończonych prób. Zachowuje [D28–D31](ROADMAP-16.0.6.md) i [protokół R21](https://github.com/DonkeyJJLove/writeups/blob/master/badania/predictive-observability/R21-protokol.md). Nowe oznaczenia R22–R25 porządkują zadania, nie zastępują wcześniejszych bramek.

## R22 — niezależność dowodu i ciągłość obiektu (D29)

Hipoteza: niezależny świadek konsumpcji i zewnętrzna generacja pozwalają odrzucić prawdziwą odpowiedź modelu dołączoną do niezależnego skutku. Oddzielić wykonawcę, świadka i arbitra etykiet. Testować replay, zmianę obiektu, ponowne użycie potwierdzenia, utratę zapisu, restart i awarię między skutkiem a publikacją. Wymagać HOLD przy niepewnej kompletności; zero błędnych rozstrzygnięć w zamrożonym zbiorze kontrprzykładów jest bramką testową, nie dowodem zerowego ryzyka. Raportować pokrycie i przedziały ufności. Nie uznawać HMAC za dowód niezależności świadka.

## R23 — rekurencyjna certyfikacja zbędności obserwacji (D28/D30)

Hipoteza: można pominąć obserwację bez utraty rozstrzygalności w określonym modelu. Certyfikat równoważności musi wiązać generację, zbiór hipotez, domenę, założenia i koszt. Po zmianie któregokolwiek elementu rewalidować albo wrócić do pełnej obserwacji. Porównać dokładny checker, pełny odczyt, heurystykę R21 i silną referencję inkrementalną; dla małych instancji wyczerpująca enumeracja. Mierzyć koszt budowy i sprawdzania certyfikatu, CPU, RSS, I/O, IPC, czas i amortyzację. Bramka: identyczne rozstrzygnięcia i brak utraty pokrycia w zadeklarowanej domenie oraz dodatnia oszczędność całego toru z przedziałem ufności wykluczającym zero. Nie utożsamiać redukcji liczby zapytań z redukcją CPU.

## R24 — reinwestycja budżetu i przewaga słabszego obserwatora (D30)

Cztery ramiona: bez reinwestycji, z reinwestycją w niezależny dowód, najsilniejszy równie poinformowany klasyfikator, rzeczywisty przypięty OpenTelemetry Collector z równoważnym analitykiem. Dodatkowo Bielik i GPT-OSS przy identycznym pakiecie dowodowym, budżecie i zadaniu. Losowanie kolejności, niezależne sesje, zamrożone etykiety, wspólny zegar lub jawna niepewność synchronizacji. Raportować FPR, FNR, BER, czułość, pokrycie, HOLD, opóźnienie i koszt całego toru. Cele robocze: FPR ≤3%, FNR ≤10%, BER ≤10%, czułość ≥90%, p99 klasyfikatora ≤5 ms; oddzielnie opóźnienie end-to-end do 300 s. Nie usuwać HOLD z mianownika bez jawnego raportu pokrycia. Przewaga wymaga porównania przy równym budżecie i przedziałów ufności na niezależnych jednostkach, nie samego spełnienia progów. Zachować wcześniejszą bramkę R21.

## R25 — transfer do Windows i niezależny odbiór (D31)

Najpierw kontrolowana usługa z niezależnym arbitrem, następnie mapowanie do Windows po wykazaniu semantyki identyfikatorów i czasu. Ślepa próba na niewidzianych scenariuszach, dryf, brak kanałów, konkurencyjne przyczyny, rzeczywisty Bielik, porównanie bez AI i z GPT-OSS. Skale 100/1000/100000/500000 rekordów są testami obciążenia, nie liczbą niezależnych przypadków. Odrębna 72h próba ciągła, odbiór operatora, rollback i zachowanie danych. Nie uruchamiać automatycznych mitygacji. Wydanie DEV nie oznacza produkcyjnej kwalifikacji.

## Rejestr eksperymentu

Przed próbą zamrozić SHA kodu, wersje modeli i referencji, generator, ziarna, jednostkę niezależną, plan liczebności, metryki, progi, reguły abstencji i kryteria przerwania. Po próbie opublikować agregaty, negatywne wyniki, odchylenia od protokołu, przedziały ufności i instrukcję odtworzenia. Dane operacyjne i klucze pozostają lokalne. Brak dowodu = HOLD; brak przewagi = wynik negatywny, nie zmiana progu po fakcie.
