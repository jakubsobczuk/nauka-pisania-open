"""Monitor brajlowski ma zwykle 40 pól: najważniejsze musi być na początku."""

import sys
import types

import pytest

import moje_lekcje
import pierwsze_kroki
import probuj_nowosci
import skroty_trening

POLA = 40


@pytest.mark.parametrize("krok", range(len(pierwsze_kroki.KROKI)))
def test_pierwsze_kroki_mowia_od_razu_co_nacisnac(krok):
    tekst, klawisze = pierwsze_kroki.KROKI[krok]
    poczatek = tekst[:POLA]
    assert "aciśnij" in poczatek or "apisz" in poczatek, poczatek


@pytest.mark.parametrize("zestaw", range(len(skroty_trening.ZESTAWY)))
def test_trening_skrotow_zaczyna_od_zadania(zestaw):
    trening = skroty_trening.Trening(zestaw)
    while not trening.ukonczone():
        assert trening.powitanie().startswith("Naciśnij: " + trening.czynnosc)
        assert len("Naciśnij: " + trening.czynnosc) <= POLA
        skrot = skroty_trening.nazwa_skrotu(trening.cel)
        assert skrot in trening.podpowiedz()[:POLA], trening.podpowiedz()
        trening.nacisnij(trening.cel)


def test_zajeta_nazwa_lekcji_jest_na_poczatku():
    nazwa = "a" * moje_lekcje.NAJDLUZSZA_NAZWA
    zdanie = moje_lekcje.blad(nazwa, "abc", [nazwa])
    assert zdanie.startswith("Nazwa zajęta:")


def test_nowosci_pisza_tez_na_monitorze_brajlowskim(monkeypatch):
    zapis = []

    class Wyjscie:
        def output(self, tekst, interrupt=False):
            zapis.append(("mowa", tekst))

        def braille(self, tekst):
            zapis.append(("brajl", tekst))

    import mowa_publiczna
    monkeypatch.setattr(mowa_publiczna, "PublicznaMowa", Wyjscie)

    probuj_nowosci.powiedz("Próba")

    assert zapis == [("mowa", "Próba"), ("brajl", "Próba")]
