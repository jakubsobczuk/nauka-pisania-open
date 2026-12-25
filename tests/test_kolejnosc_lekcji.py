"""Kurs idzie od łatwego: znak pojawia się dopiero po lekcji, która go uczy.

Pliki były kiedyś ułożone alfabetycznie, więc 100_transport szedł przed
10_rzedy i początkujący dostawał całe zdania zaraz po pierwszych klawiszach.
"""

import re
from pathlib import Path

import pytest

import lekcje

FOLDER = Path(__file__).resolve().parents[1] / "lekcje"
POLSKIE = set("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ")


def _przed(nazwa):
    """Lekcje, które kurs pokazuje wcześniej niż podana."""
    nazwy = [n for n, _ in lekcje.LEKCJE_PROGRAMU]
    return lekcje.LEKCJE_PROGRAMU[:nazwy.index(nazwa)]


@pytest.mark.parametrize("pierwsza, czy_znak", [
    ("Polskie znaki pojedynczo", POLSKIE.__contains__),
    ("Wielkie litery lewej ręki", str.isupper),
    ("Cyfry", str.isdigit),
], ids=["polskie znaki", "wielkie litery", "cyfry"])
def test_znak_dopiero_po_swojej_lekcji(pierwsza, czy_znak):
    za_wczesnie = [nazwa for nazwa, tekst in _przed(pierwsza)
                   if any(map(czy_znak, tekst))]
    assert not za_wczesnie, za_wczesnie[:5]


def test_podstawy_sa_na_poczatku_kursu():
    assert len(_przed("Wielkie litery lewej ręki")) < 60


def test_numer_pliku_jest_liczba(tmp_path):
    for nazwa in ("100_c.txt", "9_a.txt", "10_b.txt", "bez_numeru.txt"):
        (tmp_path / nazwa).write_text(nazwa + "|aaa\n", encoding="utf-8")
    zapas = {n for n, _ in lekcje._ZAPAS}
    wczytane = [n for n, _ in lekcje.wczytaj_lekcje_z_katalogu(tmp_path)
                if n not in zapas]
    assert wczytane == ["9_a.txt", "10_b.txt", "100_c.txt", "bez_numeru.txt"]


def test_program_trzyma_kolejnosc_plikow():
    numer_pliku = {}
    for plik in FOLDER.glob("*.txt"):
        for nazwa, _ in lekcje._czytaj_plik_lekcji(plik):
            numer_pliku[nazwa] = int(re.match(r"\d+", plik.name).group())
    numery = [numer_pliku[nazwa] for nazwa, _ in lekcje.LEKCJE_PROGRAMU]
    assert numery == sorted(numery)


def test_zapas_nie_dopisuje_sie_na_koncu_kursu():
    """Lekcje z kodu są też w plikach, więc stoją tam, gdzie trzeba."""
    w_plikach = {nazwa for plik in FOLDER.glob("*.txt")
                 for nazwa, _ in lekcje._czytaj_plik_lekcji(plik)}
    assert {nazwa for nazwa, _ in lekcje._ZAPAS} <= w_plikach
    assert w_plikach == {nazwa for nazwa, _ in lekcje.LEKCJE_PROGRAMU}
