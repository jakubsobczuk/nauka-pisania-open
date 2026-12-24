# -*- coding: utf-8 -*-
"""Kategoria lekcji 'Transport i komunikacja': srodki transportu, lotnisko, miasto, znaki."""

import lekcje


def _teksty_transportu():
    return [t for n, t in lekcje.LEKCJE if n.startswith("Transport i komunikacja: ")]


def test_kategoria_transport_ma_lekcje():
    assert len(_teksty_transportu()) >= 3


def test_kazda_lekcja_nazywa_sie_z_kategorii():
    for nazwa, _ in lekcje.LEKCJE:
        if nazwa.startswith("Transport i komunikacja: "):
            assert nazwa.split(": ", 1)[1].strip(), nazwa


def test_lekcje_transport_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("Transport i komunikacja: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa


def test_kategoria_transport_nie_psuje_konca_listy():
    nazwy = lekcje.nazwy_lekcji()
    assert nazwy[-3:] == ["Słowa z ogonkami", "Zdania z ogonkami",
                          "Cyfry w zdaniach"]