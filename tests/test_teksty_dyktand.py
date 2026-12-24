import string

import cwiczenia_adaptacyjne as trening
import dyktando
import teksty_dyktand as t


def wpis(poziom, celnosc):
    return {"data": "2026-12-21T22:00:00", "lekcja": t.nazwa_wpisu(poziom),
            "celnosc": celnosc, "znaki_na_minute": 60}


def test_poziomy_trzymaja_swoje_reguly():
    wszystkie = [x for _, teksty in t.POZIOMY for x in teksty]
    assert len(wszystkie) == len(set(wszystkie))
    for numer, (_, teksty) in enumerate(t.POZIOMY, 1):
        assert len(teksty) >= 5
        for tekst in teksty:
            assert tekst == " ".join(tekst.split())
            assert all(trening.jak_wpisac(z) for z in tekst), tekst
            fragmenty = dyktando.podziel_na_fragmenty(tekst)
            assert " ".join(fragmenty) == tekst
            if numer == 1:
                assert set(tekst) <= set("asdfghjkl ")
            if numer < 4:
                assert tekst == tekst.lower()
                assert not any(z.isdigit() for z in tekst)
    assert set("".join(t.POZIOMY[1][1])) <= set(string.ascii_lowercase + " .")
    assert set("ąęłżźśóćń") <= set("".join(t.POZIOMY[2][1]))


def test_wybierz_omija_uzyte():
    teksty = t.POZIOMY[0][1]
    assert t.wybierz(1, teksty[:-1]) == teksty[-1]
    assert t.wybierz(1, teksty, ziarno=1) != teksty[-1]
    assert t.wybierz(1, ziarno=5) == t.wybierz(1, ziarno=5)
    assert t.wybierz(99) in t.POZIOMY[-1][1]
    assert t.wybierz("zły") in teksty


def test_wybierz_gdy_wszystkie_teksty_uzyte(monkeypatch):
    # Poziom z jednym tekstem, który jest już w "użytych": nie może wybuchnąć.
    monkeypatch.setattr(t, "POZIOMY", [("poziom", ["jedy sens"])])
    assert t.wybierz(1, ["jedy sens"]) == "jedy sens"
    assert t.wybierz(1) == "jedy sens"


def test_dobor_poziomu():
    assert t.dobierz_poziom([])[0] == 1
    assert t.dobierz_poziom([wpis(1, 100)])[0] == 1
    assert t.dobierz_poziom([wpis(1, 96), wpis(1, 100)])[0] == 2
    assert t.dobierz_poziom([wpis(1, 100), wpis(1, 90)])[0] == 1
    assert t.dobierz_poziom([wpis(3, 100), wpis(3, 50)])[0] == 2
    assert t.dobierz_poziom([wpis(1, 10)])[0] == 1
    assert t.dobierz_poziom([wpis(4, 100), wpis(4, 100)])[0] == 4
    poziom, zdanie = t.dobierz_poziom([wpis(2, 80)])
    assert poziom == 2 and zdanie == "Zostajemy na poziomie 2: Proste zdania."
    assert t.dobierz_poziom([{"lekcja": "inna", "celnosc": 10}])[0] == 1
