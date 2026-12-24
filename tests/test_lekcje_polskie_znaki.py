# -*- coding: utf-8 -*-
"""Kategoria lekcji 'Polskie znaki': diakrytyki i ich wymowa."""

import lekcje


def _teksty_polskich_znakow():
    return [t for n, t in lekcje.LEKCJE if n.startswith("Polskie znaki: ")]


def test_kategoria_polskie_znaki_ma_lekcje():
    assert len(_teksty_polskich_znakow()) >= 4


def test_kazda_lekcja_nazywa_sie_z_kategorii():
    for nazwa, _ in lekcje.LEKCJE:
        if nazwa.startswith("Polskie znaki: "):
            assert nazwa.split(": ", 1)[1].strip(), nazwa


def test_lekcje_polskich_znakow_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("Polskie znaki: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa


def test_kategoria_polskich_znakow_nie_psuje_konca_listy():
    nazwy = lekcje.nazwy_lekcji()
    assert nazwy[-3:] == ["Słowa z ogonkami", "Zdania z ogonkami",
                          "Cyfry w zdaniach"]