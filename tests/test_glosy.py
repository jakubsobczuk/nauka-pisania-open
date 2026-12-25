"""Mowa bez NVDA: polski głos, wybór głosu i tempa w ustawieniach."""

import pytest
import wx

import dzwieki
import glosy
import logika
import mowa
import mowa_publiczna
import okno as okno_mod
import ustawienia_okno


class Token:
    def __init__(self, ident, jezyk):
        self.Id, self.jezyk = ident, jezyk

    def GetDescription(self):
        return "Głos " + self.Id

    def GetAttribute(self, nazwa):
        assert nazwa == "Language"
        if self.jezyk is None:
            raise OSError("brak języka")
        return self.jezyk


class Tokeny(list):
    Count = property(len)

    def Item(self, numer):
        return self[numer]


class Sapi:
    def __init__(self, *tokeny):
        self.tokeny = Tokeny(tokeny)
        self.Voice, self.Rate, self.mowione = tokeny[0], 0, []

    def GetVoices(self):
        return self.tokeny

    def Speak(self, tekst, flagi):
        self.mowione.append(tekst)


def z_ustawien(*tokeny):
    """Drugi spis głosów, ten z Ustawień Windows."""
    class Kategoria:
        def SetId(self, sciezka, utworz):
            assert (sciezka, utworz) == (glosy.SPIS_WINDOWS, False)

        def EnumerateTokens(self):
            return Tokeny(tokeny)
    return lambda nazwa: Kategoria()


ZIRA, DAVID = Token("zira", "409"), Token("david", "409;9")
PAULINA, ADAM = Token("paulina", "415"), Token("adam", "9;415")


def test_polski_glos_domyslny_zostaje():
    sapi = Sapi(PAULINA, ZIRA)
    assert glosy.ustaw(sapi, utworz=None).polski
    assert (sapi.Voice, sapi.Rate) == (PAULINA, 0)


@pytest.mark.parametrize("w_sapi, w_ustawieniach, oczekiwany", [
    ((ZIRA, PAULINA), (ADAM,), PAULINA),
    ((ZIRA, DAVID), (ADAM,), ADAM),
    ((ZIRA, Token("bez", None)), (), ZIRA)])
def test_obcy_glos_domyslny_ustepuje_polskiemu(w_sapi, w_ustawieniach, oczekiwany):
    sapi = Sapi(*w_sapi)
    glos = glosy.ustaw(sapi, utworz=z_ustawien(*w_ustawieniach))
    assert sapi.Voice is glos.token is oczekiwany
    assert glos.polski == (oczekiwany is not ZIRA)


def test_wybrany_glos_i_tempo():
    sapi = Sapi(PAULINA, ZIRA)
    glos = glosy.ustaw(sapi, "zira", "szybko", z_ustawien(ADAM))
    assert (sapi.Voice, sapi.Rate, glos.polski) == (ZIRA, 4, False)
    # Głos odinstalowany po zapisaniu ustawień: znowu polski.
    sapi = Sapi(ZIRA)
    assert glosy.ustaw(sapi, "nie ma", utworz=z_ustawien(ADAM)).token is ADAM


def test_spis_polskie_najpierw_i_bez_drugiego_spisu():
    sapi = Sapi(ZIRA, PAULINA)
    assert [g.ident for g in glosy.spis(sapi, z_ustawien(DAVID, ADAM))] == [
        "paulina", "adam", "zira", "david"]

    def awaria(nazwa):
        raise OSError("brak spisu")
    assert [g.ident for g in glosy.spis(sapi, awaria)] == ["paulina", "zira"]
    assert glosy.spis(None, awaria) == []


def test_prawdziwy_spis_windows_nie_rzuca():
    for glos in glosy.spis():
        assert glos.ident and glos.nazwa


class Nvda:
    def __init__(self, dziala):
        self.dziala = dziala

    def aktywny(self):
        return self.dziala

    def output(self, tekst, interrupt=False):
        pass

    braille = output


@pytest.mark.parametrize("dziala", [True, False])
def test_program_wie_czym_mowi(monkeypatch, dziala):
    sapi = Sapi(ZIRA)
    monkeypatch.setattr(glosy, "_utworz", None)
    fabryka = lambda: mowa_publiczna.SAPI(sapi, glosy.ustaw(sapi, utworz=z_ustawien(ADAM)))
    m = mowa.Mowca(lambda: mowa_publiczna.PublicznaMowa(
        lambda: Nvda(dziala), fabryka, lambda: True))
    assert m.glos_windows() is None  # jeszcze nic nie powiedział
    assert m.powiedz("Lekcja")
    assert (m.glos_windows() is None) == dziala
    assert sapi.mowione == ([] if dziala else ["Lekcja"])


def test_odswiezenie_tworzy_mowe_od_nowa():
    utworzone = []

    class Wyjscie(Nvda):
        def __init__(self):
            super().__init__(True)
            utworzone.append(self)
    m = mowa.Mowca(Wyjscie)
    m.powiedz("a")
    m.powiedz("b")
    m.odswiez()
    m.powiedz("c")
    assert len(utworzone) == 2


# --- w oknie programu ---------------------------------------------------------


class MowcaBezNvda:
    na_brajl = True
    glos = None

    def __init__(self):
        self.mowione, self.odswiezony = [], 0

    def powiedz(self, tekst, przerwij=True):
        self.mowione.append(tekst)
        return True

    def glos_windows(self):
        return self.glos

    def odswiez(self):
        self.odswiezony += 1


@pytest.fixture
def otworz(tmp_path, monkeypatch):
    app = wx.App.Get() or wx.App(False)
    monkeypatch.setattr(okno_mod, "MOWIE", True)
    monkeypatch.setattr(okno_mod, "Mowca", MowcaBezNvda)
    monkeypatch.setattr(dzwieki, "WYCISZ", True)
    logika.ustaw_katalog_danych(tmp_path)
    logika.zapisz_ustawienia(dict(logika.wczytaj_ustawienia(), pierwsze_kroki=True))
    okna = []

    def zrob(glos):
        monkeypatch.setattr(MowcaBezNvda, "glos", glos)
        okna.append(okno_mod.GlowneOkno())
        return okna[-1]
    yield zrob
    for okno in okna:
        okno.timer.Stop()
        okno.Destroy()
    app.Yield()
    logika.ustaw_katalog_danych(None)


OBCY = glosy.Glos("zira", "Zira", False, None)
POLSKI = glosy.Glos("adam", "Adam", True, None)


def test_brak_polskiego_glosu_jest_ogloszony_po_starcie(otworz):
    okno = otworz(OBCY)
    assert okno.komunikat_pole.GetValue().startswith("Lekcja: ")
    assert glosy.BRAK_POLSKIEGO in okno.komunikat_pole.GetValue()
    assert okno.mowca.mowione[-1] == glosy.BRAK_POLSKIEGO_ANG


@pytest.mark.parametrize("glos, zdanie", [
    (None, "Mówi NVDA."), (POLSKI, "Mówi głos Windows: Adam.")])
def test_proba_mowy_mowi_czym_program_mowi(otworz, glos, zdanie):
    okno = otworz(glos)
    assert glosy.BRAK_POLSKIEGO not in okno.komunikat_pole.GetValue()
    okno.sprawdz_mowe()
    assert okno.komunikat_pole.GetValue().startswith("Próba mowy.")
    assert zdanie in okno.komunikat_pole.GetValue()
    assert zdanie in okno.mowca.mowione[-1]


def test_wybor_glosu_w_ustawieniach(otworz, monkeypatch):
    monkeypatch.setattr(glosy, "spis", lambda: [POLSKI, OBCY])
    okno = otworz(None)
    dialog = ustawienia_okno.UstawieniaOkno(okno, okno.zastosuj_ustawienia)
    try:
        assert list(dialog.glos_wybor.GetItems()) == ["Automatycznie, polski", "Adam", "Zira"]
        assert dialog.glos_wybor.GetSelection() == 0
        assert dialog.tempo_wybor.GetStringSelection() == "Jak w systemie Windows"
        dialog.glos_wybor.SetSelection(2)
        dialog.tempo_wybor.SetStringSelection("Szybko")
        dialog.zapisz()
    finally:
        dialog.Destroy()
    u = logika.wczytaj_ustawienia()
    assert (u["glos_windows"], u["tempo_mowy"]) == ("zira", "szybko")
    assert okno.mowca.odswiezony == 1
    drugi = ustawienia_okno.UstawieniaOkno(okno)
    try:
        assert drugi.glos_wybor.GetStringSelection() == "Zira"
        assert drugi.tempo_wybor.GetStringSelection() == "Szybko"
    finally:
        drugi.Destroy()


def test_posluchaj_uzywa_wybranego_glosu(otworz, monkeypatch):
    monkeypatch.setattr(glosy, "spis", lambda: [POLSKI, OBCY])
    uzyte = []

    class Probka:
        def __init__(self, ident, tempo):
            uzyte.append((ident, tempo))

        def output(self, tekst, interrupt=False):
            uzyte.append(tekst)
    monkeypatch.setattr(mowa_publiczna, "sapi", Probka)
    dialog = ustawienia_okno.UstawieniaOkno(otworz(None))
    try:
        dialog.glos_wybor.SetSelection(1)
        dialog.tempo_wybor.SetStringSelection("Wolno")
        dialog.posluchaj()
    finally:
        dialog.Destroy()
    assert uzyte == [("adam", "wolno"), glosy.PROBKA]
