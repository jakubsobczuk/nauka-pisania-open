# Kontrola przed wydaniem

## Automatyczna weryfikacja

Każda zmiana na `main`, każdy pull request i każdy tag `v*` uruchamia te same kontrole:

- kod (ruff), pisownia i kolejność lekcji;
- pełne testy w Windows;
- budowa EXE, ZIP, instalatora i testowego MSIX, diagnostyka spakowanego programu, instalacja, odinstalowanie i skan Defender;
- [praktyczne testy gotowego pakietu](TESTY-PAKIETU.md), także z prawdziwym NVDA i z aktualizacją z wersji 1.0.0.

Osobny workflow sprawdza podatności zależności przy każdej zmianie i raz w tygodniu. Wydanie powstaje samo po wysłaniu taga, ale dopiero gdy wszystkie kontrole się udadzą. [Jak wydać nową wersję](PUBLIKACJA.md).

- Wersja produktu pochodzi z src/wersja_exe.py. Instalator i manifest MSIX otrzymują ją z tego samego modułu.
- Konkretne wersje bezpośrednich i pośrednich zależności Windows/Python 3.12 zapisano w requirements.txt i constraints.txt. To ograniczenia wersji, nie blokada hashy wszystkich wheel ani gwarancja identycznych bajtów kompilacji.
- Kroki GitHub Actions są przypięte do pełnych identyfikatorów commitów z oficjalnych wydań.
- Raport wydania zawiera commit, numer przebiegu, wersje zależności, wielkości plików, SHA-256 i trzy pomiary czasu diagnostyki EXE. Nie są to pomiary czasu pojawienia się GUI ani praca z rzeczywistym NVDA.
- Raport jest przeznaczony do porównania kolejnych kompilacji na porównywalnym środowisku; runner jest współdzielony, a Defender i pamięć podręczna mogą wpływać na wynik.

## Do potwierdzenia ręcznie

Tych rzeczy automat nie sprawdza. Zaznacz je dopiero po wykonaniu.

- [ ] Ręczne testy na Windows 10 i 11, z NVDA, rzeczywistym monitorem brajlowskim i bez NVDA (SAPI).
- [ ] Instalacja i aktualizacja bez administratora, zachowanie danych, obsługa klawiaturą i działanie offline.
- [ ] Wielkości czcionek, kontrast, odczyt kontrolek i kolejność fokusu.
- [ ] Prawa do treści lekcji oraz wszystkich elementów wydania i kompletność źródeł bibliotek (zobacz niżej).
- [ ] Wybór procesu podpisania, a po podpisaniu sprawdzone podpisy Authenticode, SHA-256 i skan końcowych plików.

## NVDA i kompletność odpowiadających źródeł

Oficjalny SDK 2026.3.3 oraz DLL x64 pozostają niezmienione. Dokumentacja producenta dopuszcza dystrybucję DLL na zasadach LGPL 2.1: [README API dla przypiętego commitu](https://github.com/nvaccess/nvda/blob/aeb7ab8b3511808fcf4919dc8a08707957f6c8c3/extras/controllerClient/readme.md).

Sprawdzono drzewo upstream o commicie aeb7ab8b3511808fcf4919dc8a08707957f6c8c3. Zawiera 14 wpisów podmodułów, których zawartości standardowy ZIP GitHub nie zawiera. Skrypt [nvdaHelper/client/sconscript](https://github.com/nvaccess/nvda/blob/aeb7ab8b3511808fcf4919dc8a08707957f6c8c3/nvdaHelper/client/sconscript) kompiluje client.cpp, winIPCUtils.cpp, stuby MSRPC z IDL/ACF oraz zasób projektu i linkuje user32/rpcrt4. Nie rozstrzyga to jeszcze wszystkich zależności procesu budowania opisanego przez producenta jako scons source client.

Do sprawdzenia zostają: przypięty checkout z podmodułami według [.gitmodules](https://github.com/nvaccess/nvda/blob/aeb7ab8b3511808fcf4919dc8a08707957f6c8c3/.gitmodules), lista faktycznie koniecznych zależności, możliwość odtworzenia oficjalnego klienta z tych źródeł oraz licencje komponentów Python, wx i pywin32. Repozytorium i wydanie 1.0.0 są publiczne od 24 grudnia 2026, więc warto zrobić to najpierw. Archiwum upstream dołączone do wydania nie potwierdza jeszcze kompletności źródeł. To przegląd techniczny, a nie opinia prawna.

## Aktualizacja w przyszłości

Sprawdź aktualność liczby lekcji w dokumentacji i zaktualizuj zależności świadomie. Nie używaj tego samego numeru dla różnych wydań. Kompilacje z tym samym numerem odróżnia commit i identyfikator przebiegu w raporcie.
