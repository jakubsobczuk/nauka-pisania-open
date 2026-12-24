# -*- coding: utf-8 -*-
"""Kategoria lekcji 'Ortografia': każda trudna pointa ze slowa_trudne
pojawia się w lekcji do przepisania."""

import lekcje
import slowa_trudne


def _teksty_ortografii():
    return [t for n, t in lekcje.LEKCJE if n.startswith("Ortografia: ")]


def test_kategoria_ortografia_ma_dwie_lekcje():
    assert len(_teksty_ortografii()) >= 2


def test_kazde_trudne_slowo_jest_w_lekcji():
    teksty = " ".join(_teksty_ortografii()).lower()
    for slowo, _ in slowa_trudne.SLOWA:
        assert slowo.lower() in teksty, slowo


def test_lekcje_ortografii_sa_czytelne():
    for nazwa, tekst in lekcje.LEKCJE:
        if nazwa.startswith("Ortografia: "):
            assert 10 <= len(tekst) <= 400, nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa
            assert tekst.isprintable(), nazwa