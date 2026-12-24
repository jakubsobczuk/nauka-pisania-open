"""Testy przygotowania pakietu MSIX bez uruchamiania Windows SDK."""
import importlib.util
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile
import pytest

spec = importlib.util.spec_from_file_location("msix", Path(__file__).resolve().parents[1] / "store" / "msix.py")
msix = importlib.util.module_from_spec(spec)
spec.loader.exec_module(msix)


def test_manifest():
    root = ET.fromstring(msix.manifest(msix.TEST_NAME, msix.TEST_PUBLISHER, "Test", "1.0.0.0"))
    ident = root.find(f"{{{msix.NS}}}Identity")
    assert ident.get("Name") == msix.TEST_NAME
    assert ident.get("ProcessorArchitecture") == "x64"
    assert root.find(f".//{{{msix.RESCAP}}}Capability").get("Name") == "runFullTrust"


@pytest.mark.parametrize("version", ["1.0", "1.0.0.1", "70000.0.0.0", "-1.0.0.0"])
def test_wersje(version):
    with pytest.raises(ValueError):
        msix.manifest(msix.TEST_NAME, msix.TEST_PUBLISHER, "Test", version)


def test_pakiet(tmp_path):
    zpath = tmp_path / "we.zip"
    with zipfile.ZipFile(zpath, "w") as z:
        z.writestr("NaukaPisania/NaukaPisania.exe", b"MZ")
        z.writestr("NaukaPisania/licencje/LICENSE.txt", "MIT")
        z.writestr("NaukaPisania/PODRECZNIK.html", "Pomoc")
        z.writestr("NaukaPisania/CO-NOWEGO.html", "Zmiany")
        z.writestr("NaukaPisania/nvdaControllerClient.dll", b"MZ")
        z.writestr("NaukaPisania/licencje/NVDA-LGPL-2.1.txt", "LGPL")
    out = tmp_path / "out"
    msix.przygotuj(zpath, out, msix.TEST_NAME, msix.TEST_PUBLISHER, "Test", "1.0.0.0")
    assert (out / "NaukaPisania.exe").read_bytes() == b"MZ"
    assert (out / "zainstalowany.flag").is_file()
    assert (out / "AppxManifest.xml").is_file()
    assert (out / "Assets" / "Square44x44Logo.png").read_bytes().startswith(b"\x89PNG")


@pytest.mark.parametrize("filename", ["NaukaPisania/../ex.exe", "NaukaPisania/wyniki.json",
                                      "NaukaPisania/licencje/../../ex.exe",
                                      "NaukaPisania/licencje/CON.txt",
                                      "NaukaPisania/licencje/a. ",
                                      "NaukaPisania/licencje/lpt1.txt"])
def test_niedozwolona_zawartosc(tmp_path, filename):
    zpath = tmp_path / "we.zip"
    with zipfile.ZipFile(zpath, "w") as z:
        z.writestr(filename, "x")
    out = tmp_path / "out"
    with pytest.raises(ValueError):
        msix.przygotuj(zpath, out, msix.TEST_NAME, msix.TEST_PUBLISHER, "Test", "1.0.0.0")
    assert not out.exists()


def test_brak_dll_usuwany_niekompletny_pakiet(tmp_path):
    zpath = tmp_path / "we.zip"
    with zipfile.ZipFile(zpath, "w") as z:
        for name in ("NaukaPisania.exe", "CO-NOWEGO.html", "PODRECZNIK.html",
                     "licencje/LICENSE.txt", "licencje/NVDA-LGPL-2.1.txt"):
            z.writestr("NaukaPisania/" + name, "x")
    out = tmp_path / "out"
    with pytest.raises(ValueError, match="Niekompletny"):
        msix.przygotuj(zpath, out, msix.TEST_NAME, msix.TEST_PUBLISHER, "Test", "1.0.0.0")
    assert not out.exists()
