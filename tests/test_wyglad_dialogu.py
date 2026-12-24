import pytest
import wx

import klawiatura_okno
import motyw
import raport_okno


@pytest.fixture
def ramka(monkeypatch):
    app = wx.App.Get() or wx.App()
    monkeypatch.setattr(motyw, "kontrast_windows", lambda: False)
    okno = wx.Frame(None)
    yield okno
    okno.Destroy()
    app.ProcessPendingEvents()


def klawiatura(ramka, wyglad):
    return klawiatura_okno.OknoKlawiatury(ramka, lambda t: None,
                                          wyglad=wyglad)


def raport(ramka, wyglad):
    return raport_okno.OknoRaportu(ramka, [], wyglad=wyglad)


@pytest.mark.parametrize("buduj", [klawiatura, raport])
@pytest.mark.parametrize("skala", motyw.SKALE)
def test_okno_miesci_kontrolki_i_ekran(ramka, buduj, skala):
    o = buduj(ramka, ("zolty", skala))
    try:
        ekran = wx.Display(0).GetClientArea()
        assert o.GetSize().width <= ekran.width
        assert o.GetSize().height <= ekran.height
        wnetrze = o.GetClientSize()
        for dziecko in o.GetChildren():
            prostokat = dziecko.GetRect()
            assert prostokat.right < wnetrze.width, dziecko.GetLabel()
            # Przy bardzo dużej skali na małym ekranie dół może się nie
            # zmieścić; do 200% musi.
            if skala <= 200:
                assert prostokat.bottom < wnetrze.height, dziecko.GetLabel()
        assert o.GetChildren()[-1].GetForegroundColour().Get()[:3] \
            == motyw.ZOLTY
    finally:
        o.Destroy()


def test_wieksza_skala_to_wieksza_czcionka(ramka):
    zwykle = klawiatura(ramka, None)
    duze = klawiatura(ramka, ("systemowy", 200))
    try:
        assert duze.pole.GetFont().GetFractionalPointSize() == pytest.approx(
            2 * zwykle.pole.GetFont().GetFractionalPointSize(), abs=0.6)
    finally:
        zwykle.Destroy()
        duze.Destroy()
