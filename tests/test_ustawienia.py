import json
import os

import pytest

import logika
import ustawienia as u


def test_brak_pliku_to_domyslne_bez_problemow(tmp_path):
    dane, problemy = u.wczytaj(tmp_path / "nie_ma.json")
    assert dane == u.domyslne() and problemy == []


def test_domyslne_zgodne_z_programem():
    import logika
    for klucz, wartosc in logika.DOMYSLNE_USTAWIENIA.items():
        assert u.domyslne()[klucz] == wartosc, klucz


def test_uszkodzone_pliki_daja_domyslne_i_komunikat(tmp_path):
    plik = tmp_path / "u.json"
    for tresc in (b"{zle", b"[1, 2]", b"", b"\xff\xfe\x00", b"null", b"7",
                  b"[" * 100_000):
        plik.write_bytes(tresc)
        dane, problemy = u.wczytaj(plik)
        assert dane == u.domyslne(), tresc[:10]
        assert problemy == [u.USZKODZONY], tresc[:10]
    dane, problemy = u.wczytaj(tmp_path)
    assert dane == u.domyslne() and problemy


def test_bom_z_notatnika(tmp_path):
    plik = tmp_path / "u.json"
    plik.write_text(json.dumps({"mowa": False}), encoding="utf-8-sig")
    dane, problemy = u.wczytaj(plik)
    assert dane["mowa"] is False and problemy == []


def test_zle_wartosci_wracaja_do_domyslnych():
    zle = {"ostatnia_lekcja": "x", "ignoruj_wielkosc": "false", "dzwieki": 2,
           "mowa": None, "oglaszanie": "glosno", "domyslny_tryb": 90,
           "skala": True, "motyw": ["a"], "ostatnia_lekcja_nazwa": 5}
    dane, problemy = u.waliduj(zle)
    assert dane == u.domyslne()
    assert len(problemy) == len(zle)
    for liczba in (-1, 1.5, float("inf"), float("nan"), True):
        assert u.waliduj({"ostatnia_lekcja": liczba})[0]["ostatnia_lekcja"] == 0


def test_dobre_wartosci_i_nieznane_klucze():
    dane, problemy = u.waliduj({"ostatnia_lekcja": 3.0, "dzwieki": 0,
                                "domyslny_tryb": 60.0, "nowe": [1]})
    assert problemy == []
    assert dane["ostatnia_lekcja"] == 3 and dane["dzwieki"] is False
    assert dane["domyslny_tryb"] == 60 and dane["nowe"] == [1]


def test_zapis_i_odczyt(tmp_path):
    plik = tmp_path / "podfolder" / "u.json"
    assert u.zapisz({"mowa": False, "skala": 150}, plik) is True
    dane, problemy = u.wczytaj(plik)
    assert dane["mowa"] is False and dane["skala"] == 150 and not problemy
    assert [p.name for p in plik.parent.iterdir()] == ["u.json"]


def test_nieudany_zapis_nie_psuje_starego_pliku(tmp_path, monkeypatch):
    plik = tmp_path / "u.json"
    u.zapisz({"skala": 150}, plik)
    stare = plik.read_bytes()

    def awaria(*_):
        raise OSError("dysk")

    monkeypatch.setattr(os, "replace", awaria)
    assert u.zapisz({"skala": 200}, plik) is False
    assert plik.read_bytes() == stare
    assert [p.name for p in tmp_path.iterdir()] == ["u.json"]
    assert u.zapisz({"x": object()}, plik) is False


def test_zmien_odrzuca_zle_i_zachowuje_reszte(tmp_path):
    plik = tmp_path / "u.json"
    u.zapisz({"skala": 150}, plik)
    dane, problemy = u.zmien(plik, mowa=False, skala=999)
    assert dane["mowa"] is False and dane["skala"] == 150
    assert problemy == ["Nie zmieniam ustawienia: wielkość czcionki."]
    assert u.wczytaj(plik)[0] == dane


def test_zmien_zostawia_kopie_uszkodzonego(tmp_path):
    plik = tmp_path / "u.json"
    plik.write_text("{zle", encoding="utf-8")
    dane, problemy = u.zmien(plik, mowa=False)
    assert u.USZKODZONY in problemy and dane["mowa"] is False
    assert (tmp_path / "u.json.uszkodzony").read_text(
        encoding="utf-8") == "{zle"
    assert u.wczytaj(plik) == (dane, [])


def test_opis_po_polsku():
    opis = u.opis({"mowa": False, "domyslny_tryb": 120, "oglaszanie": "znaki"})
    assert "Mówienie komunikatów: wyłączone." in opis
    assert "Domyślny tryb: na czas 120 sekund." in opis
    assert "Ogłaszanie: każdy znak." in opis
    assert u.opis(None).startswith("Dźwięki: włączone.")


def test_program_czyta_to_co_zapisuje_modul(tmp_path):
    import logika
    plik = tmp_path / "u.json"
    u.zapisz({"ostatnia_lekcja": 4, "ignoruj_wielkosc": True}, plik)
    dane = logika.wczytaj_ustawienia(plik)
    assert dane["ostatnia_lekcja"] == 4 and dane["ignoruj_wielkosc"] is True


@pytest.mark.parametrize("wartosc, cel", [
    (5, 5), (45, 45), (60.0, 60), (7, 15), (0, 15), ("30", 15), (True, 15),
    (None, 15),
])
def test_cel_na_dzien(wartosc, cel):
    assert u.cel_minut({"cel_minut": wartosc}) == cel


def test_cel_na_dzien_w_starym_pliku(tmp_path):
    sciezka = tmp_path / "ustawienia.json"
    sciezka.write_text('{"mowa": false}', encoding="utf-8")
    ustawienia, problemy = u.wczytaj(sciezka)
    assert ustawienia["cel_minut"] == 15 and not problemy
    u.zmien(sciezka, cel_minut=30)
    assert logika.wczytaj_ustawienia(sciezka)["cel_minut"] == 30
    assert "Cel na dzień: 30 minut." in u.opis(u.wczytaj(sciezka)[0])
    _, problemy = u.zmien(sciezka, cel_minut=31)
    assert problemy == ["Nie zmieniam ustawienia: cel na dzień."]
