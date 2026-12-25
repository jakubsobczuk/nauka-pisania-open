import hashlib
import io
import json
from urllib.error import HTTPError

import pytest

import aktualizacje
import miejsce_danych
import pakiet_wydania
from wersja_exe import WERSJA_PUBLICZNA


@pytest.mark.parametrize("tag", ["v1.0", "v1.0.0-rc1", "windows-1", "v01.0.0"])
def test_numer_wersji(tag):
    with pytest.raises(ValueError):
        aktualizacje.numer(tag)


@pytest.mark.parametrize("tag, fragment", [
    ("v" + WERSJA_PUBLICZNA, "aktualnej"), ("v0.9.0", "aktualnej"), ("v20.0.0", "nowsza")])
def test_sprawdz_wersje(tag, fragment):
    def otworz(req, timeout):
        assert req.full_url == aktualizacje.URL_API
        assert timeout == 6
        assert req.get_header("Authorization") is None
        return io.BytesIO(json.dumps({"tag_name": tag}).encode())
    assert fragment in aktualizacje.sprawdz(otworz)


def test_prywatne_wydanie():
    def otworz(req, timeout):
        raise HTTPError(req.full_url, 404, "Not Found", {}, None)
    assert "prywatne" in aktualizacje.sprawdz(otworz)


def test_zainstalowana_wersja(tmp_path, monkeypatch):
    obok, profil = tmp_path / "program", tmp_path / "profil"
    obok.mkdir()
    profil.mkdir()
    monkeypatch.setattr(miejsce_danych, "_tymczasowy", lambda p: False)
    (obok / "zainstalowany.flag").touch()
    assert miejsce_danych.wybierz(obok, profil) == profil
    (obok / "ustawienia.json").touch()
    assert miejsce_danych.wybierz(obok, profil) == obok


def test_sumy_wydania(tmp_path):
    for nazwa in pakiet_wydania.PLIKI:
        (tmp_path / nazwa).write_bytes(nazwa.encode())
    (tmp_path / "wyniki.json").write_text("prywatne")
    pakiet_wydania.sumy(tmp_path)
    tekst = (tmp_path / "SHA256SUMS.txt").read_text().splitlines()
    assert len(tekst) == 4
    for linia, nazwa in zip(tekst, pakiet_wydania.PLIKI):
        assert linia == hashlib.sha256(nazwa.encode()).hexdigest() + "  " + nazwa


def test_licencje_surowe_metadane(tmp_path, monkeypatch):
    import licencje_wydania as l
    class Dystrybucja:
        metadata = {"Name": "Przyklad", "License": "MIT"}
        version = "1.0"
        files = []
        def read_text(self, name):
            return "Name: Przyklad\n\nSupported Outputs:\nOpis" if name == "METADATA" else None
    monkeypatch.setattr(l.md, "distributions", lambda: [Dystrybucja()])
    (tmp_path / "LICENSE").write_text("MIT")
    (tmp_path / "THIRD_PARTY_NOTICES.md").write_text("Notices")
    out = tmp_path / "licencje"
    l.zbierz(out, tmp_path)
    assert "Supported Outputs:" in (out / "Przyklad" / "METADATA.txt").read_text(encoding="utf-8")
