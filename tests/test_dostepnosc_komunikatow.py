"""Dostepnosc: komunikaty dla czytnika ekranu i mowy to pelne zdania,
bez znakow, ktore syntezator czyta niezrozumiale (strzalki, symbole)."""
import random

import pytest

import logika
import plan_nauki
import tekst_pisania
from tekst_ukonczenia import tekst_ukonczenia

ZAKAZANE = ("->", "=>", "<-", "→", "←", "✓", "✗", "•", "…", "|", "\\", "{", "}", "[", "]")


def _sprawdz(tekst):
    assert tekst and tekst.strip() == tekst, repr(tekst)
    assert tekst.isprintable(), repr(tekst)
    assert "  " not in tekst, repr(tekst)
    assert tekst[-1] in ".!?", repr(tekst)
    for znak in ZAKAZANE:
        assert znak not in tekst, (znak, tekst)


WZORCE = ["Ala ma kota.", "zażółć gęślą jaźń", "Kasa 12,50 zł!", "ąę ćł ńó śź ż"]


@pytest.mark.parametrize("wzorzec", WZORCE)
def test_komunikaty_pisania_to_pelne_zdania(wzorzec):
    rnd = random.Random(7)
    for _ in range(40):
        dlugosc = rnd.randint(0, len(wzorzec))
        tekst = list(wzorzec[:dlugosc])
        if tekst and rnd.random() < 0.6:
            tekst[rnd.randrange(len(tekst))] = rnd.choice("xq1;ó")
        tekst = "".join(tekst)
        pozycja = logika.pierwszy_blad(tekst, wzorzec)
        for nowy, przyp in ((True, False), (False, True), (False, False)):
            msg, do_mowy = tekst_pisania.komunikat_pisania(
                tekst, wzorzec, pozycja, nowy, przyp)
            _sprawdz(msg)
            if do_mowy is not None:
                _sprawdz(do_mowy)


def test_przeciagniecie_tekstu_ma_komunikat():
    msg, _ = tekst_pisania.komunikat_pisania("abcd", "abc", 3, False, False)
    _sprawdz(msg)


@pytest.mark.parametrize("celnosc", [0.0, 50.0, 79.9, 80.0, 95.5, 100.0])
@pytest.mark.parametrize("tryb", [{}, {"wklejono": True}, {"limit_sesji": True},
                                  {"rekord": True}, {"rekord": True, "pierwszy": True},
                                  {"rekord": False, "najlepsze": (88.0, 150.0)}])
def test_komunikat_ukonczenia_to_pelne_zdania(celnosc, tryb):
    _sprawdz(tekst_ukonczenia(celnosc, 123.4, **tryb))


def test_mowiony_komunikat_bledu_ma_pozycje_na_koncu():
    t = logika.komunikat_bledu_mowiony(4, "a", "s")
    _sprawdz(t)
    assert t.rstrip(".").split()[-1] == "5"


def test_prog_zaliczenia_jest_liczba_z_sensownego_zakresu():
    assert 1 <= plan_nauki.PROG_ZALICZENIA <= 100
