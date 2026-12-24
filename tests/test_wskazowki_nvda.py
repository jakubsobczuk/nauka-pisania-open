# -*- coding: utf-8 -*-
"""Testy wskazań NVDA dla uczącego się pisać: pełne pary, unikalność, wyszukiwanie."""

import wskazowki_nvda


def test_lista_nie_pusta():
    assert len(wskazowki_nvda.SKROTY) >= 8


def test_skroty_sa_unikalne():
    skroty = [s for s, _ in wskazowki_nvda.SKROTY]
    assert len(set(skroty)) == len(skroty)


def test_kazdy_skrót_ma_opis():
    for skrót, opis in wskazowki_nvda.SKROTY:
        assert skrót and skrót.strip() == skrót
        assert opis and opis.strip() == opis


def test_opis_znajduje_po_skrocie():
    assert wskazowki_nvda.opis("Esc") is not None
    assert wskazowki_nvda.opis("nie_ma_takiego") is None


def test_nazwy_skrotow_sa_posortowane_i_zgodne_z_listą():
    nazwy = wskazowki_nvda.nazwy_skrotow()
    assert nazwy == sorted(nazwy)
    assert len(nazwy) == len(wskazowki_nvda.SKROTY)


def test_skroty_zwracaja_kopie():
    a = wskazowki_nvda.skroty()
    a.append(("x", "y"))
    assert len(wskazowki_nvda.SKROTY) == len(wskazowki_nvda.skroty())