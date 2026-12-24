"""Z4: oba zapisy zipa (kopia postępów i wydanie) robią fsync .tmp
przed os.replace, więc awaria nie zostawia pustego pliku głównego."""

import os
import zipfile
from datetime import datetime

import kopia_postepow
import wydanie


def _licznik(monkeypatch):
    """Podmienia os.fsync i os.replace, zapisując kolejność wywołań."""
    kolejka = []
    oryginal_fsync = os.fsync
    oryginal_replace = os.replace

    def liczone_fsync(fd):
        kolejka.append("fsync")
        return oryginal_fsync(fd)

    def liczone_replace(a, b):
        kolejka.append("replace")
        return oryginal_replace(a, b)

    monkeypatch.setattr(os, "fsync", liczone_fsync)
    monkeypatch.setattr(os, "replace", liczone_replace)
    return kolejka


def test_z4_kopia_postepow_fsync_przed_replace(tmp_path, monkeypatch):
    kolejka = _licznik(monkeypatch)
    sciezka = tmp_path / "kopia.zip"
    kopia_postepow._zapisz_zip(sciezka, {"postepy.json": b"{}"},
                               datetime(2026, 12, 23, 3, 0, 0))
    assert "fsync" in kolejka, "kopia zipa powinna fsync-ować plik .tmp"
    assert kolejka.index("fsync") < kolejka.index("replace")
    with zipfile.ZipFile(sciezka) as paczka:
        assert kopia_postepow.ZNACZNIK in paczka.namelist()
    assert not sciezka.with_name(sciezka.name + ".tmp").exists()


def test_z4_wydanie_fsync_przed_replace(tmp_path, monkeypatch):
    kolejka = _licznik(monkeypatch)
    exe = tmp_path / "NaukaPisania.exe"
    exe.write_bytes(b"MZ")
    md = tmp_path / "REKA.md"
    md.write_text("# Tytul\n\nTresc.", encoding="utf-8")
    cel = wydanie.zloz(exe, [md], tmp_path / "wydanie.zip")
    assert "fsync" in kolejka, "wydanie zipa powinno fsync-ować plik .tmp"
    assert kolejka.index("fsync") < kolejka.index("replace")
    with zipfile.ZipFile(cel) as paczka:
        nazwy = paczka.namelist()
        assert "NaukaPisania/NaukaPisania.exe" in nazwy
        assert any(n.endswith(".html") for n in nazwy)
    assert not cel.with_name(cel.name + ".tmp").exists()