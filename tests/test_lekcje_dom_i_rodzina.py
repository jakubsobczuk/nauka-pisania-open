# -*- coding: utf-8 -*-
"""Kategoria lekcji 'Dom i rodzina': slowa i zdania codziennego slownictwa."""

import lekcje


def _teksty_domu():
    return [t for n, t in lekcje.LEKCJE if n.startswith("Dom i rodzina: ")]


def test_kategoria_dom_ma_lekcje():
    assert len(_teksty_domu()) >= 3


def test_kazda_lekcja_nazywa_sie_z_kategorii():
    for nazwa, _ in lekcje.LEKCJE:
        if nazwa.startswith("Dom i rodzina: "):
            assert nazwa.split(": ", 1)[1].strip(), nazwa


def test_lekcje_domu_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("Dom i rodzina: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa


def test_kategoria_domu_nie_psuje_konca_listy():
    nazwy = lekcje.nazwy_lekcji()
    assert nazwy[-3:] == ["Słowa z ogonkami", "Zdania z ogonkami",
                          "Cyfry w zdaniach"]