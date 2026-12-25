"""Testy wyglądu wpiętego do głównego okna (zadanie W1 z KOLEJKA-ARCHITEKTA.md).

Pomijają się same, dopóki w okno.py nie ma metody zastosuj_wyglad.
"""

import json
import re

import pytest
import wx

import dzwieki
import logika
import motyw
import okno as okno_mod

pytestmark = pytest.mark.skipif(
    not hasattr(okno_mod.GlowneOkno, "zastosuj_wyglad"),
    reason="wygląd nie jest jeszcze wpięty do okno.py (zadanie W1)")


@pytest.fixture(scope="module")
def app():
    aplikacja = wx.App.Get() or wx.App(False)
    yield aplikacja


@pytest.fixture
def otworz(app, tmp_path, monkeypatch):
    """Zwraca funkcję otwierającą okno z podanymi ustawieniami na dysku."""
    monkeypatch.setattr(okno_mod, "MOWIE", False)
    monkeypatch.setattr(dzwieki, "WYCISZ", True)
    monkeypatch.setattr(motyw, "kontrast_windows", lambda: False)
    logika.ustaw_katalog_danych(tmp_path)
    okna = []

    def _otworz(**ustawienia):
        if ustawienia:
            with open(logika.sciezka_ustawien(), "w", encoding="utf-8") as plik:
                json.dump(ustawienia, plik)
        okna.append(okno_mod.GlowneOkno())
        return okna[-1]

    yield _otworz
    for ramka in okna:
        ramka.Destroy()
    wx.Yield()
    logika.ustaw_katalog_danych(None)


def menu(okno, numer):
    zdarzenie = wx.CommandEvent(wx.EVT_MENU.evtType[0], numer)
    okno.GetEventHandler().ProcessEvent(zdarzenie)


def zapisane():
    with open(logika.sciezka_ustawien(), encoding="utf-8") as plik:
        return json.load(plik)


def punkty(okno):
    return okno.wejscie.GetFont().GetFractionalPointSize()


def test_okno_startuje_z_zapisanym_wygladem(otworz):
    zwykle = punkty(otworz())
    okno = otworz(motyw="zolty", skala=200)
    assert okno.wejscie.GetForegroundColour().Get()[:3] == motyw.ZOLTY
    assert punkty(okno) == pytest.approx(2 * zwykle, abs=0.6)
    assert okno.GetMenuBar().IsChecked(okno_mod.ID_MOTYWY + 3)


def test_zle_ustawienia_wygladu_nie_psuja_startu(otworz):
    okno = otworz(motyw="tęczowy", skala="duża")
    assert okno.GetMenuBar().IsChecked(okno_mod.ID_MOTYWY)


def test_menu_zmienia_czcionke_i_zapisuje(otworz):
    okno = otworz()
    zwykle = punkty(okno)
    menu(okno, okno_mod.ID_WIEKSZE)
    assert zapisane()["skala"] == 125
    assert punkty(okno) > zwykle
    assert "125 procent" in okno.komunikat_pole.GetValue()
    menu(okno, okno_mod.ID_MNIEJSZE)
    menu(okno, okno_mod.ID_MNIEJSZE)
    assert zapisane()["skala"] == 100
    for _ in range(10):
        menu(okno, okno_mod.ID_WIEKSZE)
    assert zapisane()["skala"] == 300
    menu(okno, okno_mod.ID_NORMALNE)
    assert zapisane()["skala"] == 100
    assert punkty(okno) == pytest.approx(zwykle, abs=0.1)


@pytest.mark.parametrize("numer", range(len(motyw.NAZWY)))
def test_menu_zmienia_motyw_i_zapisuje(otworz, numer):
    okno = otworz()
    menu(okno, okno_mod.ID_MOTYWY + numer)
    klucz, nazwa = motyw.NAZWY[numer]
    assert zapisane()["motyw"] == klucz
    assert nazwa in okno.komunikat_pole.GetValue()
    assert okno.GetMenuBar().IsChecked(okno_mod.ID_MOTYWY + numer)


def test_wyglad_przezywa_zmiane_lekcji_i_opcji(otworz):
    okno = otworz()
    menu(okno, okno_mod.ID_MOTYWY + 2)
    menu(okno, okno_mod.ID_WIEKSZE)
    menu(okno, okno_mod.ID_NASTEPNA)
    okno.zmien_ignoruj()
    dane = zapisane()
    assert (dane["motyw"], dane["skala"]) == ("ciemny", 125)


def test_zmiana_wygladu_nie_przerywa_pisania(otworz):
    okno = otworz()
    poczatek = okno.aktualny_wzor[:4]
    okno.wejscie.SetValue(poczatek)
    start = okno.cwiczenie.start
    menu(okno, okno_mod.ID_WIEKSZE)
    menu(okno, okno_mod.ID_MOTYWY + 3)
    assert okno.wejscie.GetValue() == poczatek
    assert okno.cwiczenie.start == start


def test_podglad_idzie_za_pisaniem(otworz):
    okno = otworz()
    wzorzec = okno.aktualny_wzor
    assert (okno.podglad.wzorzec, okno.podglad.pozycja) == (wzorzec, 0)
    okno.wejscie.SetValue(wzorzec[:3])
    assert (okno.podglad.pozycja, okno.podglad.blad) == (3, False)
    okno.wejscie.SetValue(wzorzec[:3] + "#")
    assert (okno.podglad.pozycja, okno.podglad.blad) == (3, True)
    menu(okno, okno_mod.ID_NASTEPNA)
    assert okno.podglad.wzorzec == okno.aktualny_wzor
    assert okno.podglad.pozycja == 0


def test_podglad_nie_zdradza_dyktanda(otworz):
    okno = otworz()
    okno.start_dyktando()
    assert okno.podglad.ukryty is True
    menu(okno, okno_mod.ID_POWTORZ)
    assert okno.podglad.ukryty is False


@pytest.mark.parametrize("skala", motyw.SKALE)
def test_nic_nie_wystaje_w_poziomie(otworz, skala):
    okno = otworz(skala=skala)
    okno.wejscie.SetValue(okno.aktualny_wzor[:7])
    okno.SendSizeEvent()
    panel = okno.wybor.GetParent()
    szerokosc = panel.GetClientSize().width
    for kontrolka in panel.GetChildren():
        assert kontrolka.GetRect().GetRight() < szerokosc, kontrolka.GetLabel()


def test_etykieta_pola_zostaje_tuz_przed_polem(otworz):
    """NVDA bierze nazwę pola z etykiety utworzonej bezpośrednio przed nim."""
    okno = otworz()
    dzieci = list(okno.wejscie.GetParent().GetChildren())
    przed = dzieci[dzieci.index(okno.wejscie) - 1]
    assert isinstance(przed, wx.StaticText)
    assert przed.GetLabel().startswith("Twój tekst")


def test_skroty_w_menu_sie_nie_powtarzaja(otworz):
    pasek = otworz().GetMenuBar()
    skroty = []
    for lista, _ in pasek.GetMenus():
        for pozycja in lista.GetMenuItems():
            znaleziony = re.search(r"\t(.+)$", pozycja.GetItemLabel())
            if znaleziony:
                skroty.append(znaleziony.group(1).lower())
    assert len(skroty) == len(set(skroty)), skroty
