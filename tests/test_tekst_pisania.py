# -*- coding: utf-8 -*-
"""Komunikaty o postępie pisania (zadanie L, Claude 23.12)."""

import logika
import tekst_pisania as tp


def _wynik(tekst, wzorzec, nowy=False, przypomnij=False):
    poz = logika.pierwszy_blad(tekst, wzorzec)
    return tp.komunikat_pisania(tekst, wzorzec, poz, nowy, przypomnij)


def test_poprawny_postep():
    msg, mowa = _wynik("Ala", "Ala ma kota.")
    assert msg == "Poprawnie, wpisano 3 z 12."
    assert mowa is None


def test_blad_w_srodku_ma_postep_i_osobny_tekst_do_mowy():
    msg, mowa = _wynik("Alx", "Ala ma kota.", nowy=True)
    assert "Postęp: 3 z 12 znaków." in msg
    assert mowa and "Koniec tekstu" not in msg


def test_za_duzo_znakow():
    msg, mowa = _wynik("Ala ma kota.x", "Ala ma kota.")
    assert msg == "Za dużo znaków, tekst lekcji się skończył."
    assert mowa is None


def test_koniec_tekstu_z_bledem_dostaje_wyraznie_informacje():
    msg, mowa = _wynik("Alx ma kota.", "Ala ma kota.")
    assert msg.startswith("Koniec tekstu, ale jest w nim błąd.")
    assert mowa.startswith("Koniec tekstu, ale jest w nim błąd.")
    assert "Ctrl+E" in msg and "Ctrl+R" in msg


def test_przypomnienie_o_bledzie_podaje_pozycje_dla_czytnika():
    msg, mowa = _wynik("Alx ma", "Ala ma kota.", przypomnij=True)
    assert mowa == "Nadal błąd na pozycji 3. Ctrl+E cofa do błędu."


def test_przypomnienie_pomijane_gdy_tekst_juz_dojechal_do_konca():
    msg, mowa = _wynik("Alx ma kota.", "Ala ma kota.", przypomnij=True)
    assert "Nadal błąd" not in mowa


def test_komunikaty_nie_maja_podwojnych_spacji_ani_znakow_sterujacych():
    for tekst, wzor in [("", "abc"), ("ab", "abc"), ("abx", "abc"), ("abcd", "abc"),
                        ("xbc", "abc"), ("Zażółć", "Zażółć gęślą jaźń")]:
        for nowy in (False, True):
            for przyp in (False, True):
                msg, mowa = _wynik(tekst, wzor, nowy, przyp)
                for t in (msg, mowa):
                    if t is not None:
                        assert "  " not in t and t.isprintable(), (tekst, wzor, t)
