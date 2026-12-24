"""Klawiatura numeryczna. Nic nie pokazuje, nie mówi i nie gra."""

import ctypes
import random
import re
import sys

import pytest
import wx

import numeryczna as n
import numeryczna_okno as okienko


@pytest.fixture
def app():
    return wx.App.Get() or wx.App(False)


@pytest.fixture(autouse=True)
def numlock(monkeypatch):
    """Testy nie zależą od NumLocka na tym komputerze."""
    stan = {"wlaczony": True}
    monkeypatch.setattr(okienko, "numlock_wlaczony",
                        lambda: stan["wlaczony"])
    return stan


@pytest.mark.parametrize("etap, wzor", [
    (0, r"[456]{3}"),
    (1, r"(?=.*[123])[1-6]{3}"),
    (2, r"(?=.*[789])[1-9]{4}"),
    (3, r"\d{1,2},\d0|[1-9]0\d"),
    (4, r"\d{1,2}[-+*/]\d{1,2}"),
    (5, r"000\d{6}|\d{1,3},\d\d"),
])
def test_przyklady_pasuja_do_etapu(etap, wzor):
    for ziarno in range(30):
        lista = n.przyklady(etap, random.Random(ziarno))
        assert len(lista) == n.ILE_PRZYKLADOW
        assert all(re.fullmatch(wzor, p) for p in lista), lista
        assert all(a != b for a, b in zip(lista, lista[1:]))
        assert all(z in n.PALCE for p in lista for z in p)


def test_przebieg_z_bledem_i_podsumowaniem():
    zegar = iter([10.0, 40.0]).__next__
    c = n.Cwiczenie(0, random.Random(1), zegar)
    assert c.powitanie().startswith("Rząd podstawowy: 4, 5, 6. Wskazujący")
    assert c.zadanie() == "Przykład 1 z 10: {}.".format(n.po_znakach(c.cel))
    dobrze, komunikat = c.zatwierdz("999")
    assert not dobrze and komunikat.startswith("Źle, wyszło 9, 9, 9. Przykład 1")
    while not c.ukonczone():
        dobrze, komunikat = c.zatwierdz(c.cel)
        assert dobrze
    # 10 przykładów po 3 cyfry i Enter w 30 sekund to 80 znaków na minutę.
    assert komunikat == ("Dobrze. Koniec: 10 przykładów, za pierwszym razem 9."
                         " 80 znaków na minutę. Enter zamyka.")


def test_pusty_enter_powtarza_i_kropka_liczy_sie_jak_przecinek():
    c = n.Cwiczenie(5, random.Random(3))
    assert c.zatwierdz("  ") == (False, c.zadanie())
    while "," not in c.cel:
        assert c.zatwierdz(c.cel)[0]
    assert c.zatwierdz(c.cel.replace(",", "."))[0]


def test_palce():
    c = n.Cwiczenie(0)
    c.lista[0] = "454"
    assert c.palce() == "4: wskazujący; 5: środkowy."


@pytest.mark.parametrize("kod, rodzaj", [
    (wx.WXK_NUMPAD4, "numeryczny"), (wx.WXK_NUMPAD_DIVIDE, "numeryczny"),
    (ord("4"), "gorny"), (wx.WXK_NUMPAD_LEFT, "bez_numlock"),
    (wx.WXK_LEFT, "inny"), (wx.WXK_BACK, "inny"), (wx.WXK_TAB, "inny"),
])
def test_rodzaje_klawiszy(kod, rodzaj):
    assert okienko.rodzaj_klawisza(kod) == rodzaj


def _wyslij(okno, kod, shift=False, ctrl=False):
    zdarzenie = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
    zdarzenie.SetKeyCode(kod)
    zdarzenie.SetShiftDown(shift)
    zdarzenie.SetControlDown(ctrl)
    okno._klawisz_w_dol(zdarzenie)
    return zdarzenie.GetSkipped()


def test_gorny_rzad_i_numlock_nie_wchodza_do_pola(app):
    mowione = []
    with okienko.OknoKlawiaturyNumerycznej(None, mowione.append) as okno:
        assert not _wyslij(okno, ord("4"))
        assert mowione[-1] == okienko.GORNY_RZAD
        assert not _wyslij(okno, wx.WXK_NUMPAD_LEFT)
        assert mowione[-1] == okienko.NUMLOCK
        assert _wyslij(okno, wx.WXK_NUMPAD4)
        assert _wyslij(okno, wx.WXK_TAB)
        assert _wyslij(okno, ord("4"), ctrl=True)


def test_wylaczony_numlock_slychac_bez_klawiszy_bloku(app, numlock):
    numlock["wlaczony"] = False
    mowione = []
    with okienko.OknoKlawiaturyNumerycznej(None, mowione.append) as okno:
        okno._powitaj()
        assert mowione[-1].startswith(okienko.NUMLOCK + " Rząd podstawowy")
        f5 = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        f5.SetKeyCode(wx.WXK_F5)
        okno._klawisz_okna(f5)
        assert mowione[-1].startswith(okienko.NUMLOCK + " Przykład 1 z 10")
        okno.zatwierdz()
        assert mowione[-1].startswith(okienko.NUMLOCK + " Przykład 1 z 10")
        numlock["wlaczony"] = True
        okno.zatwierdz()
        assert mowione[-1].startswith("Przykład 1 z 10")


@pytest.mark.skipif(sys.platform != "win32",
                    reason="komunikaty klawiatury Windows")
def test_prawdziwe_klawisze_przechodza_caly_etap(app):
    from test_skroty_klawiszami import obsluz_komunikaty
    mowione = []
    okno = okienko.OknoKlawiaturyNumerycznej(None, mowione.append)
    user32 = ctypes.windll.user32
    uchwyt = ctypes.c_void_p(okno.pole.GetHandle())

    def klawisz(vk):
        skan = user32.MapVirtualKeyW(vk, 0)
        user32.PostMessageW(uchwyt, 0x0100, vk, 1 | skan << 16)
        user32.PostMessageW(uchwyt, 0x0101, vk, -0x3FFFFFFF | skan << 16)
        obsluz_komunikaty()

    stare = (ctypes.c_ubyte * 256)()
    user32.GetKeyboardState(stare)
    try:
        stan = (ctypes.c_ubyte * 256)()
        stan[0x90] = 1  # NumLock
        user32.SetKeyboardState(stan)
        wx.GetApp().ProcessPendingEvents()
        klawisz(ord("5"))  # górny rząd
        assert okno.pole.GetValue() == ""
        while not okno.cwiczenie.ukonczone():
            for znak in okno.cwiczenie.cel:
                klawisz(0x60 + int(znak))  # VK_NUMPAD0..9
            assert okno.pole.GetValue() == okno.cwiczenie.cel
            klawisz(0x0D)
        assert mowione[-1].startswith("Dobrze. Koniec: 10 przykładów, "
                                      "za pierwszym razem 10.")
    finally:
        user32.SetKeyboardState(stare)
        okno.Destroy()
