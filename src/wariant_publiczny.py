"""Tryb publiczny jest wybierany wyłącznie znacznikiem zaszytym w jego EXE."""
from pathlib import Path
import sys


def aktywny():
    root = getattr(sys, "_MEIPASS", None)
    return bool(getattr(sys, "frozen", False) and root and
                (Path(root) / "publiczny.flag").is_file())


def dll():
    # Biblioteka jest oddzielnym, wymienialnym plikiem w katalogu programu.
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "nvdaControllerClient.dll"
    return Path(__file__).resolve().parents[1] / "dist-publiczne" / "nvdaControllerClient.dll"
