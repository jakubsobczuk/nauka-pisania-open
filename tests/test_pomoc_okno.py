"""Testy okna pomocy (bez pokazywania okna na ekranie)."""
import pytest
import wx

import pomoc_okno


@pytest.fixture(scope="module")
def app():
    return wx.App.Get() or wx.App()


@pytest.fixture
def ramka(app):
    r = wx.Frame(None)
    pasek = wx.MenuBar()
    menu = wx.Menu()
    menu.Append(wx.ID_ANY, "&Następna lekcja\tCtrl+N")
    menu.AppendSeparator()
    menu.Append(wx.ID_ANY, "Ustawienia...")
    motywy = wx.Menu()
    motywy.Append(wx.ID_ANY, "Ciemny\tCtrl+2")
    menu.AppendSubMenu(motywy, "Motyw")
    pasek.Append(menu, "&Lekcje")
    r.SetMenuBar(pasek)
    yield r
    r.Destroy()


def test_linie_z_menu(ramka):
    assert pomoc_okno.wiersze_menu(ramka.GetMenuBar()) == [
        "", "Menu Lekcje:", "Następna lekcja: Ctrl+N",
        "Ustawienia: tylko z menu", "Motyw, Ciemny: Ctrl+2",
    ]


def test_bez_menu_zostaje_opis_trybow():
    tekst = pomoc_okno.tekst_pomocy(None)
    assert "Tryby:" in tekst
    assert "Menu " not in tekst


def test_pole_ma_etykiete_i_kursor_na_poczatku(ramka):
    okno = pomoc_okno.OknoPomocy(ramka, ramka.GetMenuBar())
    dzieci = list(okno.GetChildren())
    assert dzieci[dzieci.index(okno.pole) - 1].GetLabel() == "Pomoc:"
    assert not okno.pole.IsEditable()
    assert okno.pole.GetInsertionPoint() == 0
    assert "Następna lekcja: Ctrl+N" in okno.pole.GetValue()


@pytest.mark.parametrize("skala", [100, 300])
def test_kontrolki_mieszcza_sie_w_oknie(ramka, skala):
    okno = pomoc_okno.OknoPomocy(ramka, wyglad=("ciemny", skala))
    szerokosc, wysokosc = okno.GetClientSize()
    for dziecko in okno.GetChildren():
        assert dziecko.GetRect().GetRight() <= szerokosc
        assert dziecko.GetRect().GetBottom() <= wysokosc
