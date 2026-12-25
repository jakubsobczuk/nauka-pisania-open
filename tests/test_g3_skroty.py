"""G3: skróty z PODRECZNIK.md zgadzają się z kodem i odwrotnie.

1. W menu.MENU żadnych dwóch pozycji nie dzieli tego samego skrótu.
2. Akceleratory okien dialogowych (F2/F3 w dyktandzie, Ctrl+S w moich
   lekcjach) REALLY działają po wysłaniu prawdziwych komunikatów
   klawiatury Windows i są opisane w podręczniku.
3. Każda litera Alt+ wspominana w PODRECZNIK.md ma w kodzie prawdziwy
   przycisk z takim mnemonikiem &. Alt+Tab i Alt+F4 są wyłączone —
   programu ich nie ćwiczy (PODRECZNIK, sekcja „Skróty systemowe”).
"""

import ctypes
import re
import sys
from pathlib import Path

import pytest
import wx

import dzwieki
import logika

pytestmark = pytest.mark.skipif(sys.platform != "win32",
                                reason="komunikaty klawiatury Windows")

KATALOG = Path(__file__).resolve().parents[1]

WM_KEYDOWN, WM_KEYUP = 0x0100, 0x0101
VK_SHIFT, VK_CONTROL = 0x10, 0x11
ZNAKI = {",": 0xBC, "+": 0xBB, "-": 0xBD, ".": 0xBE}


@pytest.fixture
def app():
    return wx.App.Get() or wx.App(False)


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


# --- 1. menu -----------------------------------------------------------------


def test_menu_nie_powtarza_skrotow():
    import menu

    skroty = []
    for _nazwa, pozycje in menu.MENU:
        for pozycja in pozycje:
            if pozycja is None:
                continue
            _numer, napis, _metoda = pozycja
            assert "\t" in napis, "pozycja bez skrótu: {}".format(napis)
            skroty.append(napis.split("\t")[1])
    assert len(skroty) > 30
    duplikaty = {skr for skr in skroty if skroty.count(skr) > 1}
    assert duplikaty == set()


# --- 2. akceleratory okien dialogowych ------------------------------------------


class _FaszyweDyktando:
    """Podróbka dyktanda: tylko powtorz/literuj, żeby zauważyć akceleratory."""

    skonczone = False

    def powtorz(self):
        return "POWTORZ"

    def literuj(self):
        return "LITERUJ"


def test_f2_i_f3_w_dyktandzie(app, tmp_path, monkeypatch):
    import dyktando_okno

    monkeypatch.setattr(dzwieki, "WYCISZ", True)
    logika.ustaw_katalog_danych(tmp_path)
    mowa = []
    okno = dyktando_okno.OknoDyktanda(None, mowa.append, lambda: [],
                                       lambda wpis: None)
    try:
        okno.dyktando = _FaszyweDyktando()
        mowa.clear()
        nacisnij(okno, "F2")
        assert mowa == ["POWTORZ"]
        mowa.clear()
        nacisnij(okno, "F3")
        assert mowa == ["LITERUJ"]
    finally:
        okno.Destroy()
        wx.Yield()
        logika.ustaw_katalog_danych(None)


def test_ctrl_s_w_moich_lekcje_zapiszuje(app, tmp_path, monkeypatch):
    import moje_lekcje_okno

    monkeypatch.setattr(dzwieki, "WYCISZ", True)
    logika.ustaw_katalog_danych(tmp_path)
    mowa = []
    sciezka = tmp_path / "moje.txt"
    okno = moje_lekcje_okno.OknoMoichLekcji(None, mowa.append, str(sciezka))
    try:
        okno.nazwa.SetValue("testowa")
        okno.tekst.SetValue("ala ma kota")
        nacisnij(okno, "Ctrl+S")
        assert sciezka.exists()
        assert mowa and "Zapisano" in mowa[0]
    finally:
        okno.Destroy()
        wx.Yield()
        logika.ustaw_katalog_danych(None)


def test_skróty_okien_dialogowych_sa_w_podreczniku():
    tresc = (KATALOG / "PODRECZNIK.md").read_text(encoding="utf-8")
    assert "F2 powtarza, F3 literuje" in tresc
    assert "Ctrl+S, żeby zapisać" in tresc


# --- 3. wzmianki Alt+ w podręczniku ----------------------------------------------


def test_kazdy_wspomniany_alt_ma_mnemonicz_w_kodzie():
    tresc = (KATALOG / "PODRECZNIK.md").read_text(encoding="utf-8")
    litery = set(re.findall(r"Alt\+([A-Za-z0-9]+)", tresc))
    # Alt+Tab i Alt+F4 są świadomie niewyćwiczone, to skróty systemowe.
    litery -= {"Tab", "F4"}
    assert litery, "podręcznik w ogóle nie wspomina skrótów Alt+"
    assert all(len(litera) == 1 for litera in litery)
    zrodla = [p for p in (KATALOG / "src").glob("*.py")
               if not p.name.startswith("test_")]
    assert zrodla
    # Mnemoniki nie rozróżniają wielkości: &grę obsługuje Alt+G.
    dla_kazdej = {litera: any(("&" + litera).casefold()
                               in p.read_text(encoding="utf-8").casefold()
                               for p in zrodla)
                  for litera in litery}
    brakujace = [litera for litera, jest in dla_kazdej.items() if not jest]
    assert brakujace == []
