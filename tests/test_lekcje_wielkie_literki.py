# -*- coding: utf-8 -*-
"""Kategoria lekcji 'Wielkie litery': pisownia wielkich liter."""

import lekcje


def _teksty_wielkich_liter():
    return [t for n, t in lekcje.LEKCJE if n.startswith("Wielkie litery: ")]


def test_kategoria_wielkie_literki_ma_lekcje():
    assert len(_teksty_wielkich_liter()) >= 4


def test_kazda_lekcja_nazywa_sie_z_kategorii():
    for nazwa, _ in lekcje.LEKCJE:
        if nazwa.startswith("Wielkie litery: "):
            assert nazwa.split(": ", 1)[1].strip(), nazwa


def test_lekcje_wielkich_liter_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("Wielkie litery: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa


def test_kategoria_wielkich_liter_nie_psuje_konca_listy():
    # testy rdzenia wymagają, by ostatnie trzy lekcje były z zapasu
    nazwy = lekcje.nazwy_lekcji()
    assert nazwy[-3:] == ["Słowa z ogonkami", "Zdania z ogonkami",
                          "Cyfry w zdaniach"]