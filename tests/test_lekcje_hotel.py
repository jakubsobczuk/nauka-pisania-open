# -*- coding: utf-8 -*-
"""Kategoria lekcji 'W hotelu': rezerwacja, zameldowanie, usluga, wymeldowanie."""

import lekcje


def _teksty_hotelu():
    return [t for n, t in lekcje.LEKCJE if n.startswith("W hotelu: ")]


def test_kategoria_hotel_ma_lekcje():
    assert len(_teksty_hotelu()) >= 3


def test_kazda_lekcja_nazywa_sie_z_kategorii():
    for nazwa, _ in lekcje.LEKCJE:
        if nazwa.startswith("W hotelu: "):
            assert nazwa.split(": ", 1)[1].strip(), nazwa


def test_lekcje_hotelu_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("W hotelu: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa


def test_kategoria_hotel_nie_psuje_konca_listy():
    nazwy = lekcje.nazwy_lekcji()
    assert nazwy[-3:] == ["Słowa z ogonkami", "Zdania z ogonkami",
                          "Cyfry w zdaniach"]