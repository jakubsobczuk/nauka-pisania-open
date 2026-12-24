# -*- coding: utf-8 -*-
"""Testy własności (Claude, 23.12): losowe wejścia ze stałym ziarnem.

Zamiast pojedynczych przykładów sprawdzamy reguły, które muszą zachodzić
dla KAŻDEGO wejścia: liczby się zgadzają, nic się nie wywraca, wynik jest
czytelny dla czytnika ekranu (bez podwójnych spacji i kropek w liczbach).
"""

import random

import pytest

import dyktando
import lekcje
import logika
import statystyki

ZNAKI = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 .,;:!?-ąćęłńóśźżĄĆĘŁŃÓŚŹŻ"


def _tekst(los, maks=40):
    return "".join(los.choice(ZNAKI) for _ in range(los.randint(0, maks)))


def _pary(ile=300, ziarno=2312):
    los = random.Random(ziarno)
    for _ in range(ile):
        wzor = _tekst(los)
        # połowa par to zniekształcona kopia wzorca, żeby trafiać też w prawie-zgodne teksty
        if los.random() < 0.5 and wzor:
            wpis = list(wzor)
            for _ in range(los.randint(0, 3)):
                i = los.randrange(len(wpis))
                wpis[i] = los.choice(ZNAKI)
            wpis = "".join(wpis)
        else:
            wpis = _tekst(los)
        yield wpis, wzor


def test_porownaj_liczby_sie_zgadzaja():
    for wpis, wzor in _pary():
        for ign in (False, True):
            poprawne, bledy = logika.porownaj(wpis, wzor, ign)
            assert poprawne >= 0 and bledy >= 0
            assert poprawne + bledy == len(wpis)


def test_porownaj_identyczne_to_zero_bledow():
    los = random.Random(1)
    for _ in range(100):
        t = _tekst(los)
        assert logika.porownaj(t, t) == (len(t), 0)
        assert logika.pierwszy_blad(t, t) == -1


def test_pierwszy_blad_wskazuje_prawdziwe_niedopasowanie():
    for wpis, wzor in _pary():
        i = logika.pierwszy_blad(wpis, wzor)
        if i == -1:
            assert wzor.startswith(wpis)
        else:
            assert 0 <= i <= len(wzor)
            assert wpis[:i] == wzor[:i]
            assert wpis[i:i + 1] != wzor[i:i + 1] or i >= len(wzor)


def test_nowe_bledy_nie_wywraca_sie_i_liczy_po_jednym():
    los = random.Random(7)
    for _ in range(300):
        wzor = _tekst(los)
        przed = _tekst(los)
        po = przed + _tekst(los, 5) if los.random() < 0.5 else _tekst(los)
        wynik = logika.nowe_bledy(przed, po, wzor)
        assert isinstance(wynik, dict)
        assert all(v == 1 for v in wynik.values())
        assert all(k in wzor for k in wynik)


def test_statystyki_w_dozwolonych_granicach():
    los = random.Random(3)
    for _ in range(500):
        czas = los.uniform(-5, 600)
        znaki = los.randint(-3, 5000)
        bledy = los.randint(0, 6000)
        celnosc, tempo = logika.statystyki(czas, znaki, bledy)
        assert 0.0 <= celnosc <= 100.0
        assert tempo >= 0.0
        opis = logika.opis_sesji(czas, znaki, bledy)
        assert "  " not in opis and "nan" not in opis.lower() and "inf" not in opis.lower()


def test_odmiana_po_liczebniku():
    for n in range(0, 500):
        forma = statystyki.odmien(n, "J", "K", "W")
        assert forma in ("J", "K", "W")
        reszta10, reszta100 = n % 10, n % 100
        if n == 1:
            assert forma == "J"
        elif 12 <= reszta100 <= 14:
            assert forma == "W"
        elif 2 <= reszta10 <= 4:
            assert forma == "K"
        else:
            assert forma == "W"


def test_czas_po_polsku_czytelny_dla_czytnika():
    for s in list(range(0, 400)) + [3599, 3600, 3601, 7322, 86399, 100000]:
        tekst = statystyki.czas_po_polsku(s)
        assert tekst and "  " not in tekst and tekst == tekst.strip()
        assert not tekst.startswith("0 ") or tekst == "0 sekund"
    assert statystyki.czas_po_polsku(0) == "0 sekund"
    assert statystyki.czas_po_polsku(-5) == "0 sekund"


def test_liczba_i_tempo_bez_kropek_dziesietnych():
    los = random.Random(5)
    for _ in range(300):
        w = los.uniform(-10, 900)
        assert "." not in statystyki.liczba(w)
        assert "." not in statystyki.tempo(abs(w))
        assert statystyki.tempo(abs(w)).endswith("na minutę")


def test_tekst_do_wpisania_jest_czysty_i_idempotentny():
    los = random.Random(11)
    for _ in range(300):
        t = _tekst(los, 80).replace(".", "|") if los.random() < 0.5 else _tekst(los, 80)
        wynik = lekcje.tekst_do_wpisania(t)
        assert "|" not in wynik and "  " not in wynik
        assert wynik == wynik.strip()
        assert lekcje.tekst_do_wpisania(wynik) == wynik


def test_dyktando_porownaj_identyczne_i_symetria_slow():
    los = random.Random(13)
    for _ in range(200):
        t = " ".join(_tekst(los, 8) for _ in range(los.randint(0, 6)))
        w = dyktando.porownaj(t, t)
        if w["slowa"]:
            assert w["celnosc"] == 100.0 and w["roznice"] == []
        assert dyktando.bledy_znakow(t, t) == {}
    for wpis, wzor in _pary(150, 17):
        a = dyktando.porownaj(wpis, wzor)
        b = dyktando.porownaj(wzor, wpis)
        assert a["slowa"] == b["slowa"]
        assert 0.0 <= a["celnosc"] <= 100.0


def test_podziel_na_fragmenty_zachowuje_slowa_i_limity():
    los = random.Random(19)
    for _ in range(200):
        slowa = [_tekst(los, 9).replace(" ", "x") or "a" for _ in range(los.randint(0, 20))]
        tekst = " ".join(slowa)
        maks_slow = los.randint(1, 5)
        fragmenty = dyktando.podziel_na_fragmenty(tekst, maks_slow, 30)
        assert " ".join(fragmenty).split() == tekst.split()
        assert all(f and len(f.split()) <= maks_slow for f in fragmenty)


def test_podglad_dzieli_na_pokrywajace_sie_wiersze():
    podglad = pytest.importorskip("podglad")
    los = random.Random(23)
    for _ in range(200):
        t = _tekst(los, 120)
        szer = los.randint(1, 30)
        wiersze = podglad.podziel(t, szer)
        pozycja = 0
        for a, b in wiersze:
            assert a == pozycja and b > a and b - a <= szer
            pozycja = b
        assert pozycja == len(t)


def test_teksty_z_plikow_podziel_nie_zwraca_pustych_fragmentow():
    modul = pytest.importorskip("teksty_z_plikow")
    los = random.Random(29)
    for _ in range(100):
        t = "\n".join(
            " ".join(_tekst(los, 12) for _ in range(los.randint(0, 5)))
            for _ in range(los.randint(0, 6))
        )
        for dl in (50, 200, 400):
            fragmenty = modul.podziel(t, dl)
            assert all(f.strip() for f in fragmenty)
            assert all("  " not in f for f in fragmenty)
