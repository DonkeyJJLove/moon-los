# Dla agentów · architektura MOON ŁOŚ

[Projekt](../README.md) · [Zasady zmian](../AGENTS.md) · [Architektura systemu](../docs/architektura.md) · [Obsługa spraw](../docs/operator.md)

## Od pomiaru do sprawy

```mermaid
flowchart TD
  W["Kanały Windows"] --> O["Pomiar i kompletność"]
  O --> C["Okno w lokalnej bazie"]
  C --> B["Bielik"]
  C --> G["GPT-OSS"]
  B --> D["Porównanie z regułą i zakresem"]
  G --> D
  C --> D
  D --> H["HOLD · powód w historii"]
  D --> A["ALLOW · zapis i kontrola odczytu wpisu"]
  C --> S["Analiza okien i sygnałów"]
  S --> T["Tabela i szczegóły"]
  H --> T
  A --> T
  T --> K["Karta sprawy i decyzja operatora"]
```

[monitor3.py](../monitor3.py) zbiera dane, [scope3.py](../scope3.py) tworzy zestawienia, a [alarm12.py](../alarm12.py) analizuje sygnały. Obie ścieżki korzystają z historii. Operator może badać lukę również bez zgodnej pary odpowiedzi.

### Co wolno modelom

W [gate3.py](../gate3.py) dla parzystego indeksu bazy propozycję składa Bielik, a kontrolę wykonuje GPT-OSS. Dla nieparzystego zamieniają się rolami. Interfejs wyświetla indeks powiększony o jeden. Porównuj zapisanych autora i kontrolera, nie wyprowadzaj ról z numeru widocznego w tabeli.

Bramka wiąże skrót danych bieżącego okna z wersją zasad. Kontroluje obie oceny, odniesienie do reguły i dopuszczalny zakres wpisu. HOLD zachowuje przyczynę w historii decyzji. ALLOW dotyczy lokalnej notatki typu review lub summary. Zapis podlega sprawdzeniu w tej samej transakcji. Zgoda na review przy niepełnych danych nie potwierdza stanu ochrony.

### Jak odtworzyć wniosek

Przykład syntetyczny. W oknie 41 kanał jest niedostępny. W oknach 42–44 odczyty są pełne, odstępy wynoszą minutę i licznik zdarzeń jest zerowy. Wniosek o powrocie odczytu zależy od trzech kolejnych pomiarów. Jeżeli w 43 zabraknie danych, potwierdzenie traci podstawę. Sprawa pozostaje do rozpatrzenia w obu wariantach. Przy dodawaniu wskaźnika zachowaj źródło, zakres czasowy, warunek, dowody, braki i przykład obalający wniosek.

## Jak prowadzić operatora

| Wybór | Co identyfikuje wiersz | Dalsza droga |
|---|---|---|
| Ocena lub decyzja | Numer okna | Dane, mapa, dostępna sprawa |
| Grupa zdarzeń | Kanał oraz ID z poziomem | Ostatnie wystąpienie grupy |
| Źródło i adaptacja | Nazwa źródła | Ustawienia po jednoznacznym dopasowaniu |
| Model, okres, niezmiennik | Zakres agregacji | Porównanie ocen lub kanałów |
| Alert | Wybrany sygnał | Karta sprawy, Enter do notatki |

[Navigation.cs](../Navigation.cs) i [Cockpit.cs](../Cockpit.cs) prowadzą między sekcjami formularza Tray. [Inspector.cs](../Inspector.cs) łączy siedem tabel głównych, cztery w Studio i sześć w Care. [Alert.cs](../Alert.cs) utrzymuje odrębną kartę w tym samym formularzu. Panel zachowuje dane z chwili wyboru, więc po odświeżeniu kliknij ponownie, aby sprawdzić najnowsze wartości.

### Dodanie tabeli

1. Ustal stabilny klucz. Po odświeżeniu i sortowaniu sprawdzaj tożsamość obiektu niezależnie od pozycji na liście.
2. Dla Grid w Cockpit użyj unikalnej nazwy. W Studio i Care zachowaj zgodną kolejność Inspectors oraz keys w BindInspector. Dodaj przypadek w Inspect, objaśnienie i przejście. Przy braku jednoznacznego celu pokaż przyczynę.
3. Rozszerz CheckInspector i [test_ui.py](../test_ui.py). Test formularza wywołuje zdarzenia programowo i pomija puste listy. Osobno sprawdź fizyczny klik, strzałki, Enter, Esc, zawężenie okresu i ponowny wybór po odświeżeniu.
4. Sprawdź dwie grupy tego samego kanału, brak powiązanej sprawy i powrót do szkicu operatora. Zaktualizuj [podręcznik](../PODRECZNIK.txt).

## Hunter

[Hunter.cs](../Hunter.cs) obsługuje sekcję 18 o indeksie 17. Wydanie 15 zachowuje numery pozostałych stron. [alarm12.py](../alarm12.py) liczy projekcję na jednym obrazie bazy tylko do odczytu. Reguły Alertów wykorzystują maksymalnie 20 wcześniejszych okien kontekstu. Dla R1 odtwarzany jest także wcześniejszy kontekst par, aby wynik nie zależał od długości widoku. Zastosuj testy test7.py, test_ui.py i formularz CheckHunter.

```mermaid
flowchart TD
  A["Zakończone okna"] --> B["Reguły Alertów"]
  A --> C["R1 · 20 wcześniejszych odczytów pary"]
  C --> D["Nowe współwystąpienie"]
  D --> E{"Jest karta nowego układu w tym oknie?"}
  E -->|Tak| F["Dopisz podstawę do projekcji"]
  E -->|Nie| G["Oddzielna karta relacji"]
  B --> H["Wspólna lista spraw"]
  F --> H
  G --> H
  H --> I["Klucz próby, okna, czasu i typu"]
  I --> J["Historia operatora"]
```

Porównanie dotyczy obecności zdarzeń w kanałach. Każdy z dwóch kanałów musiał być aktywny w oknie odniesienia, ale nigdy oba w tym samym. Testowany pomiar nie należy do wzorca. Luka zeruje wyłącznie konteksty par zawierających niepełny kanał; niezależne pary pozostają dostępne. Wskazanie R1 nie wchodzi do referencji swojej pary. Dowody dla wspólnego kanału i okna mają ten sam identyfikator w obrębie próby. Przerwa ponad 90 sekund, nieciągły indeks i brak wzrostu czasu zerują kontekst. To kontrast z historią, bez trenowania modelu. Ręczny wzorzec odrzuca okna ze wskazaniami. Zatwierdzenie, pauza i cofnięcie dotyczą wyłącznie statystyk porównawczych w pamięci.

Nie wysyłaj zapytań do modeli podczas przeglądania. Dla jawnego porównania obu hipotez w zatrzymanym archiwum przypisz dowodom stabilne identyfikatory wraz z wersją projekcji, przekaż obu modelom identyczny zakres i niezależnie sprawdź każdą listę przez evidence_ids. Dwa identyczne odwołania spoza zbioru są nadal nieważne. Hipoteza wymaga alternatywy, testu obalającego i wskazania braków. Zgodność niczego nie zamyka.

## Zakres zmian i cofanie

- Monitor, scope i diagnostyka wymagają ścisłego typu ocen. Gate już sprawdza liczby całkowite i regułę, więc zachowano jego działanie. Observe oznacza brak rewizji jako brak potwierdzenia. Diagnostyka rozdziela wersje projekcji. Historia próby nie jest migrowana.
- Live zachowuje sterowanie źródłami, Care porównuje koszty na identycznych danych. Mapa, edytor, uprawnienia, czytnik, mitygacje i model danych operatora zachowują dotychczasowe kontrakty. Testy obejmują nawigację, odtworzenie i odmowę zapisu.
- build.ps1 pakuje skrypty w engine16. Starszy proces może dalej czytać swój komplet plików. Przywracaj wyłącznie poprzednią parę EXE i podręcznika z zachowanym silnikiem. Pozostaw runs, diagnostics, model-local i stan pomiaru. Nie cofaj wpisów spraw wraz z kodem.

W wydaniu 15 `pair_context` w alarm12 utrzymuje odrębne referencje par,
a `episode_groups` grupuje tylko widok. Wszystkie okna i klucze spraw nadal
są w Batch; kontroluj przejście z nagłówka epizodu do surowego okna.
`observer_versions` odczytuje dokładne wpisy evolution tylko do odczytu.
`health10.evolution` segmentuje warunki i dodaje pełne godziny UTC.
Zapis diagnostyczny wersji projekcji nie ustala wersji procesu. Manifest
kompilacji i projekt manifestu aktywacji opisano w docs/architektura.md.

`hypothesis_packet` i `validate_hypothesis` definiują przyszły identyczny
pakiet dla obu modeli (projekcja, numer okna, agregaty i identyfikatory
dowodów w obrębie próby). Każda odpowiedź musi podać zmianę, alternatywę,
falsyfikator, sprawdzenie oraz niewiadome. Niedostępny odczyt ma count=null.
Nie uruchamiają zapytań. Dwa identyczne błędne ID odrzuć oddzielnie.

### Walidacja kandydata 16 DEV
Pakiet hipotezy wiąże próbę, rewizję projekcji i zestaw dowodów przez deterministyczny skrót. Odpowiedź musi zwrócić packet_id i oczekiwany model_id; to kontrola powiązania, nie dowód tożsamości transportowej. Odrzucaj nieznane lub powtórzone ID. validate_hypothesis sprawdza format i odwołania. Sprawdź każdy zadeklarowany licznik i kompletność przez adjudicate_claims. Brak danych strukturalnych pozostawia tylko sprawdzone odwołania. Nawet przy zgodności liczb treść wyjaśnienia i zewnętrzny skutek wymagają odrębnej weryfikacji. Prefiks widoku można pominąć jedynie po udowodnionej synchronizacji każdej pary: luce albo 20 kolejnych odczytach bez wspólnej aktywności. Długa zamrożona referencja nadal jest odtwarzana. Epizody grupują też kolejne relacje tego samego typu, zbioru kanałów i identycznej podstawy; klucze spraw pozostają bez zmian.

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

[Podręcznik eksperymentatora i pomiary](../docs/arena.md).
W jednym formularzu działa 18 sekcji. Arena utrzymuje odrębne źródło WWW
dla Alertów, Huntera i Mapy. Nie dodawaj jego wyników do mianownika próby Windows.
Zachowaj przy aktualizacji katalog arena-local i sprawdź sumy arena152 w manifeście.

## Przepływ w 16.0.2 DEV

W Navigation indeks 15 otwiera teraz ARENĘ, 16 pomoc, 17 Huntera. Odwołania do ARENY i Huntera w kodzie formularza prowadź przez ArenaPage i HunterPage. Tabela DetailTable z Design.cs obsługuje nagłówek i przewijanie. W trybie szczegółów Skin.Cell odpowiada za tło i tekst pojedynczej komórki. Samo DrawItem bywa jedynym zdarzeniem przy ruchu myszy. Zamazanie w nim całego wiersza kasuje pozostałe kolumny. CheckTablePainting w Join.cs sprawdza piksele i zachowanie tożsamości wiersza. Karty SheetTabs zachowują natywny wybór i układ podpisów.

```mermaid
flowchart TD
    S["Wybór operatora"] --> Q["Próba, zakres, numer żądania"]
    Q --> W["Cockpit i scope3"]
    Q --> U["Studio i observe5"]
    Q --> A["Alert i alarm12"]
    U --> E["Engine z pamięcią wejść"]
    A --> H["Hunter i wspólny klucz"]
    W --> R{"Nadal ten sam kontekst?"}
    E --> R
    H --> R
    R -->|Tak| V["Widok i szkic"]
    R -->|Nie| X["Pomiń stary odczyt"]
    V --> D{"Jawny zapis?"}
    D -->|Tak| T["Weryfikacja i odczyt zwrotny"]
    D -->|Nie| F["Zachowaj wybór"]
```

Design.cs obsługuje styl, pasek poleceń, gęstość i powrót. Navigation.cs mapuje 18 tras. Rozdziel odczyt stanu od polecenia zapisu. Starsze odpowiedzi odczytu można pominąć. Wynik zmiany zasad wymaga weryfikacji. Przed zmianą szczegółów sprawy utrwal w pamięci szkic bieżącego klucza.

W Live.cs odczyt aktualizuje kopię. Dopiero powodzenie zapisu przenosi stan kursora. evidence.py oblicza osobno przedział i hipotezę. Ręczne Zbadaj zależności jest ograniczone do zatrzymanego archiwum i maksymalnie 4320 pomiarów. Próba starsza bez znacznika sesji nie uzyskuje go wstecz. Porównuj odtworzenie na prefiksach przed i po zmianie. Silnik nie wykonuje odpowiedzi modeli.

Nowe testy są w test_workbench.py, Join.cs i ReplayCheck.cs. Skrypty demo_fixture, validate_replay, receipt_trial i review_fixture są narzędziami badawczymi poza pakietem aplikacji. Testy domyślne nie wysyłają zapytań do modeli. Więcej w [kontrakcie odtworzenia](../docs/architektura.md#granice-odtworzenia-w-1602-dev).

## Kto odpowiada za dowód w 16.0.2 DEV

- Live.cs zapisuje zestaw próbek i potwierdzenie. Funkcja committed_rows w evidence.py prowadzi wspólny odczyt dla observe5 i health10. Logic i Coverage odczytują piąte pole stanu dodatkowego źródła. Starsze dane pozostają retrospektywne.
- alarm12.shadow_replay zwraca jedną mapę wyników według numeru w obrębie próby. To samo wejście zasila Hunter i observe5 w trybie badawczym. Kosztowny podgląd włączaj ręcznie na zatrzymanym archiwum.
- Alert.cs odpowiada za intencję operatora i obsługę szkicu. CaseJournal.cs wiąże zaznaczoną sprawę z danymi, odczytuje poprzednią rewizję, wykrywa konflikt i sprawdza plik docelowy. CheckCases obejmuje próbę powtórzenia oraz błąd odczytu.
- qualify_actor.py jest narzędziem badawczym poza pakietem. Testy syntetyczne znajdują się w test_qualification.py. [Granice i protokół](../docs/walidacja.md).


## Własność i potwierdzanie stanu w DEV

| Granica | Zapis i odczyt kontrolny | Niepowodzenie |
|---|---|---|
| monitor3 → gate3 → semantics | Cykl przed odpowiedzią trafia do pending. Po odpowiedzi bramka sprawdza role, sygnały i przypisaną wersję. Badawczy tryb U1 używa drugiego połączenia tylko do odczytu i nowej transakcji po każdym zatwierdzeniu. | Nieuzgodniony wpis nie potwierdza użycia ocen. U1 opisuje lokalny wpis Łosia. |
| Live → evidence → observe5 i health10 | Ponowne otwarcie pliku i potwierdzenie partii poprzedza przeniesienie kursora. Identyczną dostawę licz raz, konflikt oznacz jako brak wiarygodnego dowodu. | Nie wypełniaj luki zerem. Stara próbka pozostaje rekonstrukcją. |
| Care i PublicationTrack | W sesji kontrolnej porównuj licznik producenta z odczytem zatwierdzonych bajtów w zakresie jednej próby i sesji. | Nie przenoś stanu przez restart. Wcześniejsze pominięcie u producenta wymaga innego dowodu. |
| Alert, CaseJournal i Los | Szkic należy do sprawy oraz wersji. Obejmuje stan, treść i powiązanie z dowodem. | Konflikt i błąd zapisu pozostawiają szkic. Zamknięcie wymaga rozliczenia zmian. |
| Hunter i ReferenceJournal | Zatwierdzenie ręcznego porównania 20 okien, pauza, wznowienie i powrót tworzą rewizje w diagnostics/references. Wczytuj z właściwej próby i sprawdzaj ciągłość. | Niezgodność historii blokuje zapis. Porównanie wymaga zgodnych danych w zakresie. Nie służy do ponownego trenowania wzorca. |

Testy formularza uruchamia Join.cs. test_release16.py obejmuje bramkę, publikację, ocenę i historię. study_loss.py i study_release16.py służą wyłącznie do odtworzeń w izolacji.

### Pilotaż z niezależnym źródłem

[Procedura arkusza](../docs/pilot.md) dotyczy osobnego wywołania w sesji użytkownika. pilot_document.py, study_pilot.py i study_office.py pozostają poza silnikiem. Rejestrator nie zna odpowiedzi wykonawcy ani kodu operacji. Kontrole test_document.py i test_pilot16.py obejmują ciągłość, kolizje, powtórzenie, fałszywy typ oraz odczyt po zatwierdzeniu. Weryfikator powiązań U1 dostaje jednorazową kopię dokładnych pól transakcji i wykonuje niezależny SELECT po zatwierdzeniu. Dla historycznych danych zachowaj pełne odkodowanie i odtworzenie warunków.

## Analiza 16.0.3 DEV

WindowRoute.cs wiąże próbę, numer, UTC, klucz sprawy i podstawę. WindowInspector.cs obsługuje przebieg z Alert.cs, Hunter.cs i Inspector.cs oraz powrót przez Design.cs. WindowAnalysis.cs przekazuje ograniczony odczyt przez potok i stosuje istniejący Engine. window_analysis.py używa alarm12.alerts z granicą through oraz śladem referencji. Zmieniaj schemat window_analysis.schema.json razem z validate i load_record. layer_evidence.py obsługuje dopuszczone metadane. WindowHypotheses.cs i hypotheses_v2.py przyjmują wyłącznie ręcznie uruchomione porównanie na zatrzymanej historii. Modele nie są właścicielami decyzji ani zapisów spraw.

Weryfikuj dwa kierunki instalacji przez upgrade16.py oraz check_package.py. Wersja pliku określa katalog pomocników. Nie przenoś tej wersji wstecz na pomiary. Sprawdź [przepływ dowodu](../docs/architektura.md#analiza-okna-w-1603-dev).

## R21 — ścieżka dowodowa 16.0.7 DEV

[Architektura, kontrakty i mapa przepływu](../docs/r21-architecture.md) · [Mapa dziesięciu modułów](../R21-RELEASE-16.0.7-DEV.md). Rozdziel planowanie obserwacji, certyfikację epizodu i autoryzację wykonania. Plan CANDIDATE nie jest werdyktem LIVE. Raport causal_r21 ma authority=advisory_only. Brak skonfigurowanego źródła oznacza HOLD. Przed zmianą modułu sprawdź jego testy, przypięcia i granice zaufania; nie modyfikuj historycznego protokołu badawczego.

## R27 — rekonstrukcja
Moduły reconstruction27.py oraz reconstruction_report27.py. Problem, źródło, identyfikator, błędy i testy: [karta wydania](../R27-RELEASE-16.0.10-DEV.md). Nie łączyć z R21/R22 ani zapisem spraw; brak źródła daje HOLD.


## R27.010-I2.01

WindowAnalysis/1 przekazuje zweryfikowaną podstawę do hypotheses_v2.trigger_groups. event_slice dopuszcza wyłącznie ograniczoną unię całkowitych ID Security z regułą; metadane zdarzeń identyfikują obserwację, nie przyczynę. trigger_audit rozlicza pierwsze 60 s, a późniejszy kontekst nie uzupełnia podstawy. Testy: test_i2_trigger.py, test_i1_operator_entry.py i testy grafu. Brak potwierdzenia nie oznacza braku zdarzenia.

## R27.010-K3

WindowInspector.cs → WindowHypotheses.cs (reconstruct_k3) → WindowAnalysis.cs → window_analysis.serve → hypotheses_v2.investigate(operator_case=True) → report + bound route. Stary tryb reconstruct i jawny I1 zachowują własne kontrakty. Dla 0 krawędzi, pełnej bramki grafu i najwyżej 64 rekordów, plan_l3 wybiera hipotezy i kontrolę z listy (maks. 20 s w pozostałym budżecie 110 s); nie uruchamia kolejnych odczytów, poleceń ani reakcji. Luka zachowuje L0 i blokuje automatyczne planowanie. K3 nie przekazuje artefaktów badawczych jako obserwacji Windows. Testy: test_k3_operator_report.py, test_i215_operator_case.py, test_i1_operator_entry.py i test formularza --check.


K4 rozszerza wyłącznie jawny tryb `reconstruct_k3`: `hypotheses_v2.bits_artifact_lines` i `read_bits_start` są odczytem jednej stałej wartości, z bramką STOP sprawdzaną bezpośrednio przed odczytem. `window_analysis.serve` zachowuje związanie migawki przed i po. Nie traktować wspólnego Windows jako niezależnej domeny zaufania ani próbki jako generacji historycznej. Regresja: `test_k4_bits_artifact.py`.

### K5A: regresja raportu operatorskiego

K3 zachowuje lokalną tożsamość zadania BITS (3/v3 i 16403/v0) po niezależnej kontroli algorytmicznej; nie jest to krawędź skutku L2. Lokalne wnioski i zawężony planer nie znoszą globalnego HOLD. Security: dodatkowy odczyt tylko przy nierozliczonej grupie i pełnych, kolejnych agregatach tego samego źródła z zakresem kursora do 512 rekordów. Sprawdź każdy numer rekordu i pełny histogram; nie dołączaj rekordów kursora do grafu czasowego. Bieżące uprawnienia, brak eskalacji. WindowAnalysis/1 i hash snapshotu pozostają niezmienione; powtórnie sprawdź granice kursora. Test: test_k5a_report.py. Nie publikuj danych operacyjnych.

K5B: hypotheses_v2.py przekazuje do K3 pierwotne sources z niezmienionej migawki, osobno od scopes rekonstrukcji. Test test_k5b_gap_report.py sprawdza denied + empty oraz more + empty; nie zmienia bramki ani uprawnień.

### K5C: synteza dowodowa 16.0.13 DEV
`hypotheses_v2.py` i renderer raportu rozdzielają 3 klasy relacji, a `Pins3.cs` przypina zmieniony skrypt. Zgodność algorytmu referencyjnego nie zastępuje niezależnego źródła. Nie wiązać JobId z transferId na podstawie czasu lub tekstu modelu. Planer i weryfikatory mają osobne liczniki; K4 NIE DOTYCZY tylko przy braku SCM 7040. Wymagaj test_k5c_synthesis, test_k5b_gap_report, test_k5a_report, test_k4_bits_artifact i pełnej regresji po zmianie kodu. [Kontrakt, wyniki i falsyfikatory](../research/r27/evidence/R27.010-K5C-CHECKPOINT.md).
