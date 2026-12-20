# R27-TC.001 — prerejestracja testu kontraktu transportowego

Data: 2026-12-20. Cel: zdiagnozować przyczynę zatrzymania R27.003-P1 na `response_binding`. Ten test jest wyłącznie kontrolą transportu i schematu odpowiedzi, nie próbą jakości modelu.

## Zakres
Dwa istniejące endpointy loopback na MOON: Bielik :18772 i GPT-OSS :8772. Najpierw GET /v1/models, potem dokładnie jedno krótkie neutralne wywołanie na każdy dostępny endpoint. Brak ponowień, brak SaaS, brak danych Q01–Q06 ani innych faktów z R27.003-P1. Każdy model otrzymuje wyłącznie polecenie zwrócenia JSON {"decision":"OK"}.

## Kryteria
Dla każdego endpointu niezależnie zapisać: dostępność, zwrócony identyfikator modelu, czy identyfikator odpowiedzi jest identyczny, finish_reason, czy odpowiedź parsuje się jako dokładny obiekt JSON z decision="OK", tokeny jeżeli serwer je raportuje i opóźnienie. Odpowiedź niezgodna pozostaje niezgodna; nie naprawiać ani nie ponawiać. Brak metryki = null.

## Przerwanie i interpretacja
Brak modelu, błąd HTTP, timeout lub niepoprawne wiązanie kończy wyłącznie dany endpoint. Nie wysyłać dalej żadnych danych z P1. Wyniki służą wyłącznie ustaleniu zachowania transportu. Powodzenie nie potwierdza hipotezy R27 ani jakości rozumowania. Niepowodzenie potwierdza jedynie problem kontraktu dla tej konfiguracji serwera.

Runner: R27-TC.001.py. Limit odpowiedzi: 16 tokenów. Timeout: 20 s.