"""Testy wyglądu: kontrast, skala czcionek, przywracanie kolorów systemu."""

import pytest
import wx

import motyw
import ustawienia


@pytest.fixture(scope="module")
def app():
    aplikacja = wx.App.Get() or wx.App(False)
    yield aplikacja


@pytest.fixture
def ramka(app, monkeypatch):
    monkeypatch.setattr(motyw, "kontrast_windows", lambda: False)
    okno = wx.Frame(None, size=(500, 400))
    panel = wx.Panel(okno)
    okno.etykieta = wx.StaticText(panel, label="Tekst:")
    okno.pole = wx.TextCtrl(panel, style=wx.TE_MULTILINE)
    okno.przycisk = wx.Button(panel, label="Dalej")
    okno.panel = panel
    uklad = wx.BoxSizer(wx.VERTICAL)
    for kontrolka in (okno.etykieta, okno.pole, okno.przycisk):
        uklad.Add(kontrolka, 0, wx.ALL, 5)
    panel.SetSizer(uklad)
    okno.SendSizeEvent()  # bez Show panel nie zna jeszcze rozmiaru okna
    yield okno
    okno.Destroy()
    wx.Yield()


def rozmiar(kontrolka):
    return kontrolka.GetFont().GetFractionalPointSize()


def test_kontrast_wzorcowe_wartosci():
    assert motyw.kontrast((0, 0, 0), (255, 255, 255)) == pytest.approx(21.0)
    assert motyw.kontrast((9, 9, 9), (9, 9, 9)) == pytest.approx(1.0)
    assert motyw.kontrast((119, 119, 119), (255, 255, 255)) == pytest.approx(
        4.48, abs=0.01)


@pytest.mark.parametrize("nazwa", [n for n, p in motyw.MOTYWY.items() if p])
def test_palety_sa_czytelne(nazwa):
    p = motyw.MOTYWY[nazwa]
    for tekst, tlo in ((p.tekst, p.tlo), (p.pole_tekst, p.pole_tlo),
                       (p.wyroznienie_tekst, p.wyroznienie_tlo),
                       (p.blad, p.pole_tlo), (p.blad, p.tlo)):
        assert motyw.kontrast(tekst, tlo) >= 7
    assert motyw.kontrast(p.fokus, p.tlo) >= 3
    assert motyw.kontrast(p.fokus, p.pole_tlo) >= 3
    assert motyw.kontrast(p.wyroznienie_tlo, p.pole_tlo) >= 7


def test_nazwy_obejmuja_wszystkie_motywy():
    assert [klucz for klucz, _ in motyw.NAZWY] == list(motyw.MOTYWY)
    assert len({nazwa for _, nazwa in motyw.NAZWY}) == len(motyw.MOTYWY)


@pytest.mark.parametrize("wartosc, wynik", [
    ("ciemny", "ciemny"), ("nieznany", "systemowy"), (None, "systemowy"),
    (5, "systemowy"), ([], "systemowy")])
def test_popraw_motyw(wartosc, wynik):
    assert motyw.popraw_motyw(wartosc) == wynik


@pytest.mark.parametrize("wartosc, wynik", [
    (150, 150), (140, 150), (1, 100), (9999, 300), ("150", 100), (None, 100),
    (True, 100), (float("nan"), 100), (float("inf"), 100)])
def test_popraw_skale(wartosc, wynik):
    assert motyw.popraw_skale(wartosc) == wynik


def test_zmien_skale_nie_wychodzi_poza_zakres():
    assert motyw.zmien_skale(100, 1) == 125
    assert motyw.zmien_skale(100, -1) == 100
    assert motyw.zmien_skale(300, 1) == 300
    assert motyw.zmien_skale("zle", 1) == 125


def test_kontrast_windows_zwraca_bool():
    assert isinstance(motyw.kontrast_windows(), bool)


def test_motyw_kontrastowy_windows_ma_pierwszenstwo(monkeypatch):
    monkeypatch.setattr(motyw, "kontrast_windows", lambda: True)
    assert motyw.paleta("ciemny") is None


def test_skala_nie_kumuluje_sie_i_wraca(ramka):
    przed = [rozmiar(k) for k in (ramka.etykieta, ramka.pole, ramka.przycisk)]
    for _ in range(3):
        motyw.zastosuj(ramka, "systemowy", 200)
    po = [rozmiar(k) for k in (ramka.etykieta, ramka.pole, ramka.przycisk)]
    assert po == pytest.approx([2 * r for r in przed], abs=0.6)
    motyw.zastosuj(ramka, "systemowy", 100)
    assert [rozmiar(k) for k in (ramka.etykieta, ramka.pole, ramka.przycisk)
            ] == pytest.approx(przed, abs=0.1)


def test_kolory_i_powrot_do_systemowych(ramka):
    przed = [(k.GetBackgroundColour(), k.GetForegroundColour())
             for k in (ramka.panel, ramka.etykieta, ramka.pole, ramka.przycisk)]
    motyw.zastosuj(ramka, "zolty", 100)
    assert ramka.pole.GetForegroundColour().Get()[:3] == motyw.ZOLTY
    assert ramka.pole.GetBackgroundColour().Get()[:3] == motyw.CZARNY
    assert ramka.etykieta.GetForegroundColour().Get()[:3] == motyw.ZOLTY
    motyw.zastosuj(ramka, "systemowy", 100)
    assert przed == [(k.GetBackgroundColour(), k.GetForegroundColour())
                     for k in (ramka.panel, ramka.etykieta, ramka.pole,
                               ramka.przycisk)]


def test_dialog_potomny_nie_jest_skalowany_podwojnie(ramka):
    dialog_przed = wx.Dialog(ramka)
    wzorzec = rozmiar(wx.StaticText(dialog_przed, label="x"))
    dialog_przed.Destroy()
    motyw.zastosuj(ramka, "ciemny", 200)
    dialog = wx.Dialog(ramka)
    tekst = wx.StaticText(dialog, label="x")
    motyw.zastosuj(ramka, "ciemny", 200)
    assert rozmiar(tekst) == pytest.approx(wzorzec, abs=0.1)
    motyw.zastosuj(dialog, "ciemny", 200)
    assert rozmiar(tekst) == pytest.approx(2 * wzorzec, abs=0.6)
    dialog.Destroy()


def test_tresc_i_kursor_zostaja(ramka):
    ramka.pole.SetValue("zażółć gęślą")
    ramka.pole.SetInsertionPoint(5)
    zmiany = []
    ramka.pole.Bind(wx.EVT_TEXT, lambda event: zmiany.append(1))
    motyw.zastosuj(ramka, "ciemny", 300)
    assert ramka.pole.GetValue() == "zażółć gęślą"
    assert ramka.pole.GetInsertionPoint() == 5
    assert zmiany == []


@pytest.mark.parametrize("skala", [100, 200, 300])
def test_pole_miesci_zadana_liczbe_linii(ramka, skala):
    motyw.ustaw_linie(ramka.pole, 3)
    motyw.zastosuj(ramka, "systemowy", skala)
    assert ramka.pole.GetClientSize().height >= 3 * ramka.pole.GetCharHeight()


def test_dluga_etykieta_zawija_sie_zamiast_poszerzac_okno(ramka):
    etykieta = wx.StaticText(ramka.panel, label="Celność i prędkość " * 10,
                             style=wx.ST_NO_AUTORESIZE)
    ramka.panel.GetSizer().Add(etykieta, 0, wx.EXPAND | wx.ALL, 5)
    motyw.ustaw_linie(etykieta, 2)
    motyw.zastosuj(ramka, "systemowy", 300)
    assert etykieta.GetSize().width <= ramka.panel.GetClientSize().width
    assert etykieta.GetSize().height >= 2 * etykieta.GetCharHeight()


def test_okno_nie_wychodzi_poza_ekran(ramka):
    miejsce = wx.Display(0).GetClientArea().GetSize()
    motyw.rozmiar_okna(ramka, 9000, 9000)
    assert ramka.GetSize() == miejsce
    motyw.rozmiar_okna(ramka, 400, 300)
    assert ramka.GetSize() == ramka.FromDIP(wx.Size(400, 300))


def test_ustawienia_znaja_te_same_motywy_i_skale():
    for klucz in motyw.MOTYWY:
        assert ustawienia.waliduj({"motyw": klucz})[0]["motyw"] == klucz
    for skala in motyw.SKALE:
        assert ustawienia.waliduj({"skala": skala})[0]["skala"] == skala


def test_ramka_fokusu_otacza_aktywna_kontrolke(ramka, monkeypatch):
    znacznik = motyw.RamkaFokusu(ramka.panel)
    motyw.zastosuj(ramka, "ciemny", 100)
    assert znacznik.kolor.Get()[:3] == motyw.MOTYWY["ciemny"].fokus
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: ramka.pole))
    g = motyw.RamkaFokusu.GRUBOSC
    assert znacznik.prostokat() == ramka.pole.GetRect().Inflate(g, g)
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: None))
    assert znacznik.prostokat() is None
