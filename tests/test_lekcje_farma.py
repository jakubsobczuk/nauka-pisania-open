# -*- coding: utf-8 -*-
"""Kategoria lekcji 'Farma i wies': zwierzeta, pole, zabudowania, zdania."""

import lekcje


def _teksty_farmy():
    return [t for n, t in lekcje.LEKCJE if n.startswith("Farma i wieś: ")]


def test_kategoria_farma_ma_lekcje():
    assert len(_teksty_farmy()) >= 3


def test_kazda_lekcja_nazywa_sie_z_kategorii():
    for nazwa, _ in lekcje.LEKCJE:
        if nazwa.startswith("Farma i wieś: "):
            assert nazwa.split(": ", 1)[1].strip(), nazwa


def test_lekcje_farma_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("Farma i wieś: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa


def test_kategoria_farma_nie_psuje_konca_listy():
    nazwy = lekcje.nazwy_lekcji()
    assert nazwy[-3:] == ["Słowa z ogonkami", "Zdania z ogonkami",
                          "Cyfry w zdaniach"]