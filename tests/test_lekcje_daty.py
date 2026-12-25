# -*- coding: utf-8 -*-
"""Kategoria lekcji 'Daty': dni tygodnia, miesiace, pelne daty."""

import lekcje


def _teksty_dat():
    return [t for n, t in lekcje.LEKCJE if n.startswith("Daty: ")]


def test_kategoria_daty_ma_lekcje():
    assert len(_teksty_dat()) >= 3


def test_kazda_lekcja_nazywa_sie_z_kategorii():
    for nazwa, _ in lekcje.LEKCJE:
        if nazwa.startswith("Daty: "):
            assert nazwa.split(": ", 1)[1].strip(), nazwa


def test_lekcje_dat_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("Daty: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa
