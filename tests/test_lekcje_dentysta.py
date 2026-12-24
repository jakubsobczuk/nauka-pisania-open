# -*- coding: utf-8 -*-
"""Kategoria lekcji 'U dentysty': wizyta, bol zeba, wsad, higiena."""

import lekcje


def _teksty_dentysta():
    return [t for n, t in lekcje.LEKCJE if n.startswith("U dentysty: ")]


def test_kategoria_dentysta_ma_lekcje():
    assert len(_teksty_dentysta()) >= 3


def test_kazda_lekcja_nazywa_sie_z_kategorii():
    for nazwa, _ in lekcje.LEKCJE:
        if nazwa.startswith("U dentysty: "):
            assert nazwa.split(": ", 1)[1].strip(), nazwa


def test_lekcje_dentysta_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("U dentysty: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa


def test_kategoria_dentysta_nie_psuje_konca_listy():
    nazwy = lekcje.nazwy_lekcji()
    assert nazwy[-3:] == ["Słowa z ogonkami", "Zdania z ogonkami",
                          "Cyfry w zdaniach"]