"""Tryb publiczny jest wybierany wyłącznie znacznikiem zaszytym w jego EXE."""
import ctypes
from pathlib import Path
import sys

BRAK_DLL = ("Obok programu brakuje pliku nvdaControllerClient.dll. Bez niego "
            "program mówi głosem systemowym, a jego komunikaty nie pojawiają się "
            "na monitorze brajlowskim. Pobierz instalator albo plik ZIP "
            "i rozpakuj go w całości.")
_CZY_CZYTNIK = 0x0046  # SPI_GETSCREENREADER


def aktywny():
    root = getattr(sys, "_MEIPASS", None)
    return bool(getattr(sys, "frozen", False) and root and
                (Path(root) / "publiczny.flag").is_file())


def dll():
    # Biblioteka jest oddzielnym, wymienialnym plikiem w katalogu programu.
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "nvdaControllerClient.dll"
    return Path(__file__).resolve().parents[1] / "dist-publiczne" / "nvdaControllerClient.dll"


def brakuje_dll():
    """True, gdy ktoś uruchomił sam plik EXE, bez biblioteki NVDA obok."""
    return bool(getattr(sys, "frozen", False)) and not dll().is_file()


def czytnik_ekranu():
    """Czy działa czytnik ekranu. NVDA zgłasza się Windows przy starcie."""
    wynik = ctypes.c_int(0)
    try:
        udane = ctypes.windll.user32.SystemParametersInfoW(
            _CZY_CZYTNIK, 0, ctypes.byref(wynik), 0)
    except (AttributeError, OSError):
        return False
    return bool(udane and wynik.value)
