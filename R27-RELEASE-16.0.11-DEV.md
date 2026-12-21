# 16.0.11 DEV — analiza autonomiczna wybranego okna

Operator wybiera okno alertu, powiększa analizę i na karcie Hipotezy AI uruchamia Rekonstrukcję autonomiczną. Domyślnie wyłączona, jeden przebieg na żądanie. Przycisk Anuluj przerywa pracę klienta. Bez zapisu spraw, automatycznej reakcji, SaaS i zmiany kadencji. Dotychczasowe porównanie hipotez oraz próba ślepa są odrębne i wymagają zatrzymanej kopii.

Bielik i GPT-OSS niezależnie oceniają wystąpienie bieżącego wzorca aktywności kanałów na tle dwóch wcześniejszych okien. W drugiej rundzie każdy otrzymuje własną odpowiedź i do 20 poprzednich okien. Do modeli trafiają maski liczbowe bez surowych zdarzeń. System sprawdza każdą końcową odpowiedź względem odczytów, pokazuje zmiany liczników, reguły, chronologię UTC i wcześniejsze wystąpienie obalające nowość. Bit 1 oznacza System, 2 Application, 4 Defender, 8 Security. Zgodność dotyczy wzorca aktywności. Te same kanały mogą obejmować rozłączne zdarzenia.

Przy niepełnym odczycie K2 wykorzystuje maksymalnie dwa późniejsze okna tej samej migawki do ograniczenia luki szerokości 1–2. Ranking jest hipotezą. Brak dowodów, zmiana sesji, przerwa, rozbieżność lub niedostępność modelu dają HOLD. Zmiana wybranej sprawy unieważnia odpowiedź. Identyfikatorami są próba, okno, UTC i skrót rdzenia. Brak podstaw do identyfikacji sprawcy, pełnego odtworzenia procesów lub twierdzenia o skuteczności detekcji ataków.

Testy: python -B -m unittest test_autoreconstruction11 test_hypotheses_v2 test_window_analysis test_upgrade16. Wymaga pełnej regresji, kontroli pakietu i izolowanego --check. Poprzedni engine16.0.10 i historię pozostawić do wycofania aktualizacji.

## Próba dwóch lokalnych modeli na MOON

Pięć syntetycznych sekwencji z test_window_analysis.fixture, 20 odpowiedzi. Wyniki w [rejestrze](research/r27/evidence/R27-16011.json). W trzech oknach potwierdzono klasyfikację, w jednym Bielik wstrzymał ocenę pomimo znanego powtórzenia. W luce akceptacja została wstrzymana pomimo zgodności modeli. K2 zaproponował maski 8 i 0. To test funkcjonalny na małym zbiorze. Brak kwalifikacji przyczynowej.
