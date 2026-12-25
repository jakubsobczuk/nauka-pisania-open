"""Kategoria „Przecinki”: zdania pokazują zasadę, o której mówi nazwa."""

import re

import pytest

import lekcje

TRESC = {nazwa: tekst for nazwa, tekst in lekcje.LEKCJE_PROGRAMU
         if nazwa.startswith("Przecinki: ")}


def test_kategoria_przecinki_ma_lekcje():
    assert len(TRESC) >= 5


@pytest.mark.parametrize("nazwa", TRESC)
def test_kazde_zdanie_ma_przecinek(nazwa):
    for zdanie in re.findall(r"[^.!?]+[.!?]", TRESC[nazwa]):
        assert "," in zdanie, zdanie


@pytest.mark.parametrize("spojnik", ["ale", "a"])
def test_przecinek_przed_spojnikiem(spojnik):
    tekst = TRESC["Przecinki: przed spójnikiem " + spojnik]
    assert ", {} ".format(spojnik) in tekst


def test_bez_przecinka_przed_i():
    tekst = TRESC["Przecinki: bez przecinka przed i"]
    assert " i " in tekst and ", i " not in tekst


@pytest.mark.parametrize("nazwa", TRESC)
def test_lekcje_przecinkow_sa_czytelne(nazwa):
    tekst = TRESC[nazwa]
    assert 10 <= len(tekst) <= 400
    assert "|" not in tekst and "  " not in tekst
    assert tekst.isprintable()
