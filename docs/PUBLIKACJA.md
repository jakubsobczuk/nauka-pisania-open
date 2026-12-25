# Budowanie i publikacja

## Budowanie na własnym komputerze

Na Windows 10/11 x64, Python 3.12 i Inno Setup 6:

```powershell
python -m venv .venv-publiczna
.\.venv-publiczna\Scripts\python.exe -m pip install -r requirements.txt
.\.venv-publiczna\Scripts\python.exe scripts/test_windows.py
.\store\pobierz-nvda.ps1
.\.venv-publiczna\Scripts\python.exe store/publiczna.py nvda-sdk/controller.zip nvda-sdk/license.txt
$version = .\.venv-publiczna\Scripts\python.exe -c "import sys; sys.path.insert(0,'src'); import wersja_exe; print(wersja_exe.WERSJA_PUBLICZNA)"
& "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" "/DAppVersion=$version" instalator/NaukaPisaniaPubliczna.iss
```

W folderze `dist-publiczne` powstają `NaukaPisania-Windows-x64.zip` i `NaukaPisania-Setup-x64.exe`. Nie udostępniaj samego `NaukaPisania.exe`. Bez biblioteki NVDA obok mówi głosem systemowym i nie obsługuje brajla.

## Nowe wydanie

1. Zmień numer w `src/wersja_exe.py`.
2. Opisz zmiany w `CHANGELOG.md` pod nagłówkiem z tym numerem, na przykład `## 1.1.1`. Ten opis trafi na stronę wydania.
3. Scal zmiany do `main`, poczekaj na zielone testy i przejdź [listę kontroli](KONTROLA-WYDANIA.md).
4. Wyślij tag z tym samym numerem:

```powershell
git switch main
git pull
git tag v1.1.1
git push origin v1.1.1
```

GitHub Actions jeszcze raz wszystko buduje i sprawdza. Gdy testy przejdą, sam tworzy wydanie z dokładnie tych plików, które je przeszły. Są w nim instalator, ZIP, źródła programu, źródła biblioteki NVDA i sumy SHA-256. Gdy coś się nie uda albo tag nie pasuje do numeru programu, wydanie nie powstaje.

Po wydaniu dopisz jego instalator i sumę SHA-256 do próby aktualizacji w `.github/workflows/testy-gotowego-programu.yml`. Następna wersja będzie wtedy sprawdzana także na nim.

Nie używaj drugi raz tego samego numeru. MSIX z tożsamością testową nie jest pakietem do Store.

Zobacz też [procedurę podpisywania](../store/SIGNPATH.md), [licencje NVDA](../store/PRAWA-PUBLICZNE.md) i [testy ręczne](TESTY-RECZNE.md).
