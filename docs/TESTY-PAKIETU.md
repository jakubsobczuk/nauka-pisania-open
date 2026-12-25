# Testy praktyczne gotowego pakietu

## Automatyczne testy E2E

Testy uruchamiają się po każdej budowie pakietu na dwóch niezależnych maszynach: Windows Server 2022 i Windows Server 2025. Sprawdzają pakiet z tego samego przebiegu, razem z raportem i sumami SHA-256. Z tych samych plików powstaje wydanie. Testy nie importują kodu źródłowego aplikacji.

- Sprawdzenie SHA-256 całego pakietu i zgodności EXE z raportem wydania.
- Uruchomienie wersji portable, odczyt rzeczywistych natywnych kontrolek i pomiar czasu do ekranu startowego.
- Próba przejścia fokusu klawiszem Tab poprzez komunikaty Win32 (wynik niepotwierdzony, jeśli runner nie udostępnia fokusu; nie jest to udawany pozytywny wynik).
- Wpisanie błędnego znaku i sprawdzenie komunikatu, poprawienie Backspace, wpisanie pojedynczych znaków pełnej lekcji, sprawdzenie historii.
- Sprawdzenie drugiej instancji, ponownego uruchomienia i trwałości danych.
- Instalacja, zgodność EXE, ćwiczenie, lokalizacja historii w APPDATA, ponowna instalacja tego samego wydania, ponowne uruchomienie i deinstalacja bez utraty postępów.
- Aktualizacja z wydanych wersji 1.0.0 i 1.0.1: stara wersja, ćwiczenie, nowa wersja na wierzch, zachowana historia i skróty pod dzisiejszą nazwą.
- Wywołanie oficjalnej DLL testIfRunning i sprawdzenie obecności głosów SAPI. To nie jest odsłuch mowy ani test fizycznej pracy NVDA.

Wyniki są raportowane osobno dla obu systemów jako JSON; zawierają identyfikator i commit testowanego pakietu. Raport nie zawiera prywatnych danych i powstaje również po błędzie wykonania testów. Testy można też uruchomić ręcznie, podając numer wcześniejszego udanego przebiegu z main.

## Próba integracji z uruchomionym NVDA (Windows Server 2025)

Dodatkowy krok pobiera oficjalne NVDA 2026.3.3 wyłącznie do jednorazowego runnera. Sprawdza SHA-256 z [oficjalnego wydania](https://github.com/nvaccess/nvda/releases/tag/release-2026.3.3), tworzy kopię przenośną w nowym folderze, uruchamia bez dodatków, sprawdza SDK RPC, polecenie speech i brailleMessage oraz obecność komunikatu końca lekcji w logu NVDA. Nie publikuje instalatora NVDA ani pełnego logu; raportuje jedynie wyniki. Nie ocenia słyszalności mowy i fizycznego monitora brajlowskiego.

## Czego te testy nie dowodzą

Windows Server nie jest Windows 10 ani Windows 11. Komunikaty Win32 nie zastępują fizycznej klawiatury, MSAA/UIA i czytnika ekranu. Nie testujemy słyszalności mowy, prawdziwego monitora brajlowskiego ani certyfikacji MSIX/Store. Próba aktualizacji obejmuje wersje 1.0.0 i 1.0.1.

Przed publikacją przeprowadź [testy ręczne](TESTY-RECZNE.md) na Windows 10 i 11. Wypełnij szczególnie: fokus i odczyt NVDA, aktywność brajla, mowa SAPI bez NVDA, odczyt instalatora, przejście profili, kopia zapasowa, praca w trybie offline, powiększenie i kontrast. Nie oznaczaj ich jako zaliczone bez rzeczywistego wykonania. Zanotuj system, NVDA, wersję programu, numer przebiegu, kroki i wynik. Testuj na osobnym profilu, nie usuwaj istniejących danych użytkownika.
