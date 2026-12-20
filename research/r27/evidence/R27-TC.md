# R27-TC.001 / TC.002 — wynik diagnostyki transportu

Cel obu kontroli: rozdzielić błąd kontraktu endpointu od niedostatecznego limitu wyjścia, po UNKNOWN R27.003-P1. Testy użyły wyłącznie neutralnego polecenia zwrócenia {"decision":"OK"}; nie zawierały Q01–Q06 i nie oceniały jakości rozumowania.

## TC.001 — limit 16 tokenów

Bielik: identyfikator zgodny, finish_reason=stop, ścisły JSON poprawny, prompt/completion tokens 30/8, opóźnienie 128 ms. GPT-OSS: identyfikator zgodny, finish_reason=length, JSON niekompletny, 89/16 tokenów, 145 ms. Wynik endpointu GPT-OSS niekwalifikujący przy limicie 16.

## TC.002 — limit 256 tokenów

Bielik: identyfikator zgodny, stop, JSON poprawny, 30/8 tokenów, 75 ms. GPT-OSS: identyfikator zgodny, stop, JSON poprawny, 89/67 tokenów, 237 ms. Oba endpointy spełniły neutralny kontrakt przy tym limicie.

## Interpretacja

TC.001 potwierdza, że 16 tokenów nie wystarczało GPT-OSS dla tego żądania. TC.002 potwierdza prawidłowe działanie identyfikatora, zakończenia i JSON przy 256 tokenach. P1 używała limitu 64, a jej pierwsza odpowiedź nie została zwrócona. Nie można z tych prób rozstrzygnąć, czy P1 zatrzymała się przez limit 64, inny finish_reason lub odmienność odpowiedzi. R27.003-P1 pozostaje UNKNOWN; nie wykonano ponowienia.

CPU/GPU/RAM niezmierzone. Opóźnienia dotyczą pojedynczych neutralnych żądań, nie pełnego kosztu cyklu.
