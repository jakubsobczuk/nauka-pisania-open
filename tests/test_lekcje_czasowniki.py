# -*- coding: utf-8 -*-
"""Kategoria lekcji 'Czasowniki': czasy i przeczenie."""

import lekcje


def _teksty_czasownikow():
    return [t for n, t in lekcje.LEKCJE if n.startswith("Czasowniki: ")]


def test_kategoria_czasowniki_ma_lekcje():
    assert len(_teksty_czasownikow()) >= 4


def test_kazda_lekcja_nazywa_sie_z_kategorii():
    for nazwa, _ in lekcje.LEKCJE:
        if nazwa.startswith("Czasowniki: "):
            assert nazwa.split(": ", 1)[1].strip(), nazwa


def test_lekcje_czasownikow_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("Czasowniki: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa


def test_kategoria_czasownikow_nie_psuje_konca_listy():
    nazwy = lekcje.nazwy_lekcji()
    assert nazwy[-3:] == ["Słowa z ogonkami", "Zdania z ogonkami",
                          "Cyfry w zdaniach"]