"""Blad mowy trafia do dziennika (bez tresci), a okno mowi o tym tekstem."""
import pytest
import wx

import dzwieki
import dziennik
import logika
import okno as okno_mod


def test_zapisz_zdarzenie_dopisuje_linie_z_data(tmp_path):
    assert dziennik.zapisz_zdarzenie("Blad mowy: OSError", tmp_path) is True
    tresc = (tmp_path / dziennik.NAZWA).read_text(encoding="utf-8")
    assert tresc.rstrip().endswith("Blad mowy: OSError")
    assert tresc[:4].isdigit()


def test_zapisz_zdarzenie_nie_rzuca_przy_zlym_katalogu(tmp_path):
    plik = tmp_path / "plik"
    plik.write_text("x")
    assert dziennik.zapisz_zdarzenie("x", plik / "pod") is False


def test_zapisz_zdarzenie_skraca_i_czysci_opis(tmp_path):
    dziennik.zapisz_zdarzenie("a\nb\n" + "z" * 500, tmp_path)
    linie = (tmp_path / dziennik.NAZWA).read_text(encoding="utf-8").splitlines()
    assert len(linie) == 1 and len(linie[0]) < 160


def test_zapisz_zdarzenie_rotuje_duzy_plik(tmp_path):
    (tmp_path / dziennik.NAZWA).write_bytes(b"x" * (dziennik.LIMIT_BAJTOW + 1))
    assert dziennik.zapisz_zdarzenie("nowy", tmp_path)
    assert (tmp_path / dziennik.NAZWA_STAREGO).exists()


@pytest.fixture
def okno(tmp_path, monkeypatch):
    app = wx.App.Get() or wx.App(False)
    monkeypatch.setattr(okno_mod, "MOWIE", True)
    monkeypatch.setattr(dzwieki, "WYCISZ", True)
    logika.ustaw_katalog_danych(tmp_path)
    o = okno_mod.GlowneOkno()
    yield o, tmp_path
    o.timer.Stop()
    o.Destroy()
    logika.ustaw_katalog_danych(None)
    del app


class _Zepsute:
    def output(self, *a, **k):
        raise OSError("brak czytnika")

    def braille(self, *a, **k):
        pass


class _Dobre:
    def output(self, *a, **k):
        pass

    def braille(self, *a, **k):
        pass


def test_blad_mowy_pokazuje_notatke_raz_i_zapisuje_raz(okno):
    o, katalog = okno
    o.mowca._fabryka = lambda: _Zepsute()
    o.mowca._wyjscie = None
    o.komunikat_pole.SetValue("Poprawnie.")
    o.wypowiedz("raz")
    o.wypowiedz("dwa")
    wartosc = o.komunikat_pole.GetValue()
    assert wartosc.endswith(okno_mod.NOTATKA_BEZ_MOWY)
    assert wartosc.count(okno_mod.NOTATKA_BEZ_MOWY) == 1
    assert wartosc.startswith("Poprawnie.")
    dziennik_tresc = (katalog / dziennik.NAZWA).read_text(encoding="utf-8")
    assert dziennik_tresc.count("Blad mowy: OSError") == 1
    assert "brak czytnika" not in dziennik_tresc


def test_po_naprawie_mowy_notatka_moze_pojawic_sie_ponownie(okno):
    o, katalog = okno
    o.mowca._fabryka = lambda: _Zepsute()
    o.mowca._wyjscie = None
    o.wypowiedz("x")
    assert o._mowa_zgloszona
    o.mowca._fabryka = lambda: _Dobre()
    o.mowca._wyjscie = None
    o.wypowiedz("y")
    assert not o._mowa_zgloszona
    o.mowca._fabryka = lambda: _Zepsute()
    o.mowca._wyjscie = None
    o.komunikat_pole.SetValue("Dalej.")
    o.wypowiedz("z")
    assert o.komunikat_pole.GetValue().endswith(okno_mod.NOTATKA_BEZ_MOWY)
    dziennik_tresc = (katalog / dziennik.NAZWA).read_text(encoding="utf-8")
    assert dziennik_tresc.count("Blad mowy: OSError") == 2
