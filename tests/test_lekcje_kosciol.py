# -*- coding: utf-8 -*-
"""Kategoria lekcji 'W kosciele': Msza sw., zachowanie, spowiedz, sluby."""

import lekcje


def _teksty_koscioła():
    return [t for n, t in lekcje.LEKCJE if n.startswith("W kościele: ")]


def test_kategoria_kosciol_ma_lekcje():
    assert len(_teksty_koscioła()) >= 3


def test_kazda_lekcja_nazywa_sie_z_kategorii():
    for nazwa, _ in lekcje.LEKCJE:
        if nazwa.startswith("W kościele: "):
            assert nazwa.split(": ", 1)[1].strip(), nazwa


def test_lekcje_kosciola_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("W kościele: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa


def test_kategoria_kosciol_nie_psuje_konca_listy():
    nazwy = lekcje.nazwy_lekcji()
    assert nazwy[-3:] == ["Słowa z ogonkami", "Zdania z ogonkami",
                          "Cyfry w zdaniach"]
