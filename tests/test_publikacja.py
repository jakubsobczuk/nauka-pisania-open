import contextlib
from types import SimpleNamespace
from urllib.error import HTTPError

import pytest

import aktualizacje
import miejsce_danych
from wersja_exe import WERSJA_PUBLICZNA


@pytest.mark.parametrize("tag", ["v1.0", "v1.0.0-rc1", "windows-1", "v01.0.0"])
def test_numer_wersji(tag):
    with pytest.raises(ValueError):
        aktualizacje.numer(tag)


@pytest.mark.parametrize("tag, fragment", [
    ("v" + WERSJA_PUBLICZNA, "aktualnej"), ("v0.9.0", "aktualnej"), ("v20.0.0", "nowsza")])
def test_sprawdz_wersje(tag, fragment):
    assert fragment in aktualizacje.sprawdz(_strona("/tag/" + tag))


def _strona(koniec):
    """GitHub przekierowuje /latest na stronę najnowszego wydania."""
    def otworz(req, timeout):
        assert (req.full_url, req.get_method()) == (aktualizacje.URL_NAJNOWSZE, "HEAD")
        assert "api.github.com" not in req.full_url
        assert timeout == 6
        assert req.get_header("Authorization") is None
        adres = aktualizacje.URL_WYDANIA + koniec
        return contextlib.nullcontext(SimpleNamespace(geturl=lambda: adres))
    return otworz


@pytest.mark.parametrize("koniec", ["", "/tag/najnowsze", "/tag/"])
def test_strona_bez_numeru_wydania(koniec):
    assert "Nie można ustalić wersji" in aktualizacje.sprawdz(_strona(koniec))


def test_odmowa_githuba():
    def otworz(req, timeout):
        raise HTTPError(req.full_url, 429, "Too Many Requests", {}, None)
    assert "Spróbuj później" in aktualizacje.sprawdz(otworz)


def test_zainstalowana_wersja(tmp_path, monkeypatch):
    obok, profil = tmp_path / "program", tmp_path / "profil"
    obok.mkdir()
    profil.mkdir()
    monkeypatch.setattr(miejsce_danych, "_tymczasowy", lambda p: False)
    (obok / "zainstalowany.flag").touch()
    assert miejsce_danych.wybierz(obok, profil) == profil
    (obok / "ustawienia.json").touch()
    assert miejsce_danych.wybierz(obok, profil) == obok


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
