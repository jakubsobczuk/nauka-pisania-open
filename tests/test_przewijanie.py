"""Okno z długą zawartością mieści się na ekranie razem z przyciskami."""
import pytest
import wx
from wx.lib.scrolledpanel import ScrolledPanel

import przewijanie

EKRAN = wx.Rect(0, 0, 1280, 672)


class Ekran:
    def __init__(self, *a):
        pass

    @staticmethod
    def GetFromWindow(okno):
        return 0

    def GetClientArea(self):
        return EKRAN


@pytest.fixture
def zrob(monkeypatch):
    app = wx.App.Get() or wx.App(False)  # noqa: F841
    monkeypatch.setattr(wx, "Display", Ekran)
    okna = []

    def buduj(ile):
        okno = wx.Dialog(None, title="Próba")
        okna.append(okno)
        panel = ScrolledPanel(okno)
        pola = wx.BoxSizer(wx.VERTICAL)
        okno.pola = [wx.TextCtrl(panel, size=(300, 40)) for _ in range(ile)]
        for pole in okno.pola:
            pola.Add(pole, 0, wx.EXPAND | wx.ALL, 5)
        panel.SetSizer(pola)
        okno.zapisz = wx.Button(okno, wx.ID_OK, "Zapisz")
        calosc = wx.BoxSizer(wx.VERTICAL)
        calosc.Add(panel, 1, wx.EXPAND)
        calosc.Add(okno.zapisz, 0, wx.ALL, 6)
        okno.SetSizer(calosc)
        przewijanie.dopasuj(okno, panel)
        okno.panel = panel
        return okno

    yield buduj
    for okno in okna:
        okno.Destroy()


def test_krotkie_okno_bez_przewijania(zrob):
    okno = zrob(3)
    assert okno.panel.GetVirtualSize().height <= okno.panel.GetClientSize().height
    assert okno.zapisz.GetRect().bottom < okno.GetClientSize().height


def test_dlugie_okno_miesci_sie_na_ekranie(zrob):
    okno = zrob(40)
    assert okno.GetSize().height <= EKRAN.height
    assert okno.zapisz.GetRect().bottom < okno.GetClientSize().height
    assert okno.panel.GetVirtualSize().height > okno.panel.GetClientSize().height
    # Pasek przewijania nie zasłania pól.
    assert okno.pola[0].GetRect().right < okno.panel.GetClientSize().width


def test_ostatnie_pole_daje_sie_przewinac_na_ekran(zrob):
    okno = zrob(40)
    okno.panel.ScrollChildIntoView(okno.pola[-1])
    assert 0 <= okno.pola[-1].GetRect().top
    assert okno.pola[-1].GetRect().bottom <= okno.panel.GetClientSize().height
