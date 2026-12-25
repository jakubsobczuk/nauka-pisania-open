# -*- coding: utf-8 -*-
"""Kategoria lekcji 'Cytowanie': cudzysłów i mowa bezpośrednia."""

import lekcje


def _teksty_cytowan():
    return [t for n, t in lekcje.LEKCJE if n.startswith("Cytowanie: ")]


def test_kategoria_cytowanie_ma_lekcje():
    assert len(_teksty_cytowan()) >= 4


def test_lekcje_cytowania_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("Cytowanie: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa
