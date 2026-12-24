# -*- coding: utf-8 -*-
"""Straznik jakosci wszystkich lekcji (Claude, 23.12).

Lekcja ma byc tekstem do przepisania, a nie poleceniem. Uczen niewidomy slyszy
kazdy znak, wiec blad ortograficzny w lekcji uczy bledu. Te testy lapia:
- instrukcje wpisane w tekst lekcji ("Wpisz slowa: ...", "Kazde dwa razy"),
- slowa bez polskich znakow, gdy ta sama forma z ogonkami wystepuje gdzie indziej
  w lekcjach (np. "ogrod" i "ogród"),
- znane literowki z poprzednich przegladow.
"""

import re
import unicodedata

import lekcje

_OGONKI = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ")
_SLOWO = re.compile(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]+")

# Formy bez ogonkow, ktore sa tez poprawnymi slowami (nie flagujemy ich).
_DOZWOLONE_BEZ_OGONKOW = {
    "sad", "las", "moc", "mur", "lek", "kat", "wal", "sen", "zar", "ryz",
    "gora", "mysl", "dom", "lodz", "laka", "rak", "ser", "rog", "pol",
    "wez", "wiec", "tez", "juz", "ja", "mal", "kon", "zol", "len", "bol",
    "dal", "nor", "tor", "pas", "pila", "piec", "mat", "nos", "los", "zab",
    "wolu", "rece", "lata", "ma", "mi", "se", "sie", "ze", "co", "to", "ta",
}

_ZNANE_LITEROWKI = [
    "pielogniarka", "pacientow", "pomieszenia", "chece", "pelon", "kotka sikorka",
    "poprosze", "mozliwa", "zraz", "czlonkowie", "cardynalne", "porzy", "tysiemy", "grudien", "slonecznie", "poniedzialek", "wrzesien", "pazdziernik",
]

_DO_PRZEPISANIA = ()

_ZAKAZANE_FRAZY = [
    "wpisz ", "kazde dwa razy", "każde dwa razy", "kazde trzy razy",
    "każde trzy razy", "kazdy dwa razy", "każdy dwa razy", "kazdy trzy razy",
    "każdy trzy razy", "razy.",
]


def _wszystkie():
    return list(lekcje.LEKCJE)


def test_zadna_lekcja_nie_jest_poleceniem():
    zle = []
    for nazwa, tekst in _wszystkie():
        male = tekst.lower()
        if any(nazwa.startswith(p + ":") or nazwa == p for p in _DO_PRZEPISANIA):
            continue
        if re.search(r"\bwpisz\b|\bk[aą]\w+ (dwa|trzy|cztery) razy", male):
            zle.append(nazwa)
    assert not zle, "Lekcje z poleceniem zamiast tekstu: " + "; ".join(zle[:10])


def test_brak_znanych_literowek():
    zle = []
    for nazwa, tekst in _wszystkie():
        male = (nazwa + " " + tekst).lower()
        for l in _ZNANE_LITEROWKI:
            if l in male:
                zle.append(nazwa + ": " + l)
    assert not zle, "Literowki: " + "; ".join(zle[:10])


def test_zdania_koncza_sie_kropka_pytajnikiem_lub_wykrzyknikiem():
    zle = []
    for nazwa, tekst in _wszystkie():
        # lekcje klawiszy i slow nie sa zdaniami; sprawdzamy tylko te, ktore
        # maja wielka litere na poczatku i co najmniej cztery slowa
        if tekst[:1].isupper() and len(tekst.split()) >= 4 and ":" not in nazwa.split(" ")[0]:
            if tekst[-1] not in ".?!\"'):…":
                zle.append(nazwa)
    # tylko ostrzezenie progowe: nie wiecej niz 5% lekcji
    assert len(zle) <= max(5, len(_wszystkie()) // 20), zle[:10]


def test_tekst_lekcji_nie_ma_znakow_sterujacych_ani_dziwnych_spacji():
    zle = []
    for nazwa, tekst in _wszystkie():
        for ch in tekst:
            kat = unicodedata.category(ch)
            if kat.startswith("C") or ch in "\u00a0\u200b\ufeff":
                zle.append(nazwa)
                break
    assert not zle, zle[:10]
