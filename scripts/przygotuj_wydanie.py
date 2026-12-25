"""Pilnuje, żeby wydanie miało dobry numer i pliki, które przeszły testy.

Uruchamia to GitHub Actions po wysłaniu taga:
    python scripts/przygotuj_wydanie.py sprawdz v1.0.1
    python scripts/przygotuj_wydanie.py zloz v1.0.1 pakiet wydanie opis.md
"""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from wersja_exe import WERSJA_PUBLICZNA  # noqa: E402

SETUP = "NaukaPisania-Setup-x64.exe"
ZIP = "NaukaPisania-Windows-x64.zip"
ZRODLA = "NaukaPisania-Source.zip"
ZRODLA_NVDA = "NVDA-2026.3.3-upstream-source.zip"
WYDANIE = (SETUP, ZIP, ZRODLA, ZRODLA_NVDA)

OPIS = f"""Bezpłatny program do nauki pisania na klawiaturze dla Windows 10 i 11 (64-bit). Działa z NVDA i monitorem brajlowskim, a bez NVDA mówi głosem systemowym.

## Co pobrać

Wystarczy jeden z tych plików:

- `{SETUP}`: instalator. Nie wymaga uprawnień administratora. Jeśli masz już ten program, zainstaluj nową wersję na poprzedniej. Postępy zostaną.
- `{ZIP}`: wersja przenośna. Rozpakuj cały plik do zwykłego folderu i uruchom `NaukaPisania.exe`.

Program nie ma podpisu cyfrowego, więc Windows może pokazać ostrzeżenie. Nie wyłączaj ochrony Windows.

## Co się zmieniło

<zmiany>

## Pozostałe pliki

- `SHA256SUMS.txt`: sumy kontrolne plików z tego wydania.
- `{ZRODLA}`: kod źródłowy programu (licencja MIT).
- `{ZRODLA_NVDA}`: źródła biblioteki NVDA Controller Client (licencja LGPL 2.1).
"""


def zmiany(wersja, changelog):
    """Treść działu tej wersji z CHANGELOG.md."""
    for dzial in re.split(r"^## ", changelog, flags=re.M)[1:]:
        naglowek, _, tresc = dzial.partition("\n")
        if naglowek.split()[:1] == [wersja] and tresc.strip():
            return tresc.strip()
    raise ValueError(f"CHANGELOG.md nie opisuje wersji {wersja}.")


def sprawdz(tag, changelog=None):
    """Zwraca opis zmian. ValueError: tag nie pasuje do programu albo opisu."""
    if tag != "v" + WERSJA_PUBLICZNA:
        raise ValueError(f"Tag {tag} nie pasuje do wersji programu {WERSJA_PUBLICZNA}. "
                         "Numer jest w src/wersja_exe.py.")
    if changelog is None:
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    return zmiany(WERSJA_PUBLICZNA, changelog)


def suma(plik):
    with plik.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def zloz(pakiet, cel, commit, run_id):
    """Kopiuje pliki wydania i liczy sumy. Odrzuca pakiet z innej kompilacji."""
    raport = json.loads((pakiet / "raport-wydania.json").read_text(encoding="utf-8"))
    if (raport["wersja"], raport["commit"], raport["run_id"]) != (
            WERSJA_PUBLICZNA, commit, run_id):
        raise ValueError("Raport pakietu pochodzi z innej kompilacji.")
    cel.mkdir(parents=True)
    linie = []
    for nazwa in WYDANIE:
        sha = suma(pakiet / nazwa)
        if sha != raport["pliki"][nazwa]["sha256"]:
            raise ValueError(f"Plik {nazwa} jest inny niż w raporcie kompilacji.")
        shutil.copyfile(pakiet / nazwa, cel / nazwa)
        linie.append(f"{sha}  {nazwa}\n")
    (cel / "SHA256SUMS.txt").write_text("".join(linie), encoding="ascii", newline="\n")


def main(argumenty):
    if len(argumenty) < 2 or argumenty[0] not in ("sprawdz", "zloz"):
        raise SystemExit(__doc__)
    polecenie, tag, *sciezki = argumenty
    opis_zmian = sprawdz(tag)
    if polecenie == "zloz":
        pakiet, cel, opis = map(Path, sciezki)
        zloz(pakiet, cel, os.environ["GITHUB_SHA"], os.environ["GITHUB_RUN_ID"])
        opis.write_text(OPIS.replace("<zmiany>", opis_zmian), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
