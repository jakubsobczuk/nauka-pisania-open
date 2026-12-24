import ctypes

import pytest
import wx

import klawiatura
import klawiatura_okno


def test_kazdy_znak_z_zakresow_i_klawisz_specjalny_ma_opis():
    for _, znaki in klawiatura.ZAKRESY:
        for znak in znaki:
            assert klawiatura.opis_klawisza(znak).endswith("."), znak
    for nazwa in klawiatura.SPECJALNE:
        assert klawiatura.opis_klawisza(nazwa).endswith(".")
    assert set(klawiatura_okno._SPECJALNE.values()) <= set(klawiatura.SPECJALNE)
    assert klawiatura.opis_klawisza("§").endswith(".")


def test_gra_bez_pomylek():
    gra = klawiatura.ZnajdzKlawisz("fj", rundy=6, ziarno=1)
    cele = []
    while not gra.skonczone:
        cele.append(gra.cel)
        trafione, tekst = gra.odpowiedz(gra.cel)
        assert trafione and tekst.startswith("Dobrze. ")
    assert len(cele) == 6 and set(cele) == {"f", "j"}
    assert all(a != b for a, b in zip(cele, cele[1:]))
    assert gra.cel == ""
    assert gra.opis_wyniku() == (
        "Koniec gry. Za pierwszym razem: 6 z 6 pytań.")
    assert gra.odpowiedz("f") == (False, gra.opis_wyniku())


def test_pomylka_daje_podpowiedz_i_znak_wraca_raz():
    gra = klawiatura.ZnajdzKlawisz("asdf", rundy=4, ziarno=2)
    cel = gra.cel
    zly = "x"
    trafione, tekst = gra.odpowiedz(zly)
    assert not trafione and tekst.startswith("To x. Szukaj: ")
    assert "palec" not in tekst
    assert "palec" in gra.odpowiedz(zly)[1]
    assert gra.cel == cel
    gra.odpowiedz(cel)
    assert gra.rundy == 5
    pytania = 1
    while not gra.skonczone:
        gra.odpowiedz(gra.cel)
        pytania += 1
    assert pytania == 5
    assert "Poćwicz jeszcze: {}.".format(cel) in gra.opis_wyniku()


def test_caps_lock_to_nie_pomylka():
    gra = klawiatura.ZnajdzKlawisz("f", rundy=1)
    assert gra.odpowiedz("F") == (
        False, "Wyszła duża litera. Sprawdź Caps Lock.")
    assert gra.pomylki == 0 and gra.bledy_znaki == {}


def test_gra_bez_znakow():
    with pytest.raises(ValueError):
        klawiatura.ZnajdzKlawisz("")


@pytest.fixture
def okno():
    app = wx.App.Get() or wx.App()
    ramka = wx.Frame(None)
    mowa = []
    o = klawiatura_okno.OknoKlawiatury(ramka, mowa.append, ziarno=3)
    o.mowa = mowa
    yield o
    o.Destroy()
    ramka.Destroy()
    app.ProcessPendingEvents()


class Klawisz:
    def __init__(self, kod, ctrl=False, alt=False, unicode=0):
        self.kod, self.ctrl, self.alt, self.unicode = kod, ctrl, alt, unicode
        self.dalej = False

    def GetKeyCode(self):
        return self.kod

    def GetUnicodeKey(self):
        return self.unicode

    def ControlDown(self):
        return self.ctrl

    def AltDown(self):
        return self.alt

    def GetRawKeyFlags(self):
        return 0

    def Skip(self):
        self.dalej = True


def test_wyjscie_z_pola_i_skroty_przechodza_dalej(okno):
    for klawisz in (Klawisz(wx.WXK_TAB), Klawisz(wx.WXK_ESCAPE),
                    Klawisz(wx.WXK_F4, alt=True), Klawisz(65, ctrl=True),
                    Klawisz(wx.WXK_SHIFT), Klawisz(65)):
        okno._klawisz_w_dol(klawisz)
        assert klawisz.dalej
    assert okno.mowa == []


def test_klawisz_specjalny_i_alt_gr(okno):
    strzalka = Klawisz(wx.WXK_LEFT)
    okno._klawisz_w_dol(strzalka)
    assert not strzalka.dalej
    alt_gr = Klawisz(65, ctrl=True, alt=True)
    okno._klawisz_w_dol(alt_gr)
    assert alt_gr.dalej
    okno._znak(Klawisz(0, unicode=ord("ą")))
    assert okno.mowa[0] == "Strzałka w lewo."
    assert okno.mowa[1].startswith("A z ogonkiem: prawy Alt")
    assert okno.komunikat_pole.GetValue() == okno.mowa[1]


def test_gra_w_oknie(okno):
    okno.zacznij_gre()
    assert "Gra: Klawisze f i j z wypustkami." in okno.mowa[-1]
    okno.nacisnieto(" ")
    assert okno.mowa[-1] == okno.gra.polecenie()
    okno.nacisnieto("lewo")
    assert okno.mowa[-1].startswith("Strzałka w lewo. Naciśnij:")
    assert okno.gra.pomylki == 0
    while okno.gra is not None:
        okno.nacisnieto(okno.gra.cel)
    assert okno.mowa[-1].startswith("Dobrze. Koniec gry.")
    okno.nacisnieto("f")
    assert okno.mowa[-1].startswith("F: lewy wskazujący")


def test_kolejnosc_i_etykiety(okno):
    dzieci = list(okno.GetChildren())
    fokusowalne = [d for d in dzieci if not isinstance(d, wx.StaticText)]
    assert fokusowalne == [okno.pole, okno.zakres, okno.start_btn,
                           okno.komunikat_pole, okno.zamknij_btn]
    for kontrolka, etykieta in ((okno.pole, "Pole ćwiczenia:"),
                                (okno.zakres, "Zakres gry:"),
                                (okno.komunikat_pole, "Komunikat:")):
        assert dzieci[dzieci.index(kontrolka) - 1].GetLabel() == etykieta


# Klawisz Windows, numer na klawiaturze i czy jest z prawej strony.
_SHIFT_L, _SHIFT_P = (0x10, 0x2A, 0), (0x10, 0x36, 0)
_CTRL_L, _CTRL_P = (0x11, 0x1D, 0), (0x11, 0x1D, 1)
_ALT_L, _ALT_P = (0x12, 0x38, 0), (0x12, 0x38, 1)
_A = (0x41, 0x1E, 0)


def _wyslij(okno, klawisz, w_gore=False):
    """Prawdziwy komunikat Windows do pola ćwiczenia."""
    wyslij = ctypes.windll.user32.SendMessageW
    wyslij.argtypes = (ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t,
                       ctypes.c_ssize_t)
    kod, numer, prawy = klawisz
    alt = kod == 0x12
    komunikat = (0x105 if w_gore else 0x104) if alt else 0x101 if w_gore else 0x100
    wyslij(okno.pole.GetHandle(), komunikat, kod,
           1 | numer << 16 | prawy << 24 | (0xC0000000 if w_gore else 0))


@pytest.mark.parametrize("klawisz, poczatek", [
    (_SHIFT_L, "Lewy Shift: lewy mały"), (_SHIFT_P, "Prawy Shift: prawy mały"),
    (_CTRL_L, "Lewy Control"), (_CTRL_P, "Prawy Control"),
    (_ALT_L, "Lewy Alt"), (_ALT_P, "Prawy Alt: prawy kciuk")])
def test_sam_modyfikator_jest_nazwany_po_puszczeniu(okno, klawisz, poczatek):
    _wyslij(okno, klawisz)
    _wyslij(okno, klawisz)  # przytrzymany powtarza się sam
    assert okno.mowa == []
    _wyslij(okno, klawisz, w_gore=True)
    assert len(okno.mowa) == 1
    assert okno.mowa[0].startswith(poczatek)


def test_modyfikator_uzyty_z_litera_milczy(okno):
    _wyslij(okno, _SHIFT_L)
    _wyslij(okno, _A)
    _wyslij(okno, _A, w_gore=True)
    _wyslij(okno, _SHIFT_L, w_gore=True)
    assert not [t for t in okno.mowa if "Shift: lewy" in t]


def test_prawy_alt_to_nie_control(okno):
    """Windows dokłada do prawego Alt udawany lewy Control."""
    _wyslij(okno, _CTRL_L)
    _wyslij(okno, _ALT_P)
    _wyslij(okno, _CTRL_L, w_gore=True)
    _wyslij(okno, _ALT_P, w_gore=True)
    assert [t.split(":")[0] for t in okno.mowa] == ["Prawy Alt"]


def test_shift_tab_i_gra_bez_nazw(okno):
    _wyslij(okno, _SHIFT_L)
    okno.pole.GetEventHandler().ProcessEvent(
        wx.FocusEvent(wx.wxEVT_SET_FOCUS, okno.pole.GetId()))
    _wyslij(okno, _SHIFT_L, w_gore=True)
    assert okno.mowa == []
    okno.zacznij_gre()
    ile = len(okno.mowa)
    _wyslij(okno, _SHIFT_P)
    _wyslij(okno, _SHIFT_P, w_gore=True)
    assert len(okno.mowa) == ile
