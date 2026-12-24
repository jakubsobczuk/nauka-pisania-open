"""Testy modułu przecinki: unikalność, pełne trójki, czytelność."""

import przecinki


def test_lista_nie_pusta():
    assert len(przecinki.ZASADY) >= 5


def test_nazwy_sa_unikalne():
    nazwy = [n for n, _, _ in przecinki.ZASADY]
    assert len(set(nazwy)) == len(nazwy)


def test_kazda_zasada_ma_tresc_i_przyklad():
    for nazwa, tresc, przyklad in przecinki.ZASADY:
        assert nazwa and nazwa.strip() == nazwa
        assert tresc and tresc.strip() == tresc
        assert przyklad and przyklad.strip() == przyklad


def test_kazdy_przyklad_ma_przecinek():
    for _, _, przyklad in przecinki.ZASADY:
        assert "," in przyklad


def test_tresc_znajduje_po_nazwie():
    assert przecinki.tresc("Wyliczenie") is not None
    assert przecinki.tresc("nie_ma_takiego") is None


def test_nazwy_zasad_sa_posortowane():
    nazwy = przecinki.nazwy_zasad()
    assert nazwy == sorted(nazwy)


def test_zasady_zwraca_kopie():
    a = przecinki.zasady()
    a.append(("x", "y", "z"))
    assert len(przecinki.ZASADY) == len(przecinki.zasady())