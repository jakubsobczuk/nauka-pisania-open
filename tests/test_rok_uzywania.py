"""K37: rok używania. 5000 wpisów historii i 200 własnych lekcji, granica 3 s.

Bez okien na ekranie, mowy i dźwięku. Czynności, których menu jeszcze nie ma,
są pomijane. Czasy widać po uruchomieniu z -s. Pomiar innej kopii programu:
zmienna KOPIA (folder) i uruchomienie tego pliku z dowolnego miejsca.
"""

import json
import os
import random
import sys
import time
from datetime import datetime, timedelta

import pytest

if os.environ.get("KOPIA"):
    sys.path.insert(0, os.environ["KOPIA"])

import wx  # noqa: E402

import dzwieki  # noqa: E402
import logika  # noqa: E402
import menu  # noqa: E402
import okno as okno_mod  # noqa: E402
from lekcje import LEKCJE  # noqa: E402

GRANICA_S = 3.0
WPISY, WLASNE = 5000, 200


def przygotuj_rok(katalog):
    """Historia z całego roku, rekordy i własne lekcje w katalogu danych."""
    los = random.Random(37)
    nazwy = [nazwa for nazwa, _ in LEKCJE]
    wlasne = ["Moja lekcja {}".format(i + 1) for i in range(WLASNE)]
    poczatek = datetime(2026, 1, 1, 8)
    linie = []
    for i in range(WPISY):
        znaki = los.randint(40, 300)
        bledy = los.randint(0, 9)
        sekundy = los.randint(20, 400)
        wpis = {
            "data": (poczatek + timedelta(days=364 * i / WPISY,
                                          minutes=i % 600)
                     ).isoformat(timespec="seconds"),
            "lekcja": los.choice(nazwy + wlasne),
            "czas_s": sekundy,
            "znaki": znaki,
            "bledy": bledy,
            "bledy_znaki": {z: 1 for z in los.sample("asdfjklqwerty", bledy)},
            "celnosc": round(100 * (znaki - bledy) / znaki, 1),
            "znaki_na_minute": round(60 * znaki / sekundy, 1),
        }
        linie.append(json.dumps(wpis, ensure_ascii=False))
    tresc = "\n".join(linie) + "\n"
    logika.sciezka_historii().write_text(tresc, encoding="utf-8")
    logika.sciezka_postepow().write_text(tresc, encoding="utf-8")
    logika.sciezka_wynikow().write_text(
        json.dumps({n: [95.0, 120.0] for n in nazwy + wlasne},
                   ensure_ascii=False), encoding="utf-8")
    logika.sciezka_ustawien().with_name("moje_lekcje.txt").write_text(
        "".join("{}|ala ma kota i psa numer {}\n".format(n, i)
                for i, n in enumerate(wlasne)), encoding="utf-8")


@pytest.fixture
def rok(tmp_path, monkeypatch):
    monkeypatch.setattr(okno_mod, "MOWIE", False)
    monkeypatch.setattr(dzwieki, "WYCISZ", True, raising=False)
    try:
        import winsound
        for nazwa in ("Beep", "PlaySound", "MessageBeep"):
            monkeypatch.setattr(winsound, nazwa, lambda *a, **k: None)
    except ImportError:
        pass
    monkeypatch.setattr(wx.Frame, "Show", lambda s, show=True: False)
    monkeypatch.setattr(wx.Dialog, "Show", lambda s, show=True: False)
    for klasa in (wx.Dialog, wx.MessageDialog, wx.FileDialog,
                  wx.TextEntryDialog):
        monkeypatch.setattr(klasa, "ShowModal", lambda d: wx.ID_CANCEL)
    monkeypatch.setattr(wx, "MessageBox", lambda *a, **k: wx.OK)
    poprzedni = logika._katalog_danych
    logika.ustaw_katalog_danych(tmp_path)
    przygotuj_rok(tmp_path)
    app = wx.GetApp() or wx.App()
    okna = []
    yield okna
    for okno in okna:
        okno.Destroy()
    logika.ustaw_katalog_danych(poprzedni)
    del app


def zmierz(nazwa, czynnosc):
    start = time.perf_counter()
    wynik = czynnosc()
    czas = time.perf_counter() - start
    print("CZAS {}: {:.3f} s".format(nazwa, czas))
    assert czas < GRANICA_S, "{}: {:.2f} s".format(nazwa, czas)
    return wynik


def nowe(okna):
    okna.append(okno_mod.GlowneOkno())
    return okna[-1]


def test_start_okna(rok):
    zmierz("start okna", lambda: nowe(rok))


@pytest.mark.parametrize("skrot, nazwa_id", [
    ("Ctrl+S", "ID_PODSUMOWANIE"),
    ("Ctrl+B", "ID_STATYSTYKI"),
    ("Ctrl+Shift+B", "ID_RAPORT"),
    ("Ctrl+P", "ID_CO_DALEJ"),
    ("Ctrl+G", "ID_TRENING"),
])
def test_czynnosc_z_menu(rok, skrot, nazwa_id):
    ident = getattr(menu, nazwa_id, None)
    o = nowe(rok)
    pasek = o.GetMenuBar()
    if ident is None or pasek is None or pasek.FindItemById(ident) is None:
        pytest.skip("nie ma jeszcze {} w menu".format(skrot))
    przed = o.komunikat_pole.GetValue()
    zdarzenie = wx.CommandEvent(wx.EVT_MENU.evtType[0], ident)
    assert zmierz(skrot, lambda: o.GetEventHandler().ProcessEvent(zdarzenie))
    if nazwa_id in ("ID_PODSUMOWANIE", "ID_STATYSTYKI", "ID_TRENING"):
        assert o.komunikat_pole.GetValue() != przed


def test_ukonczenie_lekcji(rok):
    o = nowe(rok)
    wzor = o.aktualny_wzor
    for znak in wzor[:-1]:
        o.wejscie.AppendText(znak)
    zmierz("ukończenie lekcji", lambda: o.wejscie.AppendText(wzor[-1]))
    assert o.cwiczenie.ukonczone
