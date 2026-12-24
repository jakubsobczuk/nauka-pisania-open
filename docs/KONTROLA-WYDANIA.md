# Kontrola przed wydaniem 1.0.0

## Automatyczna weryfikacja

Każdy przebieg Windows sprawdza kod, buduje kandydat EXE, ZIP portable, instalator i testowy MSIX, przeprowadza diagnostykę spakowanego programu, test instalacji/deinstalacji oraz skan Defender. Osobny workflow sprawdza podatności zależności.

- Wersja produktu pochodzi z src/wersja_exe.py. Instalator i manifest MSIX otrzymują ją z tego samego modułu.
- Konkretne wersje bezpośrednich i pośrednich zależności Windows/Python 3.12 zapisano w requirements.txt i constraints.txt. To ograniczenia wersji, nie blokada hashy wszystkich wheel ani gwarancja identycznych bajtów kompilacji.
- Oficjalne kroki GitHub Actions zostały przypięte do pełnych identyfikatorów commitów zweryfikowanych w logu udanej kompilacji.
- Raport wydania zawiera commit, numer przebiegu, wersje zależności, wielkości plików, SHA-256 i trzy pomiary czasu diagnostyki EXE. Nie są to pomiary czasu pojawienia się GUI ani praca z rzeczywistym NVDA.
- Raport jest przeznaczony do porównania kolejnych kompilacji na porównywalnym środowisku; runner jest współdzielony, a Defender i pamięć podręczna mogą wpływać na wynik.

## Bramy przed publikacją (wymagają ręcznego potwierdzenia)

- [ ] Zaliczone testy Windows i audyt zależności dla dokładnego commitu.
- [ ] Ręczne testy na Windows 10 i 11, z NVDA, rzeczywistym monitorem brajlowskim i bez NVDA (SAPI).
- [ ] Instalacja/aktualizacja bez administratora, zachowanie danych, obsługa klawiaturą i działanie offline.
- [ ] Wielkości czcionek, kontrast, odczyt kontrolek i kolejność fokusu zweryfikowane praktycznie.
- [ ] Potwierdzone prawa do treści lekcji oraz wszystkich elementów wydania i kompletność odpowiadających źródeł bibliotek (zobacz niżej).
- [ ] Zgoda właściciela na upublicznienie repozytorium i wybór procesu podpisania.
- [ ] Po podpisaniu sprawdzone podpisy Authenticode, SHA-256 i skan końcowych plików, przygotowane informacje o wydaniu.
- [ ] Po zaakceptowaniu pierwszej stabilnej wersji utworzony tag v1.0.0 zgodny z metadanymi pliku, wydanie GitHub Releases z instalatorem oraz ZIP portable (nie testowym MSIX).

## NVDA i kompletność odpowiadających źródeł

Oficjalny SDK 2026.3.3 oraz DLL x64 pozostają niezmienione. Dokumentacja producenta dopuszcza dystrybucję DLL na zasadach LGPL 2.1: [README API dla przypiętego commitu](https://github.com/nvaccess/nvda/blob/aeb7ab8b3511808fcf4919dc8a08707957f6c8c3/extras/controllerClient/readme.md).

Sprawdzono drzewo upstream o commicie aeb7ab8b3511808fcf4919dc8a08707957f6c8c3. Zawiera 14 wpisów podmodułów, których zawartości standardowy ZIP GitHub nie zawiera. Skrypt [nvdaHelper/client/sconscript](https://github.com/nvaccess/nvda/blob/aeb7ab8b3511808fcf4919dc8a08707957f6c8c3/nvdaHelper/client/sconscript) kompiluje client.cpp, winIPCUtils.cpp, stuby MSRPC z IDL/ACF oraz zasób projektu i linkuje user32/rpcrt4. Nie rozstrzyga to jeszcze wszystkich zależności procesu budowania opisanego przez producenta jako scons source client.

Przed dystrybucją sprawdzić przypięty checkout z podmodułami według [.gitmodules](https://github.com/nvaccess/nvda/blob/aeb7ab8b3511808fcf4919dc8a08707957f6c8c3/.gitmodules), listę faktycznie koniecznych zależności i możliwość odtworzenia oficjalnego klienta z odpowiadających źródeł. Zapewnić odbiorcom wymagane źródła i warunki LGPL, zweryfikować również licencje komponentów Python/wx/pywin32. Samo dołączenie obecnego ZIP upstream nie jest potwierdzeniem kompletności. Do czasu weryfikacji pozostawić repozytorium oraz artefakty prywatne. Nie traktować tego technicznego przeglądu jako opinii prawnej.

## Aktualizacja w przyszłości

Przy zmianie wersji zmień src/wersja_exe.py i CHANGELOG.md, sprawdź aktualność liczby lekcji w dokumentacji, zaktualizuj zależności świadomie, uruchom pełny workflow i przetestuj instalację. Nie używaj tego samego stabilnego numeru dla różnych wydań. Kandydatów testowych odróżnia commit i identyfikator przebiegu w raporcie. Przebiegi CI nie tworzą publicznych wydań automatycznie.
