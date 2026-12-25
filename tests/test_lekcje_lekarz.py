# -*- coding: utf-8 -*-
"""Kategoria lekcji 'U lekarza': rejestracja, badanie, leki, wyniki."""

import lekcje


def _teksty_lekarza():
    return [t for n, t in lekcje.LEKCJE if n.startswith("U lekarza: ")]


def test_kategoria_lekarz_ma_lekcje():
    assert len(_teksty_lekarza()) >= 3


def test_kazda_lekcja_nazywa_sie_z_kategorii():
    for nazwa, _ in lekcje.LEKCJE:
        if nazwa.startswith("U lekarza: "):
            assert nazwa.split(": ", 1)[1].strip(), nazwa


def test_lekcje_lekarza_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("U lekarza: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa
