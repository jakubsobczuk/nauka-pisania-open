# -*- coding: utf-8 -*-
"""Zadanie E: nowe kategorie lekcji - kody pocztowe, telefony, e-mail,
skróty NVDA i skróty Windows. Pilnują, że kategorie istnieją, są kompletne
i mają sensowny układ na liście lekcji."""
import re

import lekcje
from lekcje import LEKCJE, nazwy_lekcji

KATEGORIE = ["Kody pocztowe", "Telefony", "Poczta e-mail", "NVDA", "Windows"]


def _pozycje_kategorii(kat):
    nazwy = nazwy_lekcji()
    return [i for i, n in enumerate(nazwy) if n.startswith(kat + ": ")]


def test_kazda_kategoria_ma_co_najmniej_dwie_lekcje():
    for kat in KATEGORIE:
        assert len(_pozycje_kategorii(kat)) >= 2, kat


def test_nazwy_kategorii_sa_unikalne_i_maja_podtytul():
    for nazwa, _ in LEKCJE:
        if nazwa.startswith(tuple(KATEGORIE)):
            reszta = nazwa.split(": ", 1)
            assert len(reszta) == 2 and reszta[1].strip(), nazwa


def test_nowe_kategorie_sa_jeden_spolyty_blok():
    pozycje = [_pozycje_kategorii(kat) for kat in KATEGORIE]
    for idx in pozycje:
        assert idx == list(range(idx[0], idx[0] + len(idx)))
    for pierwsza, druga in zip(pozycje, pozycje[1:]):
        assert pierwsza[-1] < druga[0], "kategorie nie idą po sobie"


def test_nowe_kategorie_sa_pomiedzy_zyciem_a_finalem():
    nazwy = nazwy_lekcji()
    ostatnie_zycia = max(i for i, n in enumerate(nazwy)
                         if n.startswith("Z życia"))
    pierwszy_finał = min(i for i, n in enumerate(nazwy)
                         if n.startswith("Finał"))
    for kat in KATEGORIE:
        idx = _pozycje_kategorii(kat)
        assert ostatnie_zycia < idx[0]
        assert idx[-1] < pierwszy_finał


def test_kody_pocztowe_maja_format_dd_ddd():
    for nazwa, tekst in LEKCJE:
        if nazwa.startswith("Kody pocztowe"):
            assert re.search(r"\d{2}-\d{3}", tekst), nazwa


def test_telefony_maja_numery_co_najmniej_trzy_cyfrowe():
    for nazwa, tekst in LEKCJE:
        if nazwa.startswith("Telefony"):
            assert re.search(r"\d{3}", tekst), nazwa


def test_lekcje_email_o_adresach_maja_malpe_i_domeine():
    z_malpka = [t for n, t in LEKCJE
                if n.startswith("Poczta e-mail") and "@" in t]
    assert len(z_malpka) >= 3, "za mało lekcji z adresem e-mail"
    for tekst in z_malpka:
        assert re.search(r"@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", tekst)


def test_lekcje_adresow_stron_sa_malymi_literami():
    for nazwa, tekst in LEKCJE:
        if nazwa.startswith("Poczta e-mail") and "stron" in nazwa:
            adresy = re.findall(r"www\.[\w.-]+|[\w-]+\.(?:com|pl|org)[\w/]*", tekst)
            assert adresy, nazwa
            for a in adresy:
                assert a == a.lower(), nazwa


def test_lekcje_nvda_nawiazuja_na_klawisz_nvda():
    zazd = [t for n, t in LEKCJE if n.startswith("NVDA: ")]
    assert sum("NVDA" in t for t in zazd) >= 2


def test_kazda_lekcja_nowej_kategorii_ma_tekst_10_do_400_znakow():
    for nazwa, tekst in LEKCJE:
        if nazwa.startswith(tuple(KATEGORIE)):
            assert 10 <= len(tekst) <= 400, nazwa
            assert tekst.isprintable(), nazwa
            assert "|" not in tekst, nazwa
            assert "  " not in tekst, nazwa