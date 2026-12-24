import random

import generator

SLOWA = ["dom", "kot", "żaba", "jeż", "oko", "żona", "mama", "plaża"]


def test_k2_ogranicza_dlugosc_i_cwiczy_znak():
    for ziarno in range(30):
        tekst = generator.generuj_cwiczenie([("ż", 5)], SLOWA, 60, ziarno)
        czesci = tekst.split(" ")
        assert 0 < len(tekst) <= 60
        assert "" not in czesci
        assert sum("ż" in s for s in czesci) * 2 >= len(czesci)
        assert all(a != b for a, b in zip(czesci, czesci[1:]))


def test_k2_powtarzalny_i_pusty():
    a = generator.generuj_cwiczenie([("ż", 5)], SLOWA, ziarno=1)
    assert a == generator.generuj_cwiczenie([("ż", 5)], SLOWA, ziarno=1)
    assert generator.generuj_cwiczenie([], SLOWA) == ""
    assert generator.generuj_cwiczenie([(" ", 9)], SLOWA) == ""


def test_k2_brak_slow_daje_sylaby():
    tekst = generator.generuj_cwiczenie([("q", 3)], SLOWA, 40, 2)
    assert "q" in tekst and len(tekst) <= 40
    assert "q" in generator.generuj_cwiczenie([("q", 3)], [], 40, 2)


def test_czestszy_blad_to_czestszy_znak():
    ile_z, ile_k = 0, 0
    for ziarno in range(50):
        tekst = generator.generuj_cwiczenie(
            [("ż", 20), ("k", 1)], SLOWA, 80, ziarno)
        ile_z += tekst.count("ż")
        ile_k += tekst.count("k")
    assert ile_z > ile_k * 2


def test_nie_uzywa_globalnego_losowania():
    random.seed(5)
    oczekiwane = random.random()
    random.seed(5)
    generator.generuj_cwiczenie([("a", 1)], SLOWA, ziarno=3)
    assert random.random() == oczekiwane


def test_kazdy_znak_daje_cwiczenie_w_limicie():
    for znak in "aąbcćdeęfghijklłmnńoópqrsśtuvwxyzźżAŻ0123456789.,;:!?-()":
        for dlugosc in (1, 2, 7, 60):
            tekst = generator.generuj_cwiczenie(
                [(znak, 1)], generator.SLOWA, dlugosc, 0)
            assert len(tekst) <= dlugosc, (znak, dlugosc)
            if dlugosc >= 7:
                assert znak in tekst, (znak, dlugosc, tekst)


def test_smieci_na_wejsciu_nie_wywalaja():
    smieci = [None, ("ab", 2), (5, 1), ("a",), ("b", "x"), ("c", -1),
              ("d", float("nan"))]
    assert generator.generuj_cwiczenie(smieci, SLOWA) == ""
    assert generator.generuj_cwiczenie(None, SLOWA) == ""
    assert generator.generuj_cwiczenie([("a", 1)], SLOWA, 0) == ""


def test_slowa_domyslne_bez_powtorek_i_spacji():
    assert len(generator.SLOWA) == len(set(generator.SLOWA))
    assert all(s.isalpha() and s == s.lower() for s in generator.SLOWA)
