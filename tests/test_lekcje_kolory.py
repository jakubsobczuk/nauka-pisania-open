# -*- coding: utf-8 -*-
"""Kategoria lekcji 'Kolory i kształty': kolory, kształty, przedmioty, zdania."""

import lekcje


def _teksty_kolory():
    return [t for n, t in lekcje.LEKCJE if n.startswith("Kolory i kształty: ")]


def test_kategoria_kolory_ma_lekcje():
    assert len(_teksty_kolory()) >= 3


def test_kazda_lekcja_nazywa_sie_z_kategorii():
    for nazwa, _ in lekcje.LEKCJE:
        if nazwa.startswith("Kolory i kształty: "):
            assert nazwa.split(": ", 1)[1].strip(), nazwa


def test_lekcje_kolory_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("Kolory i kształty: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa


def test_kategoria_kolory_nie_psuje_konca_listy():
    nazwy = lekcje.nazwy_lekcji()
    assert nazwy[-3:] == ["Słowa z ogonkami", "Zdania z ogonkami",
                          "Cyfry w zdaniach"]