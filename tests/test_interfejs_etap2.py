"""Regresje ekranu startowego, mapy klawiszy i nowych opcji widoku."""

from datetime import date

import pytest
import wx

import dzwieki
import klawiatura_widok as mapa
import logika
import menu
import motyw
import okno as okno_mod
import start_okno
import ustawienia


@pytest.mark.parametrize("znak,klawisze", [
    ("a", {"a"}),
    ("Ą", {"a", "prawy Alt", "prawy Shift"}),
    ("Ź", {"x", "prawy Alt", "prawy Shift"}),
    ("%", {"5", "prawy Shift"}),
    ("P", {"p", "lewy Shift"}),
    (" ", {" "}),
    ("🙂", set()),
    ("", set()),
])
def test_mapa_polskiego_programisty(znak, klawisze):
    assert mapa.aktywne_klawisze(znak) == klawisze
    assert not mapa.aktywne_klawisze(znak, True)


def test_podsumowanie_puste():
    opis, procent = start_okno.dane_startu([], [("A", "asdf")],
                                             "A", 10)
    assert "Bieżąca lekcja: A" in opis
    assert "jeszcze żadna" in opis
    assert "Zaliczone lekcje: 0 z 1" in opis
    assert procent == 0


def test_podsumowanie_z_historia():
    historia = [
        {"data": "2026-12-24T09:00:00", "lekcja": "A", "czas_s": 300,
         "celnosc": 100, "znaki_na_minute": 30, "znaki": 4},
        {"data": "2026-12-24T09:05:00", "lekcja": "B", "czas_s": 60,
         "celnosc": 90, "znaki_na_minute": 20, "znaki": 4},
    ]
    opis, procent = start_okno.dane_startu(historia,
        [("A", "asdf"), ("B", "jkl;")], "B", 10, date(2026, 12, 24))
    assert "Ostatnia zaliczona: A" in opis
    assert "Zaliczone lekcje: 1 z 2" in opis
    assert procent == 60


@pytest.fixture(scope="module")
def app():
    aplikacja = wx.App.Get() or wx.App(False)
    yield aplikacja


@pytest.fixture
def okno(app, tmp_path, monkeypatch):
    monkeypatch.setattr(okno_mod, "MOWIE", False)
    monkeypatch.setattr(dzwieki, "WYCISZ", True)
    logika.ustaw_katalog_danych(tmp_path)
    ramka = okno_mod.GlowneOkno()
    yield ramka
    ramka.Destroy()
    wx.Yield()
    logika.ustaw_katalog_danych(None)


@pytest.mark.parametrize("skala", [100, 200, 300])
def test_natywne_przyciski_i_przewijanie(okno, skala):
    with start_okno.OknoNawigacji(okno, "Nauka pisania",
            start_okno.OPCJE_STARTU, ("systemowy", skala), "Informacja", 25) as dialog:
        assert tuple(dialog.przyciski) == tuple(k for k, _ in start_okno.OPCJE_STARTU)
        assert all(isinstance(p, wx.Button) for p in dialog.przyciski.values())
        assert not dialog.podsumowanie.IsEditable()
        assert dialog.podsumowanie.GetValue() == "Informacja"
        assert dialog.cel.GetValue() == 25
        assert dialog.GetEscapeId() == wx.ID_CANCEL
        ekran = wx.Display(max(0, wx.Display.GetFromWindow(dialog))).GetClientArea()
        assert dialog.GetSize().height <= ekran.height
        assert dialog.GetSize().width <= ekran.width
        dialog.wybierz("plan")
        assert dialog.wybrana == "plan"
        dialog._zamknij()
        assert dialog.wybrana is None


def test_cwiczenia_maja_natywne_przyciski(okno):
    with start_okno.OknoNawigacji(okno, "Ćwiczenia i gry",
                   start_okno.OPCJE_CWICZEN, okno.wyglad()) as dialog:
        assert len(dialog.przyciski) == 10
        assert dialog.podsumowanie is None


@pytest.mark.parametrize("wybor", [None, "kontynuuj"])
def test_wyjscie_z_menu_zachowuje_tekst(okno, monkeypatch, wybor):
    def wybierz(dialog):
        dialog.wybrana = wybor
        return wx.ID_CANCEL if wybor is None else wx.ID_OK

    monkeypatch.setattr(start_okno.OknoNawigacji, "ShowModal", wybierz)
    tekst = okno.aktualny_wzor[:3]
    okno.wejscie.SetValue(tekst)
    okno.pokaz_start()
    assert okno.wejscie.GetValue() == tekst
    assert okno.przerwa_od is None


def test_wylaczony_ekran_startowy(okno, monkeypatch):
    ustawienia.zmien(logika.sciezka_ustawien(), ekran_startowy=False)
    wywolane = []
    monkeypatch.setattr(okno, "zaproponuj_pierwsze_kroki", lambda: wywolane.append(True))
    okno.pokaz_start(start_programu=True)
    assert wywolane == [True]


def test_wizualny_postep_i_blad(okno):
    wzor = okno.aktualny_wzor
    assert not okno.klawiatura_widok.AcceptsFocusFromKeyboard()
    assert okno.postep_lekcji.GetRange() == len(wzor)
    okno.wejscie.SetValue(wzor[:3])
    assert okno.postep_lekcji.GetValue() == 3
    assert okno.klawiatura_widok.aktywne == mapa.aktywne_klawisze(wzor[3])
    zly = "q" if wzor[3] != "q" else "x"
    okno.wejscie.SetValue(wzor[:3] + zly)
    assert okno.postep_lekcji.GetValue() == 3
    assert okno.klawiatura_widok.blad
    assert okno.klawiatura_widok.aktywne == mapa.aktywne_klawisze(wzor[3])


def test_dyktando_nie_zdradza_znaku(okno):
    okno.start_dyktando()
    assert okno.klawiatura_widok.ukryty
    assert not okno.klawiatura_widok.aktywne
    assert not okno.postep_lekcji.IsShown()
    assert okno.postep_lekcji.GetValue() == 0
    glos = []
    okno.wypowiedz = glos.append
    okno.powiedz_klawisz()
    assert glos == [mapa.wskazowka("", True)]
    okno.powtorz_lekcje()
    assert okno.postep_lekcji.IsShown()


def test_widocznosc_klawiatury_zapisywana(okno):
    okno.przelacz_klawiature()
    assert not okno.klawiatura_widok.IsShown()
    assert not okno.GetMenuBar().IsChecked(menu.ID_WIZUALNA_KLAWIATURA)
    assert not logika.wczytaj_ustawienia()["wizualna_klawiatura"]
    okno.przelacz_klawiature()
    assert okno.klawiatura_widok.IsShown()
    assert logika.wczytaj_ustawienia()["wizualna_klawiatura"]


def test_pelny_ekran_zachowuje_menu(okno, monkeypatch):
    wywolania = []
    monkeypatch.setattr(okno, "IsShown", lambda: True)
    monkeypatch.setattr(okno, "IsFullScreen", lambda: bool(wywolania and wywolania[-1][0]))
    monkeypatch.setattr(okno, "ShowFullScreen", lambda *args: wywolania.append(args))
    okno.przelacz_pelny_ekran()
    okno.przelacz_pelny_ekran()
    assert [w[0] for w in wywolania] == [True, False]
    assert not wywolania[0][1] & wx.FULLSCREEN_NOMENUBAR


@pytest.mark.parametrize("wybor", ["kontynuuj", "od_poczatku"])
def test_pierwsze_uruchomienie_oferuje_samouczek(okno, monkeypatch, wybor):
    def wybierz(dialog):
        dialog.wybrana = wybor
        return wx.ID_OK

    monkeypatch.setattr(start_okno.OknoNawigacji, "ShowModal", wybierz)
    wywolane = []
    monkeypatch.setattr(okno, "zaproponuj_pierwsze_kroki", lambda: wywolane.append(True))
    okno.wczytaj_lekcje(2)
    okno.pokaz_start(start_programu=True)
    assert wywolane == [True]
    assert okno.wybor.GetSelection() == (0 if wybor == "od_poczatku" else 2)


def test_zapis_opcji_interfejsu_w_ustawieniach(okno):
    import ustawienia_okno
    with ustawienia_okno.UstawieniaOkno(okno, okno.zastosuj_ustawienia) as dialog:
        dialog.ekran_startowy_check.SetValue(False)
        dialog.wizualna_klawiatura_check.SetValue(False)
        dialog.zapisz()
    u = logika.wczytaj_ustawienia()
    assert not u["ekran_startowy"]
    assert not u["wizualna_klawiatura"]
    assert not okno.klawiatura_widok.IsShown()
