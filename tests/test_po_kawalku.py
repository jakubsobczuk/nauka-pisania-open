"""K18: ćwiczenie po słowie i po znaku. Nic nie pokazuje ani nie mówi."""

import ctypes
import sys

import pytest
import wx

import po_kawalku as pk
import po_kawalku_okno as okienko
from lekcje import LEKCJE


@pytest.fixture
def app():
    return wx.App.Get() or wx.App(False)


class Zegar:
    teraz = 0.0

    def __call__(self):
        return self.teraz


@pytest.mark.parametrize("slowo, mowione", [
    ("kot", "kot"),
    ("fj", "f, j"),
    ("aaa", "a, a, a"),
    ("sala;", "sala, średnik"),
    ("Ala.", "Ala, od dużej litery, kropka"),
    ("12", "1, 2"),
    ("a;", "a, średnik"),
    ("łąka", "łąka"),
])
def test_jak_mowimy_slowa(slowo, mowione):
    assert pk.mowa(slowo) == mowione


def test_po_slowie_pomylka_literuje_i_liczy_wynik():
    zegar = Zegar()
    cw = pk.PoSlowie("kot | las", zegar)
    assert cw.slowa == ["kot", "las"]
    assert cw.powtorz() == "Słowo 1 z 2: kot."
    cw.rozpocznij()
    zegar.teraz = 3.0
    assert cw.zatwierdz("kit ") == (
        False, "Źle, wyszło „kit”. Jeszcze raz: kot. Litery: k, o, t.")
    assert cw.zatwierdz("  ") == (False, "Słowo 1 z 2: kot.")
    assert cw.zatwierdz("kot") == (True, "las")
    zegar.teraz = 6.0
    dobrze, komunikat = cw.zatwierdz("las")
    assert dobrze and komunikat == (
        "Dobrze. Koniec: 2 słowa, za pierwszym razem 1. "
        "70 znaków na minutę. Enter zamyka.")
    assert cw.ukonczone() and cw.powtorz() in komunikat


def test_znaki_spoza_klawiatury_nie_blokuja():
    assert pk.slowa("„Tak” – rzekł…\u00a0on") == [
        '"Tak"', "-", "rzekł...", "on"]


def test_po_znaku():
    zegar = Zegar()
    cw = pk.PoZnaku("a |  b", zegar)
    assert cw.tekst == "a b"
    assert cw.nacisnij("a") == (True, "spacja")
    assert cw.nacisnij("b") == (False, "To b. Napisz spacja.")
    assert cw.nacisnij(" ") == (True, "b")
    zegar.teraz = 3.0
    assert cw.nacisnij("b") == (
        True, "Koniec: 3 znaki, błędów: 1. 60 znaków na minutę. "
              "Enter zamyka.")


@pytest.mark.parametrize("nazwa, tekst", LEKCJE, ids=[n for n, _ in LEKCJE])
def test_kazda_lekcja_da_sie_przejsc(nazwa, tekst):
    slowami = pk.PoSlowie(tekst)
    for slowo in pk.slowa(tekst):
        assert slowami.zatwierdz(slowo)[0]
    assert slowami.ukonczone()
    znakami = pk.PoZnaku(tekst)
    for znak in " ".join(pk.slowa(tekst)):
        assert znakami.nacisnij(znak)[0]
    assert znakami.ukonczone()


class Dzwieki:
    def __init__(self):
        self.zagrane = []

    def bledny_znak(self):
        self.zagrane.append("błąd")

    def poprawny_znak(self):
        self.zagrane.append("dobrze")

    def ukonczenie(self):
        self.zagrane.append("koniec")

    def kazdy_znak_dzwieki(self):
        return True


@pytest.mark.parametrize("tryb, oczekiwane", [
    ("slowo", ["błąd", "koniec"]),
    ("znak", ["błąd", "dobrze", "koniec"]),
])
def test_okno_gra_sygnaly(app, tryb, oczekiwane):
    dzwieki = Dzwieki()
    with okienko.OknoPoKawalku(None, "as", lambda t: None, tryb=tryb,
                               dzwieki=dzwieki) as okno:
        if tryb == "slowo":
            for wpisane in ("", "ad", "as"):
                okno.pole.SetValue(wpisane)
                okno.zatwierdz()
        else:
            for znak in "das" + "x":  # ostatni już po końcu: bez sygnału
                okno.nacisnieto(znak)
    assert dzwieki.zagrane == oczekiwane


@pytest.mark.skipif(sys.platform != "win32",
                    reason="komunikaty klawiatury Windows")
@pytest.mark.parametrize("tryb", ["slowo", "znak"])
def test_okno_prawdziwymi_klawiszami(app, tryb):
    """Spacja zatwierdza słowo, F5 powtarza, Enter po końcu zamyka."""
    from test_skroty_klawiszami import obsluz_komunikaty
    powiedziane = []
    okno = okienko.OknoPoKawalku(None, "as da", powiedziane.append, tryb=tryb)
    user32 = ctypes.windll.user32
    uchwyt = ctypes.c_void_p(okno.pole.GetHandle())
    stare = (ctypes.c_ubyte * 256)()
    user32.GetKeyboardState(stare)

    def nacisnij(kod):
        user32.PostMessageW(uchwyt, 0x0100, kod, 1)
        user32.PostMessageW(uchwyt, 0x0101, kod, -0x3FFFFFFF)
        obsluz_komunikaty()

    try:
        user32.SetKeyboardState((ctypes.c_ubyte * 256)())
        wx.GetApp().ProcessPendingEvents()
        nacisnij(0x74)  # F5
        assert powiedziane[-1] == powiedziane[0]
        for znak in "as da":
            nacisnij(ord(znak.upper()))
        if tryb == "slowo":
            nacisnij(0x0D)
        assert okno.cwiczenie.ukonczone(), powiedziane
        assert "Koniec" in powiedziane[-1]
        if tryb == "znak":
            assert okno.pole.GetValue() == "as da"
        zamkniecia = []
        okno.zamknij = lambda: zamkniecia.append(1)
        nacisnij(0x20)  # odruchowa spacja nie zamyka i nie ucina wyniku
        assert not zamkniecia and "Koniec" in powiedziane[-1]
        nacisnij(0x0D)
        assert zamkniecia == [1]
    finally:
        user32.SetKeyboardState(stare)
        okno.Destroy()


def _klawisz(typ, kod):
    zdarzenie = wx.KeyEvent(typ)
    zdarzenie.SetKeyCode(kod)
    zdarzenie.SetUnicodeKey(kod if kod < 256 else 0)
    return zdarzenie


@pytest.mark.parametrize("tryb, kod", [("slowo", "F5"), ("slowo", "F6"),
                                       ("znak", "F5")])
def test_powtorzenie_wraca_do_pola(app, monkeypatch, tryb, kod):
    with okienko.OknoPoKawalku(None, "as", lambda t: None, tryb=tryb) as okno:
        fokus = []
        monkeypatch.setattr(okno.pole, "HasFocus", lambda: False)
        monkeypatch.setattr(okno.pole, "SetFocus", lambda: fokus.append(True))
        okno.ProcessEvent(_klawisz(wx.wxEVT_CHAR_HOOK,
                                   getattr(wx, "WXK_" + kod)))
        assert fokus == [True]


@pytest.mark.parametrize("kod", [8, 127])
def test_kasowanie_po_znaku_nie_psuje_pola(app, kod):
    powiedziane = []
    with okienko.OknoPoKawalku(None, "as", powiedziane.append,
                               tryb="znak") as okno:
        okno.nacisnieto("a")
        okno.pole.GetEventHandler().ProcessEvent(_klawisz(wx.wxEVT_CHAR, kod))
        assert okno.pole.GetValue() == "a"
        assert powiedziane[-1] == "Nie trzeba poprawiać. Znak 2 z 2: s."


@pytest.mark.parametrize("slowo, po_literach", [
    ("aa", True), ("fj", True), ("zł", True), ("km", True), ("12.05", True),
    ("QWER", True), ("built-in", True), ("kot", False), ("oko", False),
])
def test_jedna_regula_zbitek(slowo, po_literach):
    assert (pk.mowa(slowo)
            == pk.przeliteruj(slowo)) is po_literach
