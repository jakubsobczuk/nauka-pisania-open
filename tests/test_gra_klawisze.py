"""Gra "Złap klawisz". Nic nie pokazuje, nie mówi i nie gra."""

import ctypes
import random
import sys

import pytest
import wx

import gra_klawisze as g
import gra_klawisze_okno as okienko


class Zegar:
    def __init__(self):
        self.teraz = 100.0

    def __call__(self):
        return self.teraz


@pytest.fixture
def app():
    return wx.App.Get() or wx.App(False)


def _zagraj(runda, zegar, czas=lambda znak: 1.0, mylony=None):
    padly = []
    while not runda.skonczona:
        cel = runda.cel
        padly.append(cel)
        if cel == mylony:
            runda.odpowiedz("=")
        zegar.teraz += czas(cel)
        assert runda.odpowiedz(cel)[0]
    return padly


@pytest.mark.parametrize("zestaw", range(len(g.ZESTAWY)))
def test_runda_ma_20_znakow_kazdy_i_bez_powtorki_z_rzedu(zestaw):
    for ziarno in range(30):
        zegar = Zegar()
        runda = g.Runda(zestaw, random.Random(ziarno), zegar)
        padly = _zagraj(runda, zegar)
        assert len(padly) == g.DLUGOSC
        assert set(padly) == set(runda.znaki)
        assert all(a != b for a, b in zip(padly, padly[1:]))


@pytest.mark.parametrize("wada", ["wolny", "mylony"])
def test_wolny_i_mylony_klawisz_wraca_czesciej(wada):
    ze_wada = bez_wady = 0
    for ziarno in range(100):
        for wadliwy in (False, True):
            zegar = Zegar()
            runda = g.Runda(0, random.Random(ziarno), zegar)
            czas = (lambda z: 4.0 if z == "f" and wada == "wolny" and wadliwy
                    else 1.0)
            mylony = "f" if wada == "mylony" and wadliwy else None
            ile = _zagraj(runda, zegar, czas, mylony).count("f")
            ze_wada, bez_wady = ((ze_wada + ile, bez_wady) if wadliwy
                                 else (ze_wada, bez_wady + ile))
    assert ze_wada > 1.2 * bez_wady


@pytest.mark.parametrize("poprzednia, zdanie", [
    (2.0, "Szybciej"), (1.0, "Wolniej"), (1.5, "Podobnie")])
def test_wynik_mowi_czas_porownanie_i_palce(poprzednia, zdanie):
    zegar = Zegar()
    runda = g.Runda(0, random.Random(1), zegar, poprzednia)
    _zagraj(runda, zegar, lambda z: 3.0 if z in "asd" else 1.4)
    wynik = runda.wynik()
    assert wynik.startswith("Koniec rundy: 20 znaków, bez pomyłki 20.")
    assert "w sekundach: około 1,5." in wynik and zdanie in wynik
    assert sorted(runda.najwolniejsze()) == ["a", "d", "s"]
    assert wynik.count("palec") == 3


def test_przerwa_i_pierwszy_znak_nie_licza_sie_do_czasu():
    zegar = Zegar()
    runda = g.Runda(0, random.Random(2), zegar)
    zegar.teraz += 9
    runda.odpowiedz(runda.cel)
    assert runda.typowy_czas() is None
    zegar.teraz += g.PRZERWA + 1
    runda.odpowiedz(runda.cel)
    assert runda.typowy_czas() is None
    zegar.teraz += 5
    runda.powtorz()
    zegar.teraz += 1
    runda.odpowiedz(runda.cel)
    assert runda.typowy_czas() == 1.0


def test_pomylka_podpowiada_palec_a_caps_lock_to_nie_pomylka():
    runda = g.Runda(0, random.Random(4))
    cel = runda.cel
    if cel.isalpha():
        assert runda.odpowiedz(cel.upper())[1].endswith("Sprawdź Caps Lock.")
    assert runda.odpowiedz("=")[1].count("Szukaj") == 1
    assert "palec" in runda.odpowiedz("=")[1]
    runda.odpowiedz(cel)
    assert runda.bez_pomylki == 0 and runda.waga[cel] == 4


def _klawisz(okno, kod, ctrl=False, alt=False):
    zdarzenie = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
    zdarzenie.SetKeyCode(kod)
    zdarzenie.SetControlDown(ctrl)
    zdarzenie.SetAltDown(alt)
    okno._klawisz_w_dol(zdarzenie)
    return zdarzenie.GetSkipped()


def test_okno_cala_runda_i_porownanie_z_poprzednia(app):
    mowione, zegar, poprzednie = [], Zegar(), {}
    with okienko.OknoGry(None, mowione.append, los=random.Random(5),
                         zegar=zegar, poprzednie=poprzednie) as okno:
        okno.nacisnieto("x")
        assert mowione[-1] == "Zestaw: Rząd podstawowy. Enter zaczyna rundę."
        for tempo in (2.0, 1.0):
            assert not _klawisz(okno, wx.WXK_RETURN)
            assert mowione[-1].startswith("Rząd podstawowy, 20 znaków. ")
            assert not _klawisz(okno, wx.WXK_F5)
            assert mowione[-1] == okno.runda.polecenie()
            assert _klawisz(okno, wx.WXK_TAB)
            while okno.runda:
                zegar.teraz += tempo
                okno.nacisnieto(okno.runda.cel)
            assert mowione[-1].startswith("Koniec rundy")
        assert "Szybciej niż w poprzedniej rundzie." in mowione[-1]
        assert poprzednie == {0: 1.0}
        ile = len(mowione)
        okno.nacisnieto("f")  # zapędzony klawisz nie przerywa wyniku
        assert len(mowione) == ile
        okno.nacisnieto("f5")
        assert mowione[-1] == okno.ostatni_wynik


def test_dzwieki_i_zmiana_zestawu(app):
    grane = []

    class Dzwieki:
        bledny_znak = staticmethod(lambda: grane.append("zle"))
        poprawny_znak = staticmethod(lambda: grane.append("dobrze"))
        ukonczenie = staticmethod(lambda: grane.append("koniec"))
        kazdy_znak_dzwieki = staticmethod(lambda: False)

    mowione = []
    with okienko.OknoGry(None, mowione.append, dzwieki=Dzwieki,
                         los=random.Random(6), poprzednie={}) as okno:
        okno.zakres.SetSelection(3)  # polskie litery
        okno.zacznij_gre()
        okno.nacisnieto(okno.runda.cel.upper())
        assert grane == []
        okno.nacisnieto("q")
        okno.nacisnieto("lewo")
        assert grane == ["zle"] and "Szukaj" in mowione[-1]
        okno.nacisnieto(okno.runda.cel)
        assert grane == ["zle"]
        okno._zmien_zestaw()
        assert okno.runda is None


@pytest.mark.skipif(sys.platform != "win32",
                    reason="komunikaty klawiatury Windows")
def test_prawdziwe_klawisze_przechodza_runde(app):
    from test_skroty_klawiszami import obsluz_komunikaty
    okno = okienko.OknoGry(None, lambda t: None, los=random.Random(7),
                           poprzednie={})
    user32 = ctypes.windll.user32
    uchwyt = ctypes.c_void_p(okno.pole.GetHandle())

    def klawisz(vk):
        skan = user32.MapVirtualKeyW(vk, 0)
        user32.PostMessageW(uchwyt, 0x0100, vk, 1 | skan << 16)
        user32.PostMessageW(uchwyt, 0x0101, vk, -0x3FFFFFFF | skan << 16)
        obsluz_komunikaty()

    stare = (ctypes.c_ubyte * 256)()
    user32.GetKeyboardState(stare)
    try:
        user32.SetKeyboardState((ctypes.c_ubyte * 256)())
        wx.GetApp().ProcessPendingEvents()
        klawisz(0x0D)  # Enter zaczyna rundę
        assert okno.runda is not None
        while okno.runda:
            zadane = okno.runda.zadane
            klawisz(user32.VkKeyScanW(ord(okno.runda.cel)) & 0xFF)
            assert not okno.runda or okno.runda.zadane == zadane + 1
        assert okno.ostatni_wynik.startswith(
            "Koniec rundy: 20 znaków, bez pomyłki 20.")
    finally:
        user32.SetKeyboardState(stare)
        okno.Destroy()
