"""Testy wydajnosci: wczytanie lekcji ma byc szybkie takze przy setkach lekcji."""
import time

import lekcje


def test_wczytanie_wszystkich_lekcji_trwa_najwyzej_dwie_sekundy():
    start = time.perf_counter()
    wynik = lekcje.wczytaj_lekcje_z_katalogu()
    czas = time.perf_counter() - start
    assert len(wynik) > 100
    assert czas <= 2.0, "wczytanie lekcji trwalo {:.2f} s".format(czas)


def test_lista_nazw_lekcji_trwa_najwyzej_dwie_sekundy():
    start = time.perf_counter()
    nazwy = lekcje.nazwy_lekcji()
    czas = time.perf_counter() - start
    assert len(nazwy) > 100
    assert czas <= 2.0, "lista nazw trwala {:.2f} s".format(czas)


def test_pobranie_tekstu_pojedynczej_lekcji_jest_natychmiastowe():
    ile = len(lekcje.nazwy_lekcji())
    start = time.perf_counter()
    for i in range(0, ile, max(1, ile // 20)):
        assert lekcje.tekst_lekcji(i)
    assert time.perf_counter() - start <= 2.0
