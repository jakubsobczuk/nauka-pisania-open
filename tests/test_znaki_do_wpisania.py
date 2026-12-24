"""Każdy tekst do przepisania musi dać się wpisać na klawiaturze (Konstruktor).

Niewidomy uczeń nie zobaczy, że w tekście jest np. długa myślnikowa kreska,
cudzysłów drukarski albo podwójna spacja, a lekcji nie da się wtedy skończyć.
Dozwolone są znaki z klawiatury "polski programisty".
"""

import string

import pytest

import lekcje
import teksty_dyktand

DOZWOLONE = set(string.ascii_letters + string.digits + string.punctuation
                + " ąćęłńóśźżĄĆĘŁŃÓŚŹŻ")


def klopoty(tekst):
    """Lista powodów, dla których tekstu nie da się wygodnie przepisać."""
    powody = ["znak {!r} (U+{:04X})".format(z, ord(z))
              for z in sorted(set(tekst) - DOZWOLONE)]
    if "  " in tekst:
        powody.append("podwójna spacja")
    if tekst != tekst.strip():
        powody.append("spacja na początku lub końcu")
    if not tekst:
        powody.append("pusty tekst")
    return powody


def teksty_z(dane):
    """Wszystkie napisy z zagnieżdżonych list, krotek i słowników."""
    if isinstance(dane, str):
        yield dane
    elif isinstance(dane, dict):
        for wartosc in dane.values():
            yield from teksty_z(wartosc)
    elif isinstance(dane, (list, tuple)):
        for element in dane:
            yield from teksty_z(element)


def test_lekcje_w_programie_i_w_folderze():
    zle = {nazwa: klopoty(tekst) for nazwa, tekst in lekcje.LEKCJE
           if klopoty(tekst)}
    assert zle == {}


def test_teksty_dyktand():
    publiczne = [getattr(teksty_dyktand, n) for n in dir(teksty_dyktand)
                 if n.isupper()]
    teksty = list(teksty_z(publiczne))
    assert len(teksty) >= 40
    assert {t: klopoty(t) for t in teksty if klopoty(t)} == {}


@pytest.mark.parametrize("tekst", [
    "a – b", "„cytat”", "dwie  spacje", " brzeg", "twarda\u00a0spacja", ""])
def test_sprawdzenie_lapie_typowe_pulapki(tekst):
    assert klopoty(tekst)
