"""Ratowanie uszkodzonych plików przy starcie. Bez okien i mowy."""

import json

import pytest

import logika
import naprawa_danych as nd


@pytest.fixture(autouse=True)
def dane(tmp_path):
    logika.ustaw_katalog_danych(tmp_path)
    yield tmp_path
    logika.ustaw_katalog_danych(None)


def wpis(nazwa="Górny rząd", celnosc=97.0, tempo=120.0, **reszta):
    return dict({"lekcja": nazwa, "celnosc": celnosc,
                 "znaki_na_minute": tempo}, **reszta)


def test_brak_plikow_i_dobre_pliki_bez_uwag_i_bez_kopii(dane):
    assert nd.sprawdz() == [] and list(dane.iterdir()) == []
    logika.zapisz_ustawienia(logika.wczytaj_ustawienia())
    logika.zapisz_najlepszy_wynik("Górny rząd", 97.0, 120.0)
    przed = {p.name: p.read_bytes() for p in dane.iterdir()}
    assert nd.sprawdz() == []
    assert {p.name: p.read_bytes() for p in dane.iterdir()} == przed


def test_uszkodzone_ustawienia_maja_kopie_i_zdanie(dane):
    plik = dane / "ustawienia.json"
    plik.write_bytes(b'{"motyw": "cie')
    assert nd.sprawdz() == ["Plik ustawień był uszkodzony, ustawienia są "
                            "domyślne.", "Stary plik zachowałem."]
    assert (dane / "ustawienia.json.uszkodzony").read_bytes() == b'{"motyw": "cie'


def test_zle_ustawienie_jest_nazwane(dane):
    (dane / "ustawienia.json").write_text('{"motyw": "tęcza"}', "utf-8")
    uwagi = nd.sprawdz()
    assert len(uwagi) == 1 and "motyw kolorów" in uwagi[0]


def test_nastepna_kopia_nie_nadpisuje_poprzedniej(dane):
    plik = dane / "wyniki.json"
    for tresc in (b"{1", b"{1", b"{2"):
        plik.write_bytes(tresc)
        nd.zachowaj(plik)
    assert (dane / "wyniki.json.uszkodzony").read_bytes() == b"{1"
    assert (dane / "wyniki.json.uszkodzony2").read_bytes() == b"{2"
    assert len(list(dane.iterdir())) == 3


@pytest.mark.parametrize("tresc", [b"", b"  \n"])
def test_pusty_plik_nie_ma_kopii(dane, tresc):
    (dane / "wyniki.json").write_bytes(tresc)
    assert nd.sprawdz() == ["Plik z rekordami był uszkodzony."]
    assert [p.name for p in dane.iterdir()] == ["wyniki.json"]
    assert nd.sprawdz() == []  # drugi start już o tym nie mówi


def test_rekordy_wracaja_z_historii(dane):
    for w in (wpis(celnosc=95.0), wpis(), wpis(tempo=110.0), wpis("Rzeki", 99.0),
              wpis("Cyfry", 100.0, wklejony=True),
              wpis("Cyfry", 100.0, tryb="na czas 60"),
              wpis("Cyfry", 100.0, tryb="dyktando"),
              wpis("Cyfry", None), wpis(None), wpis("Cyfry", 0.0, 0.0)):
        logika.dodaj_rekord_historii(w)
    (dane / "wyniki.json").write_text("[1, 2]", "utf-8")
    assert nd.sprawdz() == ["Plik z rekordami był uszkodzony. "
                            "Z historii wróciły 2 rekordy."]
    assert logika.wczytaj_wyniki() == {"Górny rząd": (97.0, 120.0),
                                       "Rzeki": (99.0, 120.0)}


@pytest.mark.parametrize("ile, zdanie", [
    (1, "Z historii wrócił 1 rekord."), (3, "Z historii wróciły 3 rekordy."),
    (5, "Z historii wróciło 5 rekordów."), (22, "Z historii wróciły 22 rekordy.")])
def test_odmiana(dane, ile, zdanie):
    for i in range(ile):
        logika.dodaj_rekord_historii(wpis("Lekcja {}".format(i)))
    (dane / "wyniki.json").write_text("{", "utf-8")
    assert nd.sprawdz()[0].endswith(zdanie)


def test_uszkodzona_historia_nie_wywraca(dane):
    (dane / "wyniki.jsonl").write_bytes(b'\xff\xfe{"a\n[1]\n5\n{"lekcja": []}\n')
    (dane / "wyniki.json").write_text("{", "utf-8")
    assert nd.sprawdz() == ["Plik z rekordami był uszkodzony."]


@pytest.mark.parametrize("zapisana, historia, wynik", [
    ("Górny rząd", [wpis("Rzeki")], "Górny rząd"),
    ("", [wpis("Rzeki"), wpis("Górny rząd")], "Górny rząd"),
    ("", [wpis("Rzeki"), wpis("Skasowana"), wpis(None)], "Rzeki"),
    ("", [wpis("Znoski w słowach")], "Ogonki w słowach"),
    ("Znoski w słowach", [], "Ogonki w słowach"),
    ("Skasowana", [wpis("Rzeki")], ""),
    ("", [], "")])
def test_lekcja_na_start(zapisana, historia, wynik):
    nazwy = ["Górny rząd", "Rzeki", "Ogonki w słowach"]
    assert nd.ostatnia_lekcja(zapisana, historia, nazwy) == wynik


def test_rekord_przechodzi_pod_nowa_nazwe(dane):
    stara, nowa = "Znoski w słowach", "Ogonki w słowach"
    logika.zapisz_najlepszy_wynik(stara, 97.0, 120.0)
    logika.zapisz_najlepszy_wynik("Skasowana", 90.0, 80.0)
    przed = (dane / "wyniki.json").read_bytes()
    assert nd.sprawdz([stara]) == []  # w starym zestawie nic się nie zmienia
    assert (dane / "wyniki.json").read_bytes() == przed
    assert nd.sprawdz([nowa]) == []
    assert logika.wczytaj_wyniki() == {nowa: (97.0, 120.0),
                                       "Skasowana": (90.0, 80.0)}
    logika.zapisz_najlepszy_wynik(nowa, 99.0, 100.0)
    logika.zapisz_najlepszy_wynik(stara, 95.0, 100.0)
    nd.sprawdz([nowa])
    assert logika.wczytaj_wyniki()[nowa] == (99.0, 100.0)


def test_uszkodzone_zakladki_maja_kopie(dane):
    (dane / "zakladki.json").write_bytes(b'{"a": {"prz')
    uwagi = nd.sprawdz()
    assert len(uwagi) == 1 and "zakładkami" in uwagi[0]
    assert (dane / "zakladki.json.uszkodzony").read_bytes() == b'{"a": {"prz'
    assert nd.sprawdz() == []
