# -*- coding: utf-8 -*-
"""Kategoria lekcji 'Sport': dyscypliny, czasowniki, obiekty, cele."""

import lekcje


def _teksty_sportu():
    return [t for n, t in lekcje.LEKCJE if n.startswith("Sport: ")]


def test_kategoria_sport_ma_lekcje():
    assert len(_teksty_sportu()) >= 3


def test_kazda_lekcja_nazywa_sie_z_kategorii():
    for nazwa, _ in lekcje.LEKCJE:
        if nazwa.startswith("Sport: "):
            assert nazwa.split(": ", 1)[1].strip(), nazwa


def test_lekcje_sportu_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("Sport: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa
