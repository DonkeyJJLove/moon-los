# Praca nad MOON ŁOŚ

Zacznij od [architektury i mapy kodu](agents/README.md). Dla każdej zmiany opisz problem operatora, źródło danych, identyfikator obiektu, możliwy błąd oraz test odtwarzający problem.

* Zachowaj jeden formularz Tray i jedną ikonę. Wybór wiersza pokazuje dane. Zapis decyzji lub zmiana ustawień wymagają osobnej akcji.
* Nie utożsamiaj pustego poprawnego odczytu z luką. Brak danych nie dowodzi incydentu ani bezpieczeństwa. Zgodność modeli z regułą mierzy zgodność klasyfikacji.
* Do repozytorium trafiają kod, dokumentacja i syntetyczne przykłady. Zostaw na komputerze operatora bazy, dzienniki, notatki, identyfikatory hosta i lokalne kompilacje.
* Uruchom `python -B -m unittest discover`. Na Windows sprawdź `build.ps1`, zgodność przypiętych plików i wynik `MOON-LOS.exe --check` w katalogu aplikacji. Odnotuj pominięte scenariusze i stan działającego procesu.
* Nie przerywaj pomiaru ani pracy nad otwartym szkicem przy aktualizacji. Nie zmieniaj uprawnień systemowych w ramach naprawy widoku.

## Wydanie 16 DEV

Buduj pakiet w czystym katalogu. Zachowaj podkatalog engine16, jego sumy oraz wspólny katalog danych aplikacji. Zmiana numeru sekcji wymaga sprawdzenia powrotu do karty, filtrów i szkicu. Rozróżniaj okno, sygnał, klucz sprawy i zapis operatora. Testuj brak ID, brak wersji zasad, wartości logiczne i niepełny wzorzec. Metodę R1 i jej ograniczenia opisuje [mapa agentów](agents/README.md#hunter).

Dla R1 testuj kontrprzykład z luką niezależnego kanału i zmianą badanego
kanału. Epizod nie jest nową sprawą. Nie wstawiaj wersji do historii bez
konkretnego dowodu. Build manifest i aktywacja to różne dokumenty.

Testuj dokładność skróconego zasiewania historii par wobec pełnego odtworzenia. Nie skracaj zamrożonej podstawy bez dowodu synchronizacji. Grupowanie relacji nie zmienia kluczy spraw. Nie zamykaj aplikacji z niezapisanymi szkicami spraw.

Weryfikuj widoczny tytuł formularza i numer wersji pliku w teście Windows --check. Numer interfejsu i wersja diagnostyki mają pochodzić z ReleaseInfo, a nie z kopiowanego literału.

## Kontrakt rozwojowy 16.0.5 DEV

- W próbie ciągłej health10 otrzymuje progress=None. Widok ma wyświetlić tryb ciągły, bez procentu, razem z oknami, przerwami i szacowaną stratą. Nie zmieniaj kadencji ani danych próby.
- Każdy moduł silnika rozpoznaje engine16.0.5. Zaktualizuj Pins3.cs oraz przypięcia health10.py w Care.cs, alarm12.py w Alert.cs i observe5.py w Studio.cs.
- Utrzymaj osobne katalogi engine16, engine16.0.3, engine16.0.4 i engine16.0.5. Migracja i rollback zachowują poprzednie silniki, wspólne dane oraz komplet logów; sprawdź każdy kierunek przejścia.
- Uruchom test_evolution, test_upgrade16, pełne unittest discover, build.ps1 z zachowaniem zainstalowanego czytnika, check_package.py i odizolowane MOON-LOS.exe --check.
- R21 jest osobnym, prerejestrowanym eksperymentem z publicznego protokołu writeups. Nie łącz jego replay z P16-B ani nie zmieniaj aktywnej kadencji, uprawnień, dzienników czy konfiguracji MOON. Zachowuj wyniki ujemne i nie deklaruj przewagi przed spełnieniem bramek.

## Interfejs 15.1

WebObservation.cs udostępnia osobny ręczny start i kończy pracę
w Dispose. Jeden klient na raz, limit nagłówka 4096 bajtów, licznik połączeń
przed odczytem. Journal.Log zapisuje wyniki do rotowanego dziennika.
Nie łącz próbek WWW z czterema kanałami próby. Sprawdź WebObservation.Check
dla 200 i 404 oraz oznaczenie w historii. Nie otwieraj interfejsu sieciowego
poza loopback. Nie zapisuj danych klienta.

Coverage.cs wyznacza przodków wyniku. JointPlan sprawdza wszystkie dopuszczalne kombinacje do 16 kandydatów. Dla większej puli wybiera zachłannie pojedyncze źródła lub pary. Wspólny cel ma wartość dopiero po uzyskaniu obu dowodów. Plan uwzględnia limit odczytów i dostępne miejsca. Koszt wymaga pomiaru.
Testuj CoveragePlan.Check, TraceResult i powtórzony czas w TestIntegrated.
Zachowaj limit 24 źródeł, zapisane wyłączenia i rozdzielenie próbki od reguły.
Wersję UI identyfikuje ui_version w manifeście i ui w diagnostyce.

## ARENA WWW 15.2

[Podręcznik eksperymentatora i pomiary](docs/arena.md).
W jednym formularzu działa 18 sekcji. Arena utrzymuje odrębne źródło WWW
dla Alertów, Huntera i Mapy. Nie dodawaj jego wyników do mianownika próby Windows.
Zachowaj przy aktualizacji katalog arena-local i sprawdź sumy arena152 w manifeście.

## Kontrakt rozwojowy 16.0.3 DEV

- Do tabel używaj DetailTable, do kart SheetTabs. Odtwórz ruch nad drugą kolumną, zaznaczenie, przewinięcie i skrócenie listy w CheckTablePainting. Sprawdź nagłówki po zmianie rozmiaru. Zachowaj Tag i wybór operatora.
- Pracuj w jednym formularzu. Zachowaj 18 identyfikatorów Navigation.labels9 i 6 kart Care. Zmieniaj jednocześnie pomoc F1, obsługę klawiatury, testy i [mapę modułów](agents/README.md).
- Uszanuj STOP i oddziel pauzę od braku procesu. Weryfikuj świeżość próbki i raportu oraz tożsamość próby przy każdym zapisie. Własność szkicu wynika z klucza. Numer wiersza nie wystarcza.
- Po zmianie skryptów przelicz Pins3.cs, przypięcia w Alert, Studio i Care oraz manifest kompilacji. Zapisuj SHA kodu wyłącznie dla potwierdzonego pochodzenia. Pozostaw historyczne braki jawne.
- Użyj test_workbench.py, procedury z [architektury](docs/architektura.md#walidacja-w-izolacji) i syntetycznego dist. Pełne wykrywanie testów obejmuje osobny eksperyment, który wymaga izolacji. Testy usług pozostają wyłączone w standardowym --check.
- Nie mieszaj wyników symulatora z pomiarem Windows. Wskazanie w H2 wymaga interpretacji. Nie łącz prognozy stanu kanałów z identyfikacją aktora. Zachowaj oznaczenie DEV do ukończenia niezależnej walidacji.

## Kontrakt rozwojowy 16.0.4 DEV

- Próba ma brak terminu końcowego w config.deadline. Pauzy, wznowienia i konwersja starszego terminu zapisują zdarzenia w trial_events; nie uzupełniaj przerw.
- report.json.end jest null dla próby ciągłej. Zachowaj zgodność health10, alarm12 i narzędzia pilot_document z tą wartością.
- control_signal/1 jest deterministycznym, wyłącznie informacyjnym wyjaśnieniem stanu, dowodów, niepewności i następnego kroku. Nie przypisuje aktora ani przyczyny, nie daje uprawnień i nie wykonuje napraw.
- Zachowaj stały interwał 60 s; nie opisuj go jako adaptacyjnej selekcji. R20 pozostaje badaniem oddzielnym od aktywnego monitora.
- Uruchom test_continuous.py, pełne unittest discover, build.ps1 i odizolowane MOON-LOS.exe --check. Sprawdź manifest, Pins3.cs, wersję widoczną, puste poprawne zero, lukę, pauzę, wznowienie i brak backfill.

## Warunki kontroli 16.0.3 DEV

Przed zmianą przypnij źródło i uruchom test_qualification.py. Zmieniaj regułę potwierdzenia danych jednocześnie w Live, evidence, observe5, health10, Logic i Coverage. Po zmianie spraw sprawdź starszy wpis, konflikt, pomyłkę próby, utratę potwierdzenia po przeniesieniu i powrót do szkicu w CheckCases. Stosuj [protokół](docs/walidacja.md). Zachowaj osobne wersje eksperymentu, czytnika oraz projekcji historycznej.


## Odbiór zmian

Włącz test_release16.py do regresji. Przetestuj awarię po zapisie, szkic bez tekstu, wczytanie wzorca w innej próbie, konflikt identyfikatora partii i brak całej grupy dowodów. Testy mają działać w prywatnym katalogu. Zmiana trybu czytnika wymaga zgodności przypięcia i osobnego sprawdzenia pakietu. Eksperymenty i zasady odrzucenia wyniku opisują [semantyka](docs/semantyka.md) i [walidacja](docs/walidacja.md).

Przy zmianach analizy utrzymaj WindowAnalysis/1 i rozdzielenie pierwotnego wyniku, późniejszej obserwacji i wariantu w pamięci. Sprawdź przejścia z Alertów i Huntera, także przy dwóch podstawach i odrębnych sprawach dla jednego okna. Kontroluj przypięcia modułów, schematu i obu ścieżek silnika. Uruchom test_window_analysis, test_hypotheses_v2, test_layers i test_upgrade16. Procedura aktualizacji w miejscu znajduje się w docs/pilot.md.


## Kontrakt rozwojowy 16.0.6 DEV
- Faktoryzacja S2-G musi zachować każdy klucz grupy, kolejność remisu, wartości prognoz, listy wsparcia i limity. Testuj niezależną referencję 16.0.5 na nowych syntetycznych profilach.
- Zachowaj wszystkie engine16.0.2–16.0.6 (16.0.2 używa engine16), przepływ aktualizacji i rollback oraz przypięcia pięciu zmienionych skryptów i semantics.py, bez zmian logów i modeli.
- Termin „klasyfikator semantyczny” oznacza obliczeniową strukturę relacji, nie automatyczną atrybucję AI. D26/D27 dotyczą modelu rejestru, wymagają osobnego adaptera semantycznego dla Windows.
- Roadmap i warunki falsyfikacji: research/r21/ROADMAP-16.0.6.md. Nie utożsamiaj wydania DEV z kwalifikacją R21. Sprawdź build Windows/--check, nie aktywuj w trakcie pracy operatora.

## Kontrakt rozwojowy 16.0.7 DEV — R21

Przeczytaj [architekturę dowodową](docs/r21-architecture.md) i [kwalifikację](R21-RELEASE-16.0.7-DEV.md). Nie utożsamiaj LIVE/NONLIVE/HOLD z ALLOW/HOLD bramki notatek. Nie omijaj integralności, kompletności, generacji, wiązania konsumpcji i czasu. Nie ustawiaj integrity_verified=True na podstawie deklaracji modelu. Domyślne źródło pozostaje HOLD; klucz i generacja muszą pochodzić z zaufanej integracji. Nie zmieniaj kadencji 60 s ani uprawnień. Zachowaj engine16.0.7 i starsze silniki, 18 sekcji i 6 kart. Publikuj migawki GUI wyłącznie na wątku właściciela kontrolki, odrzucaj stare żądania. Uruchom pełną regresję, dedykowane testy R21, build, check_package i izolowany --check. Nie instaluj syntetycznej historii. Nie deklaruj kwalifikacji produkcyjnej bez niezależnej próby.

## Kontrakt 16.0.9 DEV — R27
Zachowaj R21/R22, 18 sekcji, 6 kart, STOP, kadencję i historię. TOP-2 dotyczy tylko zdefiniowanego celu i szerokości 1–2; nowe generacje unieważniają ramki, cache ma limit, brak uwierzytelnionego źródła jest HOLD. Nie utożsamiaj rankingu z atrybucją. Uruchom test_reconstruction27 i pełną regresję oraz build/check_package/izolowany --check Windows.

## Język dokumentacji projektu
Materiały opisowe, karty wydań, wyniki i kierunki badań publikuj po polsku.
Zachowuj oryginalne identyfikatory kodu, kontraktów, statusów i surowych danych.
Nie twórz dodatkowej angielskiej wersji dokumentacji bez wyraźnego polecenia.

## Rekurencyjny proces badawczy R27

Przed nowym eksperymentem odczytaj [plan R27](research/r27/PROGRAM.md),
[protokół agentów](research/r27/PROTOKOL-AGENTOW.md),
[stan](research/r27/STAN.md) i [porządek maszynowy](research/r27/porzadek.toml).
Przypnij rewizję, ustal hipotezę, niezależny wzorzec i budżet, zapisz także
wyniki ujemne. Preferuj deterministyczny test i modele lokalne na MOON;
silniejszy model tylko przy uzasadnionej potrzebie. Odpowiedź modelu nie
nadaje uprawnień, a brak modelu nie uruchamia SaaS. Uruchom
`python -B -m unittest -v test_reconstruction27 test_r27_laboratorium`
i pełną regresję; modelowe próby są jawnie włączane, poza domyślnym CI.
Nie naruszaj pracy operatora. Nie ogłaszaj zakończenia etapu na podstawie
pojedynczej próby ani liczby iteracji.

## 16.0.10 DEV — K2
Zachowaj odrębność domyślnego K2 i porównawczego research/r27/kernel_1609.py. Weryfikuj test_r27_k2, test_r27_008, test_upgrade16 i pełny kontrakt R27 powyżej. [Procedura wydania](R27-RELEASE-16.0.10-DEV.md).


## Kontrakt 16.0.12 DEV FIX
Zachowaj osobną kartę Dochodzenie autonomiczne i rozdzielenie raportu od historycznych Hipotez AI. Odczyt 60/300/900 s jest tylko do odczytu, ma limit 512 wpisów na kanał i 110 s dla backendu. Relacje wymagają zgodności tożsamości, typu skutku i czasu obserwacyjnego; tekst modelu nie jest ustaleniem. Brak, konflikt, zniknięcie rekordu, przekroczenie budżetu lub rozbieżność modeli powodują HOLD. Testuj pełną regresję, rzeczywistą ścieżkę GUI, poprawność pakietu oraz hotfix i rollback tej samej wersji. Nie publikuj surowych rekordów Windows ani prywatnego śladu fix-trace.

## Kontrakt 16.0.13 DEV — R27.010-K5C

Zobacz [checkpoint](research/r27/evidence/R27.010-K5C-CHECKPOINT.md). Nie zmieniaj WindowAnalysis/1, tożsamości migawki i granic budżetu przy pracy nad rendererem. Sprawdź trzy osobne liczniki relacji, błędy referencji, niejednoznaczny 7040, nierozliczony Security oraz pierwotne quality=ok/denied. Weryfikuj `test_k5c_synthesis`, `test_k5b_gap_report`, `test_k5a_report`, `test_k4_bits_artifact`. Dokumentacja, build i aktywacja to osobne wyniki; nie deklaruj kwalifikacji R21 na podstawie syntetyki. Nie publikuj surowych danych operacyjnych.
