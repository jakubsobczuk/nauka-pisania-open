# -*- coding: utf-8 -*-
"""Kategoria lekcji 'Bezpieczenstwo': dom, ulica, numery alarmowe, szkola."""

import lekcje


def _teksty_bezpieczenstwa():
    return [t for n, t in lekcje.LEKCJE if n.startswith("Bezpieczeństwo: ")]


def test_kategoria_bezpieczenstwo_ma_lekcje():
    assert len(_teksty_bezpieczenstwa()) >= 3


def test_kazda_lekcja_nazywa_sie_z_kategorii():
    for nazwa, _ in lekcje.LEKCJE:
        if nazwa.startswith("Bezpieczeństwo: "):
            assert nazwa.split(": ", 1)[1].strip(), nazwa


def test_lekcje_bezpieczenstwo_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("Bezpieczeństwo: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa


def test_kategoria_bezpieczenstwo_nie_psuje_konca_listy():
    nazwy = lekcje.nazwy_lekcji()
    assert nazwy[-3:] == ["Słowa z ogonkami", "Zdania z ogonkami",
                          "Cyfry w zdaniach"]