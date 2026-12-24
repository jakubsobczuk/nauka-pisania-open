"""Program bez NVDA i bez karty dźwiękowej (K35).

Prawdziwa mowa i prawdziwe dźwięki nie są tu nigdy wywoływane: biblioteka
mowy i winsound są podmienione na atrapy. Okno nie pojawia się na ekranie.
"""
import sys
import threading
import time
import types

import pytest
import wx

import dzwieki
import logika
import okno as okno_mod

PRZYPADKI = (
    "nvda_wylaczone",       # biblioteka działa, ale nikt nie słucha
    "brak_biblioteki",      # sam import zgłasza ImportError
    "blad_przy_starcie",    # Auto() zgłasza błąd
    "blad_przy_mowieniu",   # output() zgłasza błąd
    "brak_karty",           # winsound.Beep zgłasza RuntimeError
)


class Atrapy:
    def __init__(self, przypadek):
        self.przypadek = przypadek
        self.proby_mowy = []
        self.proby_dzwieku = []
        self.bledy_watkow = []

    def Beep(self, czestotliwosc, czas_ms):
        self.proby_dzwieku.append(czestotliwosc)
        if self.przypadek == "brak_karty":
            raise RuntimeError("Failed to beep")

    def auto(self):
        atrapy = self

        class Wyjscie:
            def __init__(self):
                if atrapy.przypadek == "blad_przy_starcie":
                    atrapy.proby_mowy.append("start")
                    raise RuntimeError("brak czytnika")

            def output(self, tekst, **opcje):
                atrapy.proby_mowy.append(tekst)
                if atrapy.przypadek == "blad_przy_mowieniu":
                    raise OSError("czytnik nie odpowiada")

        return Wyjscie


def _podstaw_biblioteke(monkeypatch, atrapy):
    import mowa_publiczna
    def brak():
        raise ImportError("brak biblioteki")
    monkeypatch.setattr(mowa_publiczna, "PublicznaMowa",
                        brak if atrapy.przypadek == "brak_biblioteki" else atrapy.auto())


@pytest.fixture(params=PRZYPADKI)
def atrapy(request, monkeypatch, tmp_path):
    wynik = Atrapy(request.param)
    _podstaw_biblioteke(monkeypatch, wynik)
    monkeypatch.setattr(okno_mod, "MOWIE", True)
    monkeypatch.setattr(dzwieki, "winsound", wynik)
    monkeypatch.setattr(dzwieki, "WYCISZ", False)
    monkeypatch.setattr(threading, "excepthook",
                        lambda dane: wynik.bledy_watkow.append(dane))
    logika.ustaw_katalog_danych(tmp_path)
    yield wynik
    logika.ustaw_katalog_danych(None)
    assert not wynik.bledy_watkow


@pytest.fixture
def ramka(atrapy):
    app = wx.App.Get() or wx.App(False)  # noqa: F841
    okno = okno_mod.GlowneOkno()
    yield okno
    if okno:
        okno.timer.Stop()
        okno.Destroy()
    wx.Yield()


def _czekaj_na(warunek, sekundy=3.0):
    koniec = time.monotonic() + sekundy
    while not warunek() and time.monotonic() < koniec:
        time.sleep(0.01)
    return warunek()


def _sprawdz_probe_mowy(atrapy):
    if atrapy.przypadek != "brak_biblioteki":
        assert atrapy.proby_mowy, "program nie próbował mówić przez atrapę"


def test_caly_przebieg_bez_mowy_i_dzwieku(ramka, atrapy):
    pole = ramka.komunikat_pole
    assert not ramka.IsShown()
    assert pole.GetValue().startswith("Lekcja:")

    wzorzec = ramka.aktualny_wzor
    zly = "#" if wzorzec[0] != "#" else "@"
    ramka.wejscie.SetValue(zly)
    assert "Postęp: 1 z" in pole.GetValue()
    assert _czekaj_na(lambda: dzwieki.CZESTOTLIWOSC_BLEDNY
                      in atrapy.proby_dzwieku)

    ramka.wejscie.SetValue(wzorzec)
    assert pole.GetValue().startswith("Lekcja ukończona")
    assert _czekaj_na(lambda: dzwieki.TONY_UKONCZENIA[0][0]
                      in atrapy.proby_dzwieku)
    assert dzwieki._watek.is_alive()

    ramka.start_dyktando()
    assert pole.GetValue().startswith("Dyktando:")
    assert ramka.wzor.GetValue() == ""
    ramka.wejscie.SetValue(ramka.aktualny_wzor)
    # Od P8 dyktando ma własny komunikat końcowy.
    assert pole.GetValue().startswith(
        ("Lekcja ukończona!", "Dyktando zakończone."))
    assert ramka.wzor.GetValue() == ramka.aktualny_wzor

    _sprawdz_probe_mowy(atrapy)
    assert ramka.Close()
    wx.Yield()
    assert not ramka


def _pozycja_menu(okno, skrot):
    for menu, _ in okno.GetMenuBar().GetMenus():
        for pozycja in menu.GetMenuItems():
            if pozycja.GetItemLabel().endswith("\t" + skrot):
                return pozycja.GetId()
    return None


def test_f2_czyta_bez_mowy_i_bez_wyjatku(ramka, atrapy):
    identyfikator = _pozycja_menu(ramka, "F2")
    if identyfikator is None:
        pytest.skip("F2 nie ma jeszcze w menu")
    zdarzenie = wx.CommandEvent(wx.wxEVT_MENU, identyfikator)
    assert ramka.GetEventHandler().ProcessEvent(zdarzenie)
    # F2 tylko mówi; tekst do przepisania cały czas stoi w polu wzoru.
    assert ramka.wzor.GetValue() == ramka.aktualny_wzor
    _sprawdz_probe_mowy(atrapy)
