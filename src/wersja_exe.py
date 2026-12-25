"""Właściwości pliku NaukaPisania.exe i jego ikona.

NaukaPisaniaPubliczna.spec bierze stąd informacje() do właściwości pliku.
Po zmianie rysunku: python wersja_exe.py (zapisuje NaukaPisania.ico).
NVDA czyta OPIS na przykład w Menedżerze zadań.
"""

import struct
import zlib
from pathlib import Path

NAZWA = "Nauka pisania"
OPIS = "Nauka pisania na klawiaturze dla niewidomych"
WERSJA = (1, 0, 1, 0)
WERSJA_PUBLICZNA = ".".join(map(str, WERSJA[:3]))

ROZMIARY = (16, 32, 48, 256)
TLO = bytes((16, 20, 28, 255))
JASNY = bytes((255, 244, 214, 255))
# Litera F i kreska pod nią (jak wypustka na klawiszu F): prostokąty
# (lewo, góra, prawo, dół) na siatce 16 na 16. Każdy rozmiar ikony jest jej
# wielokrotnością, więc krawędzie są ostre także w najmniejszej.
KSZTALT = ((4, 1, 7, 11), (4, 1, 13, 4), (4, 5, 11, 8), (4, 13, 13, 15))


def _kawalek(typ, dane):
    return (struct.pack(">I", len(dane)) + typ + dane
            + struct.pack(">I", zlib.crc32(typ + dane)))


def png(rozmiar):
    """Obraz ikony o boku `rozmiar` pikseli jako plik PNG."""
    wiersze = bytearray()
    for y in range(rozmiar):
        wiersze.append(0)  # wiersz bez filtra
        gy = y * 16 // rozmiar
        for x in range(rozmiar):
            gx = x * 16 // rozmiar
            jasny = any(lewo <= gx < prawo and gora <= gy < dol
                        for lewo, gora, prawo, dol in KSZTALT)
            wiersze += JASNY if jasny else TLO
    naglowek = struct.pack(">IIBBBBB", rozmiar, rozmiar, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _kawalek(b"IHDR", naglowek)
            + _kawalek(b"IDAT", zlib.compress(bytes(wiersze), 9))
            + _kawalek(b"IEND", b""))


def ikona():
    """Plik .ico z obrazami we wszystkich rozmiarach."""
    obrazy = [png(r) for r in ROZMIARY]
    spis = struct.pack("<HHH", 0, 1, len(obrazy))
    polozenie = len(spis) + 16 * len(obrazy)
    for rozmiar, obraz in zip(ROZMIARY, obrazy):
        bok = rozmiar % 256  # 256 zapisuje się jako 0
        spis += struct.pack("<BBBBHHII", bok, bok, 0, 0, 1, 32,
                            len(obraz), polozenie)
        polozenie += len(obraz)
    return spis + b"".join(obrazy)


def informacje():
    """Właściwości pliku dla PyInstallera. Bez nazwiska i adresu autora."""
    from PyInstaller.utils.win32.versioninfo import (
        FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo,
        VarStruct, VSVersionInfo)

    numer = WERSJA_PUBLICZNA
    pola = [("FileDescription", OPIS), ("ProductName", NAZWA),
            ("FileVersion", numer), ("ProductVersion", numer),
            ("InternalName", "NaukaPisania"),
            ("OriginalFilename", "NaukaPisania.exe")]
    return VSVersionInfo(
        ffi=FixedFileInfo(filevers=WERSJA, prodvers=WERSJA),
        kids=[
            # 0415 to język polski, 04B0 to Unicode.
            StringFileInfo([StringTable(
                "041504B0", [StringStruct(n, w) for n, w in pola])]),
            VarFileInfo([VarStruct("Translation", [0x0415, 0x04B0])]),
        ])


if __name__ == "__main__":
    (Path(__file__).resolve().parents[1] / "assets" / "NaukaPisania.ico").write_bytes(ikona())
