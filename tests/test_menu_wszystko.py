"""Każda pozycja menu uruchomiona naprawdę, w trzech chwilach pracy.

Okna dialogowe są od razu "zamykane Escape", nic nie pojawia się na ekranie,
nie mówi i nie gra. Nowe pozycje menu wchodzą do testu same, gdy tylko okno
dostanie swoją metodę. Sprawdza też, czy pola w otwieranych oknach mają
etykiety dla NVDA i czy okno da się zamknąć klawiszem Escape.
"""
import os
import webbrowser

import pytest
import wx

import dzwieki
import logika
import menu
import okno as okno_mod

POZYCJE = [(numer, napis.replace("&", "").split("\t")[0], metoda)
           for _, lista in menu.MENU for pozycja in lista if pozycja
           for numer, napis, metoda in [pozycja] if metoda != "zakoncz"]
STANY = ("nowy", "w_trakcie", "po_lekcji")
POLA = (wx.TextCtrl, wx.Choice, wx.ListBox, wx.ComboBox, wx.ListCtrl,
        wx.SpinCtrl)


def _pola_bez_etykiety(rodzic):
    braki, poprzednia = [], None
    for dziecko in rodzic.GetChildren():
        if isinstance(dziecko, POLA):
            etykieta = (isinstance(poprzednia, wx.StaticText)
                        and poprzednia.GetLabel().strip())
            if not etykieta:
                braki.append(type(dziecko).__name__ + " " + dziecko.GetName())
        else:
            braki += _pola_bez_etykiety(dziecko)
        poprzednia = dziecko
    return braki


def _zamyka_sie_escapem(dialog):
    identyfikator = dialog.GetEscapeId()
    if identyfikator not in (wx.ID_ANY, wx.ID_NONE):
        return dialog.FindWindow(identyfikator) is not None
    if identyfikator == wx.ID_NONE:
        return False
    return any(dialog.FindWindow(i) for i in (wx.ID_CANCEL, wx.ID_OK))


@pytest.fixture
def otwarte(monkeypatch):
    """Lista uwag z okien, które program próbował otworzyć."""
    uwagi = []

    def modalnie(dialog):
        if type(dialog).__module__.startswith("wx"):
            return wx.ID_CANCEL  # okna systemowe (plik, pytanie, tekst)
        nazwa = type(dialog).__name__
        for brak in _pola_bez_etykiety(dialog):
            uwagi.append("{}: pole bez etykiety: {}".format(nazwa, brak))
        if not dialog.GetTitle().strip():
            uwagi.append(nazwa + ": okno bez tytułu")
        if not _zamyka_sie_escapem(dialog):
            uwagi.append(nazwa + ": brak zamykania Escape")
        return wx.ID_CANCEL

    for klasa in (wx.Dialog, wx.FileDialog, wx.MessageDialog,
                  wx.TextEntryDialog, wx.SingleChoiceDialog):
        monkeypatch.setattr(klasa, "ShowModal", modalnie)
    for klasa in (wx.Dialog, wx.Frame):
        monkeypatch.setattr(klasa, "Show", lambda self, show=True: False)
    monkeypatch.setattr(wx, "MessageBox", lambda *a, **k: wx.NO)
    monkeypatch.setattr(os, "startfile", lambda *a, **k: None, raising=False)
    monkeypatch.setattr(webbrowser, "open", lambda *a, **k: True)
    return uwagi


@pytest.fixture
def ramka(otwarte, monkeypatch, tmp_path):
    app = wx.App.Get() or wx.App(False)  # noqa: F841
    monkeypatch.setattr(okno_mod, "MOWIE", False)
    monkeypatch.setattr(dzwieki, "WYCISZ", True)
    logika.ustaw_katalog_danych(tmp_path)
    okno = okno_mod.GlowneOkno()
    yield okno
    okno.timer.Stop()
    okno.Destroy()
    wx.Yield()
    logika.ustaw_katalog_danych(None)


def _ustaw_stan(okno, stan):
    if stan == "w_trakcie":
        okno.wejscie.SetValue(okno.aktualny_wzor[:3] + "#")
    elif stan == "po_lekcji":
        okno.wejscie.SetValue(okno.aktualny_wzor)


@pytest.mark.parametrize("stan", STANY)
@pytest.mark.parametrize("numer, nazwa, metoda", POZYCJE,
                         ids=[p[2] + "_" + str(p[0]) for p in POZYCJE])
def test_pozycja_menu_dziala(ramka, otwarte, stan, numer, nazwa, metoda):
    if ramka.GetMenuBar().FindItemById(numer) is None:
        pytest.skip("pozycji „{}” nie ma jeszcze w oknie".format(nazwa))
    _ustaw_stan(ramka, stan)
    przed = len(wx.GetTopLevelWindows())
    zdarzenie = wx.CommandEvent(wx.wxEVT_MENU, numer)
    assert ramka.GetEventHandler().ProcessEvent(zdarzenie)
    wx.Yield()
    assert otwarte == []
    assert ramka.komunikat_pole.GetValue().strip()
    assert len(wx.GetTopLevelWindows()) <= przed, "okno nie zostało usunięte"
    # Po powrocie z okna dalej można pisać.
    assert ramka.wejscie.IsEnabled() and ramka.wejscie.IsEditable()
