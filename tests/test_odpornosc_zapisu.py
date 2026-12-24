"""Testy odpornosci: blad zapisu (pelny dysk, brak uprawnien) nie moze
wywrocic programu ani zniszczyc dotychczasowych danych."""
import json
import os

import pytest

import logika
import ustawienia


def _zepsuj_fsync(monkeypatch):
    def blad(_fd):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(os, "fsync", blad)


def _zepsuj_replace(monkeypatch):
    def blad(_a, _b):
        raise PermissionError(13, "Permission denied")
    monkeypatch.setattr(os, "replace", blad)


@pytest.mark.parametrize("zepsuj", [_zepsuj_fsync, _zepsuj_replace])
def test_zapis_wynikow_przy_bledzie_zwraca_false_i_zachowuje_stary_plik(
        tmp_path, monkeypatch, zepsuj):
    sciezka = tmp_path / "wyniki.json"
    assert logika.zapisz_najlepszy_wynik("Lekcja A", 90.0, 100.0, sciezka)
    przed = sciezka.read_bytes()
    zepsuj(monkeypatch)
    assert logika.zapisz_najlepszy_wynik("Lekcja A", 99.0, 120.0, sciezka) is False
    assert sciezka.read_bytes() == przed
    assert not list(tmp_path.glob("*.tmp"))


@pytest.mark.parametrize("zepsuj", [_zepsuj_fsync, _zepsuj_replace])
def test_zapis_ustawien_przy_bledzie_zwraca_false_i_zachowuje_stary_plik(
        tmp_path, monkeypatch, zepsuj):
    sciezka = tmp_path / "ustawienia.json"
    assert ustawienia.zapisz(ustawienia.domyslne(), sciezka)
    przed = sciezka.read_bytes()
    zepsuj(monkeypatch)
    nowe = ustawienia.domyslne()
    assert ustawienia.zapisz(nowe, sciezka) is False
    assert sciezka.read_bytes() == przed
    assert not list(tmp_path.glob("*.tmp"))


def test_dodaj_postep_przy_bledzie_fsync_nie_rzuca(tmp_path, monkeypatch):
    sciezka = tmp_path / "postepy.jsonl"
    _zepsuj_fsync(monkeypatch)
    assert logika.dodaj_postep({"lekcja": "A", "celnosc": 90.0}, sciezka) is False


def test_dodaj_postep_dopisuje_i_naprawia_urwana_linie(tmp_path):
    sciezka = tmp_path / "postepy.jsonl"
    sciezka.write_bytes(b'{"data": "x", "lekcja": "A"}\n{"urwana": ')
    assert logika.dodaj_postep({"lekcja": "B"}, sciezka) is True
    linie = sciezka.read_bytes().split(b"\n")
    assert json.loads(linie[0])["lekcja"] == "A"
    assert json.loads(linie[-2])["lekcja"] == "B"


def test_zapis_do_katalogu_zamiast_pliku_nie_rzuca(tmp_path):
    cel = tmp_path / "to_jest_katalog"
    cel.mkdir()
    assert logika.zapisz_najlepszy_wynik("A", 90.0, 100.0, cel) is False
    assert ustawienia.zapisz(ustawienia.domyslne(), cel) is False


@pytest.mark.parametrize("tresc", [b"", b"{", b"[1, 2]", b"null", b"\xff\xfe\x00",
                                   b"[" * 5000])
def test_uszkodzony_plik_wynikow_daje_pusty_slownik(tmp_path, tresc):
    sciezka = tmp_path / "wyniki.json"
    sciezka.write_bytes(tresc)
    assert logika.wczytaj_wyniki(sciezka) == {}


@pytest.mark.parametrize("tresc", [b"", b"{", b"[1, 2]", b"null", b"\xff\xfe\x00",
                                   b"[" * 5000])
def test_uszkodzone_ustawienia_nie_rzucaja(tmp_path, tresc):
    sciezka = tmp_path / "ustawienia.json"
    sciezka.write_bytes(tresc)
    dane, problemy = ustawienia.wczytaj(sciezka)
    assert isinstance(dane, dict)
    assert isinstance(problemy, list)


def test_zapis_po_naprawie_miejsca_znow_dziala(tmp_path, monkeypatch):
    sciezka = tmp_path / "wyniki.json"
    with monkeypatch.context() as m:
        _zepsuj_fsync(m)
        assert logika.zapisz_najlepszy_wynik("A", 90.0, 100.0, sciezka) is False
    assert logika.zapisz_najlepszy_wynik("A", 90.0, 100.0, sciezka) is True
    assert logika.wczytaj_wyniki(sciezka)["A"] == (90.0, 100.0)
