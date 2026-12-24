"""Testy ochrony przed drugim programem. Niczego nie pokazują na ekranie."""

import subprocess
import sys
import uuid

import pytest
import wx

import jedna_kopia


@pytest.fixture
def nazwa():
    return "NaukaPisania-test-" + uuid.uuid4().hex


def test_drugi_program_wie_ze_jest_drugi(nazwa):
    pierwszy = jedna_kopia.zajmij(nazwa)
    assert pierwszy
    assert jedna_kopia.zajmij(nazwa) is None
    jedna_kopia.zwolnij(pierwszy)
    znowu = jedna_kopia.zajmij(nazwa)
    assert znowu
    jedna_kopia.zwolnij(znowu)


def test_blokada_dziala_miedzy_procesami_i_znika_z_procesem(nazwa):
    kod = ("import sys, jedna_kopia\n"
           "print(bool(jedna_kopia.zajmij(sys.argv[1])))\n")

    def drugi():
        return subprocess.run([sys.executable, "-c", kod, nazwa],
                              capture_output=True, text=True).stdout.strip()

    pierwszy = jedna_kopia.zajmij(nazwa)
    assert drugi() == "False"
    jedna_kopia.zwolnij(pierwszy)
    assert drugi() == "True"
    assert drugi() == "True"


def test_brak_blokady_nie_zatrzymuje_programu(monkeypatch):
    class Atrapa:
        @staticmethod
        def CreateMutexW(*_):
            return None

    monkeypatch.setattr(jedna_kopia, "_kernel32", Atrapa)
    assert jedna_kopia.zajmij("x") is not None


def test_znajduje_okno_programu_po_tytule_i_klasie(nazwa):
    aplikacja = wx.App.Get() or wx.App(False)
    okno = wx.Frame(None, title=nazwa)
    try:
        assert jedna_kopia.znajdz_okno(nazwa, tylko_widoczne=False) == okno.GetHandle()
        assert jedna_kopia.znajdz_okno(nazwa) is None  # jeszcze niepokazane
        assert jedna_kopia.znajdz_okno(nazwa + "x", tylko_widoczne=False) is None
    finally:
        okno.Destroy()
        aplikacja.ProcessPendingEvents()


def test_czeka_az_pierwszy_program_otworzy_okno():
    czas, pokazane = [0.0], []
    wynik = jedna_kopia.pokaz_dzialajaca(
        znajdz=lambda: 77 if czas[0] > 3 else None,
        na_wierzch=pokazane.append, zegar=lambda: czas[0],
        spij=lambda s: czas.__setitem__(0, czas[0] + s))
    assert wynik is True and pokazane == [77]


def test_nie_czeka_bez_konca():
    czas = [0.0]
    assert jedna_kopia.pokaz_dzialajaca(
        czekaj_s=5, znajdz=lambda: None, na_wierzch=pytest.fail,
        zegar=lambda: czas[0],
        spij=lambda s: czas.__setitem__(0, czas[0] + s)) is False
    assert 5 <= czas[0] < 6
