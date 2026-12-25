# Szybki start – Nauka pisania

## Przygotowanie

Do nauki wystarczy Windows 10 lub 11 x64 i klawiatura. Zainstaluj NVDA, jeżeli chcesz korzystać z czytnika ekranu. Bez niego program mówi polskim głosem Windows.

1. Wejdź na [stronę najnowszego wydania](https://github.com/jakubsobczuk/nauka-pisania-open/releases/latest).
2. Pobierz instalator, którego nazwa kończy się na `Setup-x64.exe`, i uruchom go. Możesz też pobrać wersję przenośną w pliku ZIP i rozpakować ją w całości do zwykłego folderu. Nie uruchamiaj programu prosto z archiwum.
3. W wersji przenośnej zostaw bibliotekę NVDA, podręcznik i licencje obok programu. Instalator umieści je sam.
4. Uruchom NVDA, a potem Naukę pisania. Program nie ma podpisu cyfrowego, więc Windows może pokazać ostrzeżenie. Nie wyłączaj Defendera ani SmartScreen.

## Pierwsza lekcja

1. Na ekranie startowym przechodź między opcjami klawiszami Tab i Shift+Tab, wybierz opcję Enterem.
2. Użyj Shift+F1, aby przejść pierwsze kroki. Ctrl+K otworzy poznawanie klawiatury.
3. Ctrl+F pozwala wyszukać lekcję po poziomie, temacie i nazwie. F2 odczytuje wzorzec, F4 stan ćwiczenia, F5 ostatni komunikat.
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
- Zgłoszenie błędu powinno zawierać wersję programu (Ctrl+Shift+A), wersję Windows i NVDA, kroki odtworzenia oraz oczekiwany i rzeczywisty wynik. Nie przesyłaj danych ucznia, tekstów ćwiczeń ani całego dziennika bez sprawdzenia jego zawartości.

## Status

Program sprawdzają testy automatyczne, także z prawdziwym NVDA. Nie zastępują one prób na każdym czytniku i monitorze brajlowskim. Jeśli coś nie działa, [zgłoś to](https://github.com/jakubsobczuk/nauka-pisania-open/issues).
