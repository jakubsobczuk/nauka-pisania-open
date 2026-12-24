# -*- coding: utf-8 -*-
"""Kategoria lekcji 'Pytania i odpowiedzi': tak/nie, jak i gdzie, czy, rozmowa."""

import lekcje


def _teksty_pytania():
    return [t for n, t in lekcje.LEKCJE if n.startswith("Pytania i odpowiedzi: ")]


def test_kategoria_pytania_ma_lekcje():
    assert len(_teksty_pytania()) >= 3


def test_kazda_lekcja_nazywa_sie_z_kategorii():
    for nazwa, _ in lekcje.LEKCJE:
        if nazwa.startswith("Pytania i odpowiedzi: "):
            assert nazwa.split(": ", 1)[1].strip(), nazwa


def test_lekcje_pytania_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("Pytania i odpowiedzi: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa


def test_kategoria_pytania_nie_psuje_konca_listy():
    nazwy = lekcje.nazwy_lekcji()
    assert nazwy[-3:] == ["Słowa z ogonkami", "Zdania z ogonkami",
                          "Cyfry w zdaniach"]
