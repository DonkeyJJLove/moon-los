# 16.0.12 DEV FIX — autonomiczne dochodzenie wybranego okna

## Problem operatora

Pierwsze wydanie 16.0.12 prezentowało rekonstrukcję w sposób mieszający historyczną klasyfikację masek, odpowiedzi modeli i właściwe ustalenia dowodowe. Słabsze modele otrzymywały zbyt mały lub niejednoznaczny kontekst. Raport nie rozdzielał dostatecznie relacji potwierdzonych od narracji modelu.

## Dostarczona funkcja

W osobnej karcie „Dochodzenie autonomiczne” operator uruchamia analizę wybranego okna. Silnik:

- czyta lokalne dzienniki w zakresach 60, 300 i 900 sekund, bez zapisu;
- zachowuje pełne pola wybranych zdarzeń i maksymalnie 512 wpisów na kanał;
- porządkuje rekordy według czasu obserwacyjnego, kanału i identyfikatora;
- buduje bezstronny graf dowodowy i stronicuje kontekst bez utraty rekordów;
- wiąże procesy wyłącznie przy zgodności PID, obrazu, dostawcy, kanału i kolejności;
- wiąże BITS 3→4 po jobId oraz 59→60 po transferId, bez łączenia typów;
- wymaga zgodności Bielika i GPT-OSS z niezależnie wyznaczonymi relacjami;
- oznacza tekst modeli jako niezweryfikowaną hipotezę;
- odrzuca nieaktualny skrót migawki, sprzeczne rekordy i niepełny odczyt;
- kończy backend po maksymalnie 110 sekundach, przed limitem interfejsu 125 sekund.

Funkcja pozostaje doradcza. Nie przypisuje intencji, sprawcy ani przyczyny. Nie wykonuje reakcji i nie zmienia Windows.

## Dowód kwalifikacyjny

Na MOON wykonano trzy odtworzenia historyczne jako zwykły operator. Przypadek bez rekordów zakończył się bez wywołań modeli. Dwa przypadki BITS dały po dwie relacje, łącznie 4/4 zgodne z niezależnym odczytem surowego XML Windows. Brak odrzuconych roszczeń modeli. Czasy backendu wyniosły 1,17 s, 9,81 s i 11,65 s.

Pełna ścieżka C# → pakietowy Python → Bielik/GPT-OSS → raport związany SHA przeszła w 17,6 s bez uprawnień administratora. Pełna regresja: 477/477. Testy ukierunkowane: 49/49. Aktualizator i rollback: 13/13. Kontrolowany hotfix i powrót wykonano na kopiach rzeczywistych pakietów z zachowaniem historii.

Publiczne dane zbiorcze: [R27-160012-FIX.json](research/r27/evidence/R27-160012-FIX.json).

## Ograniczenia

Security i Sysmon są filtrowane do wskazanych identyfikatorów zdarzeń. Sysmon może być nieobecny. Potwierdzone relacje BITS nie dowodzą wspólnej przyczyny ani złośliwości. Pomiar CPU obejmuje klienta Python, nie pełne procesy modeli. GPU, energia i pełny RAM nie zostały zmierzone. Wynik nie dowodzi przewagi C>B ani kwalifikacji całego programu R27.