# -*- coding: utf-8 -*-
"""Kategoria lekcji 'Przymiotniki': cechy rzeczy i odmiana przymiotników."""

import lekcje


def _teksty_przymnikow():
    return [t for n, t in lekcje.LEKCJE if n.startswith("Przymiotniki: ")]


def test_kategoria_przymiotniki_ma_lekcje():
    assert len(_teksty_przymnikow()) >= 4


def test_kazda_lekcja_nazywa_sie_z_kategorii():
    for nazwa, _ in lekcje.LEKCJE:
        if nazwa.startswith("Przymiotniki: "):
            assert nazwa.split(": ", 1)[1].strip(), nazwa


def test_lekcje_przymnikow_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("Przymiotniki: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa
