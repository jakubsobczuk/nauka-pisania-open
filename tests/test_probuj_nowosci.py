"""Testy okienka z nowościami (nic nie pokazują na ekranie)."""
import pytest
import wx

import logika
import probuj_nowosci


@pytest.fixture
def app():
    return wx.App.Get() or wx.App()


def test_kazdy_przycisk_otwiera_swoje_okno(app, monkeypatch):
    otwarte = []
    monkeypatch.setattr(logika, "wczytaj_historie", lambda *a: [])
    monkeypatch.setattr(
        wx.Dialog, "ShowModal",
        lambda d: otwarte.append(d.GetTitle()) or wx.ID_CANCEL)
    okno = probuj_nowosci.OknoNowosci()
    for metoda in (okno.pierwsze_kroki, okno.klawiatura,
                   okno.po_slowie, okno.po_znaku, okno.skroty, okno.numeryczna,
                   okno.zlap_klawisz,
                   okno.dyktando, okno.lekcje, okno.plan,
                   okno.raport, okno.pomoc):
        metoda()
    assert otwarte == ["Pierwsze kroki", "Poznaj klawiaturę",
                       "Ćwiczenie po słowie", "Ćwiczenie po znaku", "Trening skrótów",
                       "Klawiatura numeryczna", "Złap klawisz",
                       "Dyktando z poziomami",
                       "Moje lekcje", "Co dalej?", "Raport postępów",
                       "Pomoc"]
    okno.Destroy()


def test_tekst_z_pliku_zakladki_w_katalogu_tymczasowym(app, monkeypatch):
    katalogi = []
    monkeypatch.setattr(
        probuj_nowosci.tekst_z_pliku_okno, "wybierz_fragment",
        lambda rodzic, katalog: katalogi.append(katalog))
    okno = probuj_nowosci.OknoNowosci()
    okno.z_pliku()
    assert katalogi == [okno.tymczasowy.name]
    okno.Destroy()


def test_proby_nie_zapisuja_na_dysku():
    with open(probuj_nowosci.__file__, encoding="utf-8") as plik:
        kod = plik.read()
    assert "zapisz_wynik" not in kod


def test_lekcja_z_listy_trafia_do_cwiczenia_po_slowie(app, monkeypatch):
    teksty = []

    class Atrapa:
        def __init__(self, rodzic, tekst, powiedz, tryb):
            teksty.append((tekst, tryb))

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def ShowModal(self):
            return wx.ID_CANCEL

    monkeypatch.setattr(probuj_nowosci.po_kawalku_okno, "OknoPoKawalku", Atrapa)
    okno = probuj_nowosci.OknoNowosci()
    lekcje_programu = probuj_nowosci.lekcje.LEKCJE
    assert okno.lekcja.GetStrings() == [nazwa for nazwa, _ in lekcje_programu]
    okno.po_slowie()
    okno.lekcja.SetSelection(3)
    okno.po_znaku()
    assert teksty == [(lekcje_programu[0][1], "slowo"),
                      (lekcje_programu[3][1], "znak")]
    # NVDA bierze nazwę listy z napisu utworzonego tuż przed nią.
    dzieci = list(okno.lekcja.GetParent().GetChildren())
    przed = dzieci[dzieci.index(okno.lekcja) - 1]
    assert przed.GetLabel() == probuj_nowosci.ETYKIETA_LEKCJI
    # Tab: po liście idzie przycisk, którego dotyczy.
    assert dzieci[dzieci.index(okno.lekcja) + 1].GetLabel() == "Ćwicz po &słowie"
    okno.Destroy()
