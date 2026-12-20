# R27-TC.002 — prerejestracja powtórzonej kontroli transportu

Data: 2026-12-20. Kontynuacja diagnostyki po R27-TC.001: Bielik przeszedł neutralny JSON przy limicie 16 tokenów; GPT-OSS osiągnął finish_reason=length przy tym limicie. TC.002 sprawdza oba endpointy po jednym razie przy limicie 256 tokenów, zgodnym z kwalifikacją P0. Nie jest to wznowienie P1.

Zakres identyczny funkcjonalnie z TC.001: GET modeli oraz jedno neutralne wywołanie z żądaniem {"decision":"OK"} na endpoint, bez danych z P1. Sprawdzać identyfikator, finish_reason, ścisły JSON, tokeny i czas. Brak ponowień, bez SaaS. Sukces kwalifikuje tylko transport i schemat dla tego limitu; nie orzeka o jakości modeli ani P1.
