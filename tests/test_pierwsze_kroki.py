"""K16: pierwsze kroki. Okno nie jest pokazywane, nic nie mówi na głos."""

import ctypes
import sys

import pytest
import wx

import pierwsze_kroki as pk
import pierwsze_kroki_okno as okienko

WSZYSTKIE = [znak for _, klawisze in pk.KROKI for znak in klawisze]
BLEDNE = list("qwertyuiopasdfghjklzxcvbnm1234567890;,.'/[]- ąłżF") + [
    "enter", "backspace", "delete", "capslock", "gora", "f1", "windows"]


@pytest.fixture
def app():
    return wx.App.Get() or wx.App(False)


def test_osiem_krokow_i_kazdy_da_sie_przejsc():
    kroki = pk.PierwszeKroki()
    assert len(pk.KROKI) == 8
    for znak in WSZYSTKIE:
        assert not kroki.ukonczone()
        dobrze, komunikat = kroki.nacisnij(znak)
        assert dobrze and komunikat.startswith("Dobrze.")
    assert kroki.ukonczone() and kroki.cel == ""
    assert kroki.polecenie() == pk.KONIEC


def test_zly_klawisz_nie_przechodzi_dalej_i_teksty_sa_krotkie():
    kroki = pk.PierwszeKroki()
    for znak in WSZYSTKIE:
        for zly in BLEDNE:
            if zly == kroki.cel:
                continue
            stan = (kroki.krok, kroki.pozycja)
            dobrze, komunikat = kroki.nacisnij(zly)
            assert not dobrze and komunikat
            assert (kroki.krok, kroki.pozycja) == stan
            assert len(komunikat) <= 120, komunikat
        assert len(kroki.polecenie()) <= 120, kroki.polecenie()
        assert len(kroki.nacisnij(znak)[1]) <= 120
    assert len(pk.KONIEC) <= 112


@pytest.mark.parametrize("cel, zly, komunikat", [
    ("f", "g", "To G. F jest: jeden klawisz w lewo."),
    ("f", "r", "To R. F jest: rząd niżej."),
    ("f", "t", "To T. F jest: rząd niżej i jeden klawisz w lewo."),
    ("j", "f", "To F. J jest: 3 klawisze w prawo."),
    (";", "l", "To L. Średnik jest: jeden klawisz w prawo."),
    ("enter", ";", "To średnik. Enter jest: 2 klawisze w prawo."),
    (" ", "n",
     "To N. Spacja to długi klawisz na samym dole, pod kciukami."),
    ("f", "F", "Wyszła duża litera. Sprawdź Caps Lock."),
    ("f", "capslock", "To Caps Lock. Naciśnij F."),
])
def test_wskazowki(cel, zly, komunikat):
    kroki = pk.PierwszeKroki()
    for znak in WSZYSTKIE:
        if kroki.cel == cel:
            break
        kroki.nacisnij(znak)
    assert kroki.nacisnij(zly) == (False, komunikat)


def test_pytanie_tylko_nowej_osobie_i_raz():
    assert pk.czy_zapytac({}, [])
    assert not pk.czy_zapytac({"pierwsze_kroki": True}, [])
    assert not pk.czy_zapytac({}, [{"znaki": 40}])


def test_w_srodku_kroku_f5_przypomina_ktory_klawisz():
    kroki = pk.PierwszeKroki()
    for znak in "fjd":
        kroki.nacisnij(znak)
    assert kroki.polecenie().startswith("Teraz S.")


def test_okno_powtarza_i_zamyka(app):
    powiedziane = []
    with okienko.OknoPierwszychKrokow(None, powiedziane.append) as okno:
        assert okno.pole.GetValue() == pk.KROKI[0][0]
        okno.nacisnieto("f5")
        assert powiedziane[-1] == pk.KROKI[0][0]
        for znak in WSZYSTKIE:
            okno.nacisnieto(znak)
        assert okno.ukonczone()
        assert powiedziane[-1] == "Dobrze. " + pk.KONIEC


@pytest.mark.skipif(sys.platform != "win32",
                    reason="komunikaty klawiatury Windows")
def test_cale_przejscie_prawdziwymi_klawiszami(app):
    """Także Enter, Backspace i średnik dochodzą do okna jak z klawiatury."""
    from test_skroty_klawiszami import obsluz_komunikaty
    powiedziane = []
    okno = okienko.OknoPierwszychKrokow(None, powiedziane.append)
    kody = {";": 0xBA, " ": 0x20, "enter": 0x0D, "backspace": 0x08,
            "f5": 0x74}
    user32 = ctypes.windll.user32
    uchwyt = ctypes.c_void_p(okno.pole.GetHandle())
    stare = (ctypes.c_ubyte * 256)()
    user32.GetKeyboardState(stare)
    try:
        user32.SetKeyboardState((ctypes.c_ubyte * 256)())
        for znak in ["f5"] + WSZYSTKIE:
            kod = kody.get(znak) or ord(znak.upper())
            user32.PostMessageW(uchwyt, 0x0100, kod, 1)
            user32.PostMessageW(uchwyt, 0x0101, kod, -0x3FFFFFFF)
            obsluz_komunikaty()
        assert okno.ukonczone(), powiedziane[-3:]
        assert len(powiedziane) == len(WSZYSTKIE) + 1  # każdy klawisz raz
    finally:
        user32.SetKeyboardState(stare)
        okno.Destroy()


def test_f5_spoza_pola_wraca_do_pola(app, monkeypatch):
    powiedziane = []
    with okienko.OknoPierwszychKrokow(None, powiedziane.append) as okno:
        fokus = []
        monkeypatch.setattr(okno.pole, "HasFocus", lambda: False)
        monkeypatch.setattr(okno.pole, "SetFocus", lambda: fokus.append(True))
        zdarzenie = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        zdarzenie.SetKeyCode(wx.WXK_F5)
        okno.ProcessEvent(zdarzenie)
        assert fokus == [True]
        assert powiedziane == [pk.KROKI[0][0]]
