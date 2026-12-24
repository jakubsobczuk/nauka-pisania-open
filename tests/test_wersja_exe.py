"""Właściwości pliku exe i ikona (K46). Niczego nie buduje."""

import struct
import zlib
from pathlib import Path

import pytest

import wersja_exe

KATALOG = Path(__file__).resolve().parents[1]


def czytaj_spec():
    """Wykonuje NaukaPisaniaPubliczna.spec z atrapami i zwraca argumenty EXE."""
    zebrane = {}

    class Atrapa:
        pure = scripts = binaries = datas = []

        def __init__(self, *args, **kwargs):
            pass

    sciezka = KATALOG / "NaukaPisaniaPubliczna.spec"
    exec(compile(sciezka.read_text(encoding="utf-8"), str(sciezka), "exec"),
         {"Analysis": Atrapa, "PYZ": Atrapa, "SPECPATH": str(KATALOG),
          "EXE": lambda *a, **k: zebrane.update(k)})
    return zebrane


def test_spec_bez_upx_z_ikona_i_wersja():
    pytest.importorskip("PyInstaller")
    exe = czytaj_spec()
    assert exe["upx"] is False  # skompresowany exe częściej łapie antywirus
    assert Path(exe["icon"]) == KATALOG / "assets" / "NaukaPisania.ico"
    assert str(exe["version"]) == str(wersja_exe.informacje())


def obrazy(ico):
    """Rozmiar -> piksele, z pliku .ico o obrazach PNG."""
    rezerwa, typ, ile = struct.unpack_from("<HHH", ico)
    assert (rezerwa, typ) == (0, 1)
    wynik = {}
    for i in range(ile):
        bok, wys, _, _, _, bity, dlugosc, skad = struct.unpack_from(
            "<BBBBHHII", ico, 6 + 16 * i)
        assert bok == wys and bity == 32
        obraz = ico[skad:skad + dlugosc]
        assert obraz.startswith(b"\x89PNG")
        poczatek = obraz.index(b"IDAT") + 4
        rozmiar = struct.unpack_from(">I", obraz, poczatek - 8)[0]
        wynik[bok or 256] = zlib.decompress(obraz[poczatek:poczatek + rozmiar])
    return wynik


def test_ikona_ma_cztery_rozmiary_i_zgadza_sie_ze_skryptem():
    zapisana = obrazy((KATALOG / "assets" / "NaukaPisania.ico").read_bytes())
    assert sorted(zapisana) == [16, 32, 48, 256]
    assert zapisana == obrazy(wersja_exe.ikona())
    for bok, piksele in zapisana.items():
        assert len(piksele) == bok * (bok * 4 + 1)


def test_litera_jasna_na_ciemnym():
    piksele = obrazy(wersja_exe.ikona())[16]

    def kolor(x, y):
        poczatek = y * (16 * 4 + 1) + 1 + x * 4
        return piksele[poczatek:poczatek + 4]

    assert kolor(5, 9) == wersja_exe.JASNY   # pion litery
    assert kolor(8, 13) == wersja_exe.JASNY  # kreska na dole
    assert kolor(8, 12) == kolor(0, 0) == wersja_exe.TLO


def test_wlasciwosci_maja_opis_i_nie_maja_adresu():
    assert "@" not in Path(wersja_exe.__file__).read_text(encoding="utf-8")
    pytest.importorskip("PyInstaller")
    tekst = str(wersja_exe.informacje())
    for potrzebne in (wersja_exe.OPIS, wersja_exe.NAZWA, "1.0",
                      "NaukaPisania.exe"):
        assert potrzebne in tekst
    for zbedne in ("@", "CompanyName", "LegalCopyright"):
        assert zbedne not in tekst
