# Ewolucja · MOON ŁOŚ

## 16.0.13 DEV · R27.010-K5C (28.12.2026)

- Konsolidacja I1/I2/K2–K5C: raport alarmu zawiera ustalenia jednostkowe, lokalne potwierdzenie tożsamości, kandydatów i odrębną bramkę L2; modele proponują testy, nie decydują o reakcji.
- K5A/K5B/K5C rozdzielają zakres odniesienia, odczyt kursora, pierwotny pomiar i późniejszą rekonstrukcję; nie łączą JobId i transferId bez dowodu.
- Walidacja kodu: 737 Windows (720 PASS, 17 SKIP), 35/35 celowanych, CI 4/4. Pełne granice i błędy testów: [checkpoint](research/r27/evidence/R27.010-K5C-CHECKPOINT.md). Nie jest to kwalifikacja R21.

## 16.0.6 DEV · dokładna faktoryzacja klasyfikatora semantycznego

- Integracja zweryfikowanego wariantu S2-G. Identyczność wyjść i reguł wyboru, oszczędność obliczeń komponentu, bez zmian danych wejściowych.
- Osobny silnik engine16.0.6, kontrolowane przejścia dla 16.0.2–16.0.6 i przypięte skrypty.
- Program D28–D31: [roadmap](research/r21/ROADMAP-16.0.6.md). R21 niezaliczony; wersja rozwojowa opublikowana niezależnie od bramki, zgodnie z decyzją autora.

## 16.0.5 DEV · diagnostyka bezterminowej próby

- `health10.evolution` celowo zwraca `progress=None` dla trybu ciągłego. `progress_line` rozdziela opis ciągły od procentu próby z terminem; brak procentu nie przerywa raportu.
- Przypięcia źródła są spójne między Pins3.cs, Care.cs, Alert.cs i Studio.cs. Nowy engine16.0.5 pozostaje odrębny od engine16.0.4; testy migracji sprawdzają bezpieczny powrót i zachowanie danych.
- Testy 16.0.5 potwierdziły 271/271 przypadków syntetycznych. Nie mierzą skuteczności wykrywania ukrytej AI ani zrozumiałości przez operatora.
- [Protokół R21](https://github.com/DonkeyJJLove/writeups/blob/master/badania/predictive-observability/R21-protokol.md) bada, czy oszczędzony budżet poprawia rozstrzyganie po przeznaczeniu go na niezależne dowody. R21 nie został jeszcze wykonany.

## 16.0.3 DEV · od alertu do podstawy

- Podgląd i rozwinięta analiza działają w Oknach obserwacji. Jedno okno może mieć kilka spraw. Jedna sprawa może wynikać z kilku reguł. Powrót zachowuje szkic przy jego kluczu.
- WindowAnalysis/1 rozdziela dane próbki, odtworzenie detektora, nowe obliczenia oraz późniejsze potwierdzenie powrotu źródła. Widok relacji pokazuje wejścia, skutki dla obliczeń i braki pomiarów L1–L7. Symulacja działa w pamięci.
- Porównanie hipotez jest dobrowolne i wymaga zatrzymanego archiwum. Bez aktualnego pomiaru korzyści nie przypisujemy go modelom.
- Warstwa diagnostyczna filtruje dodatkowe odczyty według próby. Bez zmian schematu historii, ról modeli i progów monitora. Aktualizacja w miejscu zachowuje kod potrzebny poprzedniej sesji.

## 16.0.2 DEV · odświeżanie tabel i nawigacja

- Komórka rysuje tło i tekst razem. Najechanie myszą nie kasuje wartości sąsiedniej kolumny. Po usunięciu wierszy tabela dopasowuje nagłówek po zakończeniu przewijania.
- Ostatnia kolumna zagospodarowuje szerokość okna. ARENA WWW korzysta ze wspólnego widoku kart. Przy mniejszej szerokości podpisy przechodzą do kolejnego rzędu.
- Usunęliśmy ekran fikcyjnego alarmu i powiązane przyciski. Pozostało 18 sekcji. Historia spraw, badanie zależności i reguły monitorowania działają jak w 16.0.1.
- W czasie wymiany samego interfejsu monitor może nadal raportować własną wcześniejszą wersję. Nie przypisuj jego dotychczasowych próbek nowemu wydaniu.

## Wariant 16.0.1 DEV

- Wpis w toku ma osobny stan. Błędne typy, niespójny sygnał i sprzeczne odpowiedzi blokują zgodę na wpis. Kontrola U1 dla nowej próby badawczej jest opcjonalna i wymaga oddzielnego pomiaru kosztu.
- Szkic obejmuje zmianę stanu i dowodu także przy pustym tekście. Zatwierdzone porównania Huntera mają historię w granicach jednej próby.
- Zapis partii wymaga potwierdzenia przed przeniesieniem kursora. Powtórzenie nie zwiększa liczby próbek. Plan dla dużej puli przyznaje wartość wspólnego celu dopiero po potwierdzeniu pary.
- Testy odtwarzania rozdzielają brak jednego sygnału, brak rodziny powiązanych danych i brak niezależnej informacji o wykonawcy.

- Alarm i projekcja historii korzystają z jednego odtworzenia. Obejmuje ono wszystkie wcześniejsze dostępne oceny danej próby, do 4320. Przy większej liczbie ocen zgłoś ograniczenie. Nie odcinaj początku po cichu.
- H3 dodaje do porównania prognozę dla każdego kanału. Zachowuje poprzednią prognozę H2 i nie zmienia rejestru spraw, alarmów ani zasad. Dowód pochodzenia i etykieta wykonawcy pozostają osobnym zadaniem.
- Live potwierdza liczbę wierszy i skrót partii po utrwaleniu danych. Stare próbki mają status rekonstrukcji. Pomiary modeli bez czasu pozostawiają przerwę. Gate sprawdza typ i brak wpisu, role, rewizję oraz skrót w transakcji.
- Obsługa spraw rozpoznaje utracone potwierdzenie i konflikt wersji. Przed zamknięciem wymagane jest dołączenie danych wybranego okna.
- W jednym formularzu pozostaje 19 sekcji. Badania prowadź w izolacji zgodnie z [protokołem](docs/walidacja.md).

## Wariant 15.2.1 DEV

Porównuj te same numery okien tej samej próby. Status, liczniki, poziom i ID, sekwencje oraz przypisanie do wersji stanowią osobne poziomy informacji. Wielokrotne użycie odpowiedzi tego samego modelu nie zwiększa liczby niezależnych ocen.

- R1 opisuje obserwacje par. Po odrzuceniu okna nie wolno połączyć sąsiadujących w pamięci, lecz odległych w czasie obserwacji w następstwo.
- H2 generuje kandydatów na relacje w historii. Minimum 20 przyjętych okien, najwyżej 60. Dla pary wymagane jest 10 wcześniejszych okazji i spójna odpowiedź. Przesunięcie o jeden wymaga sąsiednich indeksów. Dla prognozy stanu potrzeba pięciu przejść. Ocena poprzedza dopuszczenie do historii. Wyłączenie spraw z uczenia może powodować błąd selekcji.
- Raportuj skuteczność odtworzenia czterech znaczników aktywności, wynik kontroli samych zer i liczbę przypadków bez prognozy. Weryfikuj dodatkowo wynik przy niezerowej aktywności. Etykieta sprawcy wymaga odrębnego, niezależnego pomiaru.
- Warianty badawcze w validate_replay.py i receipt_trial.py symulują zwykłe operacje, opóźnienie dostarczenia oraz dostępność drugiego potwierdzenia. Porównaj na tym samym ziarnie próbę z niezależnym zanikiem i z parametrem --shared. Mianowniki uwzględniają również abstencje. To test hipotezy o pomiarze, bez automatycznego zastosowania na hoście.

Uruchamiaj kontrole na syntetyce w izolacji. Reprodukcja dwóch wariantów kosztu i dostępności po zakończeniu testów jednostkowych.

```text
python -B validate_replay.py 10000
python -B receipt_trial.py 60000
python -B receipt_trial.py 60000 --shared
```

Kolumny macierzy w kolejności TP, TN, FP, FN, A+ i A−. Wersja G rozdziela czas operacji od czasu dostarczenia. H sprawdza zgodność osobnego, zaszumionego pomiaru tej samej operacji. Druga kopia tego samego stanu nie dostarcza odrębnej prawdy o sprawcy. Wyniki na próbkach znanych projektantowi pozostają rozwojowe.

Kontrola rozróżnialności w audit_validation.py używa 24 sztucznie zrównoważonych grup. Każda zawiera cztery identyczne pomiary i cztery różne etykiety wykonawcy. Tor bez dodatkowych dowodów wstrzymuje atrybucję. Drugi tor po sprawdzeniu skrótu wyniku dopasowuje prywatną referencję do potwierdzonego skutku. To sprawdzian kontraktu. Rozkład etykiet nie pochodzi od użytkowników. Tolerancja dwóch sekund dotyczy tylko danych syntetycznych.

## Historia · wersja 10
Wersja 9 prezentowała ostatnie 20 ocen i historię całości. Przerwy powodują, że 20 obserwacji może obejmować bardzo różny czas. Wersja 10 zachowuje te miary i dodaje zakresy czasowe, podział zgodności według kompletności źródeł i rozkład czasu odpowiedzi. Definicje operatora są w PODRECZNIK.txt.

## Walidacja

Uruchom `python -B -m unittest discover`. Testy syntetyczne obejmują brak danych, zero zdarzeń, pustą historię analityczną, cofnięcie czasu, granicę przedziału, nieprawidłowy typ odpowiedzi, wspólny błąd modeli, percentyle najbliższej rangi i powtórzenie zapisu. Na Windows z historią użyj `MOON-LOS.exe --check`. Test przechodzi przez zakładki i sprawdza liczbę wierszy projekcji. Odczyt źródłowej bazy pracuje w jednej transakcji tylko do odczytu. Nowa tabela w bazie diagnostycznej nie zmienia schematu próby.

## Granice wnioskowania

Do porównania wersji zachowaj numer okna, czas wdrożenia i wersję. Sprawdź zgodność z niezależnym przeliczeniem liczników, błędy interfejsu i koszt diagnostyki na tym samym zbiorze. Brakuje niezależnych etykiet incydentów do estymacji FPR, FNR i BER. Rezultaty laboratoryjne nie zastępują etykiet hosta. Przewaga cyklometru wymaga osobnego porównania na tych samych wejściach. Zmiana wersji prezentacji nie zmienia decydenta, progu ani uprawnień.

## Ciągłość po luce • wydanie 12

Pytanie operatora dotyczy rozróżnienia jednorazowej odpowiedzi od powrotu regularnych pomiarów. Sam ostatni odczyt może być identyczny w obu sytuacjach. Dla każdego kanału oddzielnie zachowujemy pozycję niepełnych okien i liczymy serię późniejszych odczytów. Wymagamy trzech kolejnych numerów z rosnącym czasem, bez odstępu ponad 90 s, błędu, luki ani kolejki. Liczba zdarzeń może wynosić zero. Przy błędnym zegarze seria zaczyna się od nowa.

Wynik stanowi dodatkowy opis historii. Nie zmienia wcześniejszej decyzji, priorytetu, stanu sprawy ani miar trafności modeli. Nie uzupełnia brakujących zdarzeń. Weryfikuj z test7.py oraz testem aplikacji --check. Sprawdź filtr, powrót do szkicu, zapis, ponowne otwarcie i nieudany zapis do niedostępnego katalogu. Zmiany dotyczą diagnostyki, interfejsu i instalacji. Monitor, uprawnienia, modele i zasady wykonania pozostają bez zmian, aby zachować porównywalność bieżącej próby.

## Wydanie 15 — niezależność dowodów i koszt pracy

Kontekst R1 jest osobny dla sześciu par. Niepełny odczyt anuluje tylko pary,
których dotyczy. Przerwa ponad 90 s, nieciągły indeks i brak wzrostu czasu
resetują konteksty. Test zmienia wyłącznie kompletność niezależnego kanału;
wskazanie nie aktualizuje wzorca swojej pary. Epizody są projekcją nad
niezmienionymi kluczami spraw; porównuj surowe wskazania i epizody osobno.

Waliduj te same zakończone okna w wersji 14 i 15, późniejszy okres pozostaw
na walidację, a liczniki i percentyle raportuj z mianownikiem. Nie obniżaj
progów po replayu. Sprawdź UI, koszt projekcji i renderowania oraz możliwość
wycofania zachowując historię i szkice. Manifest kompilacji nie stanowi
dowodu aktywacji; przypisanie wersji projekcji nie ustala wersji monitora.

Werdykt porównania projekcji wymaga identycznego zbioru, jawnego zakresu widoku, rozdzielenia kosztów i liczności pomiarów. Krótki widok nie może zmienić referencji R1. Stan dowodów wersji projekcji nie identyfikuje monitora.

## Obserwacja lokalna w 15.1

Mapa modelu → WWW pokazuje lokalny adres i wyniki od pierwszego połączenia.
GET /health zwraca 200. Błąd HTTP, błąd połączenia lub obsługa od 1 s
dostają oznaczenie do sprawdzenia. Diagnostyka WWW jest odrębna od próby.
W wariancie DEV ten moduł uruchamia się wyłącznie ręcznie. Ponowne otwarcie formularza nie wznawia go.

Mapa modelu → Pokrycie i plan łączy grupy ID i poziomu z regułami osiągalnymi
od wyniku. Plan uwzględnia koszt nowego celu i wolne miejsca. Pokaż źródło
prowadzi do odczytu, Szkic reguły do symulacji. W Porównaniu sprawdź
łańcuch przyczyn aż do źródła i wcześniejszego okna. F1 otwiera spis tematów.

Do domyślnych odczytów dodatkowych dołączają WindowsUpdateClient,
CodeIntegrity, GroupPolicy i dziennik zapory Firewall, o ile istnieją
i mieszczą się w limicie. Zapisane ustawienia mają pierwszeństwo.

## ARENA WWW 15.2

[Podręcznik eksperymentatora i pomiary](docs/arena.md).
W jednym formularzu działa 19 sekcji. Arena utrzymuje odrębne źródło WWW
dla Alertów, Huntera i Mapy. Nie dodawaj jego wyników do mianownika próby Windows.
Zachowaj przy aktualizacji katalog arena-local i sprawdź sumy arena152 w manifeście.

### Potwierdzenie decyzji i kontrola pilota

Wpis wstrzymany dla wartości logicznej lub ułamkowej nie otrzymuje nazwy prawidłowej propozycji. W trybie U1 sprawdzaj tożsamość obu wywołań, kolejność czasów, wynik odtworzenia reguły i zgodność pełnego zapisu na drugim połączeniu. Brak zdarzenia w danym oknie może wynikać z opóźnienia odczytu. [Zadanie z arkuszem](docs/pilot.md) pozwala odnieść znany skutek do przedziału odczytu. Autor operacji pozostaje osobnym pytaniem badawczym.
