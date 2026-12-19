# Weryfikacja publikacji · 19.12.2026

Sprawdzany commit: [6942101b4000c3e94d56cbad2d4f0b8e00cad1db](https://github.com/DonkeyJJLove/moon-los/commit/6942101b4000c3e94d56cbad2d4f0b8e00cad1db). Świeże drzewo w odrębnym katalogu roboczym na Windows; bez aktualizacji instalacji operatora. Następny commit dokłada wyłącznie niniejszą dokumentację i odnośnik.

| Kontrola | Wynik |
|---|---|
| Odczyt wszystkich dziewięciu zmienionych plików z opublikowanego commitu | Zgodne z przygotowaną treścią |
| Syntetyczny test kontraktu przyczynowości | 1/1 OK, również na Windows |
| `python -B -m unittest discover` | 274/274 OK (13,504 s) |
| `build.ps1` | OK, 16.0.6.0 |
| `check_package.py` | OK: 13 plików silnika, 3 zasoby, 15 przypięć, 7 osobnych modułów areny |
| Izolowany `MOON-LOS.exe --check` na syntetycznej, zatrzymanej historii | **Kod 12 — niezaliczony na koncie usługi** |

W ostatniej próbie `Tray.Query` zakończył się Win32Exception o braku pliku uruchamialnego. Potwierdzono, że konto usługi SYSTEM nie ma wymaganego interpretera Python 3.12 w swoim katalogu LocalApplicationData, podczas gdy interpreter istnieje w profilu operatora. Zmiana zmiennej środowiskowej tylko dla procesu nie zmieniała lokalizacji zwracanej przez Windows. Nie zmieniano profilu systemowego, uprawnień, ustawień ani instalacji. Wymagany jest odrębny test --check w profilu operatora; nie przedstawiamy wyniku jako pełnego odbioru Windows.

Dotychczasowy proces aplikacji pozostał uruchomiony. Nie zainstalowano nowego czytnika ani nie aktywowano pakietu, a wersja 16.0.6 DEV pozostaje bez zmian. Badanie R21-LIVE jest osobnym prototypem i zachowuje wszystkie ograniczenia opisane w [raporcie](README.md).
