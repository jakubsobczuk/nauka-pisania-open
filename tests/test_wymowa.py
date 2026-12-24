import string

import wymowa


def test_k1_nazwy_podstawowe():
    pary = {" ": "spacja", ",": "przecinek", ".": "kropka", ";": "średnik",
            "|": "pionowa kreska", "a": "a", "7": "7", "A": "duże a",
            "ą": "a z ogonkiem", "ż": "z z kropką", "ź": "z z kreską",
            "Ż": "duże z z kropką", "": "nic", "€": "€"}
    for znak, nazwa in pary.items():
        assert wymowa.nazwa_znaku(znak) == nazwa, znak


def test_k1_kazda_interpunkcja_ma_nazwe_i_sa_rozne():
    nazwy = [wymowa.nazwa_znaku(z) for z in string.punctuation]
    assert all(len(n) > 1 for n in nazwy)
    assert len(set(nazwy)) == len(nazwy)


def test_k1_opisz_tekst():
    assert wymowa.opisz_tekst("ma") == "ma"
    assert wymowa.opisz_tekst(" ma") == "spacja, ma"
    assert wymowa.opisz_tekst("dom.") == "dom, kropka"
    assert wymowa.opisz_tekst("") == ""


def test_kazdy_polski_znak_ma_wlasna_nazwe():
    male = "ąćęłńóśźż"
    nazwy = [wymowa.nazwa_znaku(z) for z in male]
    assert len(set(nazwy)) == len(male)
    for znak, nazwa in zip(male, nazwy):
        assert wymowa.nazwa_znaku(znak.upper()) == "duże " + nazwa


def test_opis_slow_nie_gubi_wielkich_liter():
    assert wymowa.opisz_tekst("Jan") == "Jan z dużej litery"
    assert wymowa.opisz_tekst("QWER") == "QWER dużymi literami"
    assert wymowa.opisz_tekst("aB") == "a, duże b"
    assert wymowa.opisz_tekst("A") == "duże a"
    assert wymowa.opisz_tekst("ż") == "z z kropką"


def test_opis_spacji():
    assert wymowa.opisz_tekst(" ") == "spacja"
    assert wymowa.opisz_tekst("ma ") == "ma, spacja"
    assert wymowa.opisz_tekst("ala ma") == "ala, ma"
    assert wymowa.opisz_tekst("a  b") == "a, spacja, spacja, b"
    assert wymowa.opisz_tekst("a | b") == "a, pionowa kreska, b"


def test_wszystkie_znaki_lekcji_maja_cos_do_powiedzenia():
    from lekcje import LEKCJE
    for _, tekst in LEKCJE:
        for znak in tekst:
            assert wymowa.nazwa_znaku(znak).strip(), repr(znak)
