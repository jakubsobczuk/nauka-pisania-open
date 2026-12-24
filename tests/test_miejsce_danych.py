"""Testy wyboru folderu danych dla exe."""

import pytest

import miejsce_danych


@pytest.fixture
def foldery(tmp_path, monkeypatch):
    """Folder programu, profil i osobny folder tymczasowy."""
    tymczasowy = tmp_path / "temp"
    obok, profil = tmp_path / "program", tmp_path / "profil"
    for folder in (tymczasowy, obok):
        folder.mkdir()
    monkeypatch.setattr(miejsce_danych.tempfile, "gettempdir",
                        lambda: str(tymczasowy))
    return obok, profil, tymczasowy


def _dane(folder, nazwa="wyniki.jsonl"):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / nazwa).write_text("{}\n", encoding="utf-8")


def test_zwykle_obok_programu_i_bez_sladow(foldery):
    obok, profil, _ = foldery
    assert miejsce_danych.wybierz(obok, profil) == obok
    assert list(obok.iterdir()) == []
    assert not profil.exists()


def test_uruchomienie_prosto_z_zipa_zapisuje_w_profilu(foldery):
    _, profil, tymczasowy = foldery
    z_zipa = tymczasowy / "Temp1_NaukaPisania.zip" / "NaukaPisania"
    z_zipa.mkdir(parents=True)
    _dane(z_zipa)
    assert miejsce_danych.wybierz(z_zipa, profil) == profil


def test_folder_bez_prawa_zapisu(foldery, monkeypatch):
    obok, profil, _ = foldery

    def odmowa(**_):
        raise PermissionError("Program Files")

    monkeypatch.setattr(miejsce_danych.tempfile, "TemporaryFile", odmowa)
    assert miejsce_danych.wybierz(obok, profil) == profil


@pytest.mark.parametrize("nazwa", miejsce_danych.PLIKI_DANYCH)
def test_dane_z_profilu_nie_gina_po_rozpakowaniu(foldery, nazwa):
    obok, profil, _ = foldery
    _dane(profil, nazwa)
    assert miejsce_danych.wybierz(obok, profil) == profil


def test_dane_obok_programu_maja_pierwszenstwo(foldery):
    obok, profil, _ = foldery
    _dane(profil)
    _dane(obok)
    assert miejsce_danych.wybierz(obok, profil) == obok


def test_wybor_raz_na_uruchomienie(foldery, monkeypatch):
    """Zapis pierwszego pliku nie może w trakcie pracy zmienić folderu."""
    obok, profil, _ = foldery
    monkeypatch.setattr(miejsce_danych.sys, "executable",
                        str(obok / "NaukaPisania.exe"))
    monkeypatch.setenv("APPDATA", str(profil))
    miejsce_danych.katalog_programu.cache_clear()
    try:
        assert miejsce_danych.katalog_programu() == obok
        _dane(profil / "NaukaPisaniaPubliczna")
        assert miejsce_danych.katalog_programu() == obok
        miejsce_danych.katalog_programu.cache_clear()
        assert miejsce_danych.katalog_programu() == profil / "NaukaPisaniaPubliczna"
    finally:
        miejsce_danych.katalog_programu.cache_clear()
