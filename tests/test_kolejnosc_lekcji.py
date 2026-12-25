"""Kurs idzie od łatwego: znak pojawia się dopiero po lekcji, która go uczy.

Pliki były kiedyś ułożone alfabetycznie, więc 100_transport szedł przed
10_rzedy i początkujący dostawał całe zdania zaraz po pierwszych klawiszach.
"""

from pathlib import Path

import pytest

import kategorie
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


def test_poziomy_ida_po_kolei_i_maja_wszystkie_lekcje():
    poziomy = [lekcje.dzial(nazwa)[0] for nazwa, _ in lekcje.LEKCJE_PROGRAMU]
    assert tuple(dict.fromkeys(poziomy)) == kategorie.POZIOMY
    assert poziomy == sorted(poziomy)
    # Długie teksty i podsumowanie kursu są na samym końcu.
    assert lekcje.LEKCJE_PROGRAMU[-1][0].startswith("Finał 8")


def test_kurs_wymienia_tylko_istniejace_pliki():
    pliki = {plik.stem for plik in FOLDER.glob("*.txt")}
    wymienione = [plik for _, lista in kategorie.KURS for plik in lista]
    assert set(wymienione) <= pliki and set(kategorie.TEMATY) <= pliki
    assert len(wymienione) == len(set(wymienione))


def test_temat_jest_krotki_i_ma_kilka_lekcji():
    ile = {}
    for nazwa, _ in lekcje.LEKCJE_PROGRAMU:
        dzial = lekcje.dzial(nazwa)
        ile[dzial] = ile.get(dzial, 0) + 1
    assert [d for d in ile if ile[d] < 3 or not 3 <= len(d[1]) <= 30] == []
    # Ten sam temat w dwóch poziomach myliłby przy szukaniu.
    assert len({temat for _, temat in ile}) == len(ile)


def test_wlasna_lekcja_ma_swoj_dzial():
    assert lekcje.dzial("Nie ma takiej w programie") == ("Moje lekcje", "Moje lekcje")


def test_zapas_nie_dopisuje_sie_na_koncu_kursu():
    """Lekcje z kodu są też w plikach, więc stoją tam, gdzie trzeba."""
    w_plikach = {nazwa for plik in FOLDER.glob("*.txt")
                 for nazwa, _ in lekcje._czytaj_plik_lekcji(plik)}
    assert {nazwa for nazwa, _ in lekcje._ZAPAS} <= w_plikach
    assert w_plikach == {nazwa for nazwa, _ in lekcje.LEKCJE_PROGRAMU}
