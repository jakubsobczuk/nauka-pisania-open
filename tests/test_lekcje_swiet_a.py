# -*- coding: utf-8 -*-
"""Kategoria lekcji 'Święta i uroczystości': urodziny, święta, życzenia, zdania."""

import lekcje


def _teksty_swiet_a():
    return [t for n, t in lekcje.LEKCJE if n.startswith("Święta i uroczystości: ")]


def test_kategoria_swiet_a_ma_lekcje():
    assert len(_teksty_swiet_a()) >= 3


def test_kazda_lekcja_nazywa_sie_z_kategorii():
    for nazwa, _ in lekcje.LEKCJE:
        if nazwa.startswith("Święta i uroczystości: "):
            assert nazwa.split(": ", 1)[1].strip(), nazwa


def test_lekcje_swiet_a_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("Święta i uroczystości: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa


def test_kategoria_swiet_a_nie_psuje_konca_listy():
    nazwy = lekcje.nazwy_lekcji()
    assert nazwy[-3:] == ["Słowa z ogonkami", "Zdania z ogonkami",
                          "Cyfry w zdaniach"]