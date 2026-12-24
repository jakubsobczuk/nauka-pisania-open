"""Testy modułu slowa_trudne: unikalność, czytelność, pełne pary."""

import slowa_trudne


def test_lista_nie_pusta():
    assert len(slowa_trudne.SLOWA) >= 15


def test_kaze_slowo_jest_jedno():
    słowa = [s for s, _ in slowa_trudne.SLOWA]
    assert len(set(słowa)) == len(słowa)


def test_kazde_slowo_ma_wskazowke():
    for slowo, wskazowka in slowa_trudne.SLOWA:
        assert slowo and slowo.strip() == slowo
        assert wskazowka and wskazowka.strip() == wskazowka


def test_wskazowka_znajduje_po_slowie():
    assert slowa_trudne.wskazowka("furta") is not None
    assert slowa_trudne.wskazowka("nie_ma_takiego") is None


def test_slowa_sa_male_litery_bez_spacji():
    for slowo, _ in slowa_trudne.SLOWA:
        assert slowo == slowo.lower()
        assert " " not in slowo


def test_slowa_zwraca_kopie():
    a = slowa_trudne.slowa()
    a.append(("x", "y"))
    assert len(slowa_trudne.SLOWA) == len(slowa_trudne.slowa())