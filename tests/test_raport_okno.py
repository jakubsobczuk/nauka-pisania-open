import datetime

import pytest
import wx

import raport_okno

HISTORIA = [{"data": "2026-12-21T22:00:00", "lekcja": "Lekcja 1",
             "celnosc": 90, "znaki_na_minute": 60, "czas_s": 30,
             "znaki": 30, "bledy": 3, "bledy_znaki": {"a": 3}}]
DZIS = datetime.date(2026, 12, 21)


@pytest.fixture
def okno():
    app = wx.App.Get() or wx.App()
    ramka = wx.Frame(None)
    powiadomienia = []
    utworzone = []

    def nowe(historia=HISTORIA, wybierz=None):
        o = raport_okno.OknoRaportu(
            ramka, historia, DZIS, wybierz=wybierz,
            powiadom=lambda rodzic, tekst: powiadomienia.append(tekst))
        utworzone.append(o)
        return o

    nowe.powiadomienia = powiadomienia
    yield nowe
    for o in utworzone:
        o.Destroy()
    ramka.Destroy()
    app.ProcessPendingEvents()


def test_tekst_raportu_ma_dzialy_w_kolejnosci():
    tekst = raport_okno.tekst_raportu(HISTORIA, DZIS)
    miejsca = [tekst.index(t + "\n") for t in
               ("Podsumowanie", "Celność", "Prędkość", "Dni")]
    assert miejsca == sorted(miejsca) and miejsca[0] == 0
    assert "\n\n\n" not in tekst


def test_poziomy_kursu_sa_blisko_poczatku():
    tekst = raport_okno.tekst_raportu(HISTORIA, DZIS, "1. Klawisze: zaliczone 1 z 29.")
    assert "\n\nPoziomy kursu\n1. Klawisze: zaliczone 1 z 29.\n\n" in tekst
    assert tekst.index("Poziomy kursu") < tekst.index("Celność\n")


def test_pole_tylko_do_odczytu_z_etykieta_przed_nim(okno):
    o = okno()
    dzieci = list(o.GetChildren())
    assert isinstance(dzieci[0], wx.StaticText)
    assert dzieci[0].GetLabel() == "Raport:"
    assert dzieci[1] is o.pole and not o.pole.IsEditable()
    assert dzieci[2:] == [o.zapisz_btn, o.zamknij_btn]
    assert o.pole.GetValue().startswith("Podsumowanie")
    assert o.pole.GetInsertionPoint() == 0
    assert o.GetEscapeId() == wx.ID_CANCEL
    assert o.zamknij_btn.GetId() == wx.ID_CANCEL


def test_pusta_historia_tez_otwiera_raport(okno):
    assert okno(historia=[]).pole.GetValue().strip()


def test_przycisk_zapisuje_i_informuje(okno, tmp_path):
    cel = tmp_path / "wyniki.csv"
    o = okno(wybierz=lambda rodzic: str(cel))
    zdarzenie = wx.CommandEvent(wx.wxEVT_BUTTON, o.zapisz_btn.GetId())
    o.zapisz_btn.GetEventHandler().ProcessEvent(zdarzenie)
    assert "Lekcja 1" in cel.read_text(encoding="utf-8-sig")
    assert okno.powiadomienia == ["Zapisano 1 wynik do pliku wyniki.csv."]


def test_anulowany_zapis_nic_nie_robi(okno):
    o = okno(wybierz=lambda rodzic: None)
    o.zapisz()
    assert okno.powiadomienia == []


def test_esc_zamyka_inne_klawisze_przechodza(okno):
    class Klawisz:
        def __init__(self, kod):
            self.kod, self.dalej = kod, False

        def GetKeyCode(self):
            return self.kod

        def Skip(self):
            self.dalej = True

    o = okno()
    zamkniecia = []
    o.zamknij = lambda: zamkniecia.append(1)
    tab, esc = Klawisz(wx.WXK_TAB), Klawisz(wx.WXK_ESCAPE)
    o._klawisz(tab)
    assert tab.dalej and not zamkniecia
    o._klawisz(esc)
    assert not esc.dalej and zamkniecia == [1]
