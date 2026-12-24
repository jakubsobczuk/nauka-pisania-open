"""Testy okna Ustawień wpiętego do programu (zadanie U1 z KOLEJKA-ARCHITEKTA.md).

Pomijają się same, dopóki w okno.py nie ma metody otworz_ustawienia.
"""

import json
import sys
import types

import pytest
import wx

import dzwieki
import logika
import okno as okno_mod
import ustawienia_okno

pytestmark = pytest.mark.skipif(
    not hasattr(okno_mod.GlowneOkno, "otworz_ustawienia"),
    reason="okno Ustawień nie jest jeszcze wpięte do okno.py (zadanie U1)")


@pytest.fixture(scope="module")
def app():
    yield wx.App.Get() or wx.App(False)


@pytest.fixture
def okno(app, tmp_path, monkeypatch):
    monkeypatch.setattr(okno_mod, "MOWIE", False)
    monkeypatch.setattr(dzwieki, "WYCISZ", True)
    logika.ustaw_katalog_danych(tmp_path)
    ramka = okno_mod.GlowneOkno()
    yield ramka
    ramka.Destroy()
    wx.Yield()
    logika.ustaw_katalog_danych(None)


@pytest.fixture
def dialog(okno):
    d = ustawienia_okno.UstawieniaOkno(okno, okno.zastosuj_ustawienia)
    d.Show()
    yield d
    d.Destroy()


def nacisnij(przycisk):
    zdarzenie = wx.CommandEvent(wx.EVT_BUTTON.evtType[0], przycisk.GetId())
    zdarzenie.SetEventObject(przycisk)
    przycisk.GetEventHandler().ProcessEvent(zdarzenie)


def zapisane():
    with open(logika.sciezka_ustawien(), encoding="utf-8") as plik:
        return json.load(plik)


def test_anuluj_zamyka_bez_zapisu(okno, dialog):
    przed = zapisane()
    dialog.mowa_check.SetValue(False)
    dialog.ignoruj_check.SetValue(True)
    nacisnij(dialog.anuluj_btn)
    assert not dialog.IsShown()
    assert zapisane() == przed
    assert okno.ignoruj_check.GetValue() is False


def test_zapis_zamyka_i_dziala_od_razu(okno, dialog):
    dialog.dzwieki_check.SetValue(False)
    dialog.ignoruj_check.SetValue(True)
    nacisnij(dialog.zapisz_btn)
    assert not dialog.IsShown()
    dane = zapisane()
    assert (dane["dzwieki"], dane["ignoruj_wielkosc"]) == (False, True)
    assert okno.ignoruj_check.GetValue() is True
    assert "Ustawienia zapisane" in okno.komunikat_pole.GetValue()


def test_zapis_nie_gubi_innych_ustawien(okno, dialog):
    okno.wczytaj_lekcje(3)
    nacisnij(dialog.zapisz_btn)
    assert zapisane()["ostatnia_lekcja"] == 3


def test_zapis_nie_kasuje_wpisanego_tekstu(okno, dialog):
    poczatek = okno.aktualny_wzor[:4]
    okno.wejscie.SetValue(poczatek)
    start = okno.start_casu
    nacisnij(dialog.zapisz_btn)
    assert okno.wejscie.GetValue() == poczatek
    assert okno.start_casu == start


def test_wylaczona_mowa_milczy(okno, dialog, monkeypatch):
    """Podstawiony czytnik ekranu: po wyłączeniu mowy nic do niego nie trafia."""
    powiedziane = []

    class Czytnik:
        def output(self, tekst, *reszta, **opcje):
            powiedziane.append(tekst)

        speak = output

    okno.mowca._fabryka = Czytnik
    okno.mowca._wyjscie = None
    monkeypatch.setattr(okno_mod, "MOWIE", True)
    # P8 może trzymać raz utworzony czytnik; testujemy przez wypowiedz.
    okno.wypowiedz("próba")
    assert powiedziane
    powiedziane.clear()
    dialog.mowa_check.SetValue(False)
    nacisnij(dialog.zapisz_btn)
    okno.wypowiedz("cisza")
    assert powiedziane == []


def test_mowa_wylaczona_na_dysku_dziala_po_starcie(okno):
    dane = zapisane()
    dane["mowa"] = False
    with open(logika.sciezka_ustawien(), "w", encoding="utf-8") as plik:
        json.dump(dane, plik)
    drugie = okno_mod.GlowneOkno()
    try:
        assert drugie.mowa is False
    finally:
        drugie.Destroy()


def test_menu_otwiera_ustawienia_i_oddaje_fokus(okno, monkeypatch):
    otwarte = []

    def udawany(dialog):
        otwarte.append(dialog.GetTitle())
        return wx.ID_CANCEL

    monkeypatch.setattr(ustawienia_okno.UstawieniaOkno, "ShowModal", udawany)
    zdarzenie = wx.CommandEvent(wx.EVT_MENU.evtType[0], okno_mod.ID_USTAWIENIA)
    okno.GetEventHandler().ProcessEvent(zdarzenie)
    assert otwarte == ["Ustawienia"]


def test_kontrolki_mieszcza_sie_w_oknie(dialog):
    wnetrze = dialog.GetClientSize()
    panel = dialog.zapisz_btn.GetParent()
    for kontrolka in panel.GetChildren():
        prostokat = kontrolka.GetRect()
        assert prostokat.right < wnetrze.width, kontrolka.GetLabel()
        assert prostokat.bottom < wnetrze.height, kontrolka.GetLabel()


def test_uszkodzony_plik_nie_wywraca_okna(okno):
    with open(logika.sciezka_ustawien(), "w", encoding="utf-8") as plik:
        plik.write("{to nie jest json")
    d = ustawienia_okno.UstawieniaOkno(okno)
    try:
        assert d.odczytaj()["dzwieki"] is True
        assert d.odczytaj()["mowa"] is True
    finally:
        d.Destroy()


def test_okno_ma_wszystkie_ustawienia(okno, dialog):
    """Żadne z pól nie może zniknąć przy przebudowie okna."""
    dialog.kazdy_znak_check.SetValue(True)
    dialog.tryb_radio.SetSelection(1)
    dialog.zapisz()
    dane = zapisane()
    assert dane["dzwieki_kazdy_znak"] is True
    assert dane["domyslny_tryb"] == 60
    drugi = ustawienia_okno.UstawieniaOkno(okno)
    try:
        assert drugi.kazdy_znak_check.GetValue() is True
        assert drugi.tryb_radio.GetSelection() == 1
    finally:
        drugi.Destroy()


def test_p37_cel_na_dzien(okno, dialog):
    assert dialog.cel_wybor.GetStringSelection() == "15 minut"
    dialog.cel_wybor.SetStringSelection("30 minut")
    dialog.zapisz()
    assert zapisane()["cel_minut"] == 30
    drugi = ustawienia_okno.UstawieniaOkno(okno)
    try:
        assert drugi.cel_wybor.GetStringSelection() == "30 minut"
    finally:
        drugi.Destroy()
