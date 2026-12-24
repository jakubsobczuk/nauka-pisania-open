"""Testy listy menu. Okno nie jest pokazywane."""

import pytest
import wx

import menu
import motyw


def pozycje():
    return [p for _, lista in menu.MENU for p in lista if p]


def test_numery_i_skroty_nie_powtarzaja_sie():
    numery = [numer for numer, _, _ in pozycje()]
    skroty = [napis.partition("\t")[2] for _, napis, _ in pozycje()]
    assert len(set(numery)) == len(numery)
    assert len(set(skroty)) == len(skroty)
    assert all(skroty)


def test_numery_poza_zakresem_wx():
    for numer, _, metoda in pozycje():
        assert numer == wx.ID_EXIT or not 4999 <= numer <= 6000, metoda


def test_kazdy_numer_jest_w_menu():
    numery = {numer for numer, _, _ in pozycje()}
    assert {getattr(menu, nazwa) for nazwa in menu.__all__} <= numery


def test_klawisze_dostepu_paska_sa_rozne():
    litery = [tytul[tytul.index("&") + 1].lower() for tytul, _ in menu.MENU]
    assert len(set(litery)) == len(litery)


def test_menu_da_sie_przejsc_strzalka():
    # Czytnik czyta pozycje po kolei, więc długie menu jest męczące.
    for tytul, lista in menu.MENU:
        assert len([p for p in lista if p]) <= 12, tytul


@pytest.fixture
def ramka():
    app = wx.App.Get() or wx.App()

    class Ramka(wx.Frame):
        wywolane = []

        def __getattr__(self, nazwa):
            if nazwa not in {metoda for _, _, metoda in pozycje()}:
                raise AttributeError(nazwa)
            return lambda event: self.wywolane.append((event.GetId(), nazwa))

    okno = Ramka(None)
    yield okno
    okno.Destroy()
    app.ProcessPendingEvents()


def test_kazda_pozycja_wola_swoja_metode(ramka):
    menu.zbuduj(ramka)
    for numer, _, metoda in pozycje():
        ramka.wywolane.clear()
        ramka.ProcessEvent(wx.CommandEvent(wx.EVT_MENU.typeId, numer))
        assert ramka.wywolane == [(numer, metoda)]


def test_motywy_sa_grupa_wyboru(ramka):
    menu.zbuduj(ramka)
    pasek = ramka.GetMenuBar()
    for i in range(len(motyw.NAZWY)):
        assert pasek.FindItemById(menu.ID_MOTYWY + i).GetKind() == wx.ITEM_RADIO
    pasek.Check(menu.ID_MOTYWY + 1, True)
    assert not pasek.IsChecked(menu.ID_MOTYWY)


def test_pozycja_bez_metody_jest_pomijana():
    app = wx.App.Get() or wx.App()

    class Male(wx.Frame):
        def nastepna_lekcja(self, event):
            pass

        def zakoncz(self, event):
            pass

    okno = Male(None)
    try:
        menu.zbuduj(okno)
        pasek = okno.GetMenuBar()
        assert pasek.GetMenuCount() == 1  # puste menu się nie pokazują
        pozycje_okna = pasek.GetMenu(0).GetMenuItems()
        assert [p.IsSeparator() for p in pozycje_okna] == [False, True, False]
    finally:
        okno.Destroy()
        app.ProcessPendingEvents()


def test_okno_programu_bierze_numery_z_menu():
    """Po P32 okno bierze menu stąd."""
    import okno as okno_mod
    if getattr(okno_mod, "menu", None) is not menu:
        pytest.skip("okno.py nie używa jeszcze menu.py (zadanie P32)")
    for nazwa in menu.__all__:
        assert getattr(okno_mod, nazwa) == getattr(menu, nazwa)


def test_kazda_pozycja_menu_ma_metode_w_programie():
    """Po P20 wszystkie funkcje są gotowe, więc żadnej nie może brakować."""
    import okno as okno_mod
    if not hasattr(okno_mod, "OknaDodatkowe"):
        pytest.skip("menu jest pełne dopiero po P20")
    for _, _, metoda in pozycje():
        assert callable(getattr(okno_mod.GlowneOkno, metoda)), metoda
