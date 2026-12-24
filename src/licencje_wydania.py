"""Zbiera informacje o zależnościach i pliki licencyjne konkretnej kompilacji."""
import importlib.metadata as md
from pathlib import Path
import shutil
import sys


def zbierz(cel, projekt):
    cel, projekt = Path(cel), Path(projekt)
    cel.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(projekt / "LICENSE", cel / "LICENSE.txt")
    shutil.copyfile(projekt / "THIRD_PARTY_NOTICES.md", cel / "THIRD_PARTY_NOTICES.md")
    py = Path(sys.base_prefix) / "LICENSE.txt"
    if py.is_file():
        shutil.copyfile(py, cel / "Python-LICENSE.txt")
    spis = ["Zainstalowane dystrybucje w środowisku budowania:", ""]
    for dist in sorted(md.distributions(), key=lambda d: d.metadata["Name"].lower()):
        nazwa = dist.metadata["Name"]
        bezpieczna = "".join(znak if znak.isalnum() or znak in "-_." else "_" for znak in nazwa)
        spis.append(f"{nazwa} {dist.version}: {dist.metadata.get('License-Expression') or dist.metadata.get('License') or 'patrz metadane'}")
        katalog = cel / bezpieczna
        katalog.mkdir(exist_ok=True)
        metadane = dist.read_text("METADATA") or dist.read_text("PKG-INFO") or f"{nazwa} {dist.version}"
        (katalog / "METADATA.txt").write_text(metadane, encoding="utf-8")
        for f in dist.files or []:
            plik = Path(dist.locate_file(f))
            if not plik.is_file():
                continue
            if any(s in f.name.lower() for s in ("license", "licence", "copying", "notice", "copyright")) and plik.stat().st_size < 2000000:
                if plik.suffix.lower() not in (".py", ".pyc", ".pyd", ".exe", ".dll"):
                    cel_plik = katalog / ("-".join(f.parts[-3:]).replace(":", "_"))
                    shutil.copyfile(plik, cel_plik)
    (cel / "Zaleznosci.txt").write_text("\n".join(spis), encoding="utf-8")
