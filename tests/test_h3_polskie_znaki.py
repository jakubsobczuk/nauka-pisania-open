"""H3: plik lekcji z polskimi znakami ma poprawny format i sensowne treści.

Sprawdzamy trzy rzeczy:
1. format: każda niepusta linia plików w lekcje\\ ma układ "nazwa|tekst";
2. brak duplikatów nazw lekcji między plikami (inaczej loader cicho gubi);
3. każda lekcja z nowego pliku zawiera polskie znaki (ą ć ę ł ń ó ś ź ż
   albo wielkie), bo to jest jej sensem.
"""

from pathlib import Path

import lekcje

KATALOG = Path(__file__).resolve().parents[1] / "lekcje"
NOWY_PLIK = KATALOG / "70_polskie_znaki.txt"
POLSKIE = set("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ")


def _linie_pliku(sciezka):
    return [linia.strip() for linia
            in sciezka.read_text(encoding="utf-8-sig").splitlines()
            if linia.strip()]


def test_format_nowe_pliku_ma_nazwe_i_tekst():
    linie = _linie_pliku(NOWY_PLIK)
    assert len(linie) >= 20, "czekamy co najmniej 20 lekcji"
    for linia in linie:
        nazwa, _, tekst = linia.partition("|")
        assert nazwa.strip(), "linia bez nazwy: " + linia
        assert tekst.strip(), "linia bez tekstu: " + linia


def test_format_wszystkich_plikow_lekcji():
    for sciezka in sorted(KATALOG.glob("*.txt")):
        for linia in _linie_pliku(sciezka):
            if linia.startswith("#"):
                continue  # komentarz, loader go pomija
            nazwa, _, tekst = linia.partition("|")
            assert nazwa.strip(), "{}: linia bez nazwy: {}".format(
                sciezka.name, linia)
            assert tekst.strip(), "{}: linia bez tekstu: {}".format(
                sciezka.name, linia)


def test_brak_duplikatow_nazw_miedzy_plikami():
    nazwy = [linia.partition("|")[0].strip()
             for sciezka in sorted(KATALOG.glob("*.txt"))
             for linia in _linie_pliku(sciezka)
             if "|" in linia and not linia.startswith("#")]
    duplikaty = {n for n in nazwy if nazwy.count(n) > 1}
    assert duplikaty == set(), "zdublowane nazwy: {}".format(duplikaty)


def test_kazda_lekcja_nowego_pliku_ma_polskie_znaki():
    for linia in _linie_pliku(NOWY_PLIK):
        _, _, tekst = linia.partition("|")
        assert POLSKIE & set(tekst), "lekcja bez polskich znaków: " + linia


def test_nowe_lekcje_sa_wczytywane_do_programu():
    nazwy = lekcje.nazwy_lekcji()
    for linia in _linie_pliku(NOWY_PLIK):
        nazwa = linia.partition("|")[0].strip()
        assert nazwa in nazwy, "lekcja nie wczytana: " + nazwa