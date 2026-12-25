"""Każde słowo w lekcjach i dyktandach istnieje w języku polskim.

Kto nie widzi, uczy się pisowni z tego, co przepisuje, więc literówka
w lekcji uczy błędu. Słownik Morfeusz nie jest potrzebny programowi, dlatego
bez niego test jest pomijany. Uruchom go po zmianie lekcji:
pip install morfeusz2, potem python -m pytest tests/test_slownik_lekcji.py
"""

import re

import pytest

import lekcje
import teksty_dyktand

# Krótsze ciągi to zwykle ćwiczenia palców i skróty.
SLOWO = re.compile(r"[^\W\d_]{4,}")

# Poprawne, choć słownik ich nie zna. Dopisuj tylko po sprawdzeniu pisowni.
WYJATKI = {
    # ćwiczenia palców i sylaby
    "asdf", "fdsa", "qwert", "trewq", "yuiop", "poiuy", "zxcvb", "bvcxz",
    "fjdk", "qwer", "tyui", "zasd", "blio", "szko", "pocz",
    # klawisze, adresy i ścieżki
    "backspace", "control", "delete", "nvda", "users", "imie", "przyklad",
    # zmyślone miejscowości i skrót
    "nibylandia", "przykładowie", "zmyślowo", "godz",
    # rzadkie słowa i tytuł
    "podkreślnik", "mikroczipu", "vadis",
}


@pytest.fixture(scope="module")
def slownik():
    morfeusz2 = pytest.importorskip("morfeusz2")
    return morfeusz2.Morfeusz(generate=False)


def _zna(slownik, slowo):
    return any(opis[2] != "ign" for forma in (slowo, slowo.lower())
               for _, _, opis in slownik.analyse(forma))


def _nieznane(slownik, teksty):
    return {slowo: nazwa for nazwa, tekst in teksty
            for slowo in SLOWO.findall(nazwa + " " + tekst)
            if slowo.lower() not in WYJATKI and not _zna(slownik, slowo)}


def test_lekcje_bez_literowek(slownik):
    assert not _nieznane(slownik, lekcje.LEKCJE_PROGRAMU)


def test_dyktanda_bez_literowek(slownik):
    teksty = [(nazwa, tekst) for nazwa, zbior in teksty_dyktand.POZIOMY
              for tekst in zbior]
    assert not _nieznane(slownik, teksty)


def test_slownik_wykrywa_dawne_bledy(slownik):
    for slowo in ("wpisuuję", "Tablekę", "Kosule", "pociagu", "Przywieżę"):
        assert _nieznane(slownik, [("Próba", slowo)]) == {slowo: "Próba"}
