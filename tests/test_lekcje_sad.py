# -*- coding: utf-8 -*-
"""Kategoria lekcji 'Sad i ogród': drzewa, warzywa, kwiaty, prace w ogrodzie."""

import lekcje


def _teksty_sadu():
    return [t for n, t in lekcje.LEKCJE if n.startswith("Sad i ogród: ")]


def test_kategoria_sad_ma_lekcje():
    assert len(_teksty_sadu()) >= 3


def test_kazda_lekcja_nazywa_sie_z_kategorii():
    for nazwa, _ in lekcje.LEKCJE:
        if nazwa.startswith("Sad i ogród: "):
            assert nazwa.split(": ", 1)[1].strip(), nazwa


def test_lekcje_sadu_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("Sad i ogród: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa


def test_kategoria_sad_nie_psuje_konca_listy():
    nazwy = lekcje.nazwy_lekcji()
    assert nazwy[-3:] == ["Słowa z ogonkami", "Zdania z ogonkami",
                          "Cyfry w zdaniach"]