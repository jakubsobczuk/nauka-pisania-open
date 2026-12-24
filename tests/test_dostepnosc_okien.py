"""K6: nazwy pól w oknach Konstruktora i mieszczenie się przy skali 300.

Windows bierze nazwę pola tekstowego i listy wyboru z etykiety (StaticText)
utworzonej tuż przed nimi, i tę nazwę czyta NVDA. Okna nie są pokazywane.
"""

import pytest
import wx

import dyktando_okno
import gra_klawisze_okno
import klawiatura_okno
import moje_lekcje_okno
import numeryczna_okno
import motyw
import pierwsze_kroki_okno
import po_kawalku_okno
import skroty_trening_okno
import plan_nauki
import plan_okno
import pomoc_okno
import raport_okno
import tekst_z_pliku_okno
import teksty_z_plikow


@pytest.fixture
def ramka(monkeypatch):
    app = wx.App.Get() or wx.App()
    monkeypatch.setattr(motyw, "kontrast_windows", lambda: False)
    okno = wx.Frame(None)
    yield okno
    okno.Destroy()
    app.ProcessPendingEvents()


def raport(ramka, wyglad):
    return raport_okno.OknoRaportu(ramka, [], wyglad=wyglad)


def klawiatura(ramka, wyglad):
    return klawiatura_okno.OknoKlawiatury(ramka, lambda t: None,
                                          wyglad=wyglad)


def dyktando(ramka, wyglad):
    return dyktando_okno.OknoDyktanda(
        ramka, lambda t: None, lambda: [], lambda w: None, wyglad=wyglad)


def pomoc(ramka, wyglad):
    return pomoc_okno.OknoPomocy(ramka, wyglad=wyglad)


def moje_lekcje(ramka, wyglad):
    return moje_lekcje_okno.OknoMoichLekcji(
        ramka, lambda t: None, "nie_ma_takiego_pliku.txt", wyglad=wyglad)


def plan(ramka, wyglad):
    return plan_okno.OknoPlanu(
        ramka, plan_nauki.plan([], [("Rząd podstawowy", "asdf")]),
        plan_nauki.opis_postepu([], []), wyglad=wyglad)


def z_pliku(ramka, wyglad):
    sesja = teksty_z_plikow.Sesja("ksiazka.txt", ["Ala ma kota."] * 3,
                                  teksty_z_plikow.Zakladki("nie_ma_takiego"))
    return tekst_z_pliku_okno.OknoFragmentow(ramka, sesja, wyglad=wyglad)


def kroki(ramka, wyglad):
    return pierwsze_kroki_okno.OknoPierwszychKrokow(ramka, lambda t: None,
                                                   wyglad=wyglad)


def skroty(ramka, wyglad):
    return skroty_trening_okno.OknoTreninguSkrotow(ramka, lambda t: None,
                                                   wyglad=wyglad)


def numeryczna(ramka, wyglad):
    return numeryczna_okno.OknoKlawiaturyNumerycznej(ramka, lambda t: None,
                                                    wyglad=wyglad)


def zlap_klawisz(ramka, wyglad):
    return gra_klawisze_okno.OknoGry(ramka, lambda t: None, wyglad=wyglad)


def po_slowie(ramka, wyglad):
    return po_kawalku_okno.OknoPoKawalku(ramka, "kot las", lambda t: None,
                                         wyglad=wyglad)


OKNA = [po_slowie, raport, klawiatura, dyktando, pomoc, moje_lekcje, plan, z_pliku,
        kroki, skroty, numeryczna, zlap_klawisz]


def wszystkie(rodzic):
    """Kontrolki okna razem z tymi w panelach."""
    for dziecko in rodzic.GetChildren():
        yield dziecko
        if isinstance(dziecko, wx.Panel):
            yield from wszystkie(dziecko)


class Ekran:
    """Udawany ekran 1280 x 672."""

    def __init__(self, *a):
        pass

    @staticmethod
    def GetFromWindow(okno):
        return 0

    def GetClientArea(self):
        return wx.Rect(0, 0, 1280, 672)


@pytest.mark.parametrize("skala", [100, 300])
def test_moje_lekcje_pola_widac_i_reszta_sie_przewija(ramka, monkeypatch,
                                                      skala):
    monkeypatch.setattr(wx, "Display", Ekran)
    okno = moje_lekcje(ramka, ("ciemny", skala))
    try:
        assert okno.GetSize().height <= 672
        for pole in (okno.lista, okno.tekst):
            assert pole.GetSize().height >= 2 * pole.GetCharHeight()
        # Wszystko da się zobaczyć: mieści się albo panel to przewija.
        panel = okno.panel
        dol = max(d.GetRect().bottom for d in panel.GetChildren())
        assert dol < panel.GetVirtualSize().height
        for przycisk in (okno.zapisz_btn, okno.zamknij_btn):
            assert przycisk.GetSize().height >= przycisk.GetBestSize().height
        # Fokus na ostatnim przycisku przewija go na ekran.
        panel.ScrollChildIntoView(okno.zamknij_btn)
        assert okno.zamknij_btn.GetRect().bottom <= panel.GetClientSize().height
    finally:
        okno.Destroy()


@pytest.mark.parametrize("wyglad", [None, ("zolty", 300)])
@pytest.mark.parametrize("buduj", OKNA)
def test_kazde_pole_i_lista_ma_etykiete(ramka, buduj, wyglad):
    okno = buduj(ramka, wyglad)
    try:
        pola = [d for d in wszystkie(okno)
                if isinstance(d, (wx.TextCtrl, wx.Choice, wx.ListBox))]
        assert pola, "okno bez pól, test niczego by nie sprawdził"
        for pole in pola:
            etykieta = pole.GetPrevSibling()
            assert isinstance(etykieta, wx.StaticText), pole
            assert etykieta.GetLabel().strip(), pole
    finally:
        okno.Destroy()


@pytest.mark.parametrize("buduj", OKNA)
def test_przy_skali_300_nic_nie_wystaje_w_bok(ramka, buduj):
    okno = buduj(ramka, ("zolty", 300))
    try:
        for dziecko in wszystkie(okno):
            # Prostokąt jest liczony względem rodzica (okna albo panelu).
            prostokat = dziecko.GetRect()
            szerokosc = dziecko.GetParent().GetClientSize().width
            assert prostokat.left >= 0, dziecko.GetLabel()
            assert prostokat.right < szerokosc, dziecko.GetLabel()
    finally:
        okno.Destroy()


@pytest.mark.parametrize("skala", [200, 300])
@pytest.mark.parametrize("buduj", OKNA)
def test_na_malym_ekranie_wszystko_da_sie_zobaczyc(ramka, monkeypatch, buduj,
                                                   skala):
    """Słabowidzący na ekranie 1280 x 672: nic nie ginie pod dolną krawędzią."""
    monkeypatch.setattr(wx, "Display", Ekran)
    okno = buduj(ramka, ("zolty", skala))
    try:
        assert okno.GetSize().height <= 672, "okno wyższe niż ekran"
        for dziecko in wszystkie(okno):
            if not dziecko.IsShown():
                continue
            rodzic = dziecko.GetParent()
            granica = (rodzic.GetVirtualSize().height
                       if isinstance(rodzic, wx.ScrolledWindow)
                       else rodzic.GetClientSize().height)
            nazwa = dziecko.GetLabel() or dziecko.GetName()
            assert dziecko.GetRect().bottom < granica, nazwa
            if isinstance(dziecko, wx.Button):
                assert (dziecko.GetSize().height
                        >= dziecko.GetBestSize().height), nazwa
            if isinstance(dziecko, (wx.TextCtrl, wx.ListBox)):
                assert dziecko.GetSize().height >= dziecko.GetCharHeight(), nazwa
    finally:
        okno.Destroy()
