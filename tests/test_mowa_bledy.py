# -*- coding: utf-8 -*-
"""Mowa nie moze po cichu gubic bledow (zadanie K, Claude 23.12)."""

import mowa


class Wyjscie:
    def __init__(self, blad_mowy=None, blad_brajla=None):
        self.powiedziane, self.brajl = [], []
        self._bm, self._bb = blad_mowy, blad_brajla

    def output(self, tekst, interrupt=True):
        if self._bm:
            raise self._bm
        self.powiedziane.append(tekst)

    def braille(self, tekst):
        if self._bb:
            raise self._bb
        self.brajl.append(tekst)


def test_udana_mowa_nie_zostawia_sladu_bledu():
    w = Wyjscie()
    m = mowa.Mowca(fabryka=lambda: w)
    assert m.powiedz("Dzień dobry.") is True
    assert m.ostatni_blad is None and m.liczba_bledow == 0
    assert not m.mowa_niedostepna()
    assert w.powiedziane == ["Dzień dobry."]


def test_blad_mowy_jest_zapamietany_i_zapisany_bez_tresci():
    zapisane = []
    m = mowa.Mowca(fabryka=lambda: Wyjscie(blad_mowy=OSError("tajny tekst ucznia")),
                   zapisz_blad=zapisane.append)
    assert m.powiedz("Ala ma kota.") is False
    assert m.ostatni_blad == "OSError"
    assert m.liczba_bledow == 1 and m.mowa_niedostepna()
    assert zapisane == ["OSError"]
    assert "tajny" not in " ".join(zapisane)


def test_blad_fabryki_tez_jest_notowany():
    def zla():
        raise RuntimeError("brak czytnika")
    m = mowa.Mowca(fabryka=zla)
    assert m.powiedz("tekst") is False
    assert m.ostatni_blad == "RuntimeError" and m.mowa_niedostepna()


def test_awaria_zapisu_bledu_nie_wywraca_mowy():
    def zly_zapis(nazwa):
        raise ValueError("dziennik niedostepny")
    m = mowa.Mowca(fabryka=lambda: Wyjscie(blad_mowy=OSError()), zapisz_blad=zly_zapis)
    assert m.powiedz("tekst") is False
    assert m.liczba_bledow == 1


def test_po_bledzie_nastepna_udana_proba_czysci_stan():
    stan = {"psuj": True}

    class Zmienne(Wyjscie):
        def output(self, tekst, interrupt=True):
            if stan["psuj"]:
                raise OSError()
            super().output(tekst, interrupt)

    m = mowa.Mowca(fabryka=lambda: Zmienne())
    assert m.powiedz("a") is False and m.mowa_niedostepna()
    stan["psuj"] = False
    assert m.powiedz("b") is True
    assert not m.mowa_niedostepna() and m.liczba_bledow == 1


def test_brak_brajla_jest_liczony_ale_mowa_dziala():
    w = Wyjscie(blad_brajla=NotImplementedError())
    m = mowa.Mowca(fabryka=lambda: w)
    assert m.powiedz("tekst") is True
    assert m.liczba_bledow_brajla == 1 and not m.mowa_niedostepna()


def test_pusty_tekst_nie_jest_bledem():
    m = mowa.Mowca(fabryka=lambda: Wyjscie())
    assert m.powiedz("") is False
    assert m.liczba_bledow == 0 and not m.mowa_niedostepna()
