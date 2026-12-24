"""Testy własnych lekcji: logika i okno (nic nie pokazują na ekranie)."""
import pytest
import wx

import moje_lekcje as m
import moje_lekcje_okno
import tekst_wlasny


@pytest.fixture
def plik(tmp_path):
    return tmp_path / m.NAZWA_PLIKU


# --- logika ---------------------------------------------------------------

def test_dodanie_poprawienie_i_usuniecie(plik):
    assert m.wczytaj(plik) == []
    udane, komunikat, para = m.dodaj(plik, " Moje  imiona ", "Ala\nOla „Ela”")
    assert udane and para == ("Moje imiona", 'Ala Ola "Ela"')
    assert "zamieniłem" in komunikat
    assert m.dodaj(plik, "Druga", "kot")[0]
    assert m.dodaj(plik, "Imiona", "Ala", zamiast="Moje imiona")[0]
    assert m.wczytaj(plik) == [("Imiona", "Ala"), ("Druga", "kot")]
    assert m.usun(plik, "imiona") == (True, "Usunięto lekcję imiona.")
    assert m.wczytaj(plik) == [("Druga", "kot")]
    assert not m.usun(plik, "nie ma")[0]


@pytest.mark.parametrize("nazwa, tekst, poczatek", [
    ("", "kot", "Wpisz nazwę"),
    ("a|b", "kot", "Nazwa nie może"),
    ("x" * 61, "kot", "Nazwa jest za długa"),
    ("Lekcja programu", "kot", "Nazwa zajęta:"),
    ("lekcja PROGRAMU", "kot", "Nazwa zajęta:"),
    ("a", "   ", "Wpisz tekst"),
    ("a", "k" * 2001, "Tekst za długi: 2001"),
    ("a", "Привет", "Wpisz tekst"),
])
def test_bledne_dane_nie_sa_zapisywane(plik, nazwa, tekst, poczatek):
    udane, komunikat, para = m.dodaj(
        plik, nazwa, tekst, zajete=["Lekcja programu"])
    assert not udane and para is None and komunikat.startswith(poczatek)
    assert not plik.exists()


def test_zapisany_tekst_da_sie_wpisac_z_klawiatury(plik):
    udane, _, para = m.dodaj(plik, "a", "café → Straße ½ Привет “tak”…")
    assert udane
    assert set(para[1]) <= tekst_wlasny.DOZWOLONE | {" "}


def test_nieczytelny_plik_nie_jest_nadpisywany(plik):
    plik.mkdir()  # odczyt katalogu kończy się błędem systemu
    udane, komunikat, _ = m.dodaj(plik, "a", "kot")
    assert not udane and "Niczego nie zmieniam" in komunikat
    assert not m.usun(plik, "a")[0]
    assert m.polacz([("A", "a")], plik) == [("A", "a")]


def test_plik_z_notatnika_i_laczenie(plik):
    plik.write_text("Pierwsza|kot\nzła linia\nB|\n", encoding="utf-8-sig")
    assert m.wczytaj(plik) == [("Pierwsza", "kot")]
    wbudowane = [("A", "a"), ("pierwsza", "x")]
    assert m.polacz(wbudowane, plik) == wbudowane
    assert m.polacz([("A", "a")], plik) == [("A", "a"), ("Pierwsza", "kot")]


# --- okno -----------------------------------------------------------------

@pytest.fixture
def app():
    return wx.App.Get() or wx.App()


@pytest.fixture
def okno(app, plik, monkeypatch):
    monkeypatch.setattr(wx.MessageDialog, "ShowModal", lambda d: wx.ID_NO)
    mowione = []
    dialog = moje_lekcje_okno.OknoMoichLekcji(
        None, mowione.append, plik, zajete=["Lekcja programu"])
    dialog.mowione = mowione
    dialog.pytania = []
    dialog.odpowiedz = False
    dialog.potwierdz = lambda p: dialog.pytania.append(p) or dialog.odpowiedz
    yield dialog
    dialog.Destroy()
    wx.Yield()


def wpisz(dialog, nazwa, tekst):
    dialog.nazwa.SetValue(nazwa)
    dialog.tekst.SetValue(tekst)


def zamknij(dialog):
    """Wysyła to, co Escape i przycisk Zamknij; zwraca czy poszło dalej."""
    zdarzenie = wx.CommandEvent(wx.wxEVT_BUTTON, wx.ID_CANCEL)
    dalej = []
    dialog.Bind(wx.EVT_CLOSE, lambda e: None)
    zdarzenie.Skip = lambda *a: dalej.append(True)
    dialog._zamykanie(zdarzenie)
    return bool(dalej)


def test_zapis_pojawia_sie_na_liscie_i_jest_mowiony(okno, plik):
    assert not okno.usun_btn.IsEnabled()
    wpisz(okno, "Imiona", "Ala Ola")
    okno.zapisz()
    assert okno.lista.GetStrings() == ["Imiona"]
    assert okno.mowione[-1] == "Zapisano lekcję Imiona."
    assert okno.zmieniono and not okno.niezapisane
    assert okno.usun_btn.IsEnabled()
    okno.tekst.SetValue("Ela")
    okno.zapisz()
    assert m.wczytaj(plik) == [("Imiona", "Ela")]


def test_blad_zapisu_zostawia_tekst_w_polach(okno):
    wpisz(okno, "Lekcja programu", "kot")
    okno.zapisz()
    assert okno.mowione[-1].startswith("Nazwa zajęta:")
    assert okno.tekst.GetValue() == "kot" and not okno.zmieniono


def test_poprawianie_pyta_przed_porzuceniem(okno):
    wpisz(okno, "Pierwsza", "kot")
    okno.zapisz()
    okno.nowa()
    wpisz(okno, "Druga", "nie zapisana")
    okno.popraw()
    assert okno.pytania and okno.tekst.GetValue() == "nie zapisana"
    okno.odpowiedz = True
    okno.popraw()
    assert okno.tekst.GetValue() == "kot" and okno.edytowana == "Pierwsza"


def test_usuniecie_tylko_po_tak(okno, plik):
    wpisz(okno, "Pierwsza", "kot")
    okno.zapisz()
    okno.usun()
    assert m.wczytaj(plik) == [("Pierwsza", "kot")]
    okno.odpowiedz = True
    okno.usun()
    assert m.wczytaj(plik) == []
    assert okno.tekst.GetValue() == "kot" and okno.niezapisane


def test_zamkniecie_pyta_tylko_o_niezapisane(okno):
    assert zamknij(okno) and not okno.pytania
    wpisz(okno, "a", "kot")
    assert not zamknij(okno) and okno.pytania
    okno.odpowiedz = True
    assert zamknij(okno)


def test_prawdziwe_zdarzenie_zamkniecia_pyta(okno):
    wpisz(okno, "a", "kot")
    zdarzenie = wx.CommandEvent(wx.wxEVT_BUTTON, wx.ID_CANCEL)
    okno.ProcessEvent(zdarzenie)
    assert len(okno.pytania) == 1


def test_domyslne_pytanie_to_nie(app, plik, monkeypatch):
    style = []

    def pokaz(d):
        style.append(d.GetWindowStyle())
        return wx.ID_NO

    monkeypatch.setattr(wx.MessageDialog, "ShowModal", pokaz)
    dialog = moje_lekcje_okno.OknoMoichLekcji(None, lambda t: None, plik)
    assert dialog.potwierdz("Czy?") is False
    dialog.Destroy()


def _atrapa_pytania(monkeypatch, odpowiedz):
    """Zamiast okna Windows: zapamiętuje styl i od razu odpowiada."""
    style = []

    class Pytanie:
        def __init__(self, rodzic, tekst, tytul, styl):
            style.append(styl)

        def __enter__(self):
            return self

        def __exit__(self, *blad):
            return False

        def ShowModal(self):
            return odpowiedz

    monkeypatch.setattr(wx, "MessageDialog", Pytanie)
    return style


@pytest.mark.parametrize("odpowiedz", [wx.ID_CANCEL, wx.ID_NO])
def test_escape_w_pytaniu_nic_nie_usuwa(app, plik, monkeypatch, odpowiedz):
    style = _atrapa_pytania(monkeypatch, odpowiedz)
    dialog = moje_lekcje_okno.OknoMoichLekcji(None, lambda t: None, plik)
    try:
        assert dialog.potwierdz("Usunąć?") is False
        assert style[0] & wx.CANCEL and style[0] & wx.YES_NO == wx.YES_NO
    finally:
        dialog.Destroy()
