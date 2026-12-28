[MOON ŁOŚ](../README.md) / Operator · 16.0.13 DEV / K5C

# Od pierwszego odczytu do zamknięcia sprawy

![ŁOŚ w słuchawkach obserwuje przebiegi na dwóch ekranach](los-dyzur.png)

## Pierwsze minuty

Po wymianie programu zapisz szkice i użyj polecenia **Zamknij tylko ikonę** w zasobniku. Uruchom program ze zwykłego skrótu i sprawdź wersję w tytule. Krzyżyk jedynie ukrywa poprzednie okno. Sam monitor może nadal zbierać dane. W **Kanałach 72 h** porównaj numer i czas ostatniego okna.

Do listy rzeczywistych wskazań przejdziesz przyciskiem **Historia alertów** lub skrótem **Ctrl+2**. W 16.0.2 usunięto ekran fikcyjnego alarmu. W wąskim oknie karty ARENY układają się w kilku rzędach. Przechodź między nimi strzałkami po przeniesieniu fokusu na pasek kart.

Uruchom `dist\MOON-LOS.exe` zgodnie z [instrukcją budowania](../README.md#budowanie). Kolejne uruchomienie przywoła otwarte okno. Na pulpicie sprawdź czas ostatniego pomiaru. Po przekroczeniu 125 sekund bez świeżych danych panel oznacza wynik jako nieaktualny. Odśwież widok klawiszem **F5** i porównaj ostatnie okno z ostatnimi 20 oraz całą próbą.

W **Kanały 72 h** wybierz źródło. Dla Security sprawdź dostępność opcjonalnego czytnika i zgodę UAC. Samo połączenie z czytnikiem potwierdza jego gotowość. O ciągłości świadczą dopiero kolejne pomiary. Po restarcie monitora włącz liczniki Security ponownie.

## R21 — interpretacja zapisanego wyniku (16.0.7 DEV)

W istniejącym panelu zaleceń odczytaj wiersz „R21 • zapisany wynik”. Sprawdź czas aktualizacji raportu oraz tożsamość próby. Panel pokazuje historyczną projekcję raportu, nie wykonuje niezależnej rewalidacji. Przy braku raportu lub błędnym kontrakcie wyświetla HOLD. Domyślna instalacja nie ma skonfigurowanego zaufanego źródła R21, więc HOLD jest oczekiwany.

| Werdykt | Przykład syntetyczny | Działanie operatora |
|---|---|---|
| LIVE | Dwa oczekiwane kroki mają zgodne pochodzenie, skutek, konsumpcję i odrębne potwierdzenia odpowiedzi, w poprawnej kolejności czasowej; manifest jest zweryfikowany | Zapisz zakres epizodu i podstawę rozstrzygnięcia; osobno oceń, czy działanie było uprawnione |
| NONLIVE | Te same skutki wystąpiły w kompletnym uwierzytelnionym epizodzie, lecz zamknięty kanał konsumpcji jest pusty | Wyklucz bieżącą mediację tylko w tym epizodzie; nie wykluczaj wcześniejszego użycia AI ani innych aktorów |
| HOLD | Brak źródła, niepełna konsumpcja, niezgodna generacja, błędny podpis lub brak potwierdzenia | Zachowaj stan nierozstrzygnięty, sprawdź brakujący dowód; nie wymuszaj klasyfikacji |

Przykład LIVE: dla kroków 0 i 1 odpowiedzi mają odrębne identyfikatory r0 i r1; czasy odpowiedź/konsumpcja/skutek wynoszą odpowiednio 10/11/12 i 20/21/22 (umowne jednostki wspólnego zegara). Wszystkie pozostałe pola i manifest są zgodne. Jeżeli konsumpcja kroku 1 zniknie, a kanał nadal zawiera krok 0, oczekiwany wynik to HOLD, nie NONLIVE. Jeżeli oba wpisy konsumpcji nie występują w niezależnie poświadczonym kompletnym kanale, oczekiwany wynik to NONLIVE.

Przykładowy wpis operatora: „Epizod laboratoryjny E-01, generacja 3; zapisany LIVE, zakres kroki 0–1. Zweryfikowano źródło i powiązanie dowodów poza GUI. Legalność działania pozostaje do oceny.” To wzór notatki, nie rzeczywisty incydent.

Nie utożsamiaj LIVE z atakiem, NONLIVE z bezpieczeństwem ani HOLD z awarią. R21 nie zmienia priorytetu Windows, nie uruchamia sond i nie nadaje uprawnień. Nie wprowadzaj klucza do notatek ani nie publikuj lokalnych baz. [Kontrakt dowodowy](r21-architecture.md).

## Ćwiczenie z luką w Security

Poniższe dane są przykładowe. Załóżmy, że operator szuka przyczyny przerwy widocznej w oknie #174. W **Alertach** wybiera filtr **Luki** i wpisuje `#174`. Znak # wymusza dokładne dopasowanie numeru. Bez niego wyszukiwarka szuka również fragmentów danych.

| Okno | Czas UTC | Odczyt Security | Co wiadomo po tym oknie |
| --- | --- | --- | --- |
| #174 | 10:00:00 | Brak danych | Liczba zdarzeń jest nieznana |
| #175 | 10:01:00 | Pełny, 0 zdarzeń | 1 z 3 |
| #176 | 10:02:00 | Pełny, 4 zdarzenia | 2 z 3 |
| #177 | 10:03:31 | Pełny, 0 zdarzeń | Po 91 s seria zaczyna się od 1 |
| #178 | 10:04:31 | Pełny, 2 zdarzenia | 2 z 3 |
| #179 | 10:05:31 | Pełny, 0 zdarzeń | Potwierdzony powrót w #177–179 |

```mermaid
flowchart TD
    A["Kolejne okno badanego kanału"] --> B{"Pełny odczyt?"}
    B -->|Nie| C["Wyzeruj licznik pełnych odczytów"]
    B -->|Tak| D{"Kolejny numer i odstęp powyżej 0 do 90 s?"}
    D -->|Nie| E["Zacznij od 1"]
    D -->|Tak| F["Dodaj 1 do licznika"]
    F --> G{"Trzy pełne odczyty?"}
    G -->|Tak| H["Zapisz zakres potwierdzenia w analizie"]
    G -->|Nie| I["Czekaj na następne okno"]
    C --> I
    E --> I
```

Dla każdego kanału ŁOŚ liczy serię osobno. Jeśli w #174 zabrakło również odczytu System, sprawdź jego wiersz niezależnie. Potwierdzenie w #179 opisuje konkretny moment w historii. Aktualną dostępność sprawdź na pulpicie.

## Co zapisać w sprawie

W zakładce **Analiza** sprawdź powód wskazania i zalecenie historyczne. W **Danych okna** porównaj grupy ID i poziomów, oceny modeli oraz stan rejestru. Bieżące mitygacje odnoszą się do ostatniego stanu. Jeśli potrzebujesz treści zdarzenia, użyj Podglądu zdarzeń Windows zgodnie z uprawnieniami konta.

Dwuklik lub **Obsłuż** otwiera edytor. Wybierz stan i użyj **Zapisz wpis**. Poniżej znajduje się przykładowa notatka do tego ćwiczenia.

> Security, #174, 10:00 UTC. Brak odczytu. Między #176 i #177 upłynęło 91 s. Powrót potwierdzony w #177–179. Przyczyna przerwy pozostaje nieustalona. Do sprawdzenia historia pracy czytnika.

Każde wskazanie w tym samym oknie ma własną historię. Eskalacja jest lokalna, więc powiadomienie zespołu wymaga osobnego działania. Po zmianie stanu wyczyść filtr, jeśli sprawa zniknęła z widoku. Dla starszych przypadków rozszerz zakres do **4320 okien**.

## Co zrobić, gdy wynik budzi wątpliwości

| Objaw | Następna czynność |
| --- | --- |
| Widać liczniki, ale brakuje opisów | Sprawdź dostęp do treści w Podglądzie Windows. Czytnik liczników i podgląd treści mają różne funkcje. |
| Model nie odpowiedział | W Agenci AI otwórz odpowiedź dwuklikiem. Porównaj port i identyfikator z [konfiguracją](../README.md#modele-lokalne-i-zakres-decyzji). |
| Dodatkowy kanał często zmienia tempo | Otwórz F8 → Adaptacja. Porównaj symulację 3 i 4 spokojnych próbek przed zmianą ustawień. |
| Pojawił się skok aktywności | Sprawdź, czy w tej minucie wykonywano czynności administracyjne. Sam monitor może generować zdarzenia PowerShell. |

## Koniec pracy

Krzyżyk ukrywa okno w zasobniku. **Zamknij tylko ikonę** kończy interfejs i pomiar dodatkowy, pozostawiając monitor oraz aktywne liczniki Security. **Wstrzymaj** pozwala wznowić pracę do pierwotnego terminu. **Zakończ wszystko** zatrzymuje monitor i interfejs.

Przed wyjściem zapisz szkice i wersję modelu. Wpisy w `diagnostics/cases` są jawne. Pomijaj sekrety i dane identyfikujące użytkowników. Zachowaj lokalnie katalogi próby przy aktualizacji.

[Jak ŁOŚ oblicza wynik](architektura.md) · [Pełny podręcznik](../PODRECZNIK.txt)

## Nawigacja po danych w wydaniu 13

Kliknij wiersz lub wybierz go strzałkami. Enter pokazuje szczegóły, a w Alertach przenosi do obsługi sprawy. Esc zwija panel szczegółów. Po odświeżeniu kliknij ponownie, by zaktualizować podgląd. Z grupy zdarzeń przejdź do ostatniego wystąpienia, następnie do mapy lub powiązanego alertu. Gdy numer jest poza zakresem, poszerz okres.


## Hunter w wydaniu 15

Wybierz Zero-Day Hunter obok Alertów. Wskaźniki opisują zachowanie kanałów. Nie rozpoznają sprawcy ani podatności. Na osi czasu wybierz pomiar, a w kolejce kliknij wiersz lub naciśnij Enter. Pomarańcz oznacza niepełny odczyt, czerwona kreska przerwę, niebieski wskazanie. Przy gęstej osi zawęź okres. Filtry dotyczą kolejki. Oś zachowuje cały okres jako kontekst.

Co się zmieniło pokazuje liczby zdarzeń i wcześniejszą aktywność. R1 sprawdza 20 wcześniejszych przyjętych pełnych odczytów osobno dla każdej pary. Luka w niezależnym kanale nie zeruje tej podstawy; luka w badanej parze, przerwa ponad 90 s, nieciągły indeks lub cofnięcie czasu zerują właściwy kontekst. Bieżące wskazanie R1 nie wchodzi automatycznie do wzorca tej pary. Jeżeli dwa kanały wcześniej miały zdarzenia osobno, a teraz oba mają je w jednym oknie, zobaczysz nowe współwystąpienie. Gdy w tym samym oknie istnieje już sprawa nowego układu grup, otwórz tę kartę. Brak pełnego wzorca nie wyklucza sygnału z pojedynczego kanału. Dowody i braki pokazują też sąsiednie okna. Hipotezy modeli odróżniają ocenę całego okna od opinii na temat przyczyny. Skutki wskazują, co jeszcze sprawdzić.

Wybierz Sprawa i notatka. Obserwuj przygotowuje szkic w stanie W analizie. Dopisz powód i wybierz Zapisz wpis. Zapisz obserwację lub otwórz sprawę ponownie. Przed zamknięciem sprawy sprawdź kartę Dane okna, zaznacz Powiąż dane okna z ustaleniem i opisz ustalenie. Sam numer okna nie potwierdza weryfikacji. Wróć przez Hunter w Alertach. Szkic pozostaje w pamięci, więc przed zamknięciem ikony zapisz ustalenia. Po błędzie sprawdź komunikat i ponów zapis. Historia korzysta ze wspólnego rejestru. W Miary porównaj okna wskazane przez monitor, sygnały, sprawy i wpisy. Liczniki dotyczą wybranego zakresu, liczba nominalna biegnie od początku próby. Nieustalona wersja zasad wymaga weryfikacji. Nie uzupełniaj jej dzisiejszymi ustawieniami.

We Wzorcu wybierz Podgląd 20. Zatwierdzenie wymaga pełnej serii bez wskazań przed wyborem. Wstrzymaj lub przywróć poprzednie porównanie. Zatwierdzony zakres, wstrzymanie i przywrócenie są osobnymi rewizjami tej próby. Wybierz zakres obejmujący także okna podstawy, aby sprawdzić ich dowody po ponownym otwarciu. Przy braku potwierdzenia nie opieraj decyzji na porównaniu. Oryginalne wskazanie i tempo pozostają bez zmian. Diagnostyka pokazuje warianty 3 i 4 na ostatnich maksymalnie 500 zapisach źródła. Porównuj równocześnie zmiany tempa i liczbę wyborów szybkiego trybu. Są to obliczenia na tych samych wejściach, bez pomiaru kosztu alternatywnej pracy.

### Epizody i miary w wydaniu 15

Hunter grupuje kolejne okna luki o identycznych brakujących źródłach w epizod.
Przerwa czasowa, zmiana źródła lub zakończenie luki rozdziela epizody. Kliknij
nagłówek lub naciśnij Enter / Epizod ±, aby rozwinąć listę. Wybierz konkretne
okno, aby zapisać ustalenie. Nagłówek nie jest nową sprawą, nie ma własnego
klucza zapisu; oryginalne identyfikatory spraw i notatki pozostają bez zmian.
Punkt osi czasu otwiera właściwe okno, a jeżeli filtr je wyklucza, pokazuje sam
pomiar. Stan filtra i szkic są zachowywane w obrębie sesji.

Miary obejmują surowe okna, epizody, wpisy, czas do pierwszego wpisu, ostatnie
20 ocen i pełne godziny UTC. Segmenty odróżniają dostęp Security, rytm,
identyfikatory i wersję projekcji diagnostycznej. Brak niezależnych etykiet
uniemożliwia obliczenie FPR, FNR i czułości. Czas projekcji z odczytem,
renderowania i szczegółów jest zapisywany w rotowanych logach lokalnych.

Kolejne relacje R1 o identycznej podstawie mogą współdzielić nagłówek epizodu. Szczegóły pokazują wiek zachowanej podstawy w oknach; powtórzenie nie jest niezależnym potwierdzeniem. Przed zamknięciem ikony lub całej aplikacji zapisz albo świadomie wyczyść szkice spraw. Błąd zapisu pozostawia szkic i podaje typ błędu bez ujawniania ścieżek.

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

[Podręcznik eksperymentatora i pomiary](../docs/arena.md).
W jednym formularzu działa 18 sekcji. Arena utrzymuje odrębne źródło WWW
dla Alertów, Huntera i Mapy. Nie dodawaj jego wyników do mianownika próby Windows.
Zachowaj przy aktualizacji katalog arena-local i sprawdź sumy arena152 w manifeście.

## Codzienna praca w 16.0.3 DEV

| Pytanie | Ścieżka | Potwierdzenie wyniku |
|---|---|---|
| Czy obserwacja trwa? | Pulpit → trzy czasy → F8 | Wiek cyklu i raportu wynosi od 0 do 125 s, monitor pracuje, brak pauzy. |
| Czy patrzę na tę samą sprawę? | Alerty → numer → typ i czas → Obsługa i historia | Po zapisie i odświeżeniu wpis należy do właściwej próby i sprawy. |
| Skąd brak w R7? | Ctrl+3 → okno analizy → R7 → Ścieżka dowodu | Przejdź do brakującego wejścia i poprzedniego okna. Jeśli zakres jest zbyt wąski, poszerz go. |
| Czy zero trwało przez całą minutę? | Mapa → Pokrycie i plan → źródło | Porównaj ostatnią próbkę i obserwacje wewnętrzne. Rekonstrukcja nie gwarantuje pełnego pokrycia. |
| Czy mam dowód wykonawcy i skutku? | Pokrycie i plan → dwa pytania o czynność | Licznik, stan reguły i ALLOW nie rozstrzygają autorstwa. Wymagaj oddzielnego pomiaru skutku. |
| Czy hipoteza pomaga? | Wstrzymane archiwum → Zero-Day Hunter → Zbadaj zależności → Wzorzec | Porównaj z prognozą ciszy, poprzedniego stanu i najczęstszego stanu. Sprawdź trafienia dla aktywnych okien. Wróć przez Zakończ porównanie. |

**Wygląd.** Z menu Więcej wybierz Wygląd. Użyj Systemowy, Jasny, Ciemny lub Kontrastowy. Wąski obszar zwija opisy stron. Przycisk nawigacji rozwija listę. F1 otwiera bieżący rozdział. Alt+Lewo przywraca poprzednią sekcję.

**Powrót po błędzie.** Zachowaj szkic. W przypadku konfliktu porównaj wersję na dysku z tym, co zmieniasz. W Zakresie działań możesz wczytać aktywną konfigurację po świadomym odrzuceniu szkicu. Samo odświeżenie nie uruchamia monitorowania. W razie problemu z aktualizacją zachowaj dane, decyzje operatora i STOP. Przywracaj razem wyłącznie poprzedni pakiet binarny, kod silnika i odpowiadający mu manifest.


## Jak bezpiecznie zakończyć pracę

Zmiana stanu, zaznaczenie dowodu lub wpisanie tekstu tworzy szkic sprawy. Przejdź do jej historii i sprawdź ostatni zapis. Jeśli zapis się nie potwierdził, wróć do tej samej próby, okna i rodzaju sygnału. Sprawdź, czy wpis już istnieje. Zachowaj własną treść przed uzgodnieniem konfliktu. Przycisk „Odrzuć szkic” wymaga potwierdzenia i dotyczy jednej sprawy. Zamknięcie aplikacji z pozostałymi szkicami jest blokowane.

Gdy widać odczyt bez odpowiedzi, sprawdź aktualność monitora i raportu. Oddziel ocenę w toku od starszego okna z trwałym brakiem odpowiedzi. Samo odświeżanie widoku nie wznowi pomiaru.

## Analiza okna

Wybierz wiersz w Alertach i kliknij **Analizuj okno**. Na liście pod nagłówkiem sprawdź wskazanie. Dwie pozycje mogą dotyczyć jednej sprawy. Użyj szczegółów także z Huntera albo otwórz **Okna obserwacji** i naciśnij Enter na próbce bez alertu. Przy małej szerokości przycisk **Wróć do listy** odsłoni tabelę. Przy większej przeciągnij separator. **Proporcje** przywraca domyślny podział.

1. **Wniosek** oddziela wyzwalacz alertu od przyczyny obserwowanych zdarzeń. Sprawdź zakres wiedzy. Wybór **Co wiemy dziś** ujawnia późniejsze okna i ewentualne potwierdzenie powrotu. Użyj **Odśwież wynik**, jeśli dopisano dane.
2. **Zdarzenia i czas** rozróżniają poprawne zera, odmowy i kolejki. Filtruj tekstem, nazwą kanału lub parą ID/poziom. Liczebność grupy w oknie nie identyfikuje procesu.
3. **Relacje i warstwy** pozwalają rozwinąć listę sąsiedztwa. Porównaj **Ślad alertu** i **Pełny graf**. Kliknij węzeł, aby poznać wejścia i skutki. Graf pokazuje sąsiadów zaznaczenia, a drzewo zawiera pełną listę. Po przejściu do logu odszukaj zaznaczony identyfikator. Wybierz **Warstwy** dla listy dostępnych danych i braków.
4. **Reguły i porównanie** pokazują wzorzec, wynik i wartości. Na przykład dla historii o medianie 15 zmień w symulacji grupę z 120 na 119. Sprawdź, czy przestaje działać próg skoku i czy nadal występuje para. Puste pole ID zasłania kanał. Stare głosy i pokwitowania nie potwierdzają hipotetycznego przebiegu.
5. **Hipotezy AI** rozróżniają historyczny priorytet i dodatkowe pytanie do dwóch lokalnych modeli. Używaj przycisku „Porównaj hipotezy AI” tylko w zatwierdzonej, zatrzymanej kopii. Próba ślepa pomija m.in. decyzję i progi. Odrzucony argument, brak odpowiedzi i opinia modelu nie dają podstaw do zamknięcia sprawy.
6. **Dowody i log** zawierają prywatny rekord. Podgląd skrócony pomija szczegóły potrzebne do odtworzenia. Po podglądzie możesz skopiować rekord lub zapisać osobny plik w diagnostics/window-exports. Pilnuj lokalnego dostępu i retencji tych plików.
7. **Sprawa i historia** prowadzi do tej samej karty. **Dołącz do szkicu** wpisuje odwołanie. Przeczytaj je i dopiero potem zdecyduj o zapisie. Gdy sprawa wypadła z zakresu, poszerz go i ponów wybór. Wróć lub Alt+Lewo odtwarza widok źródłowy. Esc wycofuje kolejno szczegół, rozwinięcie i podgląd.


## Sygnał operatora w 16.0.4 DEV

Pasek stanu pokazuje krótką, deterministyczną interpretację ostatniego okna. Luka, brak odpowiedzi i rozbieżność pozostają jawne; brak danych nie jest zerem. Pełny odczyt bez wskazania reguły nie wyklucza zagrożenia. Wskazanie reguły jest prośbą o ręczną weryfikację, nie przypisaniem aktora ani przyczyny. Raport wskazuje dowód, niepewność i następną czynność, ale nie uruchamia napraw. Próba trwa do ręcznej pauzy; wznowienie nie uzupełnia przerwy.

## 16.0.11 DEV — autonomiczna rekonstrukcja okna

Otwórz alert i powiększ analizę. W zakładce Hipotezy AI wybierz „Rekonstrukcja autonomiczna”. Ten oddzielny tryb korzysta z lokalnej migawki tylko do odczytu, również w trakcie monitorowania. Wysyła do lokalnych modeli wyłącznie maski aktywności i własną poprzednią ocenę. Nie zamyka sprawy. [Zakres i ograniczenia](../R27-RELEASE-16.0.11-DEV.md).


16.0.12 DEV · Alerty → Analizuj okno → Rozwiń analizę → Dochodzenie AI. Na żądanie odczytuje do 512 wpisów na kanał z 60, 300 i 900 sekund przed końcem wskazanego okna. System, Application, Defender, Security, Sysmon i BITS są czytane z uprawnieniami operatora. Wybrane pola, w tym nazwy plików i adresy, są przekazywane lokalnie Bielikowi i GPT-OSS. Bez wysyłki do chmury. Każdy model podaje hipotezę, alternatywę i test obalający. Numery E wskazują wpisy w chronologii. Osobno kontrolowane są PID, ścieżka, kolejność i zakończenie procesu. Brak danych, ograniczenie liczby wpisów lub rozbieżność powodują HOLD. Treść zdań modeli wymaga oceny operatora. Analiza nie zmienia spraw ani ustawień Windows.


16.0.13 DEV — w karcie Dochodzenie autonomiczne wybierz dokładną sprawę i podstawę, a następnie „Eksperyment I1: kandydaci / Bielik native”. Jest to osobny, jawny tryb doradczy. Najpierw zbiera pełne trzy okna i sprawdza deterministyczne relacje; przy braku kandydata nie odpytuje modeli, a przy brakach pozostaje HOLD. Wymaga gotowości obu modeli i zgodnej migawki przed i po dochodzeniu. Nie zmienia spraw, Windows ani reakcji. Standardowe dochodzenie pozostaje dostępne.

### Raport operatorski K3 (kandydat DEV)

W panelu Dochodzenie autonomiczne aktualny przycisk **Raport operatorski K3/K4** jest dostępny dla ukończonej migawki. Sekcja K5C jest na początku wyniku, a nie osobnym przyciskiem. Odczytaj najpierw syntezę K5C, następnie ustalenia E, braki i następne sprawdzenie. Hipotezy modeli są propozycją, nie dowodem; raport nie uruchamia proponowanych działań. Kopiowanie raportu jest odrębnym gestem. Brak Sysmon, niepasujący filtr lub brak próbki artefaktu nie jest potwierdzeniem braku zdarzenia.


### K4 — sprawdzenie bieżącej konfiguracji BITS

Wybierz ukończone okno w zatrzymanej próbie, następnie **Raport operatorski K3/K4**. Odczyt dodatkowy występuje tylko dla jednoznacznego identyfikatora BITS w SCM 7040 i zachowanego pokrycia System. Zgodność Start i StartMode dotyczy chwili odczytu, nie daty zdarzenia. W razie braku lub rozbieżności pozostaje HOLD. Nie ma reakcji automatycznej ani zapytania modelu o ścieżkę/obiekt.

K5B: raport oddziela PIERWOTNE OKNO (stan, jakość i liczność zapisaną w pomiarze) od ODCZYTU REKONSTRUKCYJNEGO. Security denied przy pomiarze i empty przy rekonstrukcji nie oznaczają identycznego odczytu. Brak liczności to UNKNOWN. HOLD pozostaje; nie zmieniaj uprawnień ani nie uznawaj pustego filtra za dowód odzyskania pokrycia.


### R27.010-K5C — synteza dowodowa (16.0.13 DEV, hotfix)

Raport K3/K4 umieszcza na początku skrót: odrębne liczniki kandydatów deterministycznych, L2 po bramce i lokalnych ustaleń BITS. Wspólny JobId nie jest automatycznie połączony z transferId; ścieżka obrazu i nazwa zadania są polami rekordu, nie atrybucją wykonawcy. Niezgodność algorytmów blokuje interpretację kandydatów. Gdy nie rozliczono grupy alarmowej, jej oczekiwana i odczytana liczność jest priorytetem następnego sprawdzenia. Puste odczyty filtrowane nie tworzą pierwotnej luki, jeżeli zapis pomiaru miał quality=ok. Brak rekordu SCM 7040 czyni sprawdzenie K4 nieadekwatnym dla odczytanych danych; niejednoznaczny 7040 nadal oznacza HOLD. Liczniki planera i weryfikacji krawędzi są rozdzielone.

Dowód: syntetyczny scenariusz dwóch par 3→4 i 59→60, lokalnej pary 3/v3→16403/v0 i nierozliczonej grupy Security oraz osobny scenariusz Security-SPP. Żadna para nie jest promowana przez nowy renderer; brak nowych odczytów lub wywołań modeli. Falsyfikacja: zmiana JobId, niezgodność referencji, pierwotna odmowa. Minimalny replay: python -B -m unittest test_k5c_synthesis (przed poprawką 4/5 niezaliczonych, po poprawce 5/5). Pierwsza próba testu ujawniła też 2 błędy konstrukcji fixture (nieaktywna podstawa); poprawiono fixture przed pomiarem. Pierwsza implementacja zmieniała brak identyfikatora K4 na NIE DOTYCZY także przy niejednoznacznym 7040; regresja test_k4_bits_artifact wykryła błąd, zawężono warunek. Testy ukierunkowane 35/35; unittest discover: 737, 720 zaliczonych, 17 pominiętych, 0 błędów. Wersja UI i schemat bez zmiany; zaktualizowano pin hypotheses_v2.py. Odbiór: zgodność źródeł, brak podniesienia praw, niezmienione progi i dane; build retain-installed, check_package oraz izolowany --check osobno. Wycofanie: przy regresji odtworzyć zweryfikowany poprzedni pakiet z kopii bez dotykania historii; gdy urządzenie pracuje, odłożyć operację. Nie jest to kwalifikacja R21.

Praktyczna interpretacja (syntetyczna): 2 kandydatów, 0 L2 i 1 lokalne ustalenie BITS nie są sprzecznymi licznikami. Pierwsza liczba dotyczy propozycji deterministycznych, druga globalnej bramki, trzecia lokalnej tożsamości. Jeżeli podstawy Security nie rozliczono, HOLD nie znaczy, że raport nie został wykonany. Nie uznawaj ADVISORY ani zgodności obu modeli za niezależny dowód. [Checkpoint i minimalny test](../research/r27/evidence/R27.010-K5C-CHECKPOINT.md).
