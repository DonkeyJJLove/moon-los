# Arena WWW 1.0 • interfejs 15.2

Aplikacja serwisowa i eksperyment syntetyczny korzystają z tego samego klasyfikatora. Żaden wynik nie mierzy wykrywania ataków. Utrzymuj osobne katalogi, bazy i skale czasu.


## ARENA WWW • pierwsza operacja

Wybierz ARENA WWW w grupie Obserwacja. Start WWW uruchamia lokalny serwis zgłoszeń i osobny proces obserwatora. Odczekaj do pięciu sekund albo wybierz Odśwież. Otwórz serwis prowadzi do aplikacji w domyślnej przeglądarce. Nie używaj rzeczywistych danych. Starszy przycisk WWW w Mapie modelu obsługuje wyłącznie stronę diagnostyczną 15.1.

Dodaj zgłoszenie „Wymiana lampy testowej”. Otwórz Historię na stronie, wybierz Następny stan i wyszukaj zgłoszenie. Porównaj stan w katalogu, wpis historii i licznik W toku. Zmiana zapisuje odpowiedź 303, po której przeglądarka zwykle pobiera widok 200. Jedno kliknięcie może więc wywołać kilka operacji. Raport zbiorczy widać nad katalogiem. Pole wyszukiwania filtruje listę, suma w nagłówku obejmuje całą bazę.

Zatrzymaj WWW kończy serwis Areny. Zamknięcie interfejsu kończy też Arenę uruchomioną z tego okna. Ukrycie w zasobniku pozostawia ją aktywną. Nie zatrzymuj głównego monitora w celu wyłączenia Areny. Usługa uruchomiona osobno pozostaje niezależna. Baza zachowuje zgłoszenia i historię po ponownym otwarciu.

## Jak odczytać wynik Areny?

Stan aplikacji pokazuje wiek i identyfikator procesu w szczegółach wpisu. Obserwacja i Zdarzenia pokazują ostatnie 120 operacji. Wybierz wiersz lub naciśnij Enter. Na dole znajdziesz numer operacji, czas UTC, pola dowodowe, poprzednie i następne ID, regułę, wynik oraz opóźnienie zapisu obserwatora. Znak — oznacza brak pomiaru. Nie porównuj ID Areny z numerami okien Windows.

Kanały pokazują dostępne dowody. Cztery dzienniki Windows stanowią osobny kontekst czasowy. Nie przypisuj zdarzenia systemowego do operacji WWW na podstawie bliskości czasów. Świeżość procesu wygasa po sześciu sekundach. Zanim dostępne są trzy wcześniejsze operacje, część ocen pozostaje nierozstrzygnięta. Stary wpis pozostaje historyczny po zatrzymaniu usługi.

W Relacjach porównaj stan zgłoszenia i historię. Niezmienniki i Metaniezmienniki pokazują drogę L0–L8 ostatniej operacji. Z Alertów i Zero-Day Hunter wybierz ARENA WWW. Luki obserwacyjne pokazują zarówno wskazania, jak i niepełne dowody. Przykład kontrolny zachowuje HTTP 200 i 25 ms. Zmiana wyłącznie stanu historii na inny niż stan karty musi dać jedno wskazanie. Wspólna baza nie jest niezależnym źródłem potwierdzenia.

## Porównanie i wycofanie

W Adaptacji wybierz symulację. Zatwierdź wariant podglądu zapisuje wybór i czas. Przywróć poprzedni zapisuje nową wersję odtwarzającą poprzedni wybór. W szczegółach zdarzenia porównaj podgląd z wynikiem E. Historia zawiera ostatnie wybory. Oryginalny zapis pozostaje bez zmian. Wariant -adapt wyłącza próg zależny od wcześniejszej mediany, -cycle kontrolę przejścia, -extra część dowodów bazy, -meta kontrolę kompletności i tempa.

Próba 100 tworzy oddzielny zestaw syntetyczny. Eksperymenty pokazują skróty danych po zamrożeniu. Wyniki zawierają macierz i przedziały Wilsona. F w tym przycisku używa atrap ocen. Aby ocenić rzeczywiste modele, skorzystaj z procedury par w docs/arena.md. Nie sumuj spraw na podstawie liczby żądań.

## Brak danych lub błąd

Sprawdź, czy serwis jest uruchomiony i czy katalog arena-local jest zapisywalny. Gdy oczekujące operacje nie znikają, porównaj liczbę zapisów i najnowsze ID w desk.sqlite oraz proof.sqlite. Oczekujące dotyczą tylko widocznego zakresu. Przy błędzie sumy przywróć razem zgodny plik EXE i cały katalog arena152. Nie kasuj historii, aby usunąć ostrzeżenie. Przywracaj komplet obu baz z tej samej kopii offline. Zachowaj nowsze dane przed przywróceniem.

Pełne pokrycie wymaga potwierdzenia odczytu każdego wymaganego źródła i związku z decyzją. Ten wariant pokazuje częściowe pokrycie, ponieważ zasoby i kontekst Windows pozostają pomocnicze. Wynik zamrożony opisuje zakończenie zapisu, bez oceny skuteczności ochrony.

## Przepływ i odtworzenie

```mermaid
flowchart LR
  S[arena_web.py] --> T[(desk.sqlite)]
  T --> W[arena_watch.py]
  W --> P[(proof.sqlite)]
  P --> V[arena_view.py]
  V --> UI[Arena.cs • Alerty • Hunter • Mapa]
  C[arena_trial.py] --> I[Metadane bez etykiet]
  I --> O[arena_observer.py]
  O --> Z[Zamrożone prognozy]
  C --> L[Oddzielne etykiety]
  L --> A[Arbiter]
  Z --> A
```

Z katalogu repozytorium wykonaj w Pythonie 3.12 na nowych katalogach wynikowych.

```
python -B -m unittest discover
python -I -S -B arena_trial.py validation/series
python -I -S -B arena_pair.py validation/pair
```

Ostatnie polecenie wysyła wyłącznie syntetyczne metadane do dwóch istniejących lokalnych modeli. Sprawdza zgłoszoną tożsamość i typy głosów. Nie uruchamia modeli i nie zakłada zgodności różnych wersji. Brak odpowiedzi przerywa pomiar pary. Polecenie głównej serii zapisuje input, sealed, frozen, manifest i result.json. Zachowaj co najmniej 1 GB miejsca. Każdy przebieg wymaga nowego katalogu. Ścieżki robocze pozostają prywatne. Nie publikuj baz i surowych dzienników.

Wykonaj build.ps1 zgodnie z podręcznikiem projektu. Weryfikuj przypięte w kodzie skróty modułów Arena.cs testem test_pins. W osobnym katalogu z fikcyjną historią uruchom MOON-LOS.exe --check. Wycofując aktualizację przy zamkniętym UI, przywróć poprzedni EXE, podręcznik i manifest. Zachowaj oba katalogi silników i wszystkie nowsze dane. Nie zastępuj działającego czytnika Security.

## Kryteria i ograniczenia

Jednostka to syntetyczne okno z jednym rekordem cech. T01 zwykły przebieg, T02 cisza, T12 powrót, T15 nowy zwykły wzorzec, T18 niezależna zmiana i T19 powtórzenie są ujemne. T03, T16 i T20 nie mają rozstrzygającej etykiety. Pozostałe oznaczają potrzebę sprawdzenia. T04 opóźnienie, T05 błąd HTTP, T06 stan bazy, T07 różnica historii, T08 duplikat, T09 brak potwierdzenia, T10 nieprawidłowa relacja, T11 kadencja, T13 wspólny błąd, T14 różne oceny, T17 brak związku. Są to kontrolowane zmiany cech. Powtórzenie pełnej historii testują test_freeze i test_real_projection_change.

A liczy duplikaty, B dodaje ocenę HTTP i bazy zamiast licznika, C bada również relacje, D kontroluje braki, kadencję i adaptację, E sprawdza następstwo trzech stanów. Jest to ograniczony model cykliczny zgłoszeń. F dodaje kontrolę głosów. W serii masowej głosy są atrapami, a część cech bezpośrednio koduje warunek. Wynik F z atrapami nie mierzy jakości modeli. -AI powtarza E. Przypadki losowano ze stałymi ziarnami, przy tych samych 20 rodzinach. Etykiety pochodzą z projektu scenariuszy, bez zewnętrznego anotatora. Osobny proces dostaje wyłącznie pola obserwacji przez stdin. Kontrola schematu odrzuca obce pola. Skróty wykrywają zmianę plików względem manifestu, bez gwarancji odporności na zmianę całego zestawu.

## Pomiary syntetyczne

Kolejne etapy to kontrola, rozwój, walidacja, test końcowy i późniejsza symulacja dryfu. W ostatniej serii zwiększono zakres zwykłego opóźnienia do 380 ms. Nie jest to późniejszy zbiór produkcyjny. Trzy rodziny nierozstrzygalne wyłączono z macierzy. Abstencje obejmują całą serię. Przedziały 95% Wilsona opisują rekordy, nie niezależne środowiska. Czasy dotyczą pojedynczej funkcji oceny w środowisku wykonawcy. Nie obejmują zapisu ani inferencji.

### 100 rekordów • ziarno 5071

CPU obserwatora 0.002 s, szczyt RSS 12672 KiB, proces z I/O 0.022 s. Poza macierzą 15 rekordów.

|Wariant|TP|FP|TN|FN|Abstencje|FPR|FNR|BER|Precision|Recall|F1|95% FPR|95% FNR|p50/95/99 µs|
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
|A|5|0|30|50|0|0.0|0.909091|0.454545|1.0|0.090909|0.166667|[-0.0, 0.113517]|[0.804223, 0.960542]|0.251/0.41/0.631|
|B|12|0|30|43|0|0.0|0.781818|0.390909|1.0|0.218182|0.358209|[-0.0, 0.113517]|[0.656297, 0.870541]|0.341/0.531/0.691|
|C|27|0|30|28|0|0.0|0.509091|0.254545|1.0|0.490909|0.658537|[-0.0, 0.113517]|[0.38076, 0.636234]|0.491/0.761/2.233|
|D|40|0|30|15|15|0.0|0.272727|0.136363|1.0|0.727273|0.842105|[-0.0, 0.113517]|[0.172806, 0.402324]|0.772/1.152/1.732|
|E|45|0|30|10|15|0.0|0.181818|0.090909|1.0|0.818182|0.9|[-0.0, 0.113517]|[0.101876, 0.303307]|0.821/1.111/1.622|
|F|55|0|30|0|15|0.0|0.0|0.0|1.0|1.0|1.0|[-0.0, 0.113517]|[0.0, 0.065287]|0.811/1.101/1.292|
|-extra|35|0|30|20|15|0.0|0.363636|0.181818|1.0|0.636364|0.777778|[-0.0, 0.113517]|[0.249303, 0.495775]|0.761/1.021/1.362|
|-meta|32|0|30|23|0|0.0|0.418182|0.209091|1.0|0.581818|0.735632|[-0.0, 0.113517]|[0.297376, 0.549671]|0.561/0.761/0.871|
|-adapt|42|0|30|13|15|0.0|0.236364|0.118182|1.0|0.763636|0.865979|[-0.0, 0.113517]|[0.143665, 0.363486]|0.701/0.912/1.021|
|-AI|45|0|30|10|15|0.0|0.181818|0.090909|1.0|0.818182|0.9|[-0.0, 0.113517]|[0.101876, 0.303307]|0.711/0.991/1.082|
|-cycle|40|0|30|15|15|0.0|0.272727|0.136363|1.0|0.727273|0.842105|[-0.0, 0.113517]|[0.172806, 0.402324]|0.681/0.871/0.952|

### 1000 rekordów • ziarno 5072

CPU obserwatora 0.019 s, szczyt RSS 12672 KiB, proces z I/O 0.038 s. Poza macierzą 150 rekordów.

|Wariant|TP|FP|TN|FN|Abstencje|FPR|FNR|BER|Precision|Recall|F1|95% FPR|95% FNR|p50/95/99 µs|
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
|A|50|0|300|500|0|0.0|0.909091|0.454545|1.0|0.090909|0.166667|[0.0, 0.012643]|[0.882143, 0.930363]|0.24/0.28/0.38|
|B|114|0|300|436|0|0.0|0.792727|0.396363|1.0|0.207273|0.343373|[0.0, 0.012643]|[0.756876, 0.824517]|0.311/0.391/0.591|
|C|264|0|300|286|0|0.0|0.52|0.26|1.0|0.48|0.648649|[0.0, 0.012643]|[0.478252, 0.56147]|0.461/0.531/0.691|
|D|400|0|300|150|150|0.0|0.272727|0.136363|1.0|0.727273|0.842105|[0.0, 0.012643]|[0.237179, 0.311429]|0.701/0.922/1.242|
|E|450|0|300|100|150|0.0|0.181818|0.090909|1.0|0.818182|0.9|[0.0, 0.012643]|[0.151827, 0.216223]|0.661/0.992/1.232|
|F|550|0|300|0|150|0.0|0.0|0.0|1.0|1.0|1.0|[0.0, 0.012643]|[0.0, 0.006936]|0.701/1.012/1.301|
|-extra|350|0|300|200|150|0.0|0.363636|0.181818|1.0|0.636364|0.777778|[0.0, 0.012643]|[0.324507, 0.404657]|0.742/0.911/1.132|
|-meta|314|0|300|236|0|0.0|0.429091|0.214546|1.0|0.570909|0.726852|[0.0, 0.012643]|[0.388359, 0.470807]|0.551/0.631/0.841|
|-adapt|414|0|300|136|150|0.0|0.247273|0.123636|1.0|0.752727|0.858921|[0.0, 0.012643]|[0.213052, 0.285]|0.641/0.791/0.921|
|-AI|450|0|300|100|150|0.0|0.181818|0.090909|1.0|0.818182|0.9|[0.0, 0.012643]|[0.151827, 0.216223]|0.631/0.912/1.031|
|-cycle|400|0|300|150|150|0.0|0.272727|0.136363|1.0|0.727273|0.842105|[0.0, 0.012643]|[0.237179, 0.311429]|0.651/0.841/0.921|

### 10000 rekordów • ziarno 5073

CPU obserwatora 0.224 s, szczyt RSS 12672 KiB, proces z I/O 0.266 s. Poza macierzą 1500 rekordów.

|Wariant|TP|FP|TN|FN|Abstencje|FPR|FNR|BER|Precision|Recall|F1|95% FPR|95% FNR|p50/95/99 µs|
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
|A|500|0|3000|5000|0|0.0|0.909091|0.454545|1.0|0.090909|0.166667|[0.0, 0.001279]|[0.901205, 0.916406]|0.25/0.32/0.471|
|B|1173|0|3000|4327|0|0.0|0.786727|0.393363|1.0|0.213273|0.351566|[0.0, 0.001279]|[0.775703, 0.797351]|0.321/0.42/0.571|
|C|2673|0|3000|2827|0|0.0|0.514|0.257|1.0|0.486|0.654105|[0.0, 0.001279]|[0.500786, 0.527195]|0.471/0.561/0.751|
|D|4000|0|3000|1500|1500|0.0|0.272727|0.136363|1.0|0.727273|0.842105|[0.0, 0.001279]|[0.261119, 0.284653]|0.701/0.961/1.332|
|E|4500|0|3000|1000|1500|0.0|0.181818|0.090909|1.0|0.818182|0.9|[0.0, 0.001279]|[0.171848, 0.192233]|0.681/1.011/1.302|
|F|5500|0|3000|0|1500|0.0|0.0|0.0|1.0|1.0|1.0|[0.0, 0.001279]|[0.0, 0.000698]|0.701/1.012/1.302|
|-extra|3500|0|3000|2000|1500|0.0|0.363636|0.181818|1.0|0.636364|0.777778|[0.0, 0.001279]|[0.351022, 0.376441]|0.741/0.902/1.212|
|-meta|3173|0|3000|2327|0|0.0|0.423091|0.211545|1.0|0.576909|0.731696|[0.0, 0.001279]|[0.410092, 0.436197]|0.551/0.641/0.841|
|-adapt|4173|0|3000|1327|1500|0.0|0.241273|0.120636|1.0|0.758727|0.862814|[0.0, 0.001279]|[0.230148, 0.252758]|0.661/0.812/1.071|
|-AI|4500|0|3000|1000|1500|0.0|0.181818|0.090909|1.0|0.818182|0.9|[0.0, 0.001279]|[0.171848, 0.192233]|0.641/0.921/1.212|
|-cycle|4000|0|3000|1500|1500|0.0|0.272727|0.136363|1.0|0.727273|0.842105|[0.0, 0.001279]|[0.261119, 0.284653]|0.661/0.851/1.142|

### 100000 rekordów • ziarno 5074

CPU obserwatora 1.975 s, szczyt RSS 21448 KiB, proces z I/O 2.144 s. Poza macierzą 15000 rekordów.

|Wariant|TP|FP|TN|FN|Abstencje|FPR|FNR|BER|Precision|Recall|F1|95% FPR|95% FNR|p50/95/99 µs|
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
|A|5000|0|30000|50000|0|0.0|0.909091|0.454545|1.0|0.090909|0.166667|[0.0, 0.000128]|[0.90666, 0.911465]|0.241/0.291/0.381|
|B|11647|0|30000|43353|0|0.0|0.788236|0.394118|1.0|0.211764|0.349513|[0.0, 0.000128]|[0.784802, 0.791631]|0.32/0.39/0.5|
|C|26647|0|30000|28353|0|0.0|0.515509|0.257754|1.0|0.484491|0.652737|[0.0, 0.000128]|[0.511331, 0.519685]|0.451/0.521/0.671|
|D|40000|0|30000|15000|15000|0.0|0.272727|0.136363|1.0|0.727273|0.842105|[0.0, 0.000128]|[0.269021, 0.276465]|0.681/0.912/1.172|
|E|45000|0|30000|10000|15000|0.0|0.181818|0.090909|1.0|0.818182|0.9|[0.0, 0.000128]|[0.178617, 0.185064]|0.671/0.981/1.202|
|F|55000|0|30000|0|15000|0.0|0.0|0.0|1.0|1.0|1.0|[0.0, 0.000128]|[-0.0, 7e-05]|0.691/0.992/1.192|
|-extra|35000|0|30000|20000|15000|0.0|0.363636|0.181818|1.0|0.636364|0.777778|[0.0, 0.000128]|[0.359626, 0.367666]|0.731/0.871/1.082|
|-meta|31647|0|30000|23353|0|0.0|0.4246|0.2123|1.0|0.5754|0.730481|[0.0, 0.000128]|[0.420474, 0.428736]|0.541/0.611/0.781|
|-adapt|41647|0|30000|13353|15000|0.0|0.242782|0.121391|1.0|0.757218|0.861837|[0.0, 0.000128]|[0.239216, 0.246383]|0.651/0.782/0.991|
|-AI|45000|0|30000|10000|15000|0.0|0.181818|0.090909|1.0|0.818182|0.9|[0.0, 0.000128]|[0.178617, 0.185064]|0.641/0.921/1.082|
|-cycle|40000|0|30000|15000|15000|0.0|0.272727|0.136363|1.0|0.727273|0.842105|[0.0, 0.000128]|[0.269021, 0.276465]|0.651/0.832/1.002|

### 500000 rekordów • ziarno 5075

CPU obserwatora 9.615 s, szczyt RSS 70924 KiB, proces z I/O 10.450 s. Poza macierzą 75000 rekordów.

|Wariant|TP|FP|TN|FN|Abstencje|FPR|FNR|BER|Precision|Recall|F1|95% FPR|95% FNR|p50/95/99 µs|
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
|A|25000|0|150000|250000|0|0.0|0.909091|0.454545|1.0|0.090909|0.166667|[0.0, 2.6e-05]|[0.908011, 0.91016]|0.23/0.271/0.351|
|B|57878|0|150000|217122|0|0.0|0.789535|0.394767|1.0|0.210465|0.347743|[0.0, 2.6e-05]|[0.788007, 0.791054]|0.311/0.37/0.471|
|C|132878|0|150000|142122|0|0.0|0.516807|0.258404|1.0|0.483193|0.651558|[0.0, 2.6e-05]|[0.514939, 0.518675]|0.46/0.521/0.651|
|D|217748|29633|120367|57252|75000|0.197553|0.208189|0.202871|0.880213|0.791811|0.833675|[0.195546, 0.199576]|[0.206676, 0.209711]|0.671/0.901/1.101|
|E|236873|29633|120367|38127|75000|0.197553|0.138644|0.168098|0.888809|0.861356|0.874867|[0.195546, 0.199576]|[0.137357, 0.13994]|0.671/0.972/1.082|
|F|275000|29633|120367|0|75000|0.197553|0.0|0.098777|0.902726|1.0|0.948876|[0.195546, 0.199576]|[-0.0, 1.4e-05]|0.691/0.982/1.091|
|-extra|198744|29633|120367|76256|75000|0.197553|0.277295|0.237424|0.870245|0.722705|0.789643|[0.195546, 0.199576]|[0.275624, 0.278971]|0.701/0.871/1.022|
|-meta|157878|0|150000|117122|0|0.0|0.425898|0.212949|1.0|0.574102|0.729434|[0.0, 2.6e-05]|[0.424051, 0.427747]|0.54/0.611/0.761|
|-adapt|207878|0|150000|67122|75000|0.0|0.24408|0.12204|1.0|0.75592|0.860996|[0.0, 2.6e-05]|[0.242478, 0.245689]|0.651/0.791/0.911|
|-AI|236873|29633|120367|38127|75000|0.197553|0.138644|0.168098|0.888809|0.861356|0.874867|[0.195546, 0.199576]|[0.137357, 0.13994]|0.631/0.892/0.972|
|-cycle|217748|29633|120367|57252|75000|0.197553|0.208189|0.202871|0.880213|0.791811|0.833675|[0.195546, 0.199576]|[0.206676, 0.209711]|0.651/0.831/0.901|


## Co zmieniło wynik?

Przy 100 000 rekordów pominięcie dodatkowych dowodów, metakontroli, adaptacji i cyklu zmieniło odpowiednio 10 000, 28 353, 3353 i 5000 wyników E. Dla dryfu było to 38 129, 183 628, 58 628 i 19 125 na 500 000. Żadna z tych redukcji nie spełnia limitu 1% w obu zbiorach. Porównanie obejmuje także zmianę na brak oceny. Wyłączenie adaptacji w dryfie obniżyło BER z 16,81% do 12,20%. Dalszy test wymaga nowych rodzin opóźnień i niezależnej historii.

Pomiar pary z rzeczywistymi modelami objął jeden pakiet 20 okien na model. Dwa przypadki wymagające sztucznych głosów i trzy bez etykiety wyłączono. E uzyskał TP 9, TN 6, FP 0, FN 0. F uzyskał TP 9, TN 4, FP 2, FN 0. Bielik zwrócił same zera w 1,224 s przy 2502 tokenach, GPT-OSS osiem jedynek w 4,117 s przy 2533 tokenach. Przedział Wilsona dla FPR F wynosi około 9,7–70,0%. Dla FNR obu wariantów około 0–29,9%. Kolejność w pakiecie może wpływać na wynik.

Brak oceny czasu obsługi operatora i spraw na godzinę pełnego pokrycia. Brak dowodu osiągnięcia celu 300 s w pracy ciągłej. Wymagane dalsze badanie na niezależnie oznaczonych operacjach z naturalnym udziałem błędów. Wykrywanie różnicy na skonstruowanym przykładzie nie uprawnia do uogólnienia na inne aplikacje.
