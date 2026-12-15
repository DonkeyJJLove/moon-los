# MOON ŁOŚ
Łowca Odchyleń Systemowych • Windows • wydanie 12

Jedna aplikacja z ikoną w zasobniku obsługuje obserwację Windows, porównanie dwóch lokalnych modeli, analizę zdarzeń, edycję reguł i diagnostykę. Wszystkie sekcje mają wspólną nawigację. Drugie uruchomienie przywołuje istniejące okno.

[Podręcznik operatora](PODRECZNIK.txt) opisuje 17 sekcji, progi, znaczenie wyników i działanie sesji Security. Skróty klawiaturowe to Ctrl+1 dla pulpitu, Ctrl+2 dla alertów, Ctrl+3 dla mapy, F8 dla diagnostyki i F1 dla pomocy.

## Budowanie

Wymagany jest Windows x64 z Windows PowerShell, kompilatorem C# .NET Framework 4.x i Pythonem 3.12 w profilu użytkownika pod `%LOCALAPPDATA%\Programs\Python\Python312`. Polecenia uruchom z katalogu repozytorium.

```powershell
python -B -m unittest discover
.\build.ps1
.\dist\MOON-LOS.exe
```

Skrypt tworzy katalog dist. Uruchamiaj go w katalogu z prawem zapisu. Zachowaj razem pliki aplikacji i jej zasoby. Do uruchamiania całego interfejsu używaj tylko MOON-LOS.exe. Pierwsze otwarcie rozpoczyna lokalną próbę na 72 godziny. Po wznowieniu obowiązuje pierwotny termin. Do pracy z istniejącą próbą zachowaj katalogi runs, diagnostics oraz model-local w katalogu instalacji.

Opcjonalny czytnik SecurityCounts.exe jest składnikiem technicznym do odczytu liczników Security z UAC. Nie ma własnego interfejsu, skrótu ani usługi. Administrator może zainstalować zbudowany plik w `C:\Program Files\MOON-LOS\`. Program sprawdza jego SHA-256 przed użyciem. Przy aktualizacji z wcześniej zweryfikowanym czytnikiem parametr -InstalledReaderHash pozwala zachować przypisany skrót. W takim przypadku użyj istniejącego czytnika zgodnego z podanym skrótem. Decyzję o włączeniu odczytu podejmuje operator w interfejsie.

## Odczyty i oceny

Cztery podstawowe kanały dostarczają grupy identyfikatorów i poziomów zdarzeń. Dodatkowe źródła mają niezależne tempo. Lokalne API zgodne z formatem OpenAI wymaga działających modeli Bielik na porcie 18772 i GPT-OSS na porcie 8772. Oczekiwane identyfikatory definiuje scope3.py. Modele otrzymują porównania liczbowe i metadane. Brak odpowiedzi pozostaje widoczny.

Reguły trójwartościowe rozróżniają spełnienie warunku, naruszenie i brak danych. Analiza historyczna nie przepisuje decyzji. ALLOW i HOLD regulują wyłącznie wpisy w rejestrze aplikacji. Zbieżność anomalii nie rozstrzyga o tożsamości sprawcy, wykorzystaniu AI ani nieznanej podatności.

## Struktura i regresja

- Los.cs i Navigation.cs odpowiadają za jedyne okno, cykl życia i menu. Pozostałe moduły interfejsu korzystają z paneli i kontrolek osadzonych w tym oknie.
- monitor3.py i events.ps1 prowadzą pomiar. gate3.py i scope3.py obsługują wpisy, wersje reguł i symulacje. advice3.py przygotowuje zalecenia.
- Logic.cs, Map.cs i observe5.py obsługują modelowanie. alarm12.py i health10.py analizują zapisaną historię.
- Testy Pythona korzystają z lokalnych danych syntetycznych. Na Windows po zapisaniu co najmniej jednego okna można użyć `Start-Process .\dist\MOON-LOS.exe -ArgumentList '--check' -Wait -PassThru`. Kod wyjścia 0 potwierdza test techniczny. Test sprawdza między innymi liczbę okien podczas przejść, 17 sekcji, pięć zakładek diagnostyki i przypięte sumy kontrolne.
- Pliki źródłowe są przechowywane z zakończeniami LF. Przy modyfikacji obserwatorów sprawdź i uaktualnij odpowiednie sumy w Pins3.cs, Alert.cs, Studio.cs i Care.cs przed wydaniem.

Repozytorium zawiera kod, ikonę, testy i dokumentację. Dane operacyjne, lokalne modele, wyniki z hosta, kopie baz i ustawienia pozostają poza repozytorium.

## Odczyt Security

Wybierz „Security (UAC) • włącz / wyłącz” i potwierdź SecurityCounts.exe w Windows na tym samym koncie. Zgoda na liczniki obowiązuje do wyłączenia przyciskiem, zakończenia procesu monitora albo upływu 72 h. Po ponownym otwarciu aplikacja próbuje połączyć się z działającym czytnikiem. Po restarcie monitora włącz liczniki ponownie. Nie zmieniamy uprawnień konta.

Gotowość czytnika potwierdza połączenie. W „Kanały 72 h” wybierz Security i sprawdź trzy kolejne pełne okna. Zero zdarzeń przy pełnym odczycie jest prawidłowe. Brak danych oznacza lukę obserwacji. Gdy Windows ogranicza dostęp do treści zdarzeń, aplikacja pokazuje zapisane liczniki i grupy z ostatniego pomiaru, o ile są dostępne. Do treści służy Podgląd Windows (UAC).

## Wydanie 10

F8 → Ewolucja porównuje sześć okresów i dwa modele. [Metoda i ograniczenia](EVOLUTION.md). Narzędzie działa wewnątrz jednego okna. Stan eksperymentu pozostaje lokalny.

## Wydanie 11

Alerty mają wbudowaną kartę analizy, danych i historii operatora. Klucz sprawy uwzględnia próbę, numer okna, czas UTC i rodzaj sygnału. Każdy zapis tworzy oddzielny plik lokalny. Test Windows --check sprawdza również szkic, dwa wpisy i rozdzielenie dwóch wskazań dla jednego okna w tymczasowym katalogu. Zobacz PODRECZNIK.txt.

## Wydanie 12

Alerty obsługują filtrowanie po stanie sprawy, grupie, numerze okna (#) oraz fragmencie danych. Dla luk karta pokazuje późniejsze potwierdzenie ciągłości. [Metoda sprawdzania ciągłości](EVOLUTION.md). Lokalny dziennik spraw pozostaje zgodny z wydaniem 11.
