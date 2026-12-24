"""Okienka do kopii postępów: wybór pliku, pytanie i wynik.

Zwykłe okienka Windows, które NVDA czyta samo. Funkcje wybierz, potwierdz
i powiadom można podstawić w testach.
"""

import wx

import kopia_postepow

FILTR = "Kopia postępów (*.zip)|*.zip"
TYTUL = "Kopia postępów"


def _wybierz(rodzic, zapis):
    """Systemowe okno wyboru pliku. Zwraca ścieżkę albo None."""
    if zapis:
        opcje = {"message": "Zapisz kopię postępów",
                 "defaultFile": kopia_postepow.domyslna_nazwa(),
                 "style": wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT}
    else:
        opcje = {"message": "Wczytaj kopię postępów",
                 "style": wx.FD_OPEN | wx.FD_FILE_MUST_EXIST}
    with wx.FileDialog(rodzic, wildcard=FILTR, **opcje) as dialog:
        if dialog.ShowModal() != wx.ID_OK:
            return None
        sciezka = dialog.GetPath()
    if zapis and not sciezka.lower().endswith(".zip"):
        sciezka += ".zip"
    return sciezka


def _potwierdz(rodzic, pytanie):
    # Domyślnie "Nie": sam Enter niczego nie nadpisze. CANCEL daje działający
    # Escape i Alt+F4; Anuluj znaczy to samo co Nie.
    with wx.MessageDialog(
            rodzic, pytanie, TYTUL,
            wx.YES_NO | wx.CANCEL | wx.NO_DEFAULT | wx.ICON_QUESTION) as dialog:
        return dialog.ShowModal() == wx.ID_YES


def _powiadom(rodzic, tekst):
    wx.MessageBox(tekst, TYTUL, wx.OK, rodzic)


def zapisz_kopie(rodzic, katalog, wybierz=None, powiadom=None):
    """Pyta o miejsce i zapisuje. Zwraca komunikat albo None po rezygnacji."""
    sciezka = (wybierz or _wybierz)(rodzic, True)
    if not sciezka:
        return None
    _, komunikat = kopia_postepow.zapisz(katalog, sciezka)
    (powiadom or _powiadom)(rodzic, komunikat)
    return komunikat


def wczytaj_kopie(rodzic, katalog, wybierz=None, potwierdz=None,
                  powiadom=None):
    """Pyta o plik i zgodę. Zwraca True, gdy postępy zostały podmienione."""
    sciezka = (wybierz or _wybierz)(rodzic, False)
    if not sciezka:
        return False
    powiadom = powiadom or _powiadom
    try:
        _, data = kopia_postepow.wczytaj(sciezka)
    except kopia_postepow.BladKopii as blad:
        powiadom(rodzic, str(blad))
        return False
    pytanie = ("To {}. Obecne postępy zostaną nią zastąpione. Wczytać?"
               .format(kopia_postepow.opis_kopii(data)))
    if not (potwierdz or _potwierdz)(rodzic, pytanie):
        return False
    udalo, komunikat = kopia_postepow.przywroc(sciezka, katalog)
    powiadom(rodzic, komunikat)
    return udalo
