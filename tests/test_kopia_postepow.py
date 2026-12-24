"""Testy kopii postępów. Żadne okienko się nie otwiera."""

import zipfile
from datetime import datetime

import pytest
import wx

import kopia_okienka
import kopia_postepow as kopia

KIEDY = datetime(2026, 12, 21, 22, 4)


@pytest.fixture
def dane(tmp_path):
    katalog = tmp_path / "stare"
    katalog.mkdir()
    (katalog / "wyniki.jsonl").write_text('{"lekcja": "A"}\n', "utf-8")
    (katalog / "ustawienia.json").write_text('{"mowa": false}', "utf-8")
    (katalog / "moje_lekcje.txt").write_text("Żaba|żaba\n", "utf-8")
    (katalog / "inny.txt").write_text("nie do kopii", "utf-8")
    return katalog


def zrob(dane, tmp_path):
    plik = tmp_path / "k.zip"
    assert kopia.zapisz(dane, plik, KIEDY)[0]
    return plik


def test_kopia_bierze_tylko_pliki_programu(dane, tmp_path):
    with zipfile.ZipFile(zrob(dane, tmp_path)) as zip_:
        assert sorted(zip_.namelist()) == [
            "kopia_postepow.json", "moje_lekcje.txt", "ustawienia.json",
            "wyniki.jsonl"]


def test_przywrocenie_w_pustym_katalogu(dane, tmp_path):
    cel = tmp_path / "nowe"
    udalo, komunikat = kopia.przywroc(zrob(dane, tmp_path), cel)
    assert udalo
    assert komunikat == "Wczytana kopia z 21 grudnia 2026."
    assert sorted(p.name for p in cel.iterdir()) == [
        "moje_lekcje.txt", "ustawienia.json", "wyniki.jsonl"]
    assert (cel / "moje_lekcje.txt").read_bytes() == \
        (dane / "moje_lekcje.txt").read_bytes()


def test_przed_nadpisaniem_odklada_obecne_pliki(dane, tmp_path):
    plik = zrob(dane, tmp_path)
    (dane / "wyniki.jsonl").write_text("nowsze\n", "utf-8")
    (dane / "wyniki.json").write_text("{}", "utf-8")  # nie ma w kopii
    udalo, komunikat = kopia.przywroc(plik, dane, KIEDY)
    assert udalo
    zapas = dane / "przed-wczytaniem-20261221-220400.zip"
    assert zapas.name in komunikat
    assert kopia.wczytaj(zapas)[0]["wyniki.jsonl"].strip() == b"nowsze"
    assert (dane / "wyniki.jsonl").read_text("utf-8") == '{"lekcja": "A"}\n'
    assert (dane / "wyniki.json").read_text("utf-8") == "{}"


def test_pusty_katalog_nie_tworzy_kopii(tmp_path):
    plik = tmp_path / "k.zip"
    udalo, komunikat = kopia.zapisz(tmp_path / "brak", plik)
    assert not udalo and "Nie ma jeszcze" in komunikat
    assert not plik.exists()


def test_zapis_w_nieistniejacym_miejscu(dane, tmp_path):
    udalo, komunikat = kopia.zapisz(dane, tmp_path / "nie" / "ma" / "k.zip")
    assert not udalo and komunikat.startswith("Nie udało się zapisać")


def zip_z(tmp_path, pliki):
    plik = tmp_path / "zly.zip"
    with zipfile.ZipFile(plik, "w") as zip_:
        for nazwa, tresc in pliki.items():
            zip_.writestr(nazwa, tresc)
    return plik


@pytest.mark.parametrize("pliki, fragment", [
    ({"wyniki.jsonl": "x"}, "To nie jest kopia"),
    ({"kopia_postepow.json": "{}"}, "nie ma żadnych"),
    ({"kopia_postepow.json": "{}", "../wyniki.jsonl": "x"},
     "nie ma żadnych"),
])
def test_obcy_albo_pusty_zip_niczego_nie_zmienia(tmp_path, pliki, fragment):
    cel = tmp_path / "cel"
    udalo, komunikat = kopia.przywroc(zip_z(tmp_path, pliki), cel)
    assert not udalo
    assert fragment in komunikat
    assert not cel.exists()


def test_uszkodzony_plik_i_brak_pliku(tmp_path):
    zly = tmp_path / "zly.zip"
    zly.write_bytes(b"PK\x03\x04 to nie zip")
    for sciezka in (zly, tmp_path / "nie_ma.zip"):
        udalo, komunikat = kopia.przywroc(sciezka, tmp_path / "cel")
        assert not udalo and komunikat.startswith("Nie da się odczytać")


def test_za_duzy_plik_w_kopii(dane, tmp_path, monkeypatch):
    plik = zrob(dane, tmp_path)
    monkeypatch.setattr(kopia, "NAJWIECEJ_BAJTOW", 3)
    udalo, komunikat = kopia.przywroc(plik, tmp_path / "cel")
    assert not udalo and "za duża" in komunikat


def test_kopia_z_zepsuta_data(tmp_path):
    plik = zip_z(tmp_path, {"kopia_postepow.json": "[1]",
                            "wyniki.json": "{}"})
    dane, data = kopia.wczytaj(plik)
    assert data is None and list(dane) == ["wyniki.json"]
    assert kopia.opis_kopii(data) == "kopia bez daty"


def test_okienka_zgoda_i_odmowa(dane, tmp_path):
    plik = zrob(dane, tmp_path)
    (dane / "wyniki.jsonl").write_text("nowsze", "utf-8")
    mowione, pytania = [], []

    def wczytaj(odpowiedz):
        return kopia_okienka.wczytaj_kopie(
            None, dane, wybierz=lambda r, z: str(plik),
            potwierdz=lambda r, p: pytania.append(p) or odpowiedz,
            powiadom=lambda r, t: mowione.append(t))

    assert wczytaj(False) is False
    assert (dane / "wyniki.jsonl").read_text("utf-8") == "nowsze"
    assert mowione == []
    assert "21 grudnia 2026" in pytania[0]
    assert wczytaj(True) is True
    assert mowione[-1].startswith("Wczytana kopia z 21 grudnia 2026.")


def test_okienka_rezygnacja_i_zapis(dane, tmp_path):
    mowione = []

    def powiadom(rodzic, tekst):
        mowione.append(tekst)

    nic = lambda r, z: None
    assert kopia_okienka.zapisz_kopie(None, dane, nic, powiadom) is None
    assert kopia_okienka.wczytaj_kopie(None, dane, nic) is False
    komunikat = kopia_okienka.zapisz_kopie(
        None, dane, lambda r, z: str(tmp_path / "a.zip"), powiadom)
    assert mowione == [komunikat] and "a.zip" in komunikat


def test_dwa_wczytania_w_tej_samej_sekundzie(dane, tmp_path):
    plik = zrob(dane, tmp_path)
    (dane / "wyniki.jsonl").write_text("moje\n", "utf-8")
    assert kopia.przywroc(plik, dane, KIEDY)[0]
    assert kopia.przywroc(plik, dane, KIEDY)[0]
    pierwszy = dane / "przed-wczytaniem-20261221-220400.zip"
    assert kopia.wczytaj(pierwszy)[0]["wyniki.jsonl"].strip() == b"moje"
    assert (dane / "przed-wczytaniem-20261221-220400-2.zip").exists()


def _atrapa_pytania(monkeypatch, odpowiedz):
    """Zamiast okna Windows: zapamiętuje styl i od razu odpowiada."""
    style = []

    class Pytanie:
        def __init__(self, rodzic, tekst, tytul, styl):
            style.append(styl)

        def __enter__(self):
            return self

        def __exit__(self, *blad):
            return False

        def ShowModal(self):
            return odpowiedz

    monkeypatch.setattr(wx, "MessageDialog", Pytanie)
    return style


@pytest.mark.parametrize("odpowiedz, zgoda", [
    (wx.ID_YES, True), (wx.ID_NO, False), (wx.ID_CANCEL, False)])
def test_escape_w_pytaniu_to_nie(monkeypatch, odpowiedz, zgoda):
    style = _atrapa_pytania(monkeypatch, odpowiedz)
    assert kopia_okienka._potwierdz(None, "Nadpisać?") is zgoda
    assert style[0] & wx.CANCEL and style[0] & wx.YES_NO == wx.YES_NO


def test_nieudany_import_cofa_wczesniejsze_zmiany(dane, tmp_path, monkeypatch):
    import logika

    plik = zrob(dane, tmp_path)
    (dane / "wyniki.jsonl").write_text("nowszy wynik\n", encoding="utf-8")
    (dane / "ustawienia.json").write_text('{"mowa": true}', encoding="utf-8")
    przed = {p.name: p.read_bytes() for p in dane.iterdir() if p.is_file()}
    oryginal = logika.zapis_atomicski_bytes

    def zapisz(sciezka, tresc):
        if sciezka.name == "ustawienia.json":
            return False
        return oryginal(sciezka, tresc)

    monkeypatch.setattr(logika, "zapis_atomicski_bytes", zapisz)
    udalo, komunikat = kopia.przywroc(plik, dane, KIEDY)
    assert not udalo and "Przywrócono stan" in komunikat
    assert all((dane / nazwa).read_bytes() == tresc for nazwa, tresc in przed.items())
