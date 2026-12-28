# Aktualizacja 16.0.6 DEV · 17 grudnia 2026

**Dopisek 28.12.2026:** [16.0.13 DEV / K5C](../r27/evidence/R27.010-K5C-CHECKPOINT.md) koncentruje się na rekonstrukcji operatorskiej i zachowaniu częściowych ustaleń, nie stanowi wyniku czteroramiennej kwalifikacji R21. Progi i niezależność pozostają zamrożone; nie przenosić wyniku funkcjonalnego na twierdzenie o przewadze całego systemu.

Wersja 16.0.6 włącza zweryfikowaną bezstratną faktoryzację S2-G z poniższego historycznego doświadczenia. Wydanie DEV nie oznacza kwalifikacji R21; [plan kontynuacji D28–D31](ROADMAP-16.0.6.md). D25–D27 dotyczą niezależnego materiału transakcyjnego; nie zostały automatycznie podłączone do monitora Windows. Poniższe opisy decyzji 16.0.5 pozostają historią badania.

## Uzupełniające badania przyczynowości · 19.12.2026

[MOON-live-causal-v2: rzeczywisty aktor, kontrprzykłady i koszt dowodowy](live-causal-2026-12-19/README.md) — 200 epizodów, 333 rzeczywiste odpowiedzi Bielika, 464 trwałe efekty w odrębnej usłudze; 29 fałszywych przypisań po ablacji dziennika wykorzystania decyzji i 0 z dziennikiem. [Poprzedzająca seria syntetyczna i modelowa](live-causal-2026-12-19/preceding-experiments.md). Dwa badania uzupełniające nie zastępują D28–D31 ani bramki R21.

# R21 · development evidence: exact factorization of S2-G

## Wniosek (17 grudnia 2026)

Kandydat do następnej wersji MOON ŁOŚ **nie jest jeszcze silnikiem wydania**.
Wynik dotyczy oszczędności obliczeń już istniejącej projekcji S2-G.
Nie jest kwalifikacją pełnego R21, dowodem wykrywania ukrytego AI, pomiaru
Collector ani przewagi operacyjnej przy równym budżecie systemowym.

Problem operatora: koszt ponownego odtworzenia widoku historycznego.
Źródło: zakończone okna czterech kanałów Windows. Obiekt: para (kanał, grupa
ID/poziom) i zamrożona historia danego okna. Możliwy błąd: utożsamienie
dwóch odrębnych grup z identycznym profilem, zmiana rozstrzygnięcia remisu,
zaokrąglenia, przypisania aktywnej komórki lub uzupełnienie luki. Test:
porównanie pełnych struktur wyjściowych obu metod z zachowaniem identyfikatorów,
a następnie pełne odtworzenie w jednej transakcji tylko do odczytu.

## Konstrukcja

Dla ustalonego celu y oraz predyktora x i dwóch rozłącznych zbiorów F,V
liczebności komórek są określone przez ich przecięcia z x, y oraz x&y.
W komórce dopełniającej x liczebności otrzymujemy odejmując odpowiadające
liczebności od całości. Zatem ryzyko liścia, jego prognoza obecności i
nieobecności oraz błąd walidacyjny dają się policzyć raz, bez ponownego
wywołania funkcji straty dla odwróconych flag aktywności. Wywoływanie
pierwotnej straty liczebności treningowej nie zmienia decyzji S2-G, która
wybiera według walidacji.

Kandydat zachowuje kolejność kluczy, maski treningu i walidacji, wygładzanie,
kolejność dodawania dwóch składników błędu i porównanie round(alt,12).
Nie łączy tożsamości grup: współdzieli jedynie rachunek dla jednakowych
wektorów x, w obrębie jednego celu. Obowiązuje pierwotny limit 24 grup
i minimalnie 20 okien. Nie zmieniono wejścia, sensora, modelu ani rejestru.
Wariant z tabelą wszystkich symetrycznych przecięć również jest równoważny,
ale ma większy koszt na tym profilu i nie jest rekomendowany.

## Wynik

Referencja: publiczny i zainstalowany plik semantics.py z 16.0.5 DEV,
SHA-256 11dd917e140b4a027967f17e6c2112bc79a8d763852753452f6b6e065d375632
(identyczne bajty). Python 3.13.13, Windows. Próba zatrzymana; monitor
i jego bazy niezmienione. Raport nie zawiera danych źródłowych ani identyfikatorów.

| Pomiar | Referencja | Wariant bez tabeli par |
|---|---:|---:|
| Pełny replay, okna | 1265 | 1265 |
| Rzeczywiste wywołania S2-G | 1136 | 1136 |
| Niezgodności pełnego wyniku replay (równość obiektów Python) | — | 0 |
| CPU mediana jednej serii 1136 wywołań | 220,70 ms | 100,91 ms |
| Mediana sparowanej oszczędności CPU | — | 54,44% |
| Najmniejsza oszczędność w 12 powtórzeniach | — | 51,55% |

Pomiar CPU: 12 bloków, po 12 przejść przez te same 1136 historii w każdym
bloku; kolejność trzech ramion losowana ze stałym ziarnem. Dane wejściowe
zamrożone w pamięci, wyniki sprawdzane poza pomiarem. Timer CPU Windows
ma skok 15,625 ms, dlatego blok obejmuje 12 pełnych przejść. Mediana
sparowanych względnych oszczędności nie jest ilorazem oddzielnych median.
Pojedynczy pełny replay miał czasy ścienne 1195,03 ms, 1014,16 ms dla
tabeli par i 1037,98 ms bez tabeli; te trzy pojedyncze pomiary **nie**
stanowią podstawy twierdzenia o przyspieszeniu całej aplikacji.

Wcześniejsza próbka 232 historii, 208 niepustych kwalifikujących się,
dawała 58,42% mediany oszczędności CPU w ramieniu bez tabeli par
(12 bloków po 24 przejścia). Próba syntetyczna: 600 historii,
546 kwalifikujących się i zero rozbieżności dla obu wariantów. Wyniki
nie są niezależnymi incydentami; nie należy wyliczać z nich istotności R21.

## Odtworzenie

Z repozytorium z odpowiadającą pinowi wersją pliku semantics.py:

```console
python -B research/r21/s2g_experiment.py --engine . --repeats 1
python -B research/r21/s2g_experiment.py --engine <engine16.0.5> --database <data.sqlite>
python -B research/r21/s2g_replay_verify.py <dist>
```

Ostatnie dwie komendy służą wyłącznie lokalnie uprawnionemu operatorowi
do otwarcia bazy w trybie read-only; zbierają agregaty, nie eksportują
zdarzeń. Skrypt replay wymaga silnika 16.0.5 oraz kompletnej próby
obsługiwanej przez shadow_replay. [Surowe czasy i agregaty](measurements.json).
[Odrębne doświadczenie D6C na publicznych logach HDFS](https://github.com/DonkeyJJLove/do-t-log-observatory/blob/f5bb7b9448451226b87da977bbfd5095e9cb592f/docs/r21-d6c-factorized-computation.md).

## Decyzja o wydaniu

Pozostawiono 16.0.5 DEV oraz wszystkie poprzednie wersje. Kandydat
nie jest importowany przez aplikację i nie wchodzi do manifestu pakietu.
Przed integracją i wydaniem wymagane są pełna regresja, Windows build
i check_package/--check, audyt poprawności wykresów oraz przyjęcie
wymaganej bramki R21 (niezależne scenariusze, realny tor OpenTelemetry
z równoważnym analitykiem i pełnym budżetem, ostatni ślepy test).

## Dalsze badania D7–D10 (17.12.2026)

[Realny tor OpenTelemetry Collector oraz selektywne obliczanie cech czasowych HDFS](https://github.com/DonkeyJJLove/do-t-log-observatory/blob/2d2c902f315023ec527e30ec4f33a04c5c582fff/docs/r21-d7-d10-collector.md). W osobnym eksperymencie D9 uzyskano 34,11% dodatkowej oszczędności CPU względem wcześniej zoptymalizowanego D6C (48/48 dodatnich bloków) bez zmiany prawdopodobieństw. Po uwzględnieniu wspólnego sprawnego odbiorcy i rzeczywistego Collectora D10 oszczędza 8,01% łącznego CPU wobec eager-factorized oraz 4,02% wobec D6C. Jest to dowód obliczeniowy dla przygotowanych HDFS, nie pomiar skuteczności systemu MOON. Nie zmieniono aplikacji, wersji ani dzienników. Następna seria R21 wymaga nowych, niezależnych jednostek z możliwością poprawy rozstrzygnięć o wymagane +10 pp.
