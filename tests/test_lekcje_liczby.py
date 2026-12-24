# -*- coding: utf-8 -*-
"""Kategoria lekcji 'Liczby': liczebniki, procenty, ulamki."""

import lekcje


def _teksty_liczb():
    return [t for n, t in lekcje.LEKCJE if n.startswith("Liczby: ")]


def test_kategoria_liczby_ma_lekcje():
    assert len(_teksty_liczb()) >= 4


def test_kazda_lekcja_nazywa_sie_z_kategorii():
    for nazwa, _ in lekcje.LEKCJE:
        if nazwa.startswith("Liczby: "):
            assert nazwa.split(": ", 1)[1].strip(), nazwa


def test_lekcje_liczb_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("Liczby: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa


def test_kategoria_liczb_nie_psuje_konca_listy():
    nazwy = lekcje.nazwy_lekcji()
    assert nazwy[-3:] == ["Słowa z ogonkami", "Zdania z ogonkami",
                          "Cyfry w zdaniach"]