"""Testy podrecznik.otworz. Przeglądarka jest udawana, nic się nie otwiera."""

import sys

import podrecznik


def test_otwiera_strone_z_folderu_danych(tmp_path):
    otwarte = []
    komunikat = podrecznik.otworz(tmp_path, otwarte.append)
    assert otwarte == [str(tmp_path / "PODRECZNIK.html")]
    strona = (tmp_path / "PODRECZNIK.html").read_text(encoding="utf-8")
    assert "<h1>Nauka pisania: podręcznik</h1>" in strona
    assert komunikat.startswith("Otwieram podręcznik")


def test_w_exe_bierze_plik_ze_srodka_programu(tmp_path, monkeypatch):
    srodek, dane = tmp_path / "exe", tmp_path / "dane"
    srodek.mkdir()
    dane.mkdir()
    (srodek / "PODRECZNIK.md").write_text("# Z exe", encoding="utf-8")
    monkeypatch.setattr(sys, "_MEIPASS", str(srodek), raising=False)
    podrecznik.otworz(dane, lambda plik: None)
    assert "<h1>Z exe</h1>" in (dane / "PODRECZNIK.html").read_text("utf-8")


def test_stara_strona_jest_poprawiana_a_taka_sama_zostaje(tmp_path):
    cel = tmp_path / "PODRECZNIK.html"
    cel.write_text("stara", encoding="utf-8")
    podrecznik.otworz(tmp_path, lambda plik: None)
    assert "stara" != cel.read_text(encoding="utf-8")
    cel.chmod(0o444)  # tylko do odczytu: drugi zapis by się nie udał
    try:
        assert podrecznik.otworz(tmp_path, lambda plik: None).startswith("Otwieram")
    finally:
        cel.chmod(0o666)


def test_blad_daje_komunikat_zamiast_wyjatku(tmp_path):
    def nie_ma_przegladarki(plik):
        raise OSError("brak skojarzenia")

    for katalog, uruchom in ((tmp_path / "nie ma", lambda plik: None),
                             (tmp_path, nie_ma_przegladarki)):
        komunikat = podrecznik.otworz(katalog, uruchom)
        assert komunikat.startswith("Nie udało się") and "F1" in komunikat
