# Praca nad MOON ŁOŚ

Zacznij od [architektury i mapy kodu](agents/README.md). Dla każdej zmiany opisz problem operatora, źródło danych, identyfikator obiektu, możliwy błąd oraz test odtwarzający problem.

* Zachowaj jeden formularz Tray i jedną ikonę. Wybór wiersza pokazuje dane. Zapis decyzji lub zmiana ustawień wymagają osobnej akcji.
* Nie utożsamiaj pustego poprawnego odczytu z luką. Brak danych nie dowodzi incydentu ani bezpieczeństwa. Zgodność modeli z regułą mierzy zgodność klasyfikacji.
* Do repozytorium trafiają kod, dokumentacja i syntetyczne przykłady. Zostaw na komputerze operatora bazy, dzienniki, notatki, identyfikatory hosta i lokalne kompilacje.
* Uruchom `python -B -m unittest discover`. Na Windows sprawdź `build.ps1`, zgodność przypiętych plików i wynik `MOON-LOS.exe --check` w katalogu aplikacji. Odnotuj pominięte scenariusze i stan działającego procesu.
* Nie przerywaj pomiaru ani pracy nad otwartym szkicem przy aktualizacji. Nie zmieniaj uprawnień systemowych w ramach naprawy widoku.
