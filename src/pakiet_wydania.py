"""Sumy SHA-256 wyłącznie dla jawnie wskazanych plików wydania."""
import hashlib
from pathlib import Path

PLIKI = ("NaukaPisania.exe", "NaukaPisania-Windows-x64.zip",
         "NaukaPisania-Setup-x64.exe", "NaukaPisania-Source.zip")


def sumy(katalog):
    katalog = Path(katalog)
    linie = []
    for nazwa in PLIKI:
        with (katalog / nazwa).open("rb") as f:
            linie.append(hashlib.file_digest(f, "sha256").hexdigest() + "  " + nazwa)
    (katalog / "SHA256SUMS.txt").write_text("\n".join(linie) + "\n", encoding="ascii", newline="\n")


if __name__ == "__main__":
    sumy(Path(__file__).resolve().parents[1] / "dist-publiczne")
