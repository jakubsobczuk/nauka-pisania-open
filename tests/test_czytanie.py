"""Testy czytanie.py: tekst ćwiczenia do słuchania. Nie używają wx."""

import re

import pytest

import czytanie
from lekcje import LEKCJE


def test_zbitki_sa_literowane_z_pauzami():
    assert czytanie.do_sluchania("fff jj fjf") == "f f f, j j, f j f"


@pytest.mark.parametrize("tekst", [
    "Ala ma kota.", "Idę z psem w las, a ty?", "Spotkanie 12.05 o 9:30!", "",
    "Zapłaciłem 20 zł.", "Tak; nie: może."])
def test_zwykle_zdania_zostaja_bez_zmian(tekst):
    assert czytanie.do_sluchania(tekst) == tekst


def test_zbitka_w_srodku_zdania():
    assert czytanie.do_sluchania("dom fjf las") == "dom, f j f, las"


def test_same_znaki_sa_nazwane():
    assert czytanie.do_sluchania("; ;;") == "średnik, średnik średnik"


def test_znak_ktorego_nie_slychac_jest_nazwany():
    assert czytanie.do_sluchania("a; ;a k,k") == \
        "a średnik, średnik a, k przecinek k"


@pytest.mark.parametrize("tekst, mowa", [
    ("Był (chyba) w domu.",
     "Był, nawias otwierający chyba nawias zamykający, w domu."),
    ("biało-czarny kot", "biało minus czarny, kot"),
    ('Czytam "Lalkę".', "Czytam, cudzysłów Lalkę cudzysłów."),
    ("jan_nowak@example.com",
     "jan podkreślnik nowak małpa example kropka com"),
    ("C:\\list.txt", "duże c dwukropek ukośnik wsteczny list kropka t x t"),
    ("9:00-15:00, rabat 20%", "9:00 minus 15:00, rabat, 20 procent"),
    ("(a), [x]", "nawias otwierający a nawias zamykający, "
     "nawias kwadratowy otwierający x nawias kwadratowy zamykający"),
    ("2+2=4", "2 plus 2 znak równości 4")])
def test_znaki_w_slowie_maja_nazwy(tekst, mowa):
    assert czytanie.do_sluchania(tekst) == mowa


def test_zadna_lekcja_nie_ma_znaku_ktorego_nie_slychac():
    for nazwa, tekst in LEKCJE:
        for znak in czytanie.do_sluchania(tekst):
            assert znak.isalnum() or znak in " .,;:!?", (nazwa, znak)


def test_wielkie_litery_w_zbitce():
    assert czytanie.do_sluchania("FJ dom") == "duże f duże j, dom"


def test_kazda_lekcja_ma_te_same_slowa():
    """Nic nie ginie: tyle samo kawałków, zwykłe słowa bez zmian."""
    for nazwa, tekst in LEKCJE:
        mowione = czytanie.do_sluchania(tekst)
        for slowo in tekst.split():
            for czesc in re.findall(r"[^\W_]+", slowo):
                if len(czesc) > 1 and not czytanie.zbitka(czesc):
                    assert czesc in mowione, nazwa
        assert bool(mowione) == bool(tekst.strip()), nazwa


@pytest.mark.parametrize("tekst, mowa", [
    (" fjf", "spacja, f j f"), ("fff", "f f f"), (" dom", "spacja, dom"),
    ("om,", "om, przecinek"), ("", ""), (" ", "spacja")])
def test_kawalek_nazywa_spacje_i_zbitki(tekst, mowa):
    assert czytanie.kawalek(tekst) == mowa
