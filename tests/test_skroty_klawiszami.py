"""Każdy skrót z menu naprawdę działa po naciśnięciu klawiszy (Konstruktor).

Test wysyła ukrytemu oknu prawdziwe komunikaty klawiatury Windows, więc
sprawdza też tłumaczenie np. "Ctrl+," na kod klawisza. Działania z menu są
przechwytywane, nic się nie otwiera i nic nie widać na ekranie.
"""

import ctypes
import sys

import pytest
import wx

import dzwieki
import logika
import okno as okno_mod

pytestmark = pytest.mark.skipif(sys.platform != "win32",
                                reason="komunikaty klawiatury Windows")

WM_KEYDOWN, WM_KEYUP = 0x0100, 0x0101
VK_SHIFT, VK_CONTROL = 0x10, 0x11
ZNAKI = {",": 0xBC, "+": 0xBB, "-": 0xBD, ".": 0xBE}


@pytest.fixture
def app():
    return wx.App.Get() or wx.App(False)


@pytest.fixture
def ramka(app, tmp_path, monkeypatch):
    monkeypatch.setattr(okno_mod, "MOWIE", False)
    monkeypatch.setattr(dzwieki, "WYCISZ", True)
    logika.ustaw_katalog_danych(tmp_path)
    okno = okno_mod.GlowneOkno()
    yield okno
    okno.timer.Stop()
    okno.Destroy()
    wx.Yield()
    logika.ustaw_katalog_danych(None)


def kod_klawisza(nazwa):
    if nazwa in ZNAKI:
        return ZNAKI[nazwa]
    if len(nazwa) > 1 and nazwa[0] == "F":
        return 0x6F + int(nazwa[1:])
    return ord(nazwa.upper())


def obsluz_komunikaty():
    """Krótka prawdziwa pętla zdarzeń; samo wx.Yield nie tłumaczy skrótów."""
    petla = wx.GUIEventLoop()
    wx.CallLater(20, petla.Exit)
    petla.Run()


def nacisnij(kontrolka, skrot):
    """Wciska skrót w kontrolce; stan Ctrl i Shift ustawia tylko dla testu."""
    czesci = skrot.split("+")
    if skrot.endswith("++"):
        czesci = skrot[:-2].split("+") + ["+"]
    user32 = ctypes.windll.user32
    stare = (ctypes.c_ubyte * 256)()
    user32.GetKeyboardState(stare)
    # Od zera, bo Alt trzymany akurat na prawdziwej klawiaturze psuł test.
    nowe = (ctypes.c_ubyte * 256)()
    nowe[VK_CONTROL] = 0x80 if "Ctrl" in czesci else 0
    nowe[VK_SHIFT] = 0x80 if "Shift" in czesci else 0
    kod = kod_klawisza(czesci[-1])
    uchwyt = ctypes.c_void_p(kontrolka.GetHandle())
    try:
        user32.SetKeyboardState(nowe)
        user32.PostMessageW(uchwyt, WM_KEYDOWN, kod, 1)
        user32.PostMessageW(uchwyt, WM_KEYUP, kod, -0x3FFFFFFF)
        obsluz_komunikaty()
    finally:
        user32.SetKeyboardState(stare)


def test_kazdy_skrot_z_menu_uruchamia_swoja_pozycje(ramka):
    skroty = {}
    for menu, _ in ramka.GetMenuBar().GetMenus():
        for pozycja in menu.GetMenuItems():
            # Windows nie powtarza wyboru już zaznaczonej pozycji z grupy
            # (np. motyw w menu Widok), więc jej skrót słusznie nic nie wysyła.
            if pozycja.GetKind() == wx.ITEM_RADIO and pozycja.IsChecked():
                continue
            if "\t" in pozycja.GetItemLabel():
                skroty[pozycja.GetItemLabel().split("\t")[1]] = pozycja.GetId()
    assert skroty
    wywolane = []
    # Ostatnio dodana obsługa ma pierwszeństwo i nie puszcza zdarzenia dalej.
    ramka.Bind(wx.EVT_MENU, lambda e: wywolane.append(e.GetId()))
    zle = {}
    for skrot, numer in skroty.items():
        wywolane.clear()
        nacisnij(ramka.wejscie, skrot)
        if wywolane != [numer]:
            zle[skrot] = list(wywolane)
    assert zle == {}


def test_sam_klawisz_bez_ctrl_nic_nie_uruchamia(ramka):
    wywolane = []
    ramka.Bind(wx.EVT_MENU, lambda e: wywolane.append(e.GetId()))
    nacisnij(ramka.wejscie, "N")
    assert wywolane == []
