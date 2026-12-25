"""Nazwy kontrolek takie, jakie Windows podaje czytnikowi ekranu (Konstruktor).

SetName w wxPython nie zmienia nazwy widzianej przez NVDA, więc te testy
pytają o nią wprost Windows (MSAA, funkcja AccessibleObjectFromWindow).
Okna nie są pokazywane. Nie zastępuje to sprawdzenia z prawdziwym NVDA.
"""

import ctypes
import sys
from ctypes import wintypes

import pytest
import wx

import dyktando_okno
import gra_klawisze_okno
import dzwieki
import klawiatura_okno
import logika
import moje_lekcje_okno
import numeryczna_okno
import okno as okno_mod
import pierwsze_kroki_okno
import po_kawalku_okno
import skroty_trening_okno
import spis_lekcji_okno
import plan_nauki
import plan_okno
import pomoc_okno
import raport_okno
import tekst_z_pliku_okno
import teksty_z_plikow
import ustawienia_okno

pytestmark = pytest.mark.skipif(sys.platform != "win32",
                                reason="MSAA jest tylko w Windows")


class _GUID(ctypes.Structure):
    _fields_ = [("a", wintypes.DWORD), ("b", wintypes.WORD),
                ("c", wintypes.WORD), ("d", ctypes.c_ubyte * 8)]


class _WARIANT(ctypes.Structure):
    _fields_ = [("vt", wintypes.USHORT), ("r1", wintypes.WORD),
                ("r2", wintypes.WORD), ("r3", wintypes.WORD),
                ("wartosc", ctypes.c_longlong), ("reszta", ctypes.c_void_p)]


_IID_IACCESSIBLE = _GUID(0x618736E0, 0x3C3D, 0x11CF, (ctypes.c_ubyte * 8)(
    0x81, 0x0C, 0x00, 0xAA, 0x00, 0x38, 0x9B, 0x71))
_OBJID_CLIENT = 0xFFFFFFFC


def nazwa_dla_czytnika(kontrolka):
    """accName kontrolki; pusty napis, gdy Windows nie zna nazwy."""
    obiekt = ctypes.c_void_p()
    wynik = ctypes.oledll.oleacc.AccessibleObjectFromWindow(
        wintypes.HWND(kontrolka.GetHandle()), wintypes.DWORD(_OBJID_CLIENT),
        ctypes.byref(_IID_IACCESSIBLE), ctypes.byref(obiekt))
    assert wynik == 0
    tablica = ctypes.cast(
        obiekt, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    # Miejsce 10 w tablicy metod IAccessible to get_accName, 2 to Release.
    get_acc_name = ctypes.WINFUNCTYPE(
        ctypes.c_long, ctypes.c_void_p, _WARIANT,
        ctypes.POINTER(ctypes.c_void_p))(tablica[10])
    zwolnij = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(tablica[2])
    sam = _WARIANT(vt=3)  # VT_I4, CHILDID_SELF
    napis = ctypes.c_void_p()
    try:
        get_acc_name(obiekt, sam, ctypes.byref(napis))
        if not napis.value:
            return ""
        tekst = ctypes.wstring_at(napis.value)
        ctypes.windll.oleaut32.SysFreeString(napis)
        return tekst
    finally:
        zwolnij(obiekt)


@pytest.fixture
def app():
    return wx.App.Get() or wx.App(False)


@pytest.fixture
def glowne(app, tmp_path, monkeypatch):
    monkeypatch.setattr(okno_mod, "MOWIE", False)
    monkeypatch.setattr(dzwieki, "WYCISZ", True)
    logika.ustaw_katalog_danych(tmp_path)
    ramka = okno_mod.GlowneOkno()
    yield ramka
    ramka.timer.Stop()
    ramka.Destroy()
    wx.Yield()
    logika.ustaw_katalog_danych(None)


def pola_i_listy(rodzic):
    for dziecko in rodzic.GetChildren():
        if isinstance(dziecko, (wx.TextCtrl, wx.Choice, wx.ListBox)):
            yield dziecko
        yield from pola_i_listy(dziecko)


def _milcz(*args, **kwargs):
    pass


@pytest.mark.parametrize("utworz, oczekiwane", [
    (lambda: dyktando_okno.OknoDyktanda(None, _milcz, lambda: [], _milcz),
     ["Poziom:", "Twój tekst:", "Komunikat:"]),
    (lambda: klawiatura_okno.OknoKlawiatury(None, _milcz),
     ["Pole ćwiczenia:", "Zakres gry:", "Komunikat:"]),
    (lambda: pomoc_okno.OknoPomocy(None), ["Pomoc:"]),
    (lambda: raport_okno.OknoRaportu(None, []), ["Raport:"]),
    (lambda: moje_lekcje_okno.OknoMoichLekcji(None, _milcz, "brak.txt"),
     ["Moje lekcje:", "Nazwa lekcji:", "Tekst do przepisania:",
      "Komunikat:"]),
    (lambda: plan_okno.OknoPlanu(
        None, plan_nauki.plan([], [("A", "aaa")]), ""),
     ["Plan na dziś:", "Twoje postępy:"]),
    (lambda: tekst_z_pliku_okno.OknoFragmentow(None, teksty_z_plikow.Sesja(
        "a.txt", ["Ala ma kota."], teksty_z_plikow.Zakladki("nie_ma"))),
     ["Fragmenty do przepisania:"]),
    (lambda: pierwsze_kroki_okno.OknoPierwszychKrokow(None, _milcz),
     ["Pole ćwiczenia:", "Komunikat:"]),
    (lambda: po_kawalku_okno.OknoPoKawalku(None, "kot", _milcz),
     ["Pisz tutaj:", "Komunikat:"]),
    (lambda: skroty_trening_okno.OknoTreninguSkrotow(None, _milcz),
     ["Zestaw:", "Zadanie:", "Komunikat:"]),
    (lambda: numeryczna_okno.OknoKlawiaturyNumerycznej(None, _milcz),
     ["Etap:", "Wpisz:", "Komunikat:"]),
    (lambda: gra_klawisze_okno.OknoGry(None, _milcz),
     ["Pole ćwiczenia:", "Zestaw:", "Komunikat:"]),
    (lambda: spis_lekcji_okno.OknoSpisuLekcji(None, _milcz, [], [("A", "aaa")]),
     ["Szukaj:", "Poziom:", "Temat:", "Lekcje:"]),
    (lambda: ustawienia_okno.UstawieniaOkno(None),
     ["Co mówić podczas pisania:", "Głos, gdy NVDA nie działa:",
      "Tempo mowy, gdy NVDA nie działa:", "Kolory:", "Wielkość czcionki:",
      "Cel na dzień:"]),
], ids=["dyktando", "klawiatura", "pomoc", "raport", "moje_lekcje", "plan",
        "z_pliku", "kroki", "po_slowie",
        "skroty", "numeryczna", "zlap_klawisz", "spis_lekcji", "ustawienia"])
def test_nowe_okna_maja_nazwy_pol(app, tmp_path, utworz, oczekiwane):
    logika.ustaw_katalog_danych(tmp_path)
    dialog = utworz()
    try:
        assert [nazwa_dla_czytnika(k) for k in pola_i_listy(dialog)] \
            == oczekiwane
    finally:
        dialog.Destroy()
        wx.Yield()
        logika.ustaw_katalog_danych(None)


def test_pole_pisania_i_komunikat_maja_nazwy(glowne):
    assert nazwa_dla_czytnika(glowne.wejscie) == "Twój tekst:"
    assert nazwa_dla_czytnika(glowne.komunikat_pole) == "Komunikat:"


@pytest.mark.parametrize("pole, nazwa", [
    ("wybor", "Lekcja:"), ("wzor", "Tekst do wpisania:")])
def test_p1_lista_i_wzorzec_maja_nazwy(glowne, pole, nazwa):
    kontrolka = getattr(glowne, pole)
    poprzednik = kontrolka.GetPrevSibling()
    assert isinstance(poprzednik, wx.StaticText)
    assert poprzednik.GetLabel() == nazwa
    assert nazwa_dla_czytnika(kontrolka) == nazwa
