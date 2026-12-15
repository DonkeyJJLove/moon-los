# Praca nad MOON ŁOŚ

Zacznij od [architektury i mapy kodu](agents/README.md). Dla każdej zmiany opisz problem operatora, źródło danych, identyfikator obiektu, możliwy błąd oraz test odtwarzający problem.

* Zachowaj jeden formularz Tray i jedną ikonę. Wybór wiersza pokazuje dane. Zapis decyzji lub zmiana ustawień wymagają osobnej akcji.
* Nie utożsamiaj pustego poprawnego odczytu z luką. Brak danych nie dowodzi incydentu ani bezpieczeństwa. Zgodność modeli z regułą mierzy zgodność klasyfikacji.
* Do repozytorium trafiają kod, dokumentacja i syntetyczne przykłady. Zostaw na komputerze operatora bazy, dzienniki, notatki, identyfikatory hosta i lokalne kompilacje.
* Uruchom `python -B -m unittest discover`. Na Windows sprawdź `build.ps1`, zgodność przypiętych plików i wynik `MOON-LOS.exe --check` w katalogu aplikacji. Odnotuj pominięte scenariusze i stan działającego procesu.
* Nie przerywaj pomiaru ani pracy nad otwartym szkicem przy aktualizacji. Nie zmieniaj uprawnień systemowych w ramach naprawy widoku.

## Wydanie 15

Buduj pakiet w czystym katalogu. Zachowaj podkatalog engine15, jego sumy oraz wspólny katalog danych aplikacji. Zmiana numeru sekcji wymaga sprawdzenia powrotu do karty, filtrów i szkicu. Rozróżniaj okno, sygnał, klucz sprawy i zapis operatora. Testuj brak ID, brak wersji zasad, wartości logiczne i niepełny wzorzec. Metodę R1 i jej ograniczenia opisuje [mapa agentów](agents/README.md#hunter).

Dla R1 testuj kontrprzykład z luką niezależnego kanału i zmianą badanego
kanału. Epizod nie jest nową sprawą. Nie wstawiaj wersji do historii bez
konkretnego dowodu. Build manifest i aktywacja to różne dokumenty.

Testuj dokładność skróconego zasiewania historii par wobec pełnego odtworzenia. Nie skracaj zamrożonej podstawy bez dowodu synchronizacji. Grupowanie relacji nie zmienia kluczy spraw. Nie zamykaj aplikacji z niezapisanymi szkicami spraw.

Weryfikuj widoczny tytuł formularza i numer wersji pliku w teście Windows --check. Numer interfejsu i wersja diagnostyki mają pochodzić z ReleaseInfo, a nie z kopiowanego literału.
