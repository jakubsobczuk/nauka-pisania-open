# -*- coding: utf-8 -*-
"""Kategoria lekcji 'Spójniki': łączenie wyrazów i zdań."""

import lekcje


def _teksty_spójników():
    return [t for n, t in lekcje.LEKCJE if n.startswith("Spójniki: ")]


def test_kategoria_spójniki_ma_lekcje():
    assert len(_teksty_spójników()) >= 4


def test_kazda_lekcja_nazywa_sie_z_kategorii():
    for nazwa, _ in lekcje.LEKCJE:
        if nazwa.startswith("Spójniki: "):
            assert nazwa.split(": ", 1)[1].strip(), nazwa


def test_lekcje_spójników_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("Spójniki: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa


def test_kategoria_spójników_nie_psuje_konca_listy():
    nazwy = lekcje.nazwy_lekcji()
    assert nazwy[-3:] == ["Słowa z ogonkami", "Zdania z ogonkami",
                          "Cyfry w zdaniach"]