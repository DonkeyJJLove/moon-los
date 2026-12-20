# MOON ŁOŚ 16.0.9 DEV — karta zmiany

20 grudnia 2026 · R27.001–R27.002 + integracja algorytmiczna R27.
Status: DEV; gotowość do izolowanej regresji i badań offline, nie kwalifikacja LIVE.

## Problem, dane, obiekt, błąd, odtworzenie

Operator potrzebuje rozróżnić odzyskaną hipotezę o brakującym zdarzeniu od
obserwacji. Źródło: jawnie przekazany, ograniczony kontekst retrospektywny i
zamrożony model przejść. Identyfikator: obiekt, kontekst, generacja,
obserwator i sesja, epoch procesu, SHA-256 modelu i uporządkowanej ramki.
Błędy: pominięcie kandydatów przy remisie kwantyzacji, zależność rankingu od
kolejności macierzy, nieaktualna generacja, nieograniczona pamięć indeksu,
wielokrotne przeszukiwanie identycznego porządku krawędzi. Odtworzenie:
test_reconstruction27 i research/r27/benchmark.py.

## Co się zmienia

Algorytm R27 ma dokładny (w obrębie zdefiniowanego celu całkowitoliczbowego)
TOP-2 dla luk szerokości 1–2. Klasy kandydatów zachowują porządek remisu i
tożsamość obiektu; indeks środkowych krawędzi jest budowany raz na generację.
Ograniczony LRU nie zmienia wyniku. Epoka procesu zapobiega przyjęciu ramki z
innej instancji; to nie trwały mechanizm ochrony przed replay. Raport monitora
i istniejący panel zaleceń obejmują nowy kontrakt advisory_only, domyślnie HOLD.
Nie ma automatycznego producenta Windows — ranking jest wyłącznie eksperymentem,
nie atrybucją AI ani przywróceniem prawdy. Zachowano R21/R22 i 18 sekcji,
6 kart, 60 s, STOP, dotychczasowe silniki, dane, modele oraz uprawnienia.
Nowy engine16.0.9 i jego przypięcia stanowią osobną wersję.
Przekazanie materiału R27 wymaga jawnego adaptera; moduł nie steruje aktywną
obserwacją ani nie zmienia klasyfikacji alertów.

## Gotowość

PASS NONLIVE — deterministyczna rekonstrukcja TOP-2, testy kontraktu,
regresja Linux, syntetyczny rollback. CANDIDATE — zamrożony replay,
analiza porównawcza kosztu i dalsze badania z kontrolowanym dryfem.
HOLD — zaufane źródło produkcyjne, niezależna mediacja AI, globalna
monotoniczność, automatyczna akwizycja, pełna rewalidacja ilorazowa,
p99 end-to-end, docelowe FPR/FNR/BER, 72 h LIVE, niezależny operator.
OpenTelemetry: NOT COMPARED w równoważnym zadaniu na tym wydaniu;
nie ekstrapolować pomiaru kernela na cały system.

## Porównanie

W nowych testach syntetycznych i replay brak rozbieżności względem pełnego
wzorca w badanym zakresie. Mediana CPU nowej ścieżki 175,813 ms,
poprzedniej poprawionej 195,157 ms, wzorca wyczerpującego z cache
1455,078 ms (9 modeli, 1800 zapytań, 7 rund, Linux). Około 9,9% mniej CPU
względem poprawionego R27.002 oraz 8,28× względem tej implementacji wzorca.
Przejścia po środkowych krawędziach 173376 → 2520; 98,55% mniej pracy w
tym liczniku — NIE 98,55% mniej CPU. Nie mierzono procesu Windows ani
rzeczywistego kosztu pozyskania danych. Szczegóły [wyników](research/r27/RESULTS.md)
i [kontraktu oraz nowych kierunków](research/r27/README.md).

## Aktywacja i odbiór

Wymaga CI na finalnym SHA, testu pakietu, izolowanego Windows --check,
operatora oraz bezpiecznego zatrzymania pomiaru (nie w trakcie pracy).
Źródłowe archiwa R26 i 500 nazw MI to osobna warstwa dowodowa; brak pełnych
definicji nie pozwala kwalifikować całej bazy. Nie instalować historii
demonstracyjnej. Nie zatrzymywać aktywnego operatora ani zmieniać uprawnień.
Procedura upgrade16 rozszerza wersjonowane zestawy 16.0.2–16.0.9; weryfikacja
prawdziwych manifestów i przypiętego czytnika jest obowiązkowa.

## Potwierdzony odbiór techniczny

Scalona rewizja kodu: `084cec44e889c3dcfb4e59dd6e8a8797c1228b47`.
Windows na MOON: 361/361 testów, 30 plików silnika, 32 przypięcia SHA-256,
kompilacja i ponowna kontrola czystego pakietu — zaliczone. Odizolowany
`--check` zakończony kodem 0; nie obejmował testów sieciowych.
[Regresja GitHub po scaleniu](https://github.com/DonkeyJJLove/moon-los/actions/runs/50606076038)
zakończyła wszystkie 4 zadania powodzeniem. Aktywacja pozostaje HOLD z uwagi
na trwającą próbę 16.0.8 na MOON w chwili odbioru. Szczegóły i surowe pomiary:
[wyniki R27](research/r27/RESULTS.md).

## Zrównanie MOON i repozytorium — poprawka ARENY

Użytkownik potwierdził konieczność zachowania dotychczasowej lokalnej
poprawki ARENY dla współpracy z ARTEX-em. Włączono jej identyczny kod do
repozytorium: dokładny nagłówek Host dla adresu host.docker.internal z
bieżącym portem oraz ponawianie atomowej podmiany pliku stanu przy
chwilowej blokadzie Windows (najwyżej 10 prób). Nasłuch nadal pozostaje
na 127.0.0.1; błędne i powielone nagłówki Host są odrzucane, nie zmieniono
tokenu zapisu ani zasad uprawnień. Zaktualizowano przypięcie SHA-256 w GUI.

Rozszerzono aktualizator o jawnie wskazywany odzysk znanej lokalnej
wersji 16.0.8 z poprawką ARENY: wymaga przypiętego manifestu i pełnej
zgodności jego plików, identyfikatora wcześniejszej publicznej rewizji
R22 i dokładnej sumy poprawionego modułu. Nie oznacza to uznania starej
lokalnej kompilacji za czystą. Pakiet docelowy musi być czysty.
Dla czystych pakietów jedyna dopuszczona różnica we wspólnych zasobach
to wymiana dwóch udokumentowanych wersji arena_web.py. Kopia zapasowa,
wycofanie przy błędzie i zachowanie danych pozostają obowiązkowe.
Testy: test_arena_hotfix i test_upgrade16.
