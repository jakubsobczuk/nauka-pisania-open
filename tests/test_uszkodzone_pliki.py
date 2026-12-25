"""Zepsute pliki danych nie wywracają programu.

Po awarii prądu albo ręcznej edycji pliki w katalogu danych bywają puste,
ucięte albo pełne śmieci. Program ma się uruchomić, dać przejść całe menu
i zaliczyć lekcję. Bez okien na ekranie, mowy i dźwięku. Inna kopia
programu: zmienna KOPIA. Dopóki menu nie jest kompletne (kolejka zadań
w toku, w tym odporność odczytu plików), testy są pomijane.
"""

import os
import subprocess
import sys
import webbrowser

import pytest

if os.environ.get("KOPIA"):
    sys.path.insert(0, os.environ["KOPIA"])

import wx  # noqa: E402

import dzwieki  # noqa: E402
import logika  # noqa: E402
import menu  # noqa: E402
import okno as okno_mod  # noqa: E402

# Kompletne menu znaczy, że kolejka Programisty doszła do końca.
pytestmark = pytest.mark.skipif(
    not all(hasattr(okno_mod.GlowneOkno, pozycja[2])
            for _, pozycje in menu.MENU for pozycja in pozycje if pozycja),
    reason="program jeszcze w budowie: brakuje pozycji menu")

PLIKI = ("ustawienia.json", "wyniki.json", "wyniki.jsonl", "postepy.jsonl",
         "moje_lekcje.txt", "zakladki.json", "osiagniecia.json")

SMIECI = {
    "pusty": b"",
    "binarny": bytes(range(256)) * 20,
    "uciety_json": b'{"skala": 200, "motyw": "cie',
    "lista_zamiast_slownika": b"[1, 2, 3]\n",
    "zle_typy": (b'{"skala": "duzo", "motyw": 7, "mowa": "tak", '
                 b'"cel_dzienny": -5, "oglaszanie": null}\n'),
    "liczby_bez_sensu": (
        b'{"data": "kiedys", "lekcja": 5, "celnosc": 1e999, '
        b'"znaki_na_minute": NaN, "czas_s": -1, "znaki": "x", '
        b'"bledy_znaki": [1]}\n'
        b'{"data": null, "celnosc": "100", "bledy_znaki": {"a": 1e999}}\n'),
    "gleboki": b"[" * 100000,
    "same_kreski": b"|||\n|tekst\nnazwa|\n",
    "katalog": None,  # w miejscu pliku stoi folder
}


@pytest.fixture
def program(tmp_path, monkeypatch):
    monkeypatch.setattr(okno_mod, "MOWIE", False)
    monkeypatch.setattr(dzwieki, "WYCISZ", True, raising=False)
    try:
        import winsound
        for nazwa in ("Beep", "PlaySound", "MessageBeep"):
            monkeypatch.setattr(winsound, nazwa, lambda *a, **k: None)
    except ImportError:
        pass
    monkeypatch.setattr(os, "startfile", lambda *a, **k: None, raising=False)
    monkeypatch.setattr(webbrowser, "open", lambda *a, **k: True)
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: None)
    monkeypatch.setattr(wx.Frame, "Show", lambda s, show=True: False)
    monkeypatch.setattr(wx.Dialog, "Show", lambda s, show=True: False)
    for klasa in (wx.Dialog, wx.MessageDialog, wx.FileDialog,
                  wx.TextEntryDialog):
        monkeypatch.setattr(klasa, "ShowModal", lambda d: wx.ID_CANCEL)
    monkeypatch.setattr(wx, "MessageBox", lambda *a, **k: wx.OK)
    poprzedni = logika._katalog_danych
    logika.ustaw_katalog_danych(tmp_path)
    app = wx.GetApp() or wx.App()
    okna = []
    yield tmp_path, okna
    for okno in okna:
        okno.Destroy()
    logika.ustaw_katalog_danych(poprzedni)
    del app


def pozycje_menu(pasek):
    """Numery wszystkich pozycji menu, także z podmenu, bez Zakończ."""
    def idz(menu):
        for pozycja in menu.GetMenuItems():
            if pozycja.GetSubMenu():
                yield from idz(pozycja.GetSubMenu())
            elif not pozycja.IsSeparator() and pozycja.GetId() != wx.ID_EXIT:
                yield pozycja.GetId(), pozycja.GetItemLabelText()

    for numer in range(pasek.GetMenuCount()):
        yield from idz(pasek.GetMenu(numer))


@pytest.mark.parametrize("rodzaj", list(SMIECI))
def test_program_dziala_z_zepsutymi_plikami(program, rodzaj):
    katalog, okna = program
    for nazwa in PLIKI:
        if SMIECI[rodzaj] is None:
            (katalog / nazwa).mkdir()
        else:
            (katalog / nazwa).write_bytes(SMIECI[rodzaj])
    okno = okno_mod.GlowneOkno()
    okna.append(okno)
    pozycje = list(pozycje_menu(okno.GetMenuBar()))
    assert pozycje
    for ident, _ in pozycje:
        zdarzenie = wx.CommandEvent(wx.EVT_MENU.evtType[0], ident)
        okno.GetEventHandler().ProcessEvent(zdarzenie)
    # Po przejściu menu zwykła lekcja nadal daje się zaliczyć.
    okno.wczytaj_lekcje(0)
    for znak in okno.aktualny_wzor:
        okno.wejscie.AppendText(znak)
    assert okno.cwiczenie.ukonczone
    assert okno.komunikat_pole.GetValue()
