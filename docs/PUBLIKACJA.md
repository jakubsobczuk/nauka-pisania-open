# Budowanie i publikacja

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

GitHub Actions tworzy pakiet i raport Defender, testuje instalację i deinstalację, oblicza SHA-256 i udostępnia artefakt testowy, bez automatycznego publikowania wydania. Nie uruchamiaj samodzielnego EXE bez jego DLL i plików licencyjnych.

Przed pierwszym wydaniem: przetestuj na rzeczywistym Windows z NVDA i monitorem brajlowskim, sprawdź mowę SAPI, instalację i własne profile, zweryfikuj licencje oraz kompletność źródeł NVDA; po akceptacji właściciela przygotuj publiczne repozytorium i wniosek SignPath. Publikuj tylko wersję o nowym, jednoznacznym numerze. MSIX z tożsamością testową nie jest pakietem do Store.

Zobacz [procedurę podpisywania](../store/SIGNPATH.md), [licencje NVDA](../store/PRAWA-PUBLICZNE.md) i [testy ręczne](TESTY-RECZNE.md).

Zobacz [listę kontroli wydania](KONTROLA-WYDANIA.md). Raport JSON w artefakcie identyfikuje konkretny build i zawiera pomiar uruchomienia diagnostyki, a nie czas pojawienia się GUI.
