"""Testy okna dyktanda z poziomami (bez pokazywania okna na ekranie)."""
import pytest
import wx

import dyktando_okno
import teksty_dyktand


@pytest.fixture
def app():
    return wx.App.Get() or wx.App()


@pytest.fixture
def ramka(app):
    r = wx.Frame(None)
    yield r
    r.Destroy()


def nowe(ramka, historia=None, zapisz=None, **kw):
    historia = [] if historia is None else historia
    mowa = []
    okno = dyktando_okno.OknoDyktanda(
        ramka, mowa.append, lambda: list(historia),
        zapisz or historia.append, ziarno=1, **kw)
    okno.historia, okno.mowa = historia, mowa
    return okno


def enter(okno, tekst):
    okno.pole.SetValue(tekst)
    zdarzenie = wx.CommandEvent(wx.wxEVT_TEXT_ENTER, okno.pole.GetId())
    okno.pole.GetEventHandler().ProcessEvent(zdarzenie)


def przejdz(okno):
    while okno.trwa:
        enter(okno, okno.dyktando.fragment())


def test_etykiety_stoja_przed_kontrolkami(ramka):
    okno = nowe(ramka)
    dzieci = list(okno.GetChildren())
    for etykieta, pole in (("Poziom:", okno.wybor),
                           ("Twój tekst:", okno.pole),
                           ("Komunikat:", okno.komunikat_pole)):
        assert dzieci[dzieci.index(pole) - 1].GetLabel() == etykieta


def test_cale_dyktando_zapisuje_jeden_wpis(ramka):
    okno = nowe(ramka)
    okno.zacznij()
    przejdz(okno)
    assert len(okno.historia) == 1
    wpis = okno.historia[0]
    assert wpis["tryb"] == "dyktando"
    assert wpis["lekcja"] == teksty_dyktand.nazwa_wpisu(1)
    assert wpis["celnosc"] == 100
    assert "Alt D" in okno.komunikat_pole.GetValue()
    assert "Zostajemy na poziomie 1" in okno.mowa[-1]


def test_tekst_nie_pojawia_sie_na_ekranie(ramka):
    okno = nowe(ramka)
    okno.zacznij()
    fragment = okno.dyktando.fragment()
    assert fragment not in okno.komunikat_pole.GetValue()
    assert okno.dyktando.do_mowy() in okno.mowa[-1]
    assert okno.wybor.GetSelection() == 0


def test_pisanie_nie_podpowiada(ramka):
    okno = nowe(ramka)
    okno.zacznij()
    ile = len(okno.mowa)
    okno.pole.SetValue("#")
    assert len(okno.mowa) == ile


def test_pusty_enter_powtarza(ramka):
    okno = nowe(ramka)
    okno.zacznij()
    enter(okno, "   ")
    assert okno.mowa[-1] == okno.dyktando.do_mowy()
    assert okno.dyktando.numer == 1
    assert okno.dyktando.powtorki == 1


def test_enter_przed_startem_zaczyna(ramka):
    okno = nowe(ramka)
    enter(okno, "")
    assert okno.trwa


def test_podwojny_enter_po_koncu_powtarza_wynik(ramka):
    okno = nowe(ramka)
    okno.zacznij()
    przejdz(okno)
    enter(okno, "")
    assert okno.mowa[-1] == okno.wynik_tekst
    assert not okno.trwa
    assert len(okno.historia) == 1


def test_wybrany_poziom(ramka):
    okno = nowe(ramka)
    okno.wybor.SetSelection(3)
    okno.zacznij()
    przejdz(okno)
    assert okno.historia[0]["lekcja"] == teksty_dyktand.nazwa_wpisu(3)
    assert "Zostajemy" not in okno.mowa[-1]


def test_czas_liczy_sie_od_pierwszego_znaku(ramka):
    chwile = iter([100.0, 160.0])
    okno = nowe(ramka, zegar=lambda: next(chwile))
    okno.zacznij()
    przejdz(okno)
    assert okno.historia[0]["czas_s"] == 60.0


def test_blad_zapisu_nie_wywraca_okna(ramka):
    def zepsuty(wpis):
        raise OSError("dysk")

    okno = nowe(ramka, zapisz=zepsuty)
    okno.zacznij()
    przejdz(okno)
    assert "Nie udało się zapisać" in okno.komunikat_pole.GetValue()


def test_uzyte_teksty_nie_wracaja_od_razu(ramka):
    uzyte = []
    for _ in range(3):
        okno = nowe(ramka, uzyte=uzyte)
        okno.zacznij()
        okno.Destroy()
    assert len(set(uzyte)) == 3


def skrot(okno, identyfikator):
    zdarzenie = wx.CommandEvent(wx.wxEVT_MENU, identyfikator)
    okno.GetEventHandler().ProcessEvent(zdarzenie)


def test_powtorz_i_literuj(ramka):
    okno = nowe(ramka)
    okno.zacznij()
    skrot(okno, okno.id_powtorz)
    assert okno.mowa[-1] == okno.dyktando.do_mowy()
    skrot(okno, okno.id_literuj)
    assert okno.mowa[-1] == okno.dyktando.literuj()


@pytest.mark.parametrize("skala", [100, 200, 300])
def test_kontrolki_mieszcza_sie_w_oknie(ramka, skala):
    okno = nowe(ramka, wyglad=("zolty", skala))
    szerokosc, wysokosc = okno.GetClientSize()
    for dziecko in okno.GetChildren():
        prostokat = dziecko.GetRect()
        assert prostokat.GetRight() <= szerokosc, dziecko.GetLabel()
        assert prostokat.GetBottom() <= wysokosc, dziecko.GetLabel()
