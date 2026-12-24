"""Testy dużego podglądu tekstu."""

import pytest
import wx

import motyw
import podglad


@pytest.fixture(scope="module")
def app():
    aplikacja = wx.App.Get() or wx.App(False)
    yield aplikacja


@pytest.fixture
def okno(app, monkeypatch):
    monkeypatch.setattr(motyw, "kontrast_windows", lambda: False)
    ramka = wx.Frame(None, size=(600, 300))
    ramka.podglad = podglad.Podglad(ramka)
    ramka.SendSizeEvent()
    yield ramka
    ramka.Destroy()
    wx.Yield()


@pytest.mark.parametrize("tekst", [
    "", "a", "ala ma kota", "bardzodlugieslowobezspacji i krótkie",
    "  dwie  spacje  ", "zażółć gęślą jaźń"])
@pytest.mark.parametrize("szerokosc", [0, 1, 5, 11, 80])
def test_podzial_pokrywa_caly_tekst(tekst, szerokosc):
    wiersze = podglad.podziel(tekst, szerokosc)
    assert "".join(tekst[a:b] for a, b in wiersze) == tekst
    assert all(0 < b - a <= max(1, szerokosc) for a, b in wiersze)


def test_podzial_lamie_po_spacji():
    tekst = "ala ma kota"
    assert [tekst[a:b] for a, b in podglad.podziel(tekst, 8)] == ["ala ma ", "kota"]


@pytest.mark.parametrize("wpisane, wynik", [
    ("", (0, False)), ("al", (2, False)), ("ax", (1, True)),
    ("axa", (1, True)), ("ala", (3, False)), ("alaz", (3, True))])
def test_polozenie(wpisane, wynik):
    assert podglad.polozenie(wpisane, "ala") == wynik


def test_polozenie_ignoruje_wielkosc():
    assert podglad.polozenie("AL", "ala", True) == (2, False)
    assert podglad.polozenie("AL", "ala", False) == (0, True)


def test_nie_bierze_fokusu(okno):
    assert okno.podglad.AcceptsFocus() is False
    assert okno.podglad.AcceptsFocusFromKeyboard() is False


def test_biezacy_wiersz_zawsze_widoczny(okno):
    p = okno.podglad
    wzorzec = "ala ma kota i psa oraz chomika"
    for ile in (1, 2, 3, 50):
        for pozycja in range(len(wzorzec)):
            p.ustaw(wzorzec, wzorzec[:pozycja])
            widoczne = p.wiersze_na_ekranie(8, ile)
            assert len(widoczne) <= ile
            assert any(a <= pozycja < b for a, b in widoczne)
    p.ustaw("")
    assert p.wiersze_na_ekranie(8, 3) == []


def obraz(p):
    """Maluje podgląd do pamięci i zwraca zbiór kolorów pikseli."""
    p.Refresh()
    bitmapa = wx.Bitmap(*p.GetClientSize())
    pamiec = wx.MemoryDC(bitmapa)
    oryginal = wx.AutoBufferedPaintDC
    wx.AutoBufferedPaintDC = lambda okno: pamiec
    try:
        p._rysuj(None)
    finally:
        wx.AutoBufferedPaintDC = oryginal
    pamiec.SelectObject(wx.NullBitmap)
    return bytes(bitmapa.ConvertToImage().GetData())


def test_rysowanie_pokazuje_postep_i_blad_nie_tylko_kolorem(okno):
    p = okno.podglad
    motyw.zastosuj(okno, "zolty", 100)
    p.ustaw("ala ma", "")
    start = obraz(p)
    p.ustaw("ala ma", "al")
    postep = obraz(p)
    p.ustaw("ala ma", "alx")
    blad = obraz(p)
    assert len({start, postep, blad}) == 3
    # Ta sama pozycja i te same dwa kolory motywu, więc różni je kształt.
    piksele = [{obrazek[i:i + 3] for i in range(0, len(obrazek), 3)}
               for obrazek in (postep, blad)]
    assert bytes(motyw.ZOLTY) in piksele[0] and bytes(motyw.CZARNY) in piksele[0]
    assert bytes(motyw.ZOLTY) in piksele[1] and bytes(motyw.CZARNY) in piksele[1]


def test_spacja_do_wpisania_ma_widoczny_znak(okno):
    p = okno.podglad
    motyw.zastosuj(okno, "zolty", 100)
    p.ustaw("a b", "a")
    dane = obraz(p)
    szer_okna = p.GetClientSize().width
    pamiec = wx.MemoryDC(wx.Bitmap(10, 10))
    pamiec.SetFont(p.GetFont())
    szer, wys = pamiec.GetTextExtent("M")
    komorka = [dane[3 * (y * szer_okna + x):3 * (y * szer_okna + x) + 3]
               for y in range(p.MARGINES, p.MARGINES + wys)
               for x in range(p.MARGINES + szer, p.MARGINES + 2 * szer)]
    ciemne = komorka.count(bytes(motyw.CZARNY))
    assert 0 < ciemne < len(komorka) / 3


def test_dyktando_nie_zdradza_tekstu(okno):
    p = okno.podglad
    p.ustaw("ala ma", "", ukryty=True)
    pierwszy = obraz(p)
    p.ustaw("zupełnie inny", "", ukryty=True)
    assert obraz(p) == pierwszy
    p.ustaw("ala ma", "")
    assert obraz(p) != pierwszy


def test_skala_powieksza_czcionke(okno):
    p = okno.podglad
    przed = p.GetFont().GetFractionalPointSize()
    motyw.zastosuj(okno, "ciemny", 200)
    assert p.GetFont().GetFractionalPointSize() == pytest.approx(2 * przed, abs=0.6)
    assert p.kolory == motyw.MOTYWY["ciemny"]
