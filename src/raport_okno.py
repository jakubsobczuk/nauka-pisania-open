"""Okno raportu postępów i zapis wyników do pliku.

Raport to jedno pole tylko do odczytu, które czytnik ekranu czyta linia po
linii. Esc zamyka okno. O wyniku zapisu informuje zwykłe okienko Windows,
które NVDA odczytuje samo.
"""

import wx

import eksport
import osiagniecia
import statystyki as zestawienia
import wyglad_dialogu

FILTR = "Arkusz CSV (*.csv)|*.csv|Zwykły tekst (*.txt)|*.txt"


def tekst_raportu(historia, dzisiaj=None, poziomy=""):
    """Cały raport: tytuł działu, treść i pusty wiersz między działami.

    poziomy: gotowe linie o zaliczonych lekcjach w poziomach kursu.
    """
    historia = zestawienia.migawka(historia)
    sekcje = zestawienia.sekcje_raportu(historia, dzisiaj)
    if zestawienia.poprawne_wpisy(historia, z_gra=True):
        # Zaraz po podsumowaniu, żeby nie trzeba było przechodzić wykresów.
        sekcje.insert(1, ("Osiągnięcia", osiagniecia.opis(historia)))
    if poziomy:
        sekcje.insert(1, ("Poziomy kursu", poziomy))
    tydzien = zestawienia.opis_tygodnia(historia, dzisiaj)
    if tydzien:
        sekcje.insert(1, ("Ostatnie 7 dni", tydzien))
    return "\n\n".join(
        "{}\n{}".format(tytul, tresc) for tytul, tresc in sekcje)


def _wybierz_plik(rodzic):
    """Systemowe okno zapisu. Zwraca ścieżkę albo None po anulowaniu."""
    with wx.FileDialog(
            rodzic, "Zapisz wyniki do pliku",
            defaultFile=eksport.domyslna_nazwa("csv"), wildcard=FILTR,
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as dialog:
        if dialog.ShowModal() != wx.ID_OK:
            return None
        sciezka = dialog.GetPath()
        rozszerzenie = eksport.FORMATY[dialog.GetFilterIndex()]
    if not sciezka.lower().endswith(tuple("." + f for f in eksport.FORMATY)):
        sciezka += "." + rozszerzenie
    return sciezka


def _okienko(rodzic, tekst):
    wx.MessageBox(tekst, "Zapis wyników", wx.OK, rodzic)


def eksportuj(rodzic, historia, wybierz=None, powiadom=None):
    """Pyta o plik, zapisuje wyniki i mówi, co się stało.

    Zwraca komunikat albo None, gdy użytkownik anulował.
    """
    sciezka = (wybierz or _wybierz_plik)(rodzic)
    if not sciezka:
        return None
    _, komunikat = eksport.zapisz(historia, sciezka)
    (powiadom or _okienko)(rodzic, komunikat)
    return komunikat


class OknoRaportu(wx.Dialog):
    """Raport postępów. Użycie: with OknoRaportu(self, historia) as o: o.ShowModal()"""

    def __init__(self, rodzic, historia, dzisiaj=None, wybierz=None,
                 powiadom=None, wyglad=None, poziomy=""):
        super().__init__(rodzic, title="Raport postępów",
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.historia = historia
        self._wybierz = wybierz
        self._powiadom = powiadom
        # Etykieta musi powstać przed polem: z niej NVDA bierze nazwę pola.
        etykieta = wx.StaticText(self, label="Raport:")
        self.pole = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY)
        self.pole.SetMinSize(self.FromDIP(wx.Size(560, 360)))
        self.pole.SetValue(tekst_raportu(historia, dzisiaj, poziomy))
        self.pole.SetInsertionPoint(0)
        self.zapisz_btn = wx.Button(self, label="&Zapisz do pliku...")
        self.zamknij_btn = wx.Button(self, wx.ID_CANCEL, label="Zamknij")
        przyciski = wx.BoxSizer(wx.HORIZONTAL)
        przyciski.Add(self.zapisz_btn, 0, wx.ALL, 4)
        przyciski.Add(self.zamknij_btn, 0, wx.ALL, 4)
        uklad = wx.BoxSizer(wx.VERTICAL)
        uklad.Add(etykieta, 0, wx.LEFT | wx.TOP, 8)
        uklad.Add(self.pole, 1, wx.EXPAND | wx.ALL, 8)
        uklad.Add(przyciski, 0, wx.ALIGN_RIGHT | wx.ALL, 4)
        self.SetSizerAndFit(uklad)
        self.SetEscapeId(wx.ID_CANCEL)
        self.zapisz_btn.Bind(wx.EVT_BUTTON, self.zapisz)
        self.Bind(wx.EVT_CHAR_HOOK, self._klawisz)
        wyglad_dialogu.dopasuj(self, wyglad)
        self.pole.SetFocus()
        self.CentreOnParent()

    def zapisz(self, event=None):
        eksportuj(self, self.historia, self._wybierz, self._powiadom)

    def _klawisz(self, event):
        # Pole wielowierszowe potrafi połknąć Esc, więc łapiemy go wcześniej.
        if event.GetKeyCode() == wx.WXK_ESCAPE:
            self.zamknij()
        else:
            event.Skip()

    def zamknij(self):
        if self.IsModal():
            self.EndModal(wx.ID_CANCEL)
        else:
            self.Hide()
