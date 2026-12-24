# -*- coding: utf-8 -*-
"""Kategoria lekcji 'Przecinki': każda zasada z przecinki ma lekcję."""

import lekcje
import przecinki


def _teksty_przecinkow():
    return [t for n, t in lekcje.LEKCJE if n.startswith("Przecinki: ")]


def test_kategoria_przecinki_ma_lekcje():
    assert len(_teksty_przecinkow()) >= 5


def test_kazda_zasada_ma_lekcje():
    nazwy = " ".join(n for n, _ in lekcje.LEKCJE).lower()
    teksty = " ".join(_teksty_przecinkow()).lower()
    for nazwa, tresc, przyklad in przecinki.ZASADY:
        assert nazwa.lower() in nazwy or nazwa.lower() in teksty, nazwa
        assert przyklad.lower() in teksty, przyklad


def test_lekcje_przecinkow_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("Przecinki: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa