"""Kategoria „Ortografia”: zdania w lekcji ćwiczą to, co obiecuje jej nazwa."""

import re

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
def test_zdania_cwicza_temat_lekcji(nazwa):
    for zdanie in re.split(r"(?<=\.) ", TRESC[nazwa]):
        assert any(znak in zdanie.lower() for znak in ZNAKI[nazwa]), zdanie
    for znak in ZNAKI[nazwa]:
        assert TRESC[nazwa].lower().count(znak) >= 2, znak


@pytest.mark.parametrize("nazwa", TRESC)
def test_lekcje_ortografii_sa_czytelne(nazwa):
    tekst = TRESC[nazwa]
    assert 10 <= len(tekst) <= 400
    assert "|" not in tekst and "  " not in tekst
    assert tekst.isprintable()
