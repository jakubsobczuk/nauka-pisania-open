"""Próba losowa okna głównego (K45): po każdym kroku sprawdza, czy stan ma sens.

W zestawie testów leci jedno krótkie ziarno. Dłuższy przebieg:
    set ZIARNA=1-40
    set KROKI=400
    python -m pytest test_proba_losowa.py -s
Przy wadzie test wypisuje najkrótszą listę kroków, która ją powtarza.
Nic nie mówi, nie gra i nie otwiera okienek; dane są w katalogu tymczasowym.
"""

import json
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
import logika
import menu
import okno as m
import podrecznik
from test_stare_dane import po_kolejce

CZAS_NA_ZIARNO_S = 60
TEKSTY = ["a", "  ", "ala  ma kota", "ż" * 200, "Straße", "Łódź, żółw.",
          "ala\u00a0ma \u201ekota\u201d \u2013 tak\u2026", "\U0001f600 ok", ""]
# Nazwa kroku i jak często pada.
KROKI = (
    ("dobrze", 30), ("zle", 10), ("backspace", 8), ("wklej", 4), ("dokoncz", 7),
    ("enter", 9), ("ID_CZYTAJ_WZORZEC", 2), ("ID_CZYTAJ_DALEJ", 2),
    ("ID_STAN", 3), ("ID_POWTORZ_KOMUNIKAT", 2), ("ID_LITERUJ", 2),
    ("ID_PO_SLOWIE", 1), ("ID_PO_ZNAKU", 1), ("ID_COFNIJ", 5),
    ("ID_DYKTANDO", 4), ("ID_CAS_60", 2), ("ID_CAS_120", 1), ("czas_mija", 4),
    ("ID_WLASTY", 3), ("ID_Z_PLIKU", 2), ("ID_NASTEPNA", 2), ("ID_POWTORZ", 3),
    ("wybierz_lekcje", 3), ("ID_USTAWIENIA", 4), ("ignoruj", 2),
    ("ID_TRENING", 3), ("ID_TRAUDNE", 1), ("ID_PODSUMOWANIE", 1),
    ("ID_STATYSTYKI", 1), ("ID_CO_DALEJ", 1), ("ID_O_LEKCJI", 1),
    ("ID_EKSPORT", 1), ("ID_KOPIA_ZAPISZ", 1), ("ID_KOPIA_WCZYTAJ", 1),
    ("ID_RAPORT", 1), ("ID_MOJE_LEKCJE", 1), ("ID_DYKTANDO_POZIOMY", 1),
    ("ID_WIEKSZE", 1), ("ID_MNIEJSZE", 1),
)
# Kroki, po których komunikat o błędzie dotyczy tego, co stoi w polu.
PISANIE = ("dobrze", "zle", "backspace", "wklej", "dokoncz")


def losuj_kroki(ziarno, ile):
    """Lista (nazwa, liczba); z liczby krok bierze wszystkie swoje losowania."""
    los = random.Random(ziarno)
    nazwy, wagi = zip(*KROKI)
    return [(nazwa, los.randrange(10 ** 9))
            for nazwa in los.choices(nazwy, wagi, k=ile)]


class Nagranie:
    """Zamiast mowy i brajla."""

    mowione = []
    na_brajl = True

    def powiedz(self, tekst, przerwij=True):
        self.mowione.append(tekst)

    def glos_windows(self):
        return None

    def odswiez(self):
        pass


class Okienka:
    """Odpowiada za każde okienko od razu, bez pokazywania go."""

    def __init__(self, monkeypatch, katalog):
        self.katalog = katalog
        self.los = random.Random(0)
        self.sciezka = ""
        for klasa in (wx.Dialog, wx.MessageDialog, wx.FileDialog,
                      wx.TextEntryDialog):
            monkeypatch.setattr(klasa, "ShowModal",
                                lambda okno: self.odpowiedz(okno))
        monkeypatch.setattr(wx.FileDialog, "GetPath", lambda okno: self.sciezka)
        monkeypatch.setattr(wx.TextEntryDialog, "GetValue",
                            lambda okno: self.los.choice(TEKSTY))
        monkeypatch.setattr(wx, "MessageBox", lambda *a, **k: wx.OK)

    def odpowiedz(self, okno):
        los, nazwa = self.los, type(okno).__name__
        if isinstance(okno, wx.FileDialog):
            return self._plik(okno)
        if isinstance(okno, wx.TextEntryDialog):
            return wx.ID_OK if los.random() < 0.8 else wx.ID_CANCEL
        if isinstance(okno, wx.MessageDialog):
            return los.choice((wx.ID_YES, wx.ID_NO, wx.ID_CANCEL))
        if nazwa == "UstawieniaOkno" and los.random() < 0.8:
            for pole in ("kazdy_znak_check", "mowa_check", "ignoruj_check"):
                getattr(okno, pole).SetValue(los.random() < 0.5)
            for pole in ("oglaszanie_wybor", "motyw_wybor", "skala_wybor",
                         "cel_wybor"):
                wybor = getattr(okno, pole)
                wybor.SetSelection(los.randrange(wybor.GetCount()))
            okno.tryb_radio.SetSelection(los.choice((0, 0, 0, 1, 2)))
            okno.zapisz()
            return wx.ID_OK
        if nazwa == "OknoFragmentow":
            return wx.ID_OK if los.random() < 0.8 else wx.ID_CANCEL
        return wx.ID_CANCEL

    def _plik(self, okno):
        if self.los.random() < 0.3:
            return wx.ID_CANCEL
        if okno.HasFlag(wx.FD_SAVE):
            kopia = "kopia" in okno.GetWildcard().lower()
            self.sciezka = str(self.katalog / (
                "kopia.zip" if kopia else "wyniki.csv"))
        elif "zip" in okno.GetWildcard().lower():
            self.sciezka = str(self.katalog / "kopia.zip")
            if not os.path.exists(self.sciezka):
                return wx.ID_CANCEL
        else:
            plik = self.katalog / "ksiazka.txt"
            if not plik.exists():
                plik.write_text("Ala ma kota i psa, a kot ma dom. " * 30,
                                encoding="utf-8")
            self.sciezka = str(plik)
        return wx.ID_OK


def wyslij_menu(okno, ident):
    okno.GetEventHandler().ProcessEvent(
        wx.CommandEvent(wx.EVT_MENU.typeId, ident))


def wykonaj(okno, okienka, nazwa, liczba):
    los = random.Random(liczba)
    okienka.los = los
    pole, wzor = okno.wejscie, okno.aktualny_wzor
    teraz = pole.GetValue()
    pole.SetInsertionPointEnd()
    if nazwa == "dobrze":
        for znak in wzor[len(teraz):len(teraz) + los.randint(1, 25)]:
            pole.AppendText(znak)
            if okno.uczynczona:
                break
    elif nazwa == "zle":
        pole.AppendText(los.choice("#xq ;A"))
    elif nazwa == "backspace":
        if teraz:
            pole.Remove(pole.GetLastPosition() - 1, pole.GetLastPosition())
    elif nazwa == "wklej":
        pole.AppendText(los.choice([wzor[len(teraz):], wzor, "abc " * 40,
                                    wzor[:los.randint(0, len(wzor))]]))
    elif nazwa == "dokoncz":
        for znak in wzor[len(teraz):][:600]:
            pole.AppendText(znak)
            if okno.uczynczona:
                break
    elif nazwa == "enter":
        zdarzenie = wx.CommandEvent(wx.EVT_TEXT_ENTER.typeId, pole.GetId())
        zdarzenie.SetEventObject(pole)
        pole.GetEventHandler().ProcessEvent(zdarzenie)
    elif nazwa == "czas_mija":
        if okno.timer_limit and okno.start_casu is not None:
            okno.start_casu -= okno.timer_limit - los.choice((5, 0, -3))
            okno._on_timer(None)
    elif nazwa == "wybierz_lekcje":
        okno.wybor.SetSelection(los.randrange(okno.wybor.GetCount()))
        okno.zmien_lekcje(None)
        okno.wejscie.SetFocus()  # człowiek wraca Tabem do pisania
    elif nazwa == "ignoruj":
        okno.ignoruj_check.SetValue(not okno.ignoruj_check.GetValue())
        okno.zmien_ignoruj()
    else:
        wyslij_menu(okno, getattr(menu, nazwa, None) or getattr(wx, nazwa))
    wx.GetApp().ProcessPendingEvents()


def wady_stanu(okno, nazwa, katalog):
    """Lista zdań o tym, co się nie zgadza po kroku."""
    wady = []
    fokus = wx.Window.FindFocus()
    rodzic = fokus
    while rodzic is not None and rodzic is not okno:
        rodzic = rodzic.GetParent()
    if rodzic is None:
        wady.append("fokus poza oknem")
    elif not (fokus.IsEnabled() and fokus.IsShown()):
        wady.append("fokus na wyłączonej albo ukrytej kontrolce")

    komunikat = okno.komunikat_pole.GetValue()
    for tekst in Nagranie.mowione + [komunikat]:
        if not tekst.strip():
            wady.append("pusty komunikat albo pusta mowa")
        elif any(z in tekst for z in ("None", "{}", "Traceback", " nan", " inf")):
            wady.append("śmieć w komunikacie: " + tekst[:80])

    tekst, wzor = okno.wejscie.GetValue(), okno.aktualny_wzor
    ignoruj = okno.ignoruj_check.GetValue()
    if not okno.tryb_dyktanda and okno.wzor.GetValue() != wzor:
        wady.append("pole z tekstem inne niż wzorzec")
    if okno.tryb_dyktanda and okno.wzor.GetValue():
        wady.append("dyktando pokazuje wzorzec")
    if not okno.tryb_dyktanda and not okno.uczynczona:
        pozycja = logika.pierwszy_blad(tekst, wzor, ignoruj)
        if tekst:
            _, bledy = logika.porownaj(tekst, wzor, ignoruj)
            if okno.bledy_licznik != bledy:
                wady.append("licznik błędów {} zamiast {}".format(
                    okno.bledy_licznik, bledy))
            if okno.ostatni_blad != pozycja:
                wady.append("pozycja błędu {} zamiast {}".format(
                    okno.ostatni_blad, pozycja))
            if okno.poprzednia_dlugosc != len(tekst):
                wady.append("zapamiętana długość {} zamiast {}".format(
                    okno.poprzednia_dlugosc, len(tekst)))
            a, b = ((tekst.casefold(), wzor.casefold()) if ignoruj
                    else (tekst, wzor))
            if a == b:
                wady.append("cały tekst wpisany, a lekcja nieukończona")
        if nazwa in PISANIE and "Błąd na pozycji " in komunikat:
            podana = komunikat.split("Błąd na pozycji ")[1]
            podana = int("".join(z for z in podana.split()[0] if z.isdigit()))
            if podana != pozycja + 1:
                wady.append("komunikat mówi o pozycji {}, błąd jest na {}"
                            .format(podana, pozycja + 1))
    stan = "Wpisano {} z {} znaków.".format(len(tekst), len(wzor))
    if nazwa == "ID_STAN" and Nagranie.mowione and not (
            Nagranie.mowione[-1].startswith(stan)):
        wady.append("F4 mówi co innego niż pole: " + Nagranie.mowione[-1][:60])
    if bool(okno.timer_limit) != okno.timer.IsRunning():
        wady.append("zegar i limit czasu się nie zgadzają")
    if okno.wybor.GetSelection() < 0:
        wady.append("lista lekcji bez wyboru")

    for plik in ("wyniki.jsonl", "postepy.jsonl"):
        sciezka = katalog / plik
        if sciezka.exists():
            for linia in sciezka.read_text(encoding="utf-8").splitlines():
                try:
                    assert isinstance(json.loads(linia), dict)
                except (ValueError, AssertionError):
                    wady.append("nieczytelna linia w " + plik)
    if (katalog / "dziennik.log").exists():
        wady.append("wpis w dziennik.log")
    return wady


def przebieg(katalog, kroki, limit_s=CZAS_NA_ZIARNO_S):
    """Wykonuje kroki na świeżym oknie.

    Zwraca (wada, numer kroku) przy pierwszej wadzie albo None.
    """
    shutil.rmtree(katalog, ignore_errors=True)
    katalog.mkdir(parents=True)
    logika.ustaw_katalog_danych(katalog)
    with pytest.MonkeyPatch.context() as mp:
        okienka = Okienka(mp, katalog)
        wyjatki = []

        def hak(typ, blad, slad):
            ramka = traceback.extract_tb(slad)[-1]
            wyjatki.append("wyjątek {} w {}:{}".format(
                typ.__name__, Path(ramka.filename).name, ramka.lineno))

        mp.setattr(sys, "excepthook", hak)
        mp.setattr(m, "MOWIE", True)
        mp.setattr(m, "Mowca", Nagranie)
        mp.setattr(dzwieki, "WYCISZ", True)
        mp.setattr(podrecznik, "otworz", lambda *a, **k: "Otwieram podręcznik.")
        Nagranie.mowione.clear()
        okno = m.GlowneOkno()
        try:
            okno.Show()
            okno.wejscie.SetFocus()
            koniec = time.monotonic() + limit_s
            for numer, (nazwa, liczba) in enumerate(kroki):
                Nagranie.mowione.clear()
                try:
                    wykonaj(okno, okienka, nazwa, liczba)
                    wady = wyjatki + wady_stanu(okno, nazwa, katalog)
                except Exception:
                    hak(*sys.exc_info())
                    wady = wyjatki
                if wady:
                    return wady[0], numer
                if time.monotonic() > koniec:
                    break
        finally:
            okno.timer.Stop()
            okno.Destroy()
            wx.GetApp().ProcessPendingEvents()
            logika.ustaw_katalog_danych(None)
    return None


def rodzaj(wada):
    """Wada bez liczb, żeby skracanie nie zgubiło jej po zmianie pozycji."""
    return "".join(z for z in wada.split(":")[0] if not z.isdigit())


def skroc(katalog, kroki, wada):
    """Wyrzuca po kawałku wszystko, bez czego wada dalej występuje."""
    kawalek = max(1, len(kroki) // 2)
    while True:
        i = 0
        while i < len(kroki):
            proba = kroki[:i] + kroki[i + kawalek:]
            wynik = przebieg(katalog, proba) if proba else None
            if wynik and rodzaj(wynik[0]) == rodzaj(wada):
                kroki = proba[:wynik[1] + 1]
            else:
                i += kawalek
        if kawalek == 1:
            return kroki
        kawalek //= 2


def _ziarna():
    od, _, do = os.environ.get("ZIARNA", "7").partition("-")
    return range(int(od), int(do or od) + 1)


@po_kolejce
@pytest.mark.parametrize("ziarno", _ziarna())
def test_proba_losowa(ziarno, tmp_path):
    app = wx.App.Get() or wx.App()  # noqa: F841
    kroki = losuj_kroki(ziarno, int(os.environ.get("KROKI", "30")))
    wynik = przebieg(tmp_path / "dane", kroki)
    if wynik is None:
        return
    wada, numer = wynik
    krotko = skroc(tmp_path / "dane", kroki[:numer + 1], wada)
    pytest.fail("Ziarno {}: {}\nKroki: {!r}".format(ziarno, wada, krotko),
                pytrace=False)
