# -*- coding: utf-8 -*-
"""Kategoria lekcji 'W pociągu': bilet, wagon, przesiadka, opóźnienie."""

import lekcje


def _teksty_pociagu():
    return [t for n, t in lekcje.LEKCJE if n.startswith("W pociągu: ")]


def test_kategoria_pociag_ma_lekcje():
    assert len(_teksty_pociagu()) >= 3


def test_kazda_lekcja_nazywa_sie_z_kategorii():
    for nazwa, _ in lekcje.LEKCJE:
        if nazwa.startswith("W pociągu: "):
            assert nazwa.split(": ", 1)[1].strip(), nazwa


def test_lekcje_pociagu_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("W pociągu: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa
