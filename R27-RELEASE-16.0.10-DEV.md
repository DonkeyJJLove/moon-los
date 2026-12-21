# MOON ŁOŚ 16.0.10 DEV — rekonstrukcja K2

21.12.2026 · Następca 16.0.9 DEV. Wydanie rozwojowe. E01 PARTIAL, G1 HOLD.

## Zakres i gotowość

Operator czeka na wynik rekonstrukcji brakującego zdarzenia. W `engine16.0.10/reconstruction27.py` domyślny SparseKernel obsługiwany przez GuardedKernel korzysta z K2. Ocenia tylko przekazany kontekst retrospektywny o szerokości 1 lub 2. Wiązanie obejmuje obiekt, obserwatora, sesję, generację, epokę, model i czasy dostępności. Zachowano porządek remisów, arytmetykę całkowitoliczbową, LRU i kontrolę nieaktualnych ramek. Nie włączono M1 ani automatycznego producenta ramek. Brak wejścia daje HOLD.

W poprzednim silniku dwie pule kandydatów podlegały odrębnemu wyborowi TOP-2. K2 utrzymuje po dwa minima lokalne i globalne, współdzieląc koszt ostatniej krawędzi. Wybór lokalny porównuje pełne krotki. W agregacji o remisie decydują indeks kontekstu i uporządkowanie lokalne. Zmiana kolejności, kwantyzacji lub wiązania bez testu grozi błędnym przypisaniem. Rdzeń porównawczy 16.0.9 zachowano w research/r27/kernel_1609.py. Nie wchodzi do pakietu aplikacji.

| Próba | Czas krótszy o | CPU mniej o |
|---|---:|---:|
| MOON, rdzeń, nowe dane syntetyczne | 38,64% | 37,09% |
| Linux, rdzeń, 3360 zapytań z 14 domen | 32,55% | 32,55% |
| MOON, 10 000 ramek z walidacją i potwierdzeniem | 28,90% | 32,14% |

Wyniki sprzed integracji z [R27.008](research/r27/evidence/R27.008.md) i [R27.009-GK](research/r27/evidence/R27.009-GK.json). W próbie archiwalnej szczyt alokacji K2 wraz z instrumentacją wzrósł. Oszczędności dotyczą obliczeń. Brak dowodu oszczędności całej sesji LIVE, przewagi modeli i kwalifikacji produkcyjnej.

## Odtworzenie i instalacja

W czystej kopii uruchom `python -B -m unittest discover`, `python -B -m unittest discover -s research/r27/evidence -p "test_r27_p*.py"` oraz `python -B -m research.r27.guarded_k2`. Testy obejmują starszy algorytm, K2, wymianę generacji, obsługę STOP, przejścia między wersjami i wycofanie przy błędzie. Na Windows buduj przez build.ps1 i sprawdź check_package.py. Dla instalacji z przypiętym czytnikiem użyj opcji InstalledReaderHash oraz weryfikacji --retained. Test interfejsu --check przeprowadź na osobnej kopii z syntetyczną historią.

Stosuj [procedurę pilota](docs/pilot.md) i upgrade16.py. Weryfikuj oba manifesty przed przełączeniem. Zachowaj starsze silniki oraz kopię całego poprzedniego pakietu. Powrót przez zamianę kierunku aktualizacji z czystą kopią 16.0.9 jako źródłem. Bez przenoszenia danych, zmiany polityk, ARTEX ani instalacji czytnika.
