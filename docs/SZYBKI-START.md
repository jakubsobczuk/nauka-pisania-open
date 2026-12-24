# Szybki start – Nauka pisania

## Przygotowanie

Do nauki wystarczy Windows 10 lub 11 x64 i klawiatura. Zainstaluj NVDA, jeżeli chcesz korzystać z czytnika ekranu. W przeciwnym razie program używa systemowej mowy SAPI.

1. Z artefaktu udanego przebiegu GitHub Actions pobierz archiwum testowe.
2. Rozpakuj je do zwykłego folderu. Wybierz instalator NaukaPisania-Publiczna-TEST-Setup-x64.exe lub rozpakuj cały ZIP portable. Nie uruchamiaj aplikacji bezpośrednio z archiwum.
3. W wersji portable pozostaw DLL NVDA, podręczniki i licencje w folderze programu. Instalator umieści je automatycznie.
4. Uruchom NVDA, a następnie NaukaPisania.exe. Wersja testowa nie ma podpisu cyfrowego; nie wyłączaj Defendera ani SmartScreen.

## Pierwsza lekcja

1. Na ekranie startowym przechodź między opcjami klawiszami Tab i Shift+Tab, wybierz opcję Enterem.
2. Użyj Shift+F1, aby przejść pierwsze kroki. Ctrl+K otworzy poznawanie klawiatury.
3. Ctrl+F pozwala wyszukać lekcję. F2 odczytuje wzorzec, F4 stan ćwiczenia, F5 ostatni komunikat.
4. W polu ćwiczenia pisz zgodnie z instrukcją. Ctrl+R powtarza lekcję, Ctrl+E cofa do błędu, Ctrl+N przechodzi do następnej lekcji.
5. Ctrl+Shift+H wraca do ekranu startowego. Ctrl+Shift+M otwiera Centrum nauki.

## Postępy i ustawienia

- Przed aktualizacją, zmianą komputera lub odinstalowaniem wykonaj kopię postępów: Ctrl+Shift+K.
- Użyj menu programu, aby zmienić sposób ogłaszania znaków, motyw, wielkość czcionki i ustawienia dźwięku.
- Więcej szczegółów: F1, pełny podręcznik z pakietu lub plik PODRECZNIK.md w repozytorium.

## Gdy coś nie działa

- Sprawdź, czy NVDA działa i czy plik nvdaControllerClient.dll znajduje się obok EXE.
- Sprawdź systemowe urządzenie odtwarzania dźwięku i ustawienia mowy.
- W razie problemu z instalacją sprawdź, czy rozpakowano cały pakiet. Upewnij się, że pobrano go z właściwego repozytorium i porównaj SHA-256 z plikiem SHA256SUMS.txt.
- Zgłoszenie błędu powinno zawierać wersję, identyfikator przebiegu z raport-wydania.json, Windows, wersję NVDA, kroki odtworzenia oraz oczekiwany i rzeczywisty wynik. Nie przesyłaj danych ucznia, tekstów ćwiczeń ani całego dziennika bez sprawdzenia jego zawartości.

## Status

To wersja testowa, bez gwarancji kompletnej zgodności z każdym czytnikiem i monitorem brajlowskim. Nie jest jeszcze wydaniem publicznym.
