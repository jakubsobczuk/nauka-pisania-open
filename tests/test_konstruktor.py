"""Dodatkowe testy dostępności (Konstruktor): klawiatura, fokus, mowa.

Uruchom: python -m pytest
"""

import sys
import types

import pytest
import wx

import dzwieki
import logika
import okno as okno_mod
from lekcje import LEKCJE

# Jedna aplikacja trzymana do końca procesu testów.
_APLIKACJA = None


@pytest.fixture(scope="module")
def app():
    global _APLIKACJA
    _APLIKACJA = wx.App.Get() or wx.App(False)
    yield _APLIKACJA


@pytest.fixture
def okno(app, tmp_path, monkeypatch):
    """Okno z danymi w katalogu tymczasowym; mowa zbierana do listy."""
    monkeypatch.setattr(okno_mod, "MOWIE", False)
    monkeypatch.setattr(dzwieki, "WYCISZ", True)
    logika.ustaw_katalog_danych(tmp_path)
    ramka = okno_mod.GlowneOkno()
    ramka.mowione = []
    ramka.wypowiedz = ramka.mowione.append
    yield ramka
    ramka.timer.Stop()
    ramka.Destroy()
    # Destroy tylko kolejkuje usunięcie; bez tego okna gromadzą się
    # i spowalniają kolejne testy w tym samym procesie.
    wx.Yield()
    logika.ustaw_katalog_danych(None)


def pozycje_menu(okno):
    """Wszystkie pozycje menu bez separatorów."""
    for menu, _ in okno.GetMenuBar().GetMenus():
        for pozycja in menu.GetMenuItems():
            if not pozycja.IsSeparator():
                yield pozycja


def skroty(okno):
    """Skróty z etykiet menu, np. 'Ctrl+N'."""
    return [p.GetItemLabel().split("\t")[1]
            for p in pozycje_menu(okno) if "\t" in p.GetItemLabel()]


def poprzednia_kontrolka(kontrolka):
    rodzenstwo = list(kontrolka.GetParent().GetChildren())
    return rodzenstwo[rodzenstwo.index(kontrolka) - 1]


# --- klawiatura i fokus ---

def test_kolejnosc_tab(okno):
    panel = okno.wejscie.GetParent()
    kolejnosc = [k for k in panel.GetChildren() if k.AcceptsFocusFromKeyboard()]
    oczekiwane = [okno.wybor, okno.ignoruj_check, okno.wzor, okno.wejscie,
                  okno.komunikat_pole, okno.przycisk_nast,
                  okno.przycisk_powtorz, okno.przycisk_postepy,
                  okno.przycisk_koniec]
    indeksy = [kolejnosc.index(k) for k in oczekiwane]
    assert indeksy == sorted(indeksy)


@pytest.mark.parametrize("pole, etykieta", [
    ("wejscie", "Twój tekst:"),
    ("komunikat_pole", "Komunikat:"),
])
def test_etykieta_tuz_przed_polem(okno, pole, etykieta):
    """Czytnik bierze nazwę pola z etykiety utworzonej tuż przed nim."""
    poprzednia = poprzednia_kontrolka(getattr(okno, pole))
    assert isinstance(poprzednia, wx.StaticText)
    assert poprzednia.GetLabel() == etykieta


def test_pola_tylko_do_odczytu_i_edytowalne(okno):
    assert not okno.wzor.IsEditable()
    assert not okno.komunikat_pole.IsEditable()
    assert okno.wejscie.IsEditable()


def test_skroty_menu_sa_unikalne(okno):
    wszystkie = skroty(okno)
    assert len(wszystkie) == len(set(wszystkie))


def test_kazda_pozycja_menu_ma_skrot(okno):
    for pozycja in pozycje_menu(okno):
        assert "\t" in pozycja.GetItemLabel(), pozycja.GetItemLabel()


def test_id_menu_poza_zakresem_wx(okno):
    for pozycja in pozycje_menu(okno):
        ident = pozycja.GetId()
        assert ident == wx.ID_EXIT or not 5000 <= ident <= 6000


def test_skroty_z_przyciskow_istnieja_w_menu(okno):
    przyciski = (okno.przycisk_nast, okno.przycisk_powtorz,
                 okno.przycisk_postepy, okno.przycisk_koniec)
    for przycisk in przyciski:
        skrot = przycisk.GetLabel().split("(")[1].rstrip(")")
        assert skrot in skroty(okno)


@pytest.mark.parametrize("akcja", [
    lambda o: o.nastepna_lekcja(),
    lambda o: o.powtorz_lekcje(),
    lambda o: o.wlasny_tekst(tekst="ala"),
    lambda o: o.start_tryb_czasowy(),
    lambda o: o.start_dyktando(),
])
def test_po_akcji_fokus_wraca_do_pola_pisania(okno, monkeypatch, akcja):
    wywolania = []
    monkeypatch.setattr(okno.wejscie, "SetFocus",
                        lambda: wywolania.append(True))
    akcja(okno)
    assert wywolania


# --- komunikaty dla czytnika ---

def test_poprawne_pisanie_nie_przerywa_mowa(okno):
    okno.mowione.clear()
    for dlugosc in range(1, 4):
        okno.wejscie.SetValue(okno.aktualny_wzor[:dlugosc])
    assert okno.mowione == []


def test_mowiony_komunikat_jest_tez_w_polu(okno):
    """Kto nie dosłyszał, może przeczytać to samo w polu komunikatów."""
    okno.mowione.clear()
    okno.nastepna_lekcja()
    assert okno.mowione[-1] == okno.komunikat_pole.GetValue()


def test_nazwa_lekcji_jest_mowiona(okno):
    okno.mowione.clear()
    okno.nastepna_lekcja()
    assert LEKCJE[okno.wybor.GetSelection()][0] in okno.mowione[-1]


def test_koniec_czasu_jest_mowiony_i_podpowiada_skrot(okno):
    okno.start_tryb_czasowy()
    okno.mowione.clear()
    okno._koniec_czasu()
    assert "Czas minął" in okno.mowione[-1]
    assert "Ctrl+R" in okno.mowione[-1]


def test_dyktando_mowi_wzorzec_i_chowa_go(okno):
    # Lekcja ze zwykłymi słowami: zbitki typu "fff" program literuje (P35).
    okno.wczytaj_lekcje(okno.wybor.FindString("Krótkie słowa"))
    okno.start_dyktando()
    assert okno.wzor.GetValue() == ""
    assert okno.aktualny_wzor in okno.mowione


def test_dyktando_po_ukonczeniu_pokazuje_wzorzec(okno):
    okno.start_dyktando()
    okno.wejscie.SetValue(okno.aktualny_wzor)
    assert okno.wzor.GetValue() == okno.aktualny_wzor
    assert okno.tryb_dyktanda is False


def test_wlasny_tekst_same_spacje_anuluje(okno):
    przed = okno.aktualny_wzor
    okno.wlasny_tekst(tekst="    ")
    assert okno.aktualny_wzor == przed
    assert okno.tryb_wlasny is False


def test_wlasny_tekst_obcina_spacje_z_brzegow(okno):
    okno.wlasny_tekst(tekst="  żółw  ")
    assert okno.aktualny_wzor == "żółw"


def test_ignorowanie_wielkosci_liter_pamietane_w_nowym_oknie(okno):
    okno.ignoruj_check.SetValue(True)
    okno.zmien_ignoruj()
    drugie = okno_mod.GlowneOkno()
    try:
        assert drugie.ignoruj_check.GetValue() is True
    finally:
        drugie.Destroy()


@pytest.mark.parametrize("tryb", ["start_dyktando", "start_tryb_czasowy"])
def test_nastepna_lekcja_wychodzi_z_trybu(okno, tryb):
    getattr(okno, tryb)()
    okno.nastepna_lekcja()
    assert okno.tryb_dyktanda is False
    assert okno.timer_limit == 0
    assert okno.wzor.GetValue() == okno.aktualny_wzor


@pytest.mark.parametrize("akcja", [
    "podsumowanie", "statystyki_okno", "trudne_znaki",
])
def test_raporty_na_zadanie_sa_mowione_i_widoczne(okno, akcja):
    okno.mowione.clear()
    getattr(okno, akcja)()
    assert okno.mowione == [okno.komunikat_pole.GetValue()]
    assert okno.mowione[0].strip()


def test_lista_pokazuje_wczytana_lekcje(okno):
    okno.wczytaj_lekcje(len(LEKCJE) - 1)
    assert okno.wybor.GetStringSelection() == LEKCJE[-1][0]
    okno.nastepna_lekcja()
    assert okno.wybor.GetStringSelection() == LEKCJE[0][0]


# --- biblioteka mowy ---

def _podstaw_mowe(monkeypatch, wyjscie):
    import mowa_publiczna
    monkeypatch.setattr(mowa_publiczna, "PublicznaMowa", wyjscie)


def test_wypowiedz_przekazuje_tekst_do_biblioteki(okno, monkeypatch):
    powiedziane = []

    class Udawane:
        def output(self, tekst, **kwargs):
            powiedziane.append(tekst)

    _podstaw_mowe(monkeypatch, Udawane)
    monkeypatch.setattr(okno_mod, "MOWIE", True)
    okno_mod.GlowneOkno.wypowiedz(okno, "Zażółć")
    okno_mod.GlowneOkno.wypowiedz(okno, "")
    assert powiedziane == ["Zażółć"]


def test_wypowiedz_awaria_mowy_nie_wywala_programu(okno, monkeypatch):
    class Zepsute:
        def __init__(self):
            raise RuntimeError("brak czytnika")

    _podstaw_mowe(monkeypatch, Zepsute)
    monkeypatch.setattr(okno_mod, "MOWIE", True)
    okno_mod.GlowneOkno.wypowiedz(okno, "test")


# --- treść lekcji i raportów ---

def test_kazda_lekcja_da_sie_wpisac_w_jednej_linii():
    """Tylko znaki z klawiatury programisty: ASCII i polskie litery."""
    dozwolone = {chr(k) for k in range(32, 127)} | set("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ")
    for nazwa, tekst in LEKCJE:
        assert set(tekst) <= dozwolone, (nazwa, set(tekst) - dozwolone)


def test_raport_statystyk_nie_ma_pustych_linii():
    stat = logika.statystyki_historii(
        [{"lekcja": "A", "celnosc": 90, "znaki_na_minute": 50},
         {"lekcja": "B", "celnosc": 95, "znaki_na_minute": 55}])
    linie = logika.opis_statystyk_dla_okna(stat).split("\n")
    assert all(linia.strip() for linia in linie)
    assert len(linie) >= 6
