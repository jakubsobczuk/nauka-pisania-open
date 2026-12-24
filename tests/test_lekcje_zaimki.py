# -*- coding: utf-8 -*-
"""Kategoria lekcji 'Zaimki': zaimki osobowe, dzierżawcze i inne."""

import lekcje


def _teksty_zaimkow():
    return [t for n, t in lekcje.LEKCJE if n.startswith("Zaimki: ")]


def test_kategoria_zaimki_ma_lekcje():
    assert len(_teksty_zaimkow()) >= 4


def test_kazda_lekcja_nazywa_sie_z_kategorii():
    for nazwa, _ in lekcje.LEKCJE:
        if nazwa.startswith("Zaimki: "):
            assert nazwa.split(": ", 1)[1].strip(), nazwa


def test_lekcje_zaimkow_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("Zaimki: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa


def test_kategoria_zaimkow_nie_psuje_konca_listy():
    nazwy = lekcje.nazwy_lekcji()
    assert nazwy[-3:] == ["Słowa z ogonkami", "Zdania z ogonkami",
                          "Cyfry w zdaniach"]