![MOON ŁOŚ – łoś w słuchawkach nad księżycowym lasem](docs/moon-los.png)

# MOON ŁOŚ · Łowca Odchyleń Systemowych

**Windows x64 · Kandydat rozwojowy 16.0.13 DEV · Próba ciągła do ręcznej pauzy operatora**

**28 grudnia 2026 · 16.0.13 DEV / R27.010-K5C.** Skonsolidowano raport operatorski K3/K4 z syntezą dowodową K5C. Wejdź w Okna obserwacji → wybierz ukończone okno → Dochodzenie autonomiczne → **Raport operatorski K3/K4**. Pierwsza sekcja „K5C | SYNTEZA DOWODOWA” oddziela fakty, kandydatów deterministycznych, lokalne ustalenia BITS i L2 po bramce. Dwa lokalne modele proponują dalsze sprawdzenia, nie nadają uprawnień. Brak lub konflikt dowodów pozostawia HOLD, bez automatycznej reakcji. [Checkpoint K5C](research/r27/evidence/R27.010-K5C-CHECKPOINT.md) · [Karta wydania](R27-RELEASE-16.0.13-DEV.md). Walidacja kodu: 737 testów Windows (720 PASS, 17 SKIP), 35/35 celowanych, build/package/izolowany --check PASS; [CI #408](https://github.com/DonkeyJJLove/moon-los/actions/runs/52294375308) 4/4. **R21 nadal niezakwalifikowany.**

Historyczna karta I1 wersji 16.0.13 DEV · jawny tryb „Eksperyment I1: kandydaci / Bielik native”. Wymaga wybranej sprawy, podstawy i zgodnej migawki. Odczyty wszystkich trzech okien i gotowość obu modeli poprzedzają wnioskowanie; bez kandydata relacji nie ma zapytań do modeli. Dotychczasowe tryby pozostają domyślne. [Karta wydania](R27-RELEASE-16.0.13-DEV.md).

16.0.12 DEV FIX · Alerty → Analizuj okno → Rozwiń analizę → Dochodzenie autonomiczne. Na żądanie wykonuje odczyt tylko do odczytu w zakresach 60, 300 i 900 sekund, maksymalnie 512 wpisów na kanał. System, Application, Defender, Security, Sysmon i BITS są czytane z uprawnieniami operatora. Wybrane pola trafiają wyłącznie do lokalnych modeli Bielik i GPT-OSS. Silnik wiąże relacje po tożsamości obiektu, kolejności UTC i typie skutku, odrzuca znikające lub sprzeczne rekordy, wymaga zgodności modeli z niezależnym wzorcem i zachowuje HOLD przy brakach. Raport oddziela zweryfikowane relacje od niezweryfikowanej narracji modeli. Analiza nie zmienia spraw ani ustawień Windows i ma twardy budżet 110 sekund.

**[16.0.12 DEV FIX — rekonstrukcja relacji ze śladem dowodowym](R27-RELEASE-16.0.12-FIX.md)**. Trzy rzeczywiste odtworzenia historyczne, zgodność 4/4 relacji BITS z niezależnym odczytem, pełna regresja 477/477 i kontrolowany rollback tej samej wersji.

**[16.0.11 DEV — rekonstrukcja autonomiczna na żądanie](R27-RELEASE-16.0.11-DEV.md)**. W powiększonym oknie alertu wybierz Hipotezy AI → Rekonstrukcja autonomiczna. Dwa lokalne modele, kontrola na historii, K2 dla luk i raport bez zmiany stanu sprawy.

**21 grudnia 2026 · [16.0.10 DEV i K2](R27-RELEASE-16.0.10-DEV.md).** Rekonstrukcja R27 wybiera dwa najlepsze wyniki w trakcie przeglądania kandydatów. W teście 10 000 ramek na MOON czas z walidacją i potwierdzeniem spadł o 28,90%, czas CPU o 32,14%. Wyniki i potwierdzenia pozostały zgodne. Test obejmował rekonstrukcję na dostarczonych danych. Interfejs zachowuje HOLD przy braku źródła. [Pomiary](research/r27/evidence/R27.009-GK.json) · [Ograniczenia i kontrprzykłady](research/r27/evidence/R27.008.md).

**17 grudnia 2026 · 16.0.6 DEV (kod rozwojowy).** Wdrożono bezstratną faktoryzację S2-G: współdzielenie obliczeń między identycznymi profilami przy zachowaniu tożsamości grup, progów, remisów i wyników. Odrębne badania D25–D27 dokumentują nowe klasy dowodów przyczynowych. [Program dalszych badań](research/r21/ROADMAP-16.0.6.md). Nie deklarujemy przełomu R21 ani przewagi całego systemu.


**19 grudnia 2026 · historyczne badanie R21-LIVE (protokół niezależny od integracji 16.0.7).** W izolowanej usłudze HTTP/SQLite z rzeczywistym Bielikiem: 200/200 poprawnych rozstrzygnięć w zaufanym, kompletnym torze dowodowym, 29% fałszywych przypisań AI po usunięciu dowodu faktycznego wykorzystania odpowiedzi, 0% z tym dowodem; 32/32 par interwencyjnych. Adaptacyjny odczyt zmniejszył liczbę zapytań o 24,10% wobec pełnego odczytu. [Metoda, wyniki, ograniczenia i procedura odtworzenia](research/r21/live-causal-2026-12-19/README.md). Nie jest to kwalifikacja R21, identyfikacja AI z dowolnych logów Windows ani przewaga całego systemu nad OpenTelemetry.

**Historyczne 16.0.5 DEV.** Wydanie naprawia diagnostykę próby bez terminu końcowego i utrzymuje odrębny katalog engine16.0.5 wraz z przypięciami; poprzednie silniki pozostają dostępne do odtworzenia historycznych prób. Wyniki R20 ograniczają tezę do oszczędności kosztu planowania; przewaga całego systemu i zrozumiałość operatora nie zostały wykazane.

W pełnej serii Windows przeszło 267 testów Pythona. Zbudowana paczka 16.0.4 przeszła `check_package.py` oraz `MOON-LOS.exe --check` (kod 0) na odizolowanej, syntetycznej próbie. **Otwarte pozostają** odbiór przez operatora, porównanie użyteczności hipotez Bielika i GPT-OSS oraz ciągła próba w rzeczywistej pracy po aktualizacji. [Wyniki i zakres kontroli](docs/walidacja.md#stan-wydania-dev)

**Stan prac.** Wydanie interfejsu do obserwacji lokalnej. Ocena metod badawczych nadal trwa. Sprawdzaj historię spraw i wersje ręcznych porównań według [instrukcji operatora](docs/operator.md). [Warunki kwalifikacji](docs/walidacja.md) obejmują realną próbę trwałości i niezależną ocenę. Deklaracji o wykrywaniu udziału AI nie wolno wyprowadzać z samego ruchu w kanałach.

Czy w dzienniku Windows rzeczywiście panowała cisza, czy przez kilka minut zabrakło odczytu? ŁOŚ pozwala sprawdzić, co system zarejestrował, kiedy obserwacja się urwała i od którego okna można znów śledzić zdarzenia. W jednym oknie porównasz wskazania reguł i dwóch lokalnych modeli, przejrzysz historię alertu i zapiszesz ustalenia.

[Dla agentów · architektura](agents/README.md) · [Od pierwszego odczytu do zamknięcia sprawy](docs/operator.md) · [Architektura i reguły](docs/architektura.md) · [Podręcznik 18 sekcji](PODRECZNIK.txt) · [Metoda porównania modeli](EVOLUTION.md)

[Badanie rozwojowe R21: faktoryzacja kosztu S2-G](research/r21/README.md) — potwierdzona równoważność projekcji w replay; faktoryzacja włączona do 16.0.6 DEV, nie jest kwalifikacją R21.

[Plan badań R22–R25 (historyczny)](research/r21/ROADMAP-16.0.7.md) · [Architektura dowodowa R21](docs/r21-architecture.md)

## Zmiany w 16.0.9 DEV — R27

- Retrospektywny ranking TOP-2: naprawiono remisy kwantyzacji i kolejność wierszy; współdzielenie indeksu środkowej krawędzi w generacji, ograniczony LRU i kontrola ramki dowodowej.
- R27 jest ścieżką doradczą, bez automatycznej akwizycji, domyślnie HOLD. Zachowano R21/R22, operacyjną kadencję, dane i uprawnienia.
- Testy syntetyczne: 1800 zapytań w benchmarku, zero rozbieżności, 9,9% mniej mediany CPU niż poprawiony R27.002 i 8,28× szybciej niż badany pełny wzorzec z cache. Nie jest to przewaga nad całym OpenTelemetry.
- Odbiór techniczny po scaleniu: 361/361 testów na MOON, 32 przypięcia SHA-256, odizolowane sprawdzenie interfejsu z kodem 0; [CI 4/4](https://github.com/DonkeyJJLove/moon-los/actions/runs/50606076038). Aktywacja pozostawała wstrzymana ze względu na trwającą próbę 16.0.8.
- Włączono lokalną poprawkę ARENY potrzebną ARTEX-owi: zgodność nagłówka adresu Docker przy zachowanym nasłuchu lokalnym i ponawianie zapisu przy blokadzie pliku. Zaktualizowano przypięcie GUI oraz kontrolowaną migrację lokalnej 16.0.8.
- [Karta zmiany i gotowość](R27-RELEASE-16.0.9-DEV.md) · [Kontrakt i kierunki badań](research/r27/README.md) · [Wyniki](research/r27/RESULTS.md).
- [Rekurencyjny program badawczy R27](research/r27/PROGRAM.md) · [Protokół systemów agentowych](research/r27/PROTOKOL-AGENTOW.md) · [Stan i następna iteracja](research/r27/STAN.md).

## Zmiany w 16.0.8 DEV — R22

19 grudnia 2026: scalono [PR #3](https://github.com/DonkeyJJLove/moon-los/pull/3), obejmujący 54 commity i 51 plików. Pakiet 16.0.8.0 zainstalowano na MOON po zatrzymaniu pomiaru; zachowano poprzednie silniki, dane i kopię pakietu 16.0.7. Odbiór operatorski i wznowienie pozostają otwarte.

- Pięć modułów R22: wiązanie metamarkerów, QPC i sekwencja sesji, odzyskiwanie SQLite tylko do odczytu, Two-pass i raport doradczy.
- BOUND/RECOVERED/HOLD nie oznaczają atrybucji AI. Brak zaufanego producenta raportu pozostawia HOLD.
- 351 testów Python, 28 plików silnika, 30 przypięć, 270 scenariuszy układu GUI, 18 sekcji i 6 kart; [CI PR #3](https://github.com/DonkeyJJLove/moon-los/actions/runs/50514600284) 4/4.
- W kontrolowanym I06 odzyskano 30 dodatkowych rozstrzygnięć (30 → 60 na 120); syntetyczna mediacja, nie porównanie równych kosztów. Metaadaptacja R22.018/019 nie pokonała Two-pass.
- [Dokumentacja wydania](R22-RELEASE-16.0.8-DEV.md) · [Kwalifikacja R22](research/r22/EXTENDED-QUALIFICATION.md) · [Pakiet](research/r22/I08C-PACKAGE.md) · [GUI](research/r22/I08D-GUI.md).

### Historia scalonych gałęzi

- [PR #2](https://github.com/DonkeyJJLove/moon-los/pull/2): r21/causal-classifier-integration → main, 16.0.7 DEV.
- [PR #3](https://github.com/DonkeyJJLove/moon-los/pull/3): r22/windows-causal-witness → main, 16.0.8 DEV, merge 7509300a9b597f6f0f1b78853f705af506b3abf6.

Historia badań pozostaje w main i w scalonych PR. Usunięcie scalonej gałęzi nie usuwa jej commitów osiągalnych z main.

## Zmiany w 16.0.7 DEV — R21 (historyczne)

Scalono [PR #2](https://github.com/DonkeyJJLove/moon-los/pull/2) do main. Klasyfikator semantyczny R21 rozstrzyga wyłącznie określony epizod na podstawie uwierzytelnionych dowodów pochodzenia, skutku, konsumpcji odpowiedzi i potwierdzeń. LIVE oznacza udokumentowaną konsumpcję w tym epizodzie; NONLIVE oznacza kompletny epizod bez dowodu konsumpcji; HOLD oznacza brak rozstrzygnięcia. Wynik ma charakter doradczy, nie nadaje uprawnień.

- Dziesięć modułów R21: klasyfikacja, integralność, planowanie obserwacji, adapter, raport, dekoder koperty, producent, dziennik SQLite, czytnik i konfiguracja.
- Raport monitora zawiera causal_r21; istniejący panel zaleceń prezentuje wynik historyczny. Bez jawnie skonfigurowanego zaufanego źródła monitor pozostaje HOLD.
- Zachowano 18 sekcji, 6 kart diagnostyki, kadencję 60 s i osobny engine16.0.7. Naprawiono publikację asynchroniczną GUI przez BeginInvoke oraz cykl życia kontekstu testowego.
- [CI #75](https://github.com/DonkeyJJLove/moon-los/actions/runs/50504268039): 337 testów pełnych i 63 dedykowane na każdej z dwóch platform, łącznie 800 wykonań (z powtórzeniami); build Windows, 25 przypięć i izolowany --check z kodem 0. Test usług lokalnych i rzeczywista próba operatora nie są częścią tego wyniku.
- [Dokumentacja wydania i granice zaufania](R21-RELEASE-16.0.7-DEV.md). Historyczna kwalifikacja R21 nie dowodzi uniwersalnej atrybucji AI ani przewagi całego systemu nad OpenTelemetry.

## Zmiany w 16.0.6 DEV

- S2-G: dokładna faktoryzacja obliczeń z zachowaniem tożsamości i wartości projekcji. W historycznym replay 1136 wywołań potwierdzono zero rozbieżności i medianę 54,44% mniej CPU samego klasyfikatora, nie całej aplikacji.
- Zachowane migracje i rollback 16.0.2–16.0.6, osobny engine16.0.6, brak zmian w logach, modelach, uprawnieniach i kadencji.
- [Roadmap D28–D31](research/r21/ROADMAP-16.0.6.md), D25–D27 pozostają badaniami na innych domenach, bez automatycznych decyzji procesu Windows.
- Walidacja: 274/274 testów Windows, czysty build, check_package i izolowany MOON-LOS.exe --check (kod 0). Dodatkowo 273/274 + jeden pominięty w Linux. Pakiet sprawdzony, nie przełączono aktywnej instalacji. [Szczegóły kontroli](docs/walidacja.md#walidacja-1606-dev).

## Zmiany w 16.0.5 DEV

- Raport ciągłej próby pokazuje jawnie brak terminu końcowego zamiast formatować wartość `None` jako procent. Zachowuje liczbę okien, przerwy i szacowaną stratę czasu.
- Zachowano osobny engine16.0.5, sumy kodu oraz zgodność odczytu. Aktualizacja i powrót nie podmieniają dzienników ani baz, a starszy engine16.0.4 pozostaje do wstecznego odczytu.
- Pełny zestaw regresji: 271/271 testów. Wynik kompilacji, kontroli paczki i izolowanego `--check` jest zapisany w [walidacji](docs/walidacja.md).
- Prerejestrowany eksperyment R21 porównuje reinwestycję oszczędzonego budżetu w niezależne dowody. To plan, nie wynik ani kwalifikowana detekcja. [Protokół R21](https://github.com/DonkeyJJLove/writeups/blob/master/badania/predictive-observability/R21-protokol.md).

## Zmiany w 16.0.4 DEV

- Próba nie kończy się po 72 godzinach. Ręczna pauza i wznowienie są zdarzeniami zapisanymi w raporcie.
- Przy wznowieniu starszej próby ograniczony termin jest zmieniany na brak terminu; poprzednia wartość pozostaje w historii migracji. Historia odczytów zostaje zachowana.
- Sygnał operatora wyjaśnia stan kanałów, wskazanie reguły, braki ocen oraz niepewność. Nie przypisuje działania osobie ani AI i nie wykonuje napraw.
- Następny odczyt nadal odbywa się w stałym interwale 60 s. R20 nie steruje jeszcze pozyskiwaniem danych.

## Zmiany w wariancie rozwojowym

**Jak sprawdzić, skąd wziął się alert?** W Alertach lub w Zero-Day Hunter wybierz wskazanie i kliknij **Analizuj okno**. W sekcji Okna obserwacji możesz też wybrać wiersz i rozwinąć szczegóły. Wskaż konkretną podstawę, przejdź do dowodów i sprawdź regułę na poprzednich oknach. Zachowany wynik głosowania dotyczy priorytetu pojedynczej próbki. Osobno zobaczysz, co zmieniło się względem historii. [Instrukcja analizy](docs/operator.md#analiza-okna) · [Aktualizacja i powrót](docs/pilot.md#aktualizacja-w-miejscu).

W 16.0.2 zmieniliśmy sposób rysowania tabel. Tekst pozostaje na miejscu przy ruchu myszy i zmianie zaznaczenia. Ostatnia kolumna wypełnia wolne miejsce w nagłówku. Karty ARENY mieszczą pełne podpisy, także w kilku rzędach. Z pulpitu, Alertów i menu zniknęła demonstracja fikcyjnego alarmu AI. Historia alertów pozostaje dostępna przez **Ctrl+2**.

Jeden formularz zawiera 18 sekcji i 6 kart diagnostyki. Wybierz **Więcej → Wygląd**, aby zmienić motyw lub gęstość. **F1** prowadzi do instrukcji bieżącej sekcji, **Alt+Lewo** wraca. Zasobnik rozdziela otwarcie widoku, analizę, kontrolę pomiaru i wyjście.

- **Ciągłość.** Trzy udane odczyty wymagają kolejnych indeksów i rosnących czasów z odstępem do 90 s. R5 uwzględnia wcześniejsze pomiary poza widokiem. Wyświetlane statystyki dotyczą wyłącznie żądanego zakresu.
- **Pokrycie.** W Mapie sprawdź odrębnie ostatnią próbkę i aktywność wewnątrz przedziału. Obsługa wielu spraw z tego samego okna wymaga wyboru celu.
- **Hipotezy.** Zero-Day Hunter → Zbadaj zależności analizuje już wstrzymaną historię. Próba pozostaje bez zmian. System zestawia prognozę z kontrolą samych zer i pokazuje trafienia przy aktywności. Nie ma potwierdzonego pomiaru wykonawcy czynności.
- **Pauza i wznowienie.** Aplikacja zachowuje STOP, odnotowuje zmianę trybu, pauzę i wznowienie. Próba nie ma automatycznego terminu końcowego. Przerwa pozostaje widoczna; system nie uzupełnia jej wstecz.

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
python -B -m unittest test7 test8 tests test_rows test_guard test_scope test_evolution test_ui test_workbench
.\build.ps1
```

W odrębnym, czystym drzewie testowym całego pakietu użyj `python -B -m unittest discover`. Obejmuje również testy osobnego modułu uruchamiające chwilowy nasłuch lokalny. Raportuj je oddzielnie. W świeżo zbudowanym katalogu bez danych scenariusz `python -B demo_fixture.py` tworzy wyłącznie syntetyczną historię i znacznik pauzy. Zobacz [procedurę testową](docs/architektura.md#walidacja-w-izolacji). Nie instaluj katalogu z próbkami.

Skrypt tworzy katalog dist. Zachowaj podkatalog engine16.0.13 ze skryptami oraz poprzednie wersjonowane silniki i uruchamiaj aplikację z katalogu dist. Uruchamiaj go w katalogu z prawem zapisu. Zachowaj razem pliki aplikacji i jej zasoby. Do uruchamiania całego interfejsu używaj tylko MOON-LOS.exe. Pierwsze uruchomienie rozpoczyna lokalną próbę ciągłą. Działa do jawnej pauzy operatora, zamknięcia procesu lub błędu. Wznowienie zachowuje historię i zapisuje zdarzenie; przerwy nie są uzupełniane wstecz. Security UAC ma osobną, ograniczoną zgodę czytnika. Do pracy z istniejącą próbą zachowaj katalogi runs, diagnostics oraz model-local w katalogu instalacji.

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
- Testy Pythona korzystają z lokalnych danych syntetycznych. Na Windows w oddzielnej kompilacji z historią syntetyczną użyj `Start-Process .\dist\MOON-LOS.exe -ArgumentList '--check' -Wait -PassThru`. Kod wyjścia 0 potwierdza test techniczny. Test sprawdza między innymi liczbę okien podczas przejść, 18 sekcji, sześć zakładek diagnostyki i przypięte sumy kontrolne.
- Pliki źródłowe są przechowywane z zakończeniami LF. Przy modyfikacji obserwatorów sprawdź i uaktualnij odpowiednie sumy w Pins3.cs, Alert.cs, Studio.cs i Care.cs przed wydaniem.

Repozytorium zawiera kod, ikonę, testy i dokumentację. Dane operacyjne, lokalne modele, wyniki z hosta, kopie baz i ustawienia pozostają poza repozytorium.



## Co sprawdzamy w 16.0.3 DEV — zakres historyczny

- Gdy w historii widzisz odmowę, odróżnij ją od poprawnego zera. W Pokryciu sprawdź, które dodatkowe próbki da się przypisać do próby i które zostały utrwalone przed wybranym oknem.
- W Alertach zamknięcie sprawy wymaga powiązania jej danych i opisania weryfikacji. Jeśli zapis nie został potwierdzony, pozostaw szkic i ponów tę samą operację. Powtórzenie nie tworzy drugiego wpisu po utracie potwierdzenia.
- W Hunterze porównaj H2 z H3 na tej samej historii. Oba szacują stan kanałów. Osobną metodę walidacji wykonawcy opisuje [protokół T09](docs/walidacja.md). Ta wersja wymaga dalszych prób w rzeczywistych warunkach.

## ARENA WWW 15.2

[Podręcznik eksperymentatora i pomiary](docs/arena.md).
W jednym formularzu działa 18 sekcji. Arena utrzymuje odrębne źródło WWW
dla Alertów, Huntera i Mapy. Nie dodawaj jego wyników do mianownika próby Windows.
Zachowaj przy aktualizacji katalog arena-local i sprawdź sumy arena152 w manifeście.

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

### Odbiór na nowym stanowisku

Zobacz [pierwsze uruchomienie, ćwiczenie z arkuszem i powrót do poprzedniego wydania](docs/pilot.md). Ćwiczenie jest zewnętrzne. Nie zmienia liczby sekcji, nie dodaje reguły alarmowej ani źródła etykiet w aplikacji.

## R20: wynik badania, bez twierdzenia o integracji

W R20F ograniczona optymalizacja planowania zużyła o 46,87% mniej CPU niż silna referencja przy identycznych śladach i decyzjach na syntetycznym zbiorze kwalifikacyjnym. Nie poprawiła jakości decyzji względem tej referencji i nie została zakwalifikowana do integracji z monitorem Windows. Wskazania pozostają wsparciem operatora; nie stanowią automatycznej naprawy ani dowodu identyfikacji ukrytej AI. [Raport R20 i warunki dalszej próby](https://github.com/DonkeyJJLove/writeups/blob/master/badania/predictive-observability/R20-wyniki-i-koncepcja-kontroli-czlowieka.md).

### R27.010-K3 — kandydat raportu operatorskiego

W istniejącym widoku **Okna obserwacji → Dochodzenie autonomiczne → Raport operatorski K3** wyświetlane są fakty jednostkowe, braki, następne bezpieczne sprawdzenie i doradcze hipotezy lokalnych modeli, również bez strukturalnych krawędzi, jeśli bramka dowodów na to pozwala. Nie jest to kwalifikacja R21 ani nowa wersja wydania. Obserwacja artefaktów K1/K2 pozostaje odrębnym materiałem badawczym.

## K4 — bieżący stan obiektu

Przycisk **Raport operatorski K3/K4** w tym samym formularzu, na zatrzymanej próbie, umożliwia dodatkową obserwację stałej wartości `BITS.Start`, wyłącznie przy jednoznacznym rekordzie System/SCM/7040 z `param4=BITS`. Rejestr i CIM są dwoma interfejsami tego samego Windows; zgodność nie dowodzi historycznego skutku ani niezależnego arbitra. LIMIT 5 s, brak zmiany konfiguracji, HOLD bez automatycznej reakcji. Szczegóły: [K4](research/r27/evidence/R27.010-K4-prereg.md).


### R27.010-K5D-O14 — integralność projekcji badawczej

O14 wiąże syntetyczną sekcję O13 z dokładnym raportem K3, kanonicznym
multizbiorem rekordów O12 i pełną projekcją sesyjną. Zmienione wejście,
koperta, tekst albo replay na innym raporcie pozostają HOLD. Wynik jest
[zweryfikowany tylko w ograniczonym zakresie](research/r27/evidence/R27.010-K5D-O14-CHECKPOINT.md):
7/7 testów O14, 66/66 O4–O14 i 4/4 zadania CI #448. Moduł nie jest podłączony
do aplikacji, nie zmienia wersji 16.0.13.0 i nie kwalifikuje R21. Skrót
integralności nie jest dowodem autentyczności ani świeżości; następny test
ma odrzucić starą, kompletną kopertę za pomocą niezależnego kwitu epoki.


### R27.010-K5D-O15 — syntetyczny kwit świeżości

O15 rozszerza badawcze wiązanie O14 o uwierzytelniony, monotoniczny kwit
epoki i łańcuch poprzedników. Stary, kompletny pakiet jest odrzucany przy
wyższym zaufanym progu; zmiana świadka, klucza, łańcucha lub koperty pozostaje
HOLD. [Checkpoint](research/r27/evidence/R27.010-K5D-O15-CHECKPOINT.md)
dokumentuje 9/9 testów O15, 75/75 O4–O15 i CI #454 4/4. Publiczny klucz
fixture jest wyłącznie symulacją kontraktu, nie rzeczywistym niezależnym
świadkiem. Moduł nie jest podłączony do aplikacji, nie zmienia wersji
16.0.13.0 i nie kwalifikuje R21.
