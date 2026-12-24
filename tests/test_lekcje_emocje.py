# -*- coding: utf-8 -*-
"""Kategoria lekcji 'Emocje i uczucia': podstawowe, wyrażanie, przyczyny, zdania."""

import lekcje


def _teksty_emocje():
    return [t for n, t in lekcje.LEKCJE if n.startswith("Emocje i uczucia: ")]


def test_kategoria_emocje_ma_lekcje():
    assert len(_teksty_emocje()) >= 3


def test_kazda_lekcja_nazywa_sie_z_kategorii():
    for nazwa, _ in lekcje.LEKCJE:
        if nazwa.startswith("Emocje i uczucia: "):
            assert nazwa.split(": ", 1)[1].strip(), nazwa


def test_lekcje_emocje_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("Emocje i uczucia: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa


def test_kategoria_emocje_nie_psuje_konca_listy():
    nazwy = lekcje.nazwy_lekcji()
    assert nazwy[-3:] == ["Słowa z ogonkami", "Zdania z ogonkami",
                          "Cyfry w zdaniach"]