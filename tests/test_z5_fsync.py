"""Z5: _dopisz_jsonl robi flush i fsync po kazdym wpisie."""

import os
import json
from pathlib import Path

import pytest

import logika


def test_dopisz_jsonl_fsync(monkeypatch, tmp_path):
    """Kazdy wpis: write, flush, fsync."""
    wywolania = []
    oryginal = os.fsync

    def liczone(fd):
        wywolania.append(fd)
        return oryginal(fd)

    monkeypatch.setattr(os, "fsync", liczone)
    sciezka = tmp_path / "wyniki.jsonl"
    assert logika._dopisz_jsonl(sciezka, {"a": 1}) is True
    assert logika._dopisz_jsonl(sciezka, {"a": 2}) is True
    assert len(wywolania) == 2, "fsync powinien wywolac sie dwa razy"
    linie = sciezka.read_text(encoding="utf-8").splitlines()
    assert len(linie) == 2
    assert json.loads(linie[0])["a"] == 1


def test_dopisz_jsonl_nieodpisalny(tmp_path):
    """Zablokowany zapis (katalog jako plik) nie wywala wyjatku."""
    sciezka = tmp_path / "wyniki.jsonl"
    sciezka.mkdir()  # katalog zamiast pliku: open("ab+") rzuci OSError
    assert logika._dopisz_jsonl(sciezka, {"a": 1}) is False