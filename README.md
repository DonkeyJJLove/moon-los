![MOON ŁOŚ – łoś w słuchawkach nad księżycowym lasem](docs/moon-los.png)

# MOON ŁOŚ · Łowca Odchyleń Systemowych

**Windows x64 · Wydanie 15.2 · Lokalna obserwacja przez 72 godziny**

Czy w dzienniku Windows rzeczywiście panowała cisza, czy przez kilka minut zabrakło odczytu? ŁOŚ pozwala sprawdzić, co system zarejestrował, kiedy obserwacja się urwała i od którego okna można znów śledzić zdarzenia. W jednym oknie porównasz wskazania reguł i dwóch lokalnych modeli, przejrzysz historię alertu i zapiszesz ustalenia.

[Dla agentów · architektura](agents/README.md) · [Od pierwszego odczytu do zamknięcia sprawy](docs/operator.md) · [Architektura i reguły](docs/architektura.md) · [Podręcznik 19 sekcji](PODRECZNIK.txt) · [Metoda porównania modeli](EVOLUTION.md)

## Co widać w jednym oknie pomiarowym

ŁOŚ grupuje zdarzenia według identyfikatora i poziomu. Cztery podstawowe kanały to **System, Application, Defender i Security**. Źródła dodatkowe pracują we własnym tempie i mają osobne liczniki.

```mermaid
flowchart TD
    W["Dzienniki Windows"] --> O["Okno pomiarowe"]
    O --> K["Kompletność kanałów"]
    O --> P["Priorytet według reguły"]
    O --> M["Oceny Bielika i GPT-OSS"]
    P --> Z["Zgodność ocen"]
    M --> Z
    K --> A["Analiza okna i historii"]
    Z --> A
    A --> S["Karta alertu i wpis operatora"]
```

**Przykład.** Security zwraca zero zdarzeń w pełnym odczycie. Minutę później czytnik nie dostarcza danych. Pierwsze okno można uwzględnić w analizie jako zero. W drugim liczba zdarzeń pozostaje nieznana. Trzy kolejne pełne odczyty pozwalają potwierdzić powrót kanału. Luka pozostaje w historii.

## Od czego zacząć

| Chcę… | Gdzie zajrzeć | Co sprawdzić |
| --- | --- | --- |
| Ocenić jakość danych | Pulpit · Ctrl+1 | Wiek pomiaru i stan każdego kanału |
| Wyjaśnić wskazanie | Alerty · Ctrl+2 | Powód, dane okna, późniejsze odczyty i historię wpisów |
| Prześledzić regułę | Mapa · Ctrl+3 | Który węzeł wskazał naruszenie albo brak danych |
| Porównać modele | F8 → Ewolucja | Zgodność z regułą, kompletność i czas odpowiedzi |
| Zbadać zmianę zachowania | Zero-Day Hunter | Oś czasu, dowody, wspólna karta sprawy |
| Otworzyć pomoc | F1 | Opis sekcji oraz skróty |

## Budowanie

Wymagany jest Windows x64 z Windows PowerShell, kompilatorem C# .NET Framework 4.x i Pythonem 3.12 w profilu użytkownika pod `%LOCALAPPDATA%\Programs\Python\Python312`. Polecenia uruchom z katalogu repozytorium.

```powershell
python -B -m unittest discover
.\build.ps1
.\dist\MOON-LOS.exe
```

Skrypt tworzy katalog dist. Zachowaj podkatalog engine15 ze skryptami i uruchamiaj aplikację z katalogu dist. Uruchamiaj go w katalogu z prawem zapisu. Zachowaj razem pliki aplikacji i jej zasoby. Do uruchamiania całego interfejsu używaj tylko MOON-LOS.exe. Pierwsze otwarcie rozpoczyna lokalną próbę na 72 godziny. Po wznowieniu obowiązuje pierwotny termin. Do pracy z istniejącą próbą zachowaj katalogi runs, diagnostics oraz model-local w katalogu instalacji.

Opcjonalny czytnik SecurityCounts.exe jest składnikiem technicznym do odczytu liczników Security z UAC. Nie ma własnego interfejsu, skrótu ani usługi. Administrator może zainstalować zbudowany plik w `C:\Program Files\MOON-LOS\`. Program sprawdza jego SHA-256 przed użyciem. Przy aktualizacji z wcześniej zweryfikowanym czytnikiem parametr -InstalledReaderHash pozwala zachować przypisany skrót. W takim przypadku użyj istniejącego czytnika zgodnego z podanym skrótem. Decyzję o włączeniu odczytu podejmuje operator w interfejsie.

## Modele lokalne i zakres decyzji

Do porównania modeli przygotuj lokalne API zgodne z formatem OpenAI. [monitor3.py](monitor3.py) określa porty, a [scope3.py](scope3.py) sprawdza identyfikatory.

| Model | Port | Identyfikator |
| --- | --- | --- |
| Bielik | 18772 | `bielik-research-q8` |
| GPT-OSS | 8772 | `gpt-oss-20b-MXFP4.gguf` |

Modele otrzymują porównania liczbowe i metadane. Brak odpowiedzi pozostaje widoczny. Zgodność z regułą mówi, jak często model odtwarza ustalony priorytet. Do oceny skuteczności wykrywania incydentów potrzebne byłyby niezależnie zweryfikowane przypadki.

**ALLOW i HOLD dotyczą wyłącznie wpisów w rejestrze aplikacji.** Zalecenia wymagają oceny operatora. Samo współwystąpienie anomalii nie rozstrzyga o sprawcy, użyciu AI ani wykorzystaniu nieznanej podatności.

## Odczyt Security

Wybierz „Security (UAC) • włącz / wyłącz” i potwierdź SecurityCounts.exe w Windows na tym samym koncie. Zgoda na liczniki obowiązuje do wyłączenia przyciskiem, zakończenia procesu monitora albo upływu 72 h. Po ponownym otwarciu aplikacja próbuje połączyć się z działającym czytnikiem. Po restarcie monitora włącz liczniki ponownie. Nie zmieniamy uprawnień konta.

Gotowość czytnika potwierdza połączenie. W „Kanały 72 h” wybierz Security i sprawdź trzy kolejne pełne okna. Zero zdarzeń przy pełnym odczycie jest prawidłowe. Brak danych oznacza lukę obserwacji. Gdy Windows ogranicza dostęp do treści zdarzeń, aplikacja pokazuje zapisane liczniki i grupy z ostatniego pomiaru, o ile są dostępne. Do treści służy Podgląd Windows (UAC).

## Struktura i regresja

- Los.cs i Navigation.cs odpowiadają za jedyne okno, cykl życia i menu. Pozostałe moduły interfejsu korzystają z paneli i kontrolek osadzonych w tym oknie.
- monitor3.py i events.ps1 prowadzą pomiar. gate3.py i scope3.py obsługują wpisy, wersje reguł i symulacje. advice3.py przygotowuje zalecenia.
- Logic.cs, Map.cs i observe5.py obsługują modelowanie. alarm12.py i health10.py analizują zapisaną historię.
- Testy Pythona korzystają z lokalnych danych syntetycznych. Na Windows po zapisaniu co najmniej jednego okna można użyć `Start-Process .\dist\MOON-LOS.exe -ArgumentList '--check' -Wait -PassThru`. Kod wyjścia 0 potwierdza test techniczny. Test sprawdza między innymi liczbę okien podczas przejść, 19 sekcji, sześć zakładek diagnostyki i przypięte sumy kontrolne.
- Pliki źródłowe są przechowywane z zakończeniami LF. Przy modyfikacji obserwatorów sprawdź i uaktualnij odpowiednie sumy w Pins3.cs, Alert.cs, Studio.cs i Care.cs przed wydaniem.

Repozytorium zawiera kod, ikonę, testy i dokumentację. Dane operacyjne, lokalne modele, wyniki z hosta, kopie baz i ustawienia pozostają poza repozytorium.



## ARENA WWW 15.2

[Podręcznik eksperymentatora i pomiary](docs/arena.md).
W jednym formularzu działa 19 sekcji. Arena utrzymuje odrębne źródło WWW
dla Alertów, Huntera i Mapy. Nie dodawaj jego wyników do mianownika próby Windows.
Zachowaj przy aktualizacji katalog arena-local i sprawdź sumy arena152 w manifeście.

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

## Hunter w wydaniu 15

**Zero-Day Hunter** zestawia wcześniejsze okna z bieżącym pomiarem. Przykład syntetyczny: dwa kanały wcześniej rejestrowały zdarzenia na przemian, a teraz oba są aktywne w tym samym oknie. Łączna liczba zdarzeń może pozostać taka sama. Wybierz pas na osi czasu, porównaj dane i przejdź do istniejącej sprawy. Kanał bez odczytu pozostaje oznaczony jako luka. Współwystępowanie nie dowodzi wspólnej przyczyny.

[Obsługa widoku](docs/operator.md#hunter-w-wydaniu-15) · [Przepływ danych](agents/README.md#hunter) · [Kod widoku](Hunter.cs)

## Historia zmian

### Wydanie 10

F8 → Ewolucja porównuje sześć okresów i dwa modele. [Metoda i ograniczenia](EVOLUTION.md). Narzędzie działa wewnątrz jednego okna. Stan eksperymentu pozostaje lokalny.

### Wydanie 11

Alerty mają wbudowaną kartę analizy, danych i historii operatora. Klucz sprawy uwzględnia próbę, numer okna, czas UTC i rodzaj sygnału. Każdy zapis tworzy oddzielny plik lokalny. Test Windows --check sprawdza również szkic, dwa wpisy i rozdzielenie dwóch wskazań dla jednego okna w tymczasowym katalogu. Zobacz PODRECZNIK.txt.

### Wydanie 12

Alerty obsługują filtrowanie po stanie sprawy, grupie, numerze okna (#) oraz fragmencie danych. Dla luk karta pokazuje późniejsze potwierdzenie ciągłości. [Metoda sprawdzania ciągłości](EVOLUTION.md). Lokalny dziennik spraw pozostaje zgodny z wydaniem 11.

## Dla agentów

[Mapa architektury i kodu](agents/README.md) prowadzi od pomiaru przez decyzję modeli do obsługi sprawy. [Zasady zmian](AGENTS.md) opisują testy i granice działania.

### Wydanie 13

Kliknij wiersz, aby zobaczyć jego dane i dostępne przejścia. W 17 tabelach otwiera się panel szczegółów. Alerty mają własną kartę sprawy. Wszystko pozostaje w jednym oknie.

Wydanie 15 rozdziela bazę R1 dla każdej pary źródeł, grupuje kolejne luki
bez utraty pojedynczych okien, pokazuje pochodzenie wersji diagnostycznej
i zapisuje lokalny manifest kompilacji. Dane aktywnej próby nie są migrowane.
Zobacz [atrybucję wersji](docs/architektura.md#atrybucja-wersji-i-manifest-wydania-15)
oraz [epizody](docs/operator.md#epizody-i-miary-w-wydaniu-15).

Kandydat 15 zachowuje klucze spraw przy grupowaniu powtórzeń relacji oraz rozróżnia stany pochodzenia projekcji. Przed zamknięciem aplikacji zapisz lub wyczyść szkice spraw. Manifest kompilacji obejmuje również zasoby; nie zastępuje manifestu aktywacji.
