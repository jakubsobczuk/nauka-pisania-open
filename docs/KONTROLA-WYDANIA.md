# Kontrola przed wydaniem

## Automatyczna weryfikacja

Każda zmiana na `main`, każdy pull request i każdy tag `v*` uruchamia te same kontrole:

- kod (ruff), pisownia i kolejność lekcji;
- pełne testy w Windows;
- budowa EXE, ZIP, instalatora i testowego MSIX, diagnostyka spakowanego programu, instalacja, odinstalowanie i skan Defender;
- [praktyczne testy gotowego pakietu](TESTY-PAKIETU.md), także z prawdziwym NVDA i z aktualizacją z wersji 1.0.0 i 1.0.1;
- budowa biblioteki NVDA z samego archiwum źródeł dołączanego do wydania.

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
- [ ] Prawa do treści lekcji oraz wszystkich elementów wydania.
- [ ] Wybór procesu podpisania, a po podpisaniu sprawdzone podpisy Authenticode, SHA-256 i skan końcowych plików.

## Źródła biblioteki NVDA

Oficjalny SDK 2026.3.3 oraz DLL x64 pozostają niezmienione. Producent dopuszcza rozpowszechnianie DLL na zasadach LGPL 2.1: [README API dla przypiętego commitu](https://github.com/nvaccess/nvda/blob/aeb7ab8b3511808fcf4919dc8a08707957f6c8c3/extras/controllerClient/readme.md). Licencja wymaga, żeby odbiorca dostał też źródła biblioteki.

Według [nvdaHelper/client/sconscript](https://github.com/nvaccess/nvda/blob/aeb7ab8b3511808fcf4919dc8a08707957f6c8c3/nvdaHelper/client/sconscript) biblioteka powstaje z plików client.cpp, winIPCUtils.cpp i winIPCUtils.h, z opisu interfejsu nvdaController.idl i nvdaController.acf, z listy funkcji nvdaControllerClient.def oraz z zasobu z numerem wersji. Wszystkie są w archiwum dołączanym do wydania. Nie ma w nim 14 podmodułów repozytorium NVDA, ale biblioteka z żadnego nie korzysta. Potrzebuje ich dopiero polecenie producenta scons source client, bo buduje też inne części NVDA.

Sprawdza to [zbuduj_klienta_nvda.py](../store/zbuduj_klienta_nvda.py). Przy każdej zmianie GitHub Actions buduje nim bibliotekę z samego archiwum i porównuje ją z oficjalną: funkcje, biblioteki systemowe i odpowiedź na pytanie, czy NVDA działa. Bez tego wydanie nie powstanie. To sprawdzenie techniczne, a nie opinia prawna.

## Aktualizacja w przyszłości

Sprawdź aktualność liczby lekcji w dokumentacji i zaktualizuj zależności świadomie. Nie używaj tego samego numeru dla różnych wydań. Kompilacje z tym samym numerem odróżnia commit i identyfikator przebiegu w raporcie.
