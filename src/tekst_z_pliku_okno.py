"""Okno "Tekst z pliku": lista fragmentów, Enter zaczyna przepisywanie.

Fokus stoi na liście, na pierwszym nieprzepisanym fragmencie. Strzałki
czytają kolejne, Enter wybiera, Escape zamyka.
"""

from pathlib import Path

import wx

import teksty_z_plikow
import wyglad_dialogu

POCZATEK = 60  # ile znaków fragmentu widać na liście
FILTR = "Tekst i dokumenty Worda (*.txt;*.docx)|*.txt;*.docx"


def tekst_pozycji(sesja, numer, zrobione):
    """Jedna pozycja listy, tak jak usłyszy ją czytnik ekranu."""
    fragment = sesja.fragmenty[numer]
    if len(fragment) > POCZATEK:
        # Bez wielokropka: czytnik eksonuruje go jako trzy kropki i gubi
        # rytm zdania. Jawnie powiedziano, że fragment jest urwany.
        fragment = fragment[:POCZATEK].rsplit(" ", 1)[0] + " (urwany)"
    stan = ", zrobiony" if numer < zrobione else ""
    return "{} z {}{}. {}".format(numer + 1, len(sesja.fragmenty), stan,
                                  fragment)


class OknoFragmentow(wx.Dialog):
    """Użycie: with OknoFragmentow(self, sesja) as o: o.ShowModal()"""

    def __init__(self, rodzic, sesja, wyglad=None):
        super().__init__(rodzic, title="Tekst z pliku: " + sesja.nazwa,
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.sesja = sesja
        zrobione = sesja.zrobione()
        # Etykieta musi powstać przed listą: z niej NVDA bierze nazwę.
        etykieta = wx.StaticText(self, label="Fragmenty do przepisania:")
        self.lista = wx.ListBox(self)
        self.lista.SetMinSize(self.FromDIP(wx.Size(560, 220)))
        self.cwicz_btn = wx.Button(self, wx.ID_OK, label="Ć&wicz")
        self.zamknij_btn = wx.Button(self, wx.ID_CANCEL, label="Zamknij")
        przyciski = wx.BoxSizer(wx.HORIZONTAL)
        przyciski.Add(self.cwicz_btn, 0, wx.ALL, 4)
        przyciski.Add(self.zamknij_btn, 0, wx.ALL, 4)
        uklad = wx.BoxSizer(wx.VERTICAL)
        uklad.Add(etykieta, 0, wx.LEFT | wx.TOP, 8)
        uklad.Add(self.lista, 1, wx.EXPAND | wx.ALL, 8)
        uklad.Add(przyciski, 0, wx.ALIGN_RIGHT | wx.ALL, 4)
        self.SetSizerAndFit(uklad)
        self.SetEscapeId(wx.ID_CANCEL)
        self.cwicz_btn.SetDefault()
        self.cwicz_btn.Bind(wx.EVT_BUTTON, self.wybierz)
        self.lista.Bind(wx.EVT_LISTBOX_DCLICK, self.wybierz)
        self.Bind(wx.EVT_CHAR_HOOK, self._klawisz)
        wyglad_dialogu.dopasuj(self, wyglad)
        # Lista zapełniana po ułożeniu okna: inaczej wx mierzy szerokość
        # każdej z tysięcy pozycji i okno otwiera się kilka sekund.
        self.lista.Freeze()  # bez tego 20 tysięcy pozycji trwa wiele sekund
        self.lista.Set([tekst_pozycji(sesja, numer, zrobione)
                        for numer in range(len(sesja.fragmenty))])
        self.lista.Thaw()
        self.lista.SetSelection(sesja.indeks)
        self.lista.SetFocus()
        self.CentreOnParent()

    def _zakoncz(self, wynik):
        if self.IsModal():
            self.EndModal(wynik)
        else:
            self.Hide()

    def wybierz(self, event=None):
        indeks = self.lista.GetSelection()
        if indeks == wx.NOT_FOUND:
            return
        self.sesja.indeks = indeks
        self._zakoncz(wx.ID_OK)

    def _klawisz(self, event):
        kod = event.GetKeyCode()
        if kod == wx.WXK_ESCAPE:
            self._zakoncz(wx.ID_CANCEL)
        elif (kod in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER)
              and event.GetEventObject() is self.lista):
            self.wybierz()
        else:
            event.Skip()


def _wybierz_plik(rodzic, poprzedni):
    folder, nazwa = "", ""
    if poprzedni is not None and Path(poprzedni).exists():
        folder, nazwa = str(Path(poprzedni).parent), Path(poprzedni).name
    with wx.FileDialog(rodzic, "Wybierz tekst do przepisania", folder, nazwa,
                       FILTR, wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as okno:
        if okno.ShowModal() != wx.ID_OK:
            return None
        return okno.GetPath()


def _pokaz(okno):
    return okno.ShowModal()


def _powiadom(rodzic, tekst):
    wx.MessageBox(tekst, "Tekst z pliku", wx.OK | wx.ICON_WARNING, rodzic)


def wybierz_fragment(rodzic, katalog, wyglad=None, wybierz=_wybierz_plik,
                     pokaz=_pokaz, powiadom=_powiadom):
    """Pyta o plik i fragment. Zwraca Sesja albo None po rezygnacji."""
    poprzedni = teksty_z_plikow.Zakladki(katalog).ostatni_plik()
    sciezka = wybierz(rodzic, poprzedni)
    if not sciezka:
        return None
    try:
        sesja = teksty_z_plikow.otworz(sciezka, katalog)
    except teksty_z_plikow.BladTekstu as blad:
        powiadom(rodzic, str(blad))
        return None
    with OknoFragmentow(rodzic, sesja, wyglad=wyglad) as okno:
        return sesja if pokaz(okno) == wx.ID_OK else None
