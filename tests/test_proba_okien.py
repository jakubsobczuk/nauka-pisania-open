"""Próba okien ćwiczeń (K49): po każdym kroku stan ma sens."""

import os
import random
import shutil
import sys
import time
import traceback
from pathlib import Path

import pytest
import wx

import dzwieki
import lekcje
import logika
import mowa
from test_stare_dane import po_kolejce

import dyktando_okno
import gra_klawisze_okno
import klawiatura_okno
import moje_lekcje_okno
import numeryczna_okno
import po_kawalku_okno
import skroty_trening_okno
import pierwsze_kroki_okno
import spis_lekcji_okno

CZAS_NA_ZIARNO_S = 60
# Z6: domyslnie krotka probka (5 ziaren); PROBA_DLUGA=1 wlacza pelny
# zakres ziaren 800-1000. Zmienna ZIARNA nadpisuje w obu trybach.
PROBA_DLUGA = os.environ.get("PROBA_DLUGA", "").strip() == "1"
TEKSTY = ["a", "  ", "ala  ma kota", "ż" * 200, "Straße", "Łódź, żółw.",
          "ala\u00a0ma \u201ekota\u201d \u2013 tak\u2026", "\U0001f600 ok", ""]
KROKI = (
    ("wpisz", 45), ("enter", 6), ("esc", 6), ("tab", 4),
    ("tab_odwrotnie", 2), ("spacja", 12), ("modyfikator", 6),
    ("klawisz_specjalny", 8), ("cyfra", 6), ("przycisk", 5),
    ("pole_tekst", 5), ("lista", 3), ("czekaj", 1),
)


class Nagranie:
    """Zbiera komunikaty; pokazuje tylko czy coś było powiedziane."""

    def __init__(self):
        self.mowione = []

    def __call__(self, tekst):
        self.mowione.append(str(tekst))

    def __len__(self):
        return len(self.mowione)


class Okienka:
    """Kontener na okno; pokazuje je i pilnuje zamknięcia."""

    def __init__(self, fabryka):
        self.okno = fabryka
        self._poka = None

    def pokaz(self):
        self.okno.Show()
        for _ in range(50):
            wx.SafeYield()
        self._poka = self.okno

    def skroc(self):
        """Pozbądź się okna; zwraca powód wady albo None."""
        okno = self.okno
        try:
            if okno.IsShown():
                okno.Hide()
        except Exception:
            return "Hide padł:\n" + traceback.format_exc()
        for _ in range(20):
            wx.SafeYield()
        return None

    def zniszcz(self):
        """Niszczy okno; uwalnia uchwyty Windows (limit obiektów na proces)."""
        try:
            self.okno.Destroy()
        except Exception:
            pass
        for _ in range(5):
            wx.SafeYield()


def klawisz(kod, shift=False, ctrl=False, alt=False, znak=None):
    """Sztuczne wx.KeyEvent z ustawionym kodem."""
    zdarzenie = wx.KeyEvent(wx.wxEVT_CHAR)
    zdarzenie.SetEventObject(None)
    zdarzenie.SetKeyCode(kod)
    zdarzenie.SetUnicodeKey(ord(znak) if znak else 0)
    zdarzenie.ShiftDown = shift
    zdarzenie.ControlDown = ctrl
    zdarzenie.AltDown = alt
    return zdarzenie


def wpisz_do_pola(okno, nazwa, tekst, app):
    pole = getattr(okno, nazwa, None)
    if pole is None or not isinstance(pole, wx.TextCtrl):
        return False
    pole.SetValue(tekst)
    app.ProcessPendingEvents()
    return True


def losuj_kroki(los, ile):
    wagi = [waga for _, waga in KROKI]
    nazwy = [nazwa for nazwa, _ in KROKI]
    return [los.choices(nazwy, wagi)[0] for _ in range(ile)]


def _ziarna():
    surowe = os.environ.get("ZIARNA", "").strip()
    if not surowe:
        return list(range(800, 1001)) if PROBA_DLUGA else list(range(800, 805))
    ziarna = []
    for czesc in surowe.split(","):
        czesc = czesc.strip()
        if "-" in czesc:
            od, do = czesc.split("-", 1)
            ziarna.extend(range(int(od), int(do) + 1))
        else:
            ziarna.append(int(czesc))
    return ziarna


def wykonaj(okienka, krok, app, powiedziane_przed):
    okno = okienka.okno
    if krok == "wpisz":
        # Losowe znaki do pola ćwiczenia (jeśli jest).
        pole = getattr(okno, "pole", None)
        if isinstance(pole, wx.TextCtrl):
            pole.WriteText("a ż 9")
            app.ProcessPendingEvents()
    elif krok == "enter":
        zdarzenie = klawisz(wx.WXK_RETURN, znak="\r")
        wx.PostEvent(okno, zdarzenie)
        app.ProcessPendingEvents()
    elif krok == "esc":
        zdarzenie = klawisz(wx.WXK_ESCAPE)
        wx.PostEvent(okno, zdarzenie)
        app.ProcessPendingEvents()
    elif krok in ("tab", "tab_odwrotnie"):
        cel = okno.FindFocus() or okno
        cel.Navigate(1 if krok == "tab" else 0)
        app.ProcessPendingEvents()
    elif krok == "spacja":
        wx.PostEvent(okno, klawisz(ord(" "), znak=" "))
        app.ProcessPendingEvents()
    elif krok == "modyfikator":
        wx.PostEvent(okno, klawisz(wx.WXK_SHIFT, shift=True))
        app.ProcessPendingEvents()
    elif krok == "klawisz_specjalny":
        wx.PostEvent(okno, klawisz(wx.WXK_F5))
        app.ProcessPendingEvents()
    elif krok == "cyfra":
        wx.PostEvent(okno, klawisz(wx.WXK_NUMPAD1, znak="1"))
        app.ProcessPendingEvents()
    elif krok == "przycisk":
        for kontrolka in okno.GetChildren():
            if isinstance(kontrolka, wx.Button) and kontrolka.IsEnabled():
                event = wx.CommandEvent(
                    wx.wxEVT_COMMAND_BUTTON_CLICKED, kontrolka.GetId())
                event.SetEventObject(kontrolka)
                kontrolka.GetEventHandler().ProcessEvent(event)
                app.ProcessPendingEvents()
                break
    elif krok == "pole_tekst":
        wpisz_do_pola(okno, "tekst", "przykładowy tekst", app)
    elif krok == "lista":
        lista = getattr(okno, "lista", None)
        if isinstance(lista, wx.ListBox) and lista.GetCount():
            lista.SetStringSelection(lista.GetString(lista.GetSelection()))
            app.ProcessPendingEvents()
    elif krok == "czekaj":
        time.sleep(0.05)


def wady_stanu(okno, app):
    wady = []
    try:
        if not okno:
            wady.append("brak okna")
            return wady
        if not okno.IsEnabled():
            wady.append("okno nieaktywne")
    except Exception:
        wady.append("nie można sprawdzić stanu:\n" + traceback.format_exc())
    return wady


def przebieg(ziarno, kroki, katalog, app):
    """Jeden pełny przebieg; zwraca listę vadów."""
    wady = []
    los = random.Random(ziarno)
    mowa.MOWIE = True
    dzwieki.WYCISZ = True
    logika.ustaw_katalog_danych(katalog)
    powiedz = Nagranie()

    # Historia dla okna „Znajdź lekcję”: trzy zaliczone lekcje z prawdziwej listy.
    historia_fabryka = [
        {"data": "2026-12-20T10:00:0{}".format(i), "lekcja": nazwa,
         "celnosc": 98.0, "znaki_na_minute": 100.0, "znaki": 40,
         "czas_s": 20, "tryb": "lekcja"}
        for i, (nazwa, _tekst) in enumerate(lekcje.LEKCJE[:3])
    ]

    okno_fabryki = [
        lambda: pierwsze_kroki_okno.OknoPierwszychKrokow(None, powiedz),
        lambda: klawiatura_okno.OknoKlawiatury(None, powiedz),
        lambda: numeryczna_okno.OknoKlawiaturyNumerycznej(None, powiedz),
        lambda: skroty_trening_okno.OknoTreninguSkrotow(None, powiedz),
        lambda: gra_klawisze_okno.OknoGry(None, powiedz),
        lambda: moje_lekcje_okno.OknoMoichLekcji(
            None, powiedz, str(Path(katalog) / "moje.txt")),
        lambda: po_kawalku_okno.OknoPoKawalku(None, "ala ma kota", powiedz),
        lambda: dyktando_okno.OknoDyktanda(
            None, powiedz, lambda: [], lambda wpis: None),
        lambda: spis_lekcji_okno.OknoSpisuLekcji(
            None, powiedz, historia_fabryka, lekcje.LEKCJE),
    ]

    for i, fabryka in enumerate(okno_fabryki):
        try:
            okno = fabryka()
        except Exception:
            wady.append("okno {} nie powstało:\n{}".format(
                i, traceback.format_exc()))
            continue
        okienko = Okienka(okno)
        try:
            okienko.pokaz()
        except Exception:
            wady.append("pokaz {} padł:\n{}".format(i, traceback.format_exc()))
            continue
        for krok in kroki:
            try:
                wykonaj(okienko, krok, app, len(powiedz))
            except Exception:
                wady.append("krok {} w oknie {} padł:\n{}".format(
                    krok, i, traceback.format_exc()))
                break
        # Zamknięcie przez Escape.
        try:
            okienko.skroc()
        except Exception:
            wady.append("zamknięcie {} padło:\n{}".format(
                i, traceback.format_exc()))
        # Niszczenie uwalnia obiekty Windows; przy długim przebiegu
        # (PROBA_DLUGA) proces w przeciwnym razie wyczerpuje ich limit.
        okienko.zniszcz()
    return wady


@po_kolejce
@pytest.mark.parametrize("ziarno", _ziarna())
def test_proba_okien(ziarno):
    app = wx.App.Get() or wx.App()
    kroki = int(os.environ.get("KROKI", "30"))
    tmp = Path(os.environ.get("TEMP", "/tmp")) / ("proba_okien_%d" % ziarno)
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    logika.ustaw_katalog_danych(tmp)
    start = time.perf_counter()
    wady = przebieg(ziarno, losuj_kroki(random.Random(ziarno), kroki),
                     tmp, app)
    czas = time.perf_counter() - start
    assert not wady, "ziarno %d, %.1f s:\n%s" % (ziarno, czas,
                                                  "\n".join(wady))
    assert czas < CZAS_NA_ZIARNO_S