"""Okno „Znajdź lekcję”. Bez ShowModal i bez mowy."""

import ctypes
import time

import pytest
import wx

import spis_lekcji_okno as spis

LEKCJE = [("Klawisze f i j", "f" * 40), ("Klawisze d i k", "d" * 40),
          ("Żółw i łódź", "z" * 40), ("Zdania 3", "a" * 40)]


def wpis(lekcja, celnosc=98.0, predkosc=120.0, **reszta):
    return dict({"data": "2026-12-20T10:00:00", "lekcja": lekcja,
                 "celnosc": celnosc, "znaki_na_minute": predkosc,
                 "znaki": 40, "czas_s": 20}, **reszta)


HISTORIA = [wpis("Klawisze f i j"), wpis("Klawisze f i j", 96.0, 150.0),
            wpis("Klawisze d i k", 91.0, 80.5)]


@pytest.fixture
def aplikacja():
    return wx.App.Get() or wx.App()


@pytest.fixture
def otworz(aplikacja):
    okna = []

    def _otworz(historia=HISTORIA, lekcje=LEKCJE, **reszta):
        powiedziane = []
        okno = spis.OknoSpisuLekcji(None, powiedziane.append, historia,
                                    lekcje, **reszta)
        okna.append(okno)
        return okno, powiedziane

    yield _otworz
    for okno in okna:
        okno.zegar.Stop()
        okno.Destroy()


class Klawisz:
    def __init__(self, kod, skad):
        self.kod, self.skad, self.puszczony = kod, skad, False

    def GetKeyCode(self):
        return self.kod

    def GetEventObject(self):
        return self.skad

    def Skip(self):
        self.puszczony = True


def czekaj(sekundy):
    """Prawdziwa pętla zdarzeń: samo wx.Yield nie obsłuży zegara."""
    petla = wx.GUIEventLoop()
    wx.CallLater(int(sekundy * 1000), petla.Exit)
    petla.Run()


def test_tekst_zaczyna_sie_od_nazwy_i_podaje_stan():
    assert spis.pozycje(HISTORIA, LEKCJE) == [
        ("Klawisze f i j", "Klawisze f i j. Zaliczona, najlepiej 98%, "
                           "120 znaków na minutę."),
        ("Klawisze d i k", "Klawisze d i k. Jeszcze nie zaliczona, "
                           "najlepiej 91%."),
        ("Żółw i łódź", "Żółw i łódź. Nowa."),
        ("Zdania 3", "Zdania 3. Nowa."),
    ]


@pytest.mark.parametrize("reszta", [
    {"tryb": "trening"}, {"tryb": "dyktando"}, {"tryb": "na czas 60"},
    {"tryb": "klawiatura"}, {"wklejony": True}])
def test_inne_cwiczenia_nie_sa_lekcja(reszta):
    wynik = spis.pozycje([wpis("Zdania 3", 100.0, **reszta)], LEKCJE)
    assert wynik[3][1] == "Zdania 3. Nowa."


def test_zepsute_wpisy_nie_przeszkadzaja():
    historia = [None, "x", {}, wpis("Zdania 3", "dużo"), wpis("Zdania 3")]
    assert spis.pozycje(historia, LEKCJE)[3][1].startswith(
        "Zdania 3. Zaliczona")


def test_dawna_nazwa_lekcji_sie_liczy():
    lekcje = [("Ogonki w słowach", "a" * 40)]
    wynik = spis.pozycje([wpis("Znoski w słowach")], lekcje)
    assert wynik[0][1].startswith("Ogonki w słowach. Zaliczona")


@pytest.mark.parametrize("szukane, nazwy", [
    ("", [n for n, _ in LEKCJE]),
    ("zolw", ["Żółw i łódź"]),
    ("ŁÓDŹ żół", ["Żółw i łódź"]),
    ("klawisze k", ["Klawisze f i j", "Klawisze d i k"]),
    ("d klawisze", ["Klawisze d i k"]),
    ("98", []),  # szuka w nazwie, nie w wynikach
])
def test_szukanie(szukane, nazwy):
    pozycje = spis.pozycje(HISTORIA, LEKCJE)
    assert [n for n, _ in spis.filtruj(pozycje, szukane, False)] == nazwy


def test_tylko_niezaliczone():
    pozycje = spis.pozycje(HISTORIA, LEKCJE)
    assert [n for n, _ in spis.filtruj(pozycje, "", True)] == [
        "Klawisze d i k", "Żółw i łódź", "Zdania 3"]


@pytest.mark.parametrize("ile, poczatek", [
    (0, "Nie ma takiej lekcji."), (1, "Znaleziono 1 lekcję: L1."),
    (2, "Znaleziono 2 lekcje. Pierwsza: L1."),
    (5, "Znaleziono 5 lekcji. Pierwsza: L1.")])
def test_zdanie_o_liczbie(ile, poczatek):
    widoczne = [("L{}".format(i), "L{}.".format(i)) for i in range(1, ile + 1)]
    assert spis.zdanie_o_wyniku(widoczne) == poczatek


def test_kolejnosc_tab_i_etykiety(otworz):
    okno, _ = otworz()
    dzieci = list(okno.GetChildren())
    assert [d for d in dzieci if not isinstance(d, wx.StaticText)] == [
        okno.szukaj, okno.poziom, okno.temat, okno.tylko_nowe, okno.lista,
        okno.zacznij_btn, okno.zamknij_btn]
    for pole, etykieta in ((okno.szukaj, "Szukaj:"), (okno.poziom, "Poziom:"),
                           (okno.temat, "Temat:"), (okno.lista, "Lekcje:")):
        assert dzieci[dzieci.index(pole) - 1].GetLabel() == etykieta


def test_na_poczatku_zaznaczona_biezaca(otworz):
    okno, powiedziane = otworz(biezaca="Żółw i łódź")
    assert okno.lista.GetStringSelection() == "Żółw i łódź. Nowa."
    assert powiedziane == [] and okno.wybrana is None


def test_mowi_tylko_ostatnia_zmiane(otworz):
    okno, powiedziane = otworz()
    for napis in ("z", "zd", "zda"):
        okno.szukaj.SetValue(napis)
        czekaj(0.1)
    assert powiedziane == []
    czekaj(1.0)
    assert powiedziane == ["Znaleziono 1 lekcję: Zdania 3. Nowa."]


DZIALY = {"Klawisze f i j": ("1. Klawisze", "Środek"),
          "Klawisze d i k": ("1. Klawisze", "Boki"),
          "Żółw i łódź": ("2. Słowa", "Żeglowanie"),
          "Zdania 3": ("2. Słowa", "Łąka")}


def wybierz(lista, tekst):
    lista.SetStringSelection(tekst)
    zdarzenie = wx.CommandEvent(wx.EVT_CHOICE.typeId, lista.GetId())
    zdarzenie.SetEventObject(lista)
    lista.ProcessEvent(zdarzenie)


def test_poziom_i_temat_zawezaja_liste(otworz):
    okno, powiedziane = otworz(dzial=DZIALY.get)
    assert list(okno.poziom.GetItems()) == ["Wszystkie poziomy", "1. Klawisze", "2. Słowa"]
    # Bez wybranego poziomu alfabetycznie, bo tematów jest ponad sto.
    assert list(okno.temat.GetItems()) == [
        "Wszystkie tematy", "Boki", "Łąka", "Środek", "Żeglowanie"]
    wybierz(okno.poziom, "2. Słowa")
    assert [n for n, _ in okno.widoczne] == ["Żółw i łódź", "Zdania 3"]
    assert list(okno.temat.GetItems()) == ["Wszystkie tematy", "Żeglowanie", "Łąka"]
    czekaj(1.0)
    assert powiedziane == ["Znaleziono 2 lekcje. Pierwsza: Żółw i łódź. Nowa."]
    wybierz(okno.temat, "Łąka")
    assert [n for n, _ in okno.widoczne] == ["Zdania 3"]
    # Zmiana poziomu zapomina temat, którego w nim nie ma.
    wybierz(okno.poziom, "1. Klawisze")
    assert okno.temat.GetSelection() == 0
    assert [n for n, _ in okno.widoczne] == ["Klawisze f i j", "Klawisze d i k"]
    wybierz(okno.poziom, "Wszystkie poziomy")
    assert len(okno.widoczne) == 4


def test_filtr_zostawia_zaznaczenie(otworz):
    okno, _ = otworz(biezaca="Klawisze d i k")
    okno.szukaj.SetValue("klawisze")
    assert okno.lista.GetStringSelection().startswith("Klawisze d i k")


@pytest.mark.parametrize("pole", ["szukaj", "lista", "tylko_nowe"])
def test_enter_zaczyna_zaznaczona(otworz, pole):
    okno, _ = otworz()
    okno.szukaj.SetValue("zdania")
    okno._klawisz(Klawisz(wx.WXK_RETURN, getattr(okno, pole)))
    assert okno.wybrana == "Zdania 3"
    assert not okno.zegar.IsRunning()


def test_enter_na_zamknij_nie_zaczyna(otworz):
    okno, _ = otworz()
    klawisz = Klawisz(wx.WXK_RETURN, okno.zamknij_btn)
    okno._klawisz(klawisz)
    assert klawisz.puszczony and okno.wybrana is None


def test_pusta_lista(otworz):
    okno, powiedziane = otworz()
    okno.szukaj.SetValue("nie istnieje")
    assert not okno.zacznij_btn.IsEnabled()
    okno._klawisz(Klawisz(wx.WXK_RETURN, okno.szukaj))
    assert powiedziane == [spis.BRAK] and okno.wybrana is None
    assert not okno.zegar.IsRunning()  # nie powtórzy tego po chwili
    okno.szukaj.SetValue("")
    assert okno.zacznij_btn.IsEnabled()


def test_escape_zamyka_i_zatrzymuje_zegar(otworz):
    okno, powiedziane = otworz()
    okno.szukaj.SetValue("z")
    okno._klawisz(Klawisz(wx.WXK_ESCAPE, okno.szukaj))
    assert okno.wybrana is None and not okno.zegar.IsRunning()
    czekaj(0.8)
    assert powiedziane == []


def test_strzalka_w_dol_przechodzi_na_liste(otworz):
    """Prawdziwe komunikaty Windows w polu, nie wywołanie metody."""
    okno, _ = otworz()
    okno.Show()
    czekaj(0.05)
    okno.szukaj.SetFocus()
    uchwyt = ctypes.c_void_p(okno.szukaj.GetHandle())
    ctypes.windll.user32.PostMessageW(uchwyt, 0x100, 0x28, 0x01500001)
    ctypes.windll.user32.PostMessageW(uchwyt, 0x101, 0x28, -0x3EAFFFFF)
    czekaj(0.1)
    assert wx.Window.FindFocus() is okno.lista
    assert okno.lista.GetSelection() == 0  # pierwsza strzałka nie przeskakuje


def test_strzalka_przy_pustej_liscie_zostaje_w_polu(otworz):
    okno, _ = otworz()
    okno.szukaj.SetValue("nie istnieje")
    klawisz = Klawisz(wx.WXK_DOWN, okno.szukaj)
    okno._klawisz_w_polu(klawisz)
    assert klawisz.puszczony


def test_skala_300_nie_wystaje_w_poziomie(otworz):
    dluga = [("Bardzo długa nazwa lekcji numer {} ".format(i) * 2, "a" * 40)
             for i in range(3)]
    okno, _ = otworz(historia=[], lekcje=dluga, wyglad=("czarny", 300))
    szerokosc = okno.GetClientSize().width
    for dziecko in okno.GetChildren():
        assert dziecko.GetRect().right <= szerokosc, dziecko.GetLabel()
    ekran = wx.Display(0).GetClientArea()
    assert okno.GetSize().width <= ekran.width


# Bez Freeze długa lista wypełnia się wielokrotnie wolniej. Sam czas tego
# pewnie nie wykryje (zależy od komputera), więc sprawdzamy to wprost.
def test_lista_wypelnia_sie_zamrozona(otworz, monkeypatch):
    kroki = []
    for nazwa in ("Freeze", "Set", "Thaw"):
        def szpieg(lista, *a, _nazwa=nazwa, _oryginal=getattr(wx.ListBox, nazwa)):
            kroki.append(_nazwa)
            return _oryginal(lista, *a)
        monkeypatch.setattr(wx.ListBox, nazwa, szpieg)
    okno, _ = otworz()
    assert kroki == ["Freeze", "Set", "Thaw"]
    kroki.clear()
    okno.szukaj.SetValue("zdania")
    assert kroki == ["Freeze", "Set", "Thaw"]


# Kurs ma ponad 80 lekcji, 500 to zapas na własne. To tylko straż przed dużym
# spowolnieniem: liczy się najlepsza z trzech prób, bo przy zajętym komputerze
# pojedynczy pomiar bywa kilka razy dłuższy.
@pytest.mark.parametrize("ile, granica", [(100, 1.0), (500, 2.0)])
def test_szybkie_otwarcie_i_filtr(otworz, ile, granica):
    lekcje = [("Lekcja {}".format(i), "a" * 40) for i in range(ile)]
    historia = [wpis("Lekcja {}".format(i % ile)) for i in range(2000)]
    otworz(historia=[], lekcje=LEKCJE)  # pierwsze okno rozgrzewa wx
    otwarcia, filtry = [], []
    for _ in range(3):
        start = time.perf_counter()
        okno, _ = otworz(historia=historia, lekcje=lekcje)
        otwarcia.append(time.perf_counter() - start)
        start = time.perf_counter()
        okno.szukaj.SetValue("lekcja 4")
        filtry.append(time.perf_counter() - start)
    assert min(otwarcia) < granica, otwarcia
    assert min(filtry) < granica, filtry
