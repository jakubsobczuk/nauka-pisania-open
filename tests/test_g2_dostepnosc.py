"""G2: dostępność wszystkich okien programu dla czytnika ekranu.

Każde okno programu: tytuł niepusty, każdy kontrolkowalny element ma
niepustą nazwę widoczną dla NVDA (pytanie do Windows, MSAA), a pierwszy
focus trafia na kontrolkę, nie w próżnię. Okna są pokazane i niszczon,
żeby nie wyczerpać limitu uchwytów Windows w jednym procesie.
"""

import sys

import pytest
import wx
import wx.adv

import dzwieki
import lekcje
import logika
import plan_nauki
import teksty_z_plikow

import dyktando_okno
import gra_klawisze_okno
import klawiatura_okno
import moje_lekcje_okno
import numeryczna_okno
import okno as okno_mod
import pierwsze_kroki_okno
import po_kawalku_okno
import skroty_trening_okno
import plan_okno
import pomoc_okno
import raport_okno
import spis_lekcji_okno
import ustawienia_okno
import tekst_z_pliku_okno

from test_nazwy_czytnika import nazwa_dla_czytnika

pytestmark = pytest.mark.skipif(sys.platform != "win32",
                                reason="MSAA jest tylko w Windows")

# Kontrolki, na które wchodzi focus z klawiatury (Tab).
KONTROLKOWANE = (wx.Button, wx.CheckBox, wx.RadioButton, wx.TextCtrl,
                 wx.Choice, wx.ListBox, wx.Slider, wx.SpinCtrl,
                 wx.adv.DatePickerCtrl)


def _milcz(*args, **kwargs):
    pass


def kontrolkowane(okno):
    """Wszystkie kontrolki przyjmujące focus, w kolejności tabulacji."""
    wynik = []

    def zbierz(rodzic):
        for dziecko in rodzic.GetChildren():
            if isinstance(dziecko, KONTROLKOWANE):
                wynik.append(dziecko)
            zbierz(dziecko)

    zbierz(okno)
    return wynik


def historia_fabryka():
    return [
        {"data": "2026-12-20T10:00:0{}".format(i), "lekcja": nazwa,
         "celnosc": 98.0, "znaki_na_minute": 100.0, "znaki": 40,
         "czas_s": 20, "tryb": "lekcja"}
        for i, (nazwa, _tekst) in enumerate(lekcje.LEKCJE[:3])
    ]


@pytest.fixture
def app():
    return wx.App.Get() or wx.App(False)


@pytest.fixture
def katalog(tmp_path, monkeypatch):
    monkeypatch.setattr(okno_mod, "MOWIE", False)
    monkeypatch.setattr(dzwieki, "WYCISZ", True)
    logika.ustaw_katalog_danych(tmp_path)
    yield tmp_path
    logika.ustaw_katalog_danych(None)


FABRYKI = [
    ("glowne", lambda: okno_mod.GlowneOkno()),
    ("ustawienia", lambda: ustawienia_okno.UstawieniaOkno(None)),
    ("dyktando",
     lambda: dyktando_okno.OknoDyktanda(None, _milcz, lambda: [], _milcz)),
    ("klawiatura", lambda: klawiatura_okno.OknoKlawiatury(None, _milcz)),
    ("pomoc", lambda: pomoc_okno.OknoPomocy(None)),
    ("raport", lambda: raport_okno.OknoRaportu(None, [])),
    ("moje_lekcje",
     lambda: moje_lekcje_okno.OknoMoichLekcji(None, _milcz, "brak.txt")),
    ("plan", lambda: plan_okno.OknoPlanu(
        None, plan_nauki.plan([], [("A", "aaa")]), "")),
    ("z_pliku", lambda: tekst_z_pliku_okno.OknoFragmentow(
        None, teksty_z_plikow.Sesja(
            "a.txt", ["Ala ma kota."], teksty_z_plikow.Zakladki("nie_ma")))),
    ("kroki", lambda: pierwsze_kroki_okno.OknoPierwszychKrokow(None, _milcz)),
    ("po_kawalku", lambda: po_kawalku_okno.OknoPoKawalku(None, "kot", _milcz)),
    ("skroty",
     lambda: skroty_trening_okno.OknoTreninguSkrotow(None, _milcz)),
    ("numeryczna",
     lambda: numeryczna_okno.OknoKlawiaturyNumerycznej(None, _milcz)),
    ("zlap_klawisz", lambda: gra_klawisze_okno.OknoGry(None, _milcz)),
    ("spis_lekcji",
     lambda: spis_lekcji_okno.OknoSpisuLekcji(
         None, _milcz, historia_fabryka(), lekcje.LEKCJE)),
]


@pytest.mark.parametrize("nazwa_okna, fabryka", FABRYKI,
                         ids=[n for n, _ in FABRYKI])
def test_okno_jest_dostepne(nazwa_okna, fabryka, app, katalog):
    okno = fabryka()
    try:
        okno.Show()
        for _ in range(20):
            wx.SafeYield()
        # 1. Tytuł okna musi być niepusty (NVDA czyta go przy wejściu).
        assert okno.GetTitle(), nazwa_okna + ": pusty tytuł okna"
        # 2. Pierwszy focus trafia na kontrolkę, nie w próżnię.
        focus = okno.FindFocus()
        assert isinstance(focus, KONTROLKOWANE), (
            "%s: pierwszy focus to %r, a powinien być kontrolką"
            % (nazwa_okna, focus))
        assert focus.IsEnabled(), nazwa_okna + ": focus na wyłączonej kontrolce"
        # 3. Każda kontrolkowana kontrolka ma niepustą nazwę dla NVDA.
        kontrolki = kontrolkowane(okno)
        assert kontrolki, nazwa_okna + ": brak kontrolkowalnych elementów"
        bez_nazwy = [type(k).__name__ for k in kontrolki
                     if not nazwa_dla_czytnika(k).strip()]
        assert not bez_nazwy, (
            "%s: kontrolki bez nazwy dla czytnika: %s"
            % (nazwa_okna, ", ".join(bez_nazwy)))
    finally:
        if isinstance(okno, okno_mod.GlowneOkno):
            okno.timer.Stop()
        okno.Destroy()
        for _ in range(5):
            wx.SafeYield()