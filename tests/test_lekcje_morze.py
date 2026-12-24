# -*- coding: utf-8 -*-
"""Kategoria lekcji 'Morze i ryby': zwierzeta, plaza, w wodzie, ryby."""

import lekcje


def _teksty_morza():
    return [t for n, t in lekcje.LEKCJE if n.startswith("Morze i ryby: ")]


def test_kategoria_morze_ma_lekcje():
    assert len(_teksty_morza()) >= 3


def test_kazda_lekcja_nazywa_sie_z_kategorii():
    for nazwa, _ in lekcje.LEKCJE:
        if nazwa.startswith("Morze i ryby: "):
            assert nazwa.split(": ", 1)[1].strip(), nazwa


def test_lekcje_morze_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("Morze i ryby: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa


def test_kategoria_morze_nie_psuje_konca_listy():
    nazwy = lekcje.nazwy_lekcji()
    assert nazwy[-3:] == ["Słowa z ogonkami", "Zdania z ogonkami",
                          "Cyfry w zdaniach"]