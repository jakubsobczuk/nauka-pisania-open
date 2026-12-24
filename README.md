# Nauka pisania na klawiaturze

[English README](README.en.md) | [Szybki start](docs/SZYBKI-START.md)

Bezpłatna aplikacja edukacyjna dla Windows 10 i 11 (x64), projektowana z myślą o osobach niewidomych, słabowidzących i uczących się pisania bez patrzenia na klawiaturę. Działa lokalnie, bez konta i bez internetu podczas nauki.

## Pobieranie i instalacja

Projekt jest obecnie kandydatem do publikacji. [Przebiegi GitHub Actions](https://github.com/jakubsobczuk/nauka-pisania-open/actions) zawierają pakiety testowe po udanej kompilacji. Pobierz artefakt `NaukaPisania-Publiczna-TEST`, rozpakuj archiwum i uruchom instalator albo rozpakuj cały ZIP portable. DLL NVDA musi pozostać obok EXE. Program nie jest jeszcze podpisany. Nie wyłączaj zabezpieczeń Windows.

Docelowe stabilne wydania: [GitHub Releases](https://github.com/jakubsobczuk/nauka-pisania-open/releases). Nie ma jeszcze opublikowanego stabilnego wydania w tym repozytorium. Pakiet testowy zawiera raport z numerem wersji, commitem, sumami SHA-256, rozmiarami i pomiarami diagnostyki.

## Najważniejsze możliwości

- 582 stopniowane lekcje pisania, polskie znaki, cyfry, interpunkcja i teksty praktyczne.
- Dyktanda, ćwiczenia jednej ręki, skrótów klawiaturowych i trudnych znaków.
- Centrum nauki: test poziomujący, indywidualne kursy, cele i osobne lokalne profile.
- Statystyki, raporty nauczyciela, kopie postępów i import własnych ćwiczeń.
- Natywne kontrolki Windows, obsługa klawiaturą i współpraca z NVDA; skalowalna czcionka, kontrastowe motywy i wskazówki palców.

## Pierwsze kroki

Po uruchomieniu wybierz lekcję na ekranie startowym. Tab przenosi fokus, Enter uruchamia wybraną opcję, Escape zamyka okno. F1 otwiera pomoc, Shift+F1 pierwsze kroki, Ctrl+Shift+M Centrum nauki. Ctrl+Shift+A pozwala ręcznie sprawdzić aktualizacje. Więcej: [podręcznik użytkownika](PODRECZNIK.md).

Przed zmianą komputera lub wersji zrób kopię postępów (Ctrl+Shift+K). Wersja instalowana zapisuje nowe dane w profilu Windows, a przenośna może zapisywać je obok programu. Szczegóły: [prywatność](PRIVACY.md).

## Uruchamianie ze źródeł

Na Windows x64 z Pythonem 3.12:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src/main.py
```

Mowa: oficjalny NVDA Controller Client x64 (DLL w `dist-publiczne/` dla uruchomienia ze źródeł) lub systemowe SAPI. Testy: `python scripts/test_windows.py` na Windows. Budowanie: użyj `store/pobierz-nvda.ps1` i `store/publiczna.py`. Pełna procedura znajduje się w [instrukcji wydania](docs/PUBLIKACJA.md).

## Rozwój i wsparcie

- [Zgłaszanie błędów i propozycji](https://github.com/jakubsobczuk/nauka-pisania-open/issues)
- [Jak współtworzyć projekt](CONTRIBUTING.md)
- [Zmiany w wersjach](CHANGELOG.md)
- [Bezpieczeństwo](SECURITY.md)
- [Testy ręczne dostępności](docs/TESTY-RECZNE.md)
- [Lista kontroli przed publikacją](docs/KONTROLA-WYDANIA.md)
- [Licencja MIT](LICENSE) dla własnego kodu; [licencje zależności](THIRD_PARTY_NOTICES.md).

Autor: Jakub Sobczuk.
