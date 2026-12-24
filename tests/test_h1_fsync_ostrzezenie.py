"""H1: fsync_sciezki łapie OSError i zwraca True/False (jak zapis_atomicski);
wołający (kopia postępów, wydanie) przy False nadal robią os.replace
i logują ostrzeżenie."""

import logging
import os
import zipfile
from datetime import datetime

import kopia_postepow
import logika
import wydanie


def _fail_fsync(monkeypatch):
    """Podmienia os.fsync tak, żeby zawsze rzucał OSError."""
    def awaria(fd):
        raise OSError(28, "Brak miejsca na dysku")
    monkeypatch.setattr(os, "fsync", awaria)


def test_fsync_sciezki_zwraca_false_przy_oserror(monkeypatch, tmp_path):
    _fail_fsync(monkeypatch)
    plik = tmp_path / "plik.bin"
    plik.write_bytes(b"dane")
    assert logika.fsync_sciezki(plik) is False


def test_fsync_sciezki_zwraca_true_gdy_ok(tmp_path):
    plik = tmp_path / "plik.bin"
    plik.write_bytes(b"dane")
    assert logika.fsync_sciezki(plik) is True


def test_fsync_sciezki_zwraca_false_gdy_pliku_nie_ma(tmp_path):
    """OSError z open (brak pliku) też jest łapany, nie wychodzi wyjątek."""
    assert logika.fsync_sciezki(tmp_path / "nie ma") is False


def test_kopia_postepow_mimo_bledu_fsync(tmp_path, monkeypatch, caplog):
    """Przy False kopia i tak powstaje (replace), a ostrzeżenie trafia
    do loga."""
    _fail_fsync(monkeypatch)
    sciezka = tmp_path / "kopia.zip"
    with caplog.at_level(logging.WARNING):
        kopia_postepow._zapisz_zip(sciezka, {"postepy.json": b"{}"},
                                   datetime(2026, 12, 23, 4, 0, 0))
    assert sciezka.exists(), "replace powinien wykonać się mimo błędu fsync"
    with zipfile.ZipFile(sciezka) as paczka:
        assert kopia_postepow.ZNACZNIK in paczka.namelist()
    ostrzezenia = [z for z in caplog.records if z.levelno >= logging.WARNING]
    assert ostrzezenia, "powinno być ostrzeżenie w logu"
    assert not sciezka.with_name(sciezka.name + ".tmp").exists()


def test_wydanie_mimo_bledu_fsync(tmp_path, monkeypatch, caplog):
    _fail_fsync(monkeypatch)
    exe = tmp_path / "NaukaPisania.exe"
    exe.write_bytes(b"MZ")
    md = tmp_path / "REKA.md"
    md.write_text("# Tytul\n\nTresc.", encoding="utf-8")
    with caplog.at_level(logging.WARNING):
        cel = wydanie.zloz(exe, [md], tmp_path / "wydanie.zip")
    assert cel.exists(), "replace powinien wykonać się mimo błędu fsync"
    with zipfile.ZipFile(cel) as paczka:
        assert "NaukaPisania/NaukaPisania.exe" in paczka.namelist()
    ostrzezenia = [z for z in caplog.records if z.levelno >= logging.WARNING]
    assert ostrzezenia, "powinno być ostrzeżenie w logu"
    assert not cel.with_name(cel.name + ".tmp").exists()
