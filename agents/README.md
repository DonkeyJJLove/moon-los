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
