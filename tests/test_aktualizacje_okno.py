"""Okno aktualizacji i dopasowanie wygladu dialogow: dostepnosc i zachowanie.

Okno aktualizacji nie bylo wczesniej w testach dostepnosci okien.
"""
import sys

import pytest
import wx

import aktualizacje
import aktualizacje_okno
import wyglad_dialogu
from test_g2_dostepnosc import kontrolkowane, KONTROLKOWANE

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="okna wx w Windows")


@pytest.fixture
def app():
    return wx.App.Get() or wx.App(False)


def _pompuj(razy=20):
    for _ in range(razy):
        wx.SafeYield()


def _znajdz(okno, typ, fragment):
    for dziecko in okno.GetChildren():
        if isinstance(dziecko, typ) and fragment in (
                dziecko.GetLabel() or dziecko.GetName()):
            return dziecko
        wynik = _znajdz(dziecko, typ, fragment)
        if wynik is not None:
            return wynik
    return None


@pytest.fixture
def okno(app):
    o = aktualizacje_okno.OknoAktualizacji(None)
    o.Show()
    _pompuj()
    yield o
    o.Destroy()
    _pompuj(5)


def test_okno_ma_tytul_i_fokus_na_kontrolce(okno):
    assert okno.GetTitle()
    assert isinstance(okno.FindFocus(), KONTROLKOWANE)
    assert okno.FindFocus().IsEnabled()


def test_kazda_kontrolka_ma_nazwe_dla_czytnika(okno):
    from test_nazwy_czytnika import nazwa_dla_czytnika
    kontrolki = kontrolkowane(okno)
    assert len(kontrolki) >= 3
    bez_nazwy = [type(k).__name__ for k in kontrolki
                 if not nazwa_dla_czytnika(k).strip()]
    assert not bez_nazwy, bez_nazwy


def test_otwarcie_okna_nie_laczy_sie_z_siecia(app, monkeypatch):
    def nie_wolno():
        raise AssertionError("sieć przy otwarciu okna")
    monkeypatch.setattr(aktualizacje, "sprawdz", nie_wolno)
    o = aktualizacje_okno.OknoAktualizacji(None)
    o.Show()
    _pompuj()
    o.Destroy()


def test_sprawdzanie_pokazuje_wynik_i_odblokowuje_przycisk(okno, monkeypatch):
    monkeypatch.setattr(aktualizacje, "sprawdz", lambda: "Masz najnowszą wersję.")
    przycisk = _znajdz(okno, wx.Button, "Sprawd")
    wynik = _znajdz(okno, wx.TextCtrl, "")
    assert przycisk is not None and wynik is not None
    przycisk.Command(wx.CommandEvent(wx.EVT_BUTTON.typeId, przycisk.GetId()))
    assert not przycisk.IsEnabled()
    for _ in range(200):
        _pompuj(2)
        wx.MilliSleep(10)
        if "najnowszą" in wynik.GetValue():
            break
    assert "Masz najnowszą wersję." == wynik.GetValue()
    assert przycisk.IsEnabled()


def test_zamkniecie_w_trakcie_sprawdzania_nie_rzuca(app, monkeypatch):
    import threading
    start = threading.Event()

    def wolne():
        start.wait(2)
        return "późno"
    monkeypatch.setattr(aktualizacje, "sprawdz", wolne)
    o = aktualizacje_okno.OknoAktualizacji(None)
    o.Show()
    _pompuj()
    przycisk = _znajdz(o, wx.Button, "Sprawd")
    przycisk.Command(wx.CommandEvent(wx.EVT_BUTTON.typeId, przycisk.GetId()))
    o.Destroy()
    start.set()
    for _ in range(30):
        _pompuj(2)
        wx.MilliSleep(10)


def test_numer_wersji_odrzuca_smieci():
    assert aktualizacje.numer("v1.2.3") == (1, 2, 3)
    for zly in ("", "1.2", "v01.2.3", "1.2.3.4", "abc", "v1.2.x", "1.2.3-beta"):
        with pytest.raises(ValueError):
            aktualizacje.numer(zly)


def test_dopasuj_bez_wygladu_niczego_nie_zmienia(app):
    d = wx.Dialog(None, title="T", size=(300, 200))
    try:
        rozmiar = d.GetSize()
        wyglad_dialogu.dopasuj(d, None)
        assert d.GetSize() == rozmiar
    finally:
        d.Destroy()


@pytest.mark.parametrize("skala", [100, 200, 300])
def test_dopasuj_nie_wychodzi_poza_ekran_i_zawija_tekst(app, skala):
    d = wx.Dialog(None, title="T")
    panel = wx.Panel(d)
    s = wx.BoxSizer(wx.VERTICAL)
    tekst = "bardzo długi opis " * 30
    etykieta = wx.StaticText(panel, label=tekst)
    s.Add(etykieta, 1, wx.EXPAND)
    panel.SetSizer(s)
    z = wx.BoxSizer(wx.VERTICAL)
    z.Add(panel, 1, wx.EXPAND)
    d.SetSizer(z)
    try:
        wyglad_dialogu.dopasuj(d, ("Jasny", skala), zawijane=(etykieta,))
        ekran = wx.Display(max(0, wx.Display.GetFromWindow(d))).GetClientArea()
        rozmiar = d.GetSize()
        assert rozmiar.width <= ekran.width and rozmiar.height <= ekran.height
        assert " ".join(etykieta.GetLabel().split()) == tekst.strip()
    finally:
        d.Destroy()


def test_wynik_nie_kradnie_fokusu(okno, monkeypatch):
    import threading
    gotowe = threading.Event()
    def wolne():
        gotowe.wait(2)
        return "Zakończono sprawdzanie."
    monkeypatch.setattr(aktualizacje, "sprawdz", wolne)
    sprawdz = _znajdz(okno, wx.Button, "Sprawd")
    wydania = _znajdz(okno, wx.Button, "wydania")
    wynik = _znajdz(okno, wx.TextCtrl, "")
    sprawdz.Command(wx.CommandEvent(wx.EVT_BUTTON.typeId, sprawdz.GetId()))
    wydania.SetFocus()
    _pompuj()
    gotowe.set()
    for _ in range(200):
        _pompuj(2)
        wx.MilliSleep(10)
        if sprawdz.IsEnabled():
            break
    assert wynik.GetValue() == "Zakończono sprawdzanie."
    assert okno.FindFocus() == wydania


def test_nieoczekiwany_blad_odblokowuje_sprawdz(okno, monkeypatch):
    def blad():
        raise RuntimeError("prywatny tekst")
    monkeypatch.setattr(aktualizacje, "sprawdz", blad)
    sprawdz = _znajdz(okno, wx.Button, "Sprawd")
    wynik = _znajdz(okno, wx.TextCtrl, "")
    sprawdz.Command(wx.CommandEvent(wx.EVT_BUTTON.typeId, sprawdz.GetId()))
    for _ in range(200):
        _pompuj(2)
        wx.MilliSleep(10)
        if sprawdz.IsEnabled():
            break
    assert sprawdz.IsEnabled()
    assert "Spróbuj ponownie" in wynik.GetValue()
    assert "prywatny tekst" not in wynik.GetValue()
