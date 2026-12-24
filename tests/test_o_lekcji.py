"""Testy zapowiedzi lekcji."""

import lekcje
import o_lekcji

LEKCJE = [("Podstawa", "asdf jkl;"), ("Góra", "sad qw er"),
          ("Powtórka", "fads wers"), ("Wielkie", "Ala Ela ąę")]


def test_pierwsza_lekcja_ma_same_nowe_klawisze():
    assert o_lekcji.nowe_znaki(LEKCJE, 0) == (list("asdfjkl;"), False)


def test_nowe_sa_tylko_te_ktorych_nie_bylo():
    assert o_lekcji.nowe_znaki(LEKCJE, 1) == (list("qwer"), False)
    assert o_lekcji.nowe_znaki(LEKCJE, 2) == ([], False)


def test_wielkie_litery_zglasza_raz():
    nowe, wielkie = o_lekcji.nowe_znaki(LEKCJE, 3)
    assert nowe == ["ą", "ę"] and wielkie
    dalej = LEKCJE + [("Jeszcze", "Ola")]
    assert o_lekcji.nowe_znaki(dalej, 4) == (["o"], False)


def test_opis_z_palcami():
    assert o_lekcji.opis(LEKCJE, 3).split("\n") == [
        "Lekcja 4 z 4: Wielkie.",
        "Nowe klawisze: a z ogonkiem, e z ogonkiem.",
        "A z ogonkiem: prawy Alt i klawisz a, lewy mały palec, "
        "rząd podstawowy.",
        "E z ogonkiem: prawy Alt i klawisz e, lewy środkowy palec, "
        "rząd górny.",
        "Pierwsze wielkie litery: trzymaj Shift małym palcem drugiej ręki "
        "niż ta, która pisze literę.",
        "Do wpisania: 10 znaków."]


def test_opis_bez_nowych_i_z_dluga_lista():
    assert "Bez nowych klawiszy" in o_lekcji.opis(LEKCJE, 2)
    opis = o_lekcji.opis(LEKCJE, 0)
    assert opis.count("palec,") == o_lekcji.NAJWIECEJ_PODPOWIEDZI
    assert "Poznaj klawiaturę" in opis


def test_kazda_lekcja_programu_ma_opis():
    for indeks in range(len(lekcje.LEKCJE)):
        opis = o_lekcji.opis(lekcje.LEKCJE, indeks)
        assert opis.startswith("Lekcja {} z ".format(indeks + 1))
        assert "None" not in opis
