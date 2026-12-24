"""K21: trening skrótów. Nic nie pokazuje, nie mówi i nie rusza schowka."""

import ctypes
import sys

import pytest
import wx

import skroty_trening as st
import skroty_trening_okno as okienko

SKROTY = [skrot for _, pozycje in st.ZESTAWY for _, skrot in pozycje]


@pytest.fixture
def app():
    return wx.App.Get() or wx.App(False)


def test_zestawy_male_i_bez_powtorek():
    assert [nazwa for nazwa, _ in st.ZESTAWY] == [
        "Edycja", "Poruszanie się po tekście", "Zaznaczanie",
        "Pliki i programy"]
    for _, pozycje in st.ZESTAWY:
        assert 1 <= len(pozycje) <= 8
        assert len({s for _, s in pozycje}) == len(pozycje)
        assert len({c for c, _ in pozycje}) == len(pozycje)
    assert not [s for s in SKROTY if "windows" in s or "alt" in s]


@pytest.mark.parametrize("skrot, nazwa", [
    ("ctrl+c", "Ctrl+C"),
    ("home", "Home"),
    ("shift+end", "Shift+End"),
    ("ctrl+shift+lewo", "Ctrl+Shift+strzałka w lewo"),
    ("shift+dol", "Shift+strzałka w dół"),
    ("f5", "F5"),
    ("ctrl+,", "Ctrl+przecinek"),
])
def test_nazwy(skrot, nazwa):
    assert st.nazwa_skrotu(skrot) == nazwa


@pytest.mark.parametrize("zestaw", range(len(st.ZESTAWY)))
def test_kazdy_zestaw_da_sie_przejsc(zestaw):
    trening = st.Trening(zestaw)
    for _, skrot in st.ZESTAWY[zestaw][1]:
        assert trening.nacisnij(skrot)[0]
    assert trening.ukonczone()
    assert trening.podsumowanie() == (
        "Koniec. Wszystkie skróty za pierwszym razem bez błędu. Enter zamyka.")


def test_blad_wraca_po_dwoch_nastepnych():
    trening = st.Trening()
    assert trening.powitanie() == (
        "Naciśnij: Kopiuj. Zestaw Edycja, 6 skrótów.")
    assert trening.nacisnij("ctrl+v") == (
        False, "To Ctrl+V. Skrót Ctrl+C: Kopiuj.")
    assert trening.czynnosc == "Kopiuj"
    kolejnosc = []
    while not trening.ukonczone():
        kolejnosc.append(trening.czynnosc)
        dobrze, komunikat = trening.nacisnij(trening.cel)
        assert dobrze
    assert kolejnosc == ["Kopiuj", "Wytnij", "Wklej", "Kopiuj", "Cofnij",
                         "Zaznacz wszystko", "Zapisz"]
    assert komunikat == ("Dobrze. Koniec. Warto powtórzyć: Kopiuj Ctrl+C. "
                         "Enter zamyka.")


def test_ostatnia_z_bledem_powtarza_sie_az_pojdzie_bez_bledu():
    trening = st.Trening()
    while trening.czynnosc != "Zapisz":
        trening.nacisnij(trening.cel)
    trening.nacisnij("s")
    assert trening.nacisnij("ctrl+s") == (True, "Dobrze. Zapisz.")
    assert not trening.ukonczone()
    assert trening.nacisnij("ctrl+s")[0] and trening.ukonczone()


@pytest.mark.parametrize("kod, ctrl, alt, shift, skrot", [
    (ord("C"), True, False, False, "ctrl+c"),
    (wx.WXK_LEFT, True, False, True, "ctrl+shift+lewo"),
    (wx.WXK_NUMPAD_HOME, False, False, False, "home"),
    (ord("A"), False, False, False, "a"),
    (wx.WXK_SHIFT, False, False, True, ""),
    (wx.WXK_CONTROL, True, False, False, ""),
    (wx.WXK_CAPITAL, False, False, False, ""),
    (wx.WXK_INSERT, False, False, False, ""),
])
def test_klawisz_na_skrot(kod, ctrl, alt, shift, skrot):
    assert okienko.skrot_z_klawisza(kod, ctrl, alt, shift) == skrot


def test_tab_zostaje_tabem(app):
    powiedziane = []
    with okienko.OknoTreninguSkrotow(None, powiedziane.append) as okno:
        for shift in (False, True):
            zdarzenie = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
            zdarzenie.SetKeyCode(wx.WXK_TAB)
            zdarzenie.SetShiftDown(shift)
            okno._klawisz_w_dol(zdarzenie)
            assert zdarzenie.GetSkipped()
    assert not okno.trening.z_bledem


def test_zmiana_zestawu_nie_mowi_dopoki_nie_wrocisz_do_pola(app):
    powiedziane = []
    with okienko.OknoTreninguSkrotow(None, powiedziane.append) as okno:
        wx.GetApp().ProcessPendingEvents()
        okno.zestaw.SetSelection(2)
        okno._zmien_zestaw()
        assert len(powiedziane) == 1
        assert okno.pole.GetValue() == "Zaznacz znak w lewo."
        okno._fokus_w_polu(wx.FocusEvent(wx.wxEVT_SET_FOCUS))
        wx.GetApp().ProcessPendingEvents()
        assert powiedziane[-1].endswith("Zestaw Zaznaczanie, 8 skrótów.")


@pytest.mark.skipif(sys.platform != "win32",
                    reason="komunikaty klawiatury Windows")
@pytest.mark.parametrize("zestaw", range(len(st.ZESTAWY)))
def test_prawdziwe_klawisze_nic_nie_robia_naprawde(app, zestaw):
    """Cały zestaw z klawiatury: schowek, tekst i zaznaczenie bez zmian."""
    from test_skroty_klawiszami import obsluz_komunikaty
    kody = {"home": 0x24, "end": 0x23, "lewo": 0x25, "gora": 0x26,
            "prawo": 0x27, "dol": 0x28, "f2": 0x71, "f3": 0x72}
    okno = okienko.OknoTreninguSkrotow(None, lambda t: None)
    user32 = ctypes.windll.user32
    uchwyt = ctypes.c_void_p(okno.pole.GetHandle())
    stare = (ctypes.c_ubyte * 256)()
    user32.GetKeyboardState(stare)
    try:
        wx.GetApp().ProcessPendingEvents()
        if zestaw:
            okno.zestaw.SetSelection(zestaw)
            okno._zmien_zestaw()
        schowek = user32.GetClipboardSequenceNumber()
        for _, skrot in st.ZESTAWY[zestaw][1]:
            *modyfikatory, klawisz = skrot.split("+")
            stan = (ctypes.c_ubyte * 256)()
            if "ctrl" in modyfikatory:
                stan[0x11] = 0x80
            if "shift" in modyfikatory:
                stan[0x10] = 0x80
            user32.SetKeyboardState(stan)
            kod = kody.get(klawisz) or ord(klawisz.upper())
            przed = okno.pole.GetValue()
            user32.PostMessageW(uchwyt, 0x0100, kod, 1)
            user32.PostMessageW(uchwyt, 0x0101, kod, -0x3FFFFFFF)
            obsluz_komunikaty()
            assert okno.pole.GetValue() != przed, skrot  # przyjęty
            koniec = okno.pole.GetLastPosition()
            assert okno.pole.GetSelection() == (koniec, koniec), skrot
        assert okno.trening.ukonczone() and not okno.trening.z_bledem
        assert user32.GetClipboardSequenceNumber() == schowek
    finally:
        user32.SetKeyboardState(stare)
        okno.Destroy()
