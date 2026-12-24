"""Tworzy roboczy układ pakietu MSIX z już zweryfikowanego wydania ZIP.

To nie jest podpisywanie ani certyfikacja sklepu. Tożsamość domyślna jest
wyłącznie testowa. W wersji sklepowej podaj dane z Partner Center.
"""
import argparse
import hashlib
from pathlib import Path, PurePosixPath
import re
import shutil
import sys
import zipfile
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import wersja_exe

NS = "http://schemas.microsoft.com/appx/manifest/foundation/windows10"
UAP = "http://schemas.microsoft.com/appx/manifest/uap/windows10"
RESCAP = "http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
ET.register_namespace("", NS)
ET.register_namespace("uap", UAP)
ET.register_namespace("rescap", RESCAP)

TEST_NAME = "JakubSobczuk.NaukaPisania.Test"
TEST_PUBLISHER = "CN=NaukaPisania-Test"


def manifest(nazwa, wydawca, wyswietlany, wersja):
    if not re.fullmatch(r"[a-zA-Z0-9.-]{3,50}", nazwa):
        raise ValueError("Niepoprawna nazwa tożsamości MSIX.")
    if not wydawca.startswith("CN=") or not wyswietlany.strip():
        raise ValueError("Podaj wydawcę z Partner Center.")
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+\.0", wersja) or any(
            int(v) > 65535 for v in wersja.split(".")):
        raise ValueError("Niepoprawna wersja MSIX (cztery liczby, ostatnia 0).")
    root = ET.Element(f"{{{NS}}}Package", {"IgnorableNamespaces": "uap rescap"})
    sub = lambda obj, tag, **attrs: ET.SubElement(obj, f"{{{NS}}}{tag}", attrs)
    sub(root, "Identity", Name=nazwa, Publisher=wydawca, Version=wersja,
        ProcessorArchitecture="x64")
    props = sub(root, "Properties")
    sub(props, "DisplayName").text = "Nauka pisania na klawiaturze"
    sub(props, "PublisherDisplayName").text = wyswietlany
    sub(props, "Logo").text = "Assets\\StoreLogo.png"
    deps = sub(root, "Dependencies")
    sub(deps, "TargetDeviceFamily", Name="Windows.Desktop",
        MinVersion="10.0.17763.0", MaxVersionTested="10.0.26100.0")
    sub(sub(root, "Resources"), "Resource", Language="pl-pl")
    app = sub(sub(root, "Applications"), "Application", Id="NaukaPisania",
              Executable="NaukaPisania.exe", EntryPoint="Windows.FullTrustApplication")
    ET.SubElement(app, f"{{{UAP}}}VisualElements", {
        "DisplayName": "Nauka pisania na klawiaturze",
        "Description": "Dostępna aplikacja edukacyjna do nauki pisania na klawiaturze.",
        "Square150x150Logo": "Assets\\Square150x150Logo.png",
        "Square44x44Logo": "Assets\\Square44x44Logo.png",
        "BackgroundColor": "#14141C"})
    ET.SubElement(sub(root, "Capabilities"), f"{{{RESCAP}}}Capability", {"Name":"runFullTrust"})
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def przygotuj(archiwum, cel, nazwa, wydawca, wyswietlany, wersja):
    cel = Path(cel)
    if cel.exists():
        raise FileExistsError("Folder roboczy MSIX już istnieje; wybierz pusty, nowy folder.")
    xml = manifest(nazwa, wydawca, wyswietlany, wersja)
    cel.mkdir(parents=True)
    try:
        with zipfile.ZipFile(archiwum) as z:
            seen = set()
            for item in z.infolist():
                name = PurePosixPath(item.filename)
                p = name.parts
                if ("\\" in item.filename or ":" in item.filename or
                        ".." in p or name.is_absolute() or not p or p[0] != "NaukaPisania"):
                    raise ValueError("Niedozwolona ścieżka w ZIP.")
                # Windows normalizuje końcowe kropki/spacje i ma zastrzeżone
                # nazwy urządzeń. Odrzuć je przed zapisem i porównaniem aliasów.
                if any(part.endswith((" ", ".")) or
                       re.fullmatch(r"(?i:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])",
                                    part.split(".")[0]) or
                       any(c in part for c in '<>:"|?*') or
                       any(ord(c) < 32 for c in part) for part in p):
                    raise ValueError("Niedozwolona nazwa pliku Windows.")
                if item.is_dir():
                    continue
                if len(p) < 2 or (p[1] not in ("NaukaPisania.exe", "PODRECZNIK.html",
                         "CO-NOWEGO.html", "nvdaControllerClient.dll", "licencje")) or (
                             p[1] != "licencje" and len(p) != 2):
                    raise ValueError("ZIP zawiera plik spoza pakietu wydania.")
                rel = "/".join(p[1:]).lower()
                if rel in seen:
                    raise ValueError("Powtarzająca się ścieżka.")
                seen.add(rel)
                out = cel.joinpath(*p[1:])
                out.parent.mkdir(parents=True, exist_ok=True)
                with z.open(item) as f, out.open("xb") as target:
                    shutil.copyfileobj(f, target)
            wymagane = ("NaukaPisania.exe", "nvdaControllerClient.dll",
                        "PODRECZNIK.html", "CO-NOWEGO.html", "licencje/LICENSE.txt",
                        "licencje/NVDA-LGPL-2.1.txt")
            if not all((cel / nazwa).is_file() for nazwa in wymagane):
                raise ValueError("Niekompletny pakiet: brak programu, DLL, podręcznika lub licencji.")
        (cel / "zainstalowany.flag").write_text("installed\n", encoding="ascii")
        (cel / "AppxManifest.xml").write_bytes(xml)
        (cel / "Assets").mkdir()
        for filename, size in (("StoreLogo.png",50), ("Square150x150Logo.png",150),
                               ("Square44x44Logo.png",44)):
            (cel / "Assets" / filename).write_bytes(wersja_exe.png(size))
    except BaseException:
        shutil.rmtree(cel)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--version", required=True, help="np. 1.0.0.0")
    parser.add_argument("--name", default=TEST_NAME)
    parser.add_argument("--publisher", default=TEST_PUBLISHER)
    parser.add_argument("--publisher-display", default="Jakub Sobczuk (test)")
    a = parser.parse_args()
    przygotuj(a.zip, a.folder, a.name, a.publisher, a.publisher_display, a.version)


if __name__ == "__main__":
    main()
