"""Raport kompilacji testowej: rozmiary, wersje i pomiar diagnostyki EXE."""
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from wersja_exe import WERSJA_PUBLICZNA
from lekcje import LEKCJE_PROGRAMU

PLIKI = (
    "NaukaPisania.exe", "NaukaPisania-Publiczna-TEST.zip",
    "NaukaPisania-Publiczna-TEST-Setup-x64.exe",
    "NaukaPisania-Publiczna-TEST.msix", "NaukaPisania-Source.zip",
    "NVDA-2026.3.3-upstream-source.zip", "defender-report.json",
)


def sprawdz_diagnostyke(dane, ile_lekcji):
    if not (dane.get("ok") is True and dane.get("wariant_publiczny") is True
            and dane.get("sapi") is True and dane.get("podrecznik") is True
            and dane.get("wersja") == WERSJA_PUBLICZNA
            and dane.get("nvda_dll") == ["nvdaControllerClient.dll"]
            and dane.get("lekcje") == ile_lekcji):
        raise ValueError("Diagnostyka EXE nie zgadza się ze źródłami.")


def zmierz(exe, ile_lekcji):
    czasy = []
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(3):
            raport = Path(tmp) / f"diagnostyka-{i}.json"
            start = time.perf_counter()
            subprocess.run([str(exe), "--sprawdz-pakiet", str(raport)],
                           timeout=90, check=True)
            czasy.append(round(time.perf_counter() - start, 3))
            sprawdz_diagnostyke(json.loads(raport.read_text(encoding="utf-8")), ile_lekcji)
    return czasy


def spis_plikow(folder):
    wynik = {}
    for nazwa in PLIKI:
        plik = folder / nazwa
        with plik.open("rb") as f:
            suma = hashlib.file_digest(f, "sha256").hexdigest()
        wynik[nazwa] = {"bajty": plik.stat().st_size, "sha256": suma}
    return wynik


def main(folder):
    folder = Path(folder).resolve()
    exe = folder / "NaukaPisania.exe"
    czasy = zmierz(exe, len(LEKCJE_PROGRAMU))
    raport = {
        "wersja": WERSJA_PUBLICZNA,
        "kanal": "test, bez podpisu i bez automatycznej publikacji",
        "commit": os.environ.get("GITHUB_SHA"),
        "run_id": os.environ.get("GITHUB_RUN_ID"),
        "liczba_lekcji": len(LEKCJE_PROGRAMU),
        "pliki": spis_plikow(folder),
        "diagnostyka_exe": {
            "sekundy": czasy, "mediana_s": statistics.median(czasy),
            "zakres": "Uruchomienie procesu, rozpakowanie EXE, importy i diagnostyka DLL/SAPI; nie czas pojawienia się okna.",
        },
        "python": sys.version.split()[0],
        "zaleznosci_srodowiska": {
            d.metadata["Name"]: d.version for d in importlib.metadata.distributions()
        },
    }
    tekst = json.dumps(raport, ensure_ascii=False, indent=2, sort_keys=True)
    (folder / "raport-wydania.json").write_text(tekst + "\n", encoding="utf-8")
    # Plik pozostaje czytelny w UTF-8. Log Windows może używać CP1252.
    print(json.dumps(raport, ensure_ascii=True, indent=2, sort_keys=True))


if __name__ == "__main__":
    main(sys.argv[1])
