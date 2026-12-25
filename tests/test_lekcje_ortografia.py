"""Kategoria „Ortografia”: słowa w lekcji ćwiczą to, co obiecuje jej nazwa."""

import pytest

import lekcje

TRESC = {nazwa: tekst for nazwa, tekst in lekcje.LEKCJE_PROGRAMU
         if nazwa.startswith("Ortografia: ")}
ZNAKI = {
    "Ortografia: ó czy u": ("ó", "u"),
    "Ortografia: rz czy ż": ("rz", "ż"),
    "Ortografia: ogonki w małych literach": ("ą", "ę"),
}


@pytest.mark.parametrize("nazwa", ZNAKI)
def test_kazde_slowo_cwiczy_temat_lekcji(nazwa):
    slowa = set(TRESC[nazwa].split())
    for slowo in slowa:
        assert any(znak in slowo for znak in ZNAKI[nazwa]), slowo
    for znak in ZNAKI[nazwa]:
        assert any(znak in slowo for slowo in slowa), znak


@pytest.mark.parametrize("nazwa", TRESC)
def test_lekcje_ortografii_sa_czytelne(nazwa):
    tekst = TRESC[nazwa]
    assert 10 <= len(tekst) <= 400
    assert "|" not in tekst and "  " not in tekst
    assert tekst.isprintable()
