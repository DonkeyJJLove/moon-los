# Ewolucja • wersja 10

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
Zatrzymaj WWW kończy nasłuch do ręcznego wznowienia lub kolejnego startu UI.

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
