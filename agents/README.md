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

Nie wysyłaj zapytań do modeli z widoku. Dla przyszłego porównania obu hipotez przypisz dowodom stabilne identyfikatory wraz z wersją projekcji, przekaż obu modelom identyczny zakres i niezależnie sprawdź każdą listę przez evidence_ids. Dwa identyczne odwołania spoza zbioru są nadal nieważne. Hipoteza wymaga alternatywy, testu obalającego i wskazania braków. Zgodność niczego nie zamyka.

## Zakres zmian i cofanie

- Monitor, scope i diagnostyka wymagają ścisłego typu ocen. Gate już sprawdza liczby całkowite i regułę, więc zachowano jego działanie. Observe oznacza brak rewizji jako brak potwierdzenia. Diagnostyka rozdziela wersje projekcji. Historia próby nie jest migrowana.
- Live zachowuje sterowanie źródłami, Care porównuje koszty na identycznych danych. Mapa, edytor, uprawnienia, czytnik, mitygacje i model danych operatora zachowują dotychczasowe kontrakty. Testy obejmują nawigację, odtworzenie i odmowę zapisu.
- build.ps1 pakuje skrypty w engine15. Starszy proces może dalej czytać swój komplet plików. Przywracaj wyłącznie poprzednią parę EXE i podręcznika z zachowanym silnikiem. Pozostaw runs, diagnostics, model-local i stan pomiaru. Nie cofaj wpisów spraw wraz z kodem.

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

### Walidacja kandydata 15
Pakiet hipotezy wiąże próbę, rewizję projekcji i zestaw dowodów przez deterministyczny skrót. Odpowiedź musi zwrócić packet_id i oczekiwany model_id; to kontrola powiązania, nie dowód tożsamości transportowej. Odrzucaj nieznane lub powtórzone ID. Prefiks widoku można pominąć jedynie po udowodnionej synchronizacji każdej pary: luce albo 20 kolejnych odczytach bez wspólnej aktywności. Długa zamrożona referencja nadal jest odtwarzana. Epizody grupują też kolejne relacje tego samego typu, zbioru kanałów i identycznej podstawy; klucze spraw pozostają bez zmian.

## Interfejs 15.1

WebObservation.cs uruchamia lokalny nasłuch w Studio.BeginLive i kończy
w Dispose. Jeden klient na raz, limit nagłówka 4096 bajtów, licznik połączeń
przed odczytem. Journal.Log zapisuje wyniki do rotowanego dziennika.
Nie łącz próbek WWW z czterema kanałami próby. Sprawdź WebObservation.Check
dla 200 i 404 oraz oznaczenie w historii. Nie otwieraj interfejsu sieciowego
poza loopback. Nie zapisuj danych klienta.

Coverage.cs wyznacza przodków ostatniego węzła i proponuje cele zachłannie
według przyrostu pokrycia na odczyt. To częściowy katalog i koszt nominalny.
Testuj CoveragePlan.Check, TraceResult i powtórzony czas w TestIntegrated.
Zachowaj limit 24 źródeł, zapisane wyłączenia i rozdzielenie próbki od reguły.
Wersję UI identyfikuje ui_version w manifeście i ui w diagnostyce.

## ARENA WWW 15.2

[Podręcznik eksperymentatora i pomiary](../docs/arena.md).
W jednym formularzu działa 19 sekcji. Arena utrzymuje odrębne źródło WWW
dla Alertów, Huntera i Mapy. Nie dodawaj jego wyników do mianownika próby Windows.
Zachowaj przy aktualizacji katalog arena-local i sprawdź sumy arena152 w manifeście.
