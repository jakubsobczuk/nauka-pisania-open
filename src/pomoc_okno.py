"""Okno pomocy (F1): skróty czytane prosto z menu i krótki opis trybów.

Lista skrótów powstaje z paska menu, więc nie trzeba jej poprawiać po
dodaniu nowej pozycji. Jedna pozycja to jedna linia, bez tabel.
"""

import wx

import wyglad_dialogu

WSTEP = (
    "Strzałki w górę i w dół czytają pomoc linia po linii. Escape zamyka.",
    "Tab przechodzi między polami. Alt otwiera menu.",
)
TRYBY = (
    "Lekcja: przepisujesz pokazany tekst.",
    "Tryb na czas: piszesz do końca czasu, liczy się od pierwszego znaku.",
    "Dyktando: program mówi tekst, a ty piszesz ze słuchu.",
    "Własny tekst: ćwiczysz na tym, co podasz.",
)


def _nazwa(etykieta):
    return etykieta.split("\t")[0].replace("&", "").rstrip(". ")


def wiersze_menu(pasek):
    """Lista linii: nagłówek każdego menu i po jednej linii na pozycję."""
    wiersze = []
    if pasek is None:
        return wiersze
    for menu, tytul in pasek.GetMenus():
        wiersze.append("")
        wiersze.append("Menu {}:".format(tytul.replace("&", "")))
        _dodaj(menu, wiersze, "")
    return wiersze


def _dodaj(menu, wiersze, przedrostek):
    for pozycja in menu.GetMenuItems():
        if pozycja.IsSeparator():
            continue
        etykieta = pozycja.GetItemLabel()
        nazwa = przedrostek + _nazwa(etykieta)
        if pozycja.IsSubMenu():
            _dodaj(pozycja.GetSubMenu(), wiersze, nazwa + ", ")
        elif "\t" in etykieta:
            wiersze.append("{}: {}".format(nazwa, etykieta.split("\t")[1]))
        else:
            wiersze.append("{}: tylko z menu".format(nazwa))


def tekst_pomocy(pasek=None):
    """Cały tekst okna pomocy."""
    wiersze = list(WSTEP) + wiersze_menu(pasek) + ["", "Tryby:"] + list(TRYBY)
    return "\n".join(wiersze)


class OknoPomocy(wx.Dialog):
    """pasek to wx.MenuBar okna głównego (self.GetMenuBar())."""

    def __init__(self, rodzic, pasek=None, wyglad=None):
        super().__init__(rodzic, title="Pomoc",
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        etykieta = wx.StaticText(self, label="Pomoc:")
        self.pole = wx.TextCtrl(
            self, value=tekst_pomocy(pasek),
            style=wx.TE_READONLY | wx.TE_MULTILINE)
        self.pole.SetMinSize(self.FromDIP(wx.Size(560, 360)))
        self.zamknij_btn = wx.Button(self, wx.ID_CANCEL, label="Zamknij")
        uklad = wx.BoxSizer(wx.VERTICAL)
        uklad.Add(etykieta, 0, wx.ALL, 4)
        uklad.Add(self.pole, 1, wx.EXPAND | wx.ALL, 4)
        uklad.Add(self.zamknij_btn, 0, wx.ALIGN_RIGHT | wx.ALL, 4)
        self.SetSizerAndFit(uklad)
        self.SetEscapeId(wx.ID_CANCEL)
        self.Bind(wx.EVT_CHAR_HOOK, self._klawisz)
        wyglad_dialogu.dopasuj(self, wyglad)
        self.pole.SetFocus()
        self.pole.SetInsertionPoint(0)
        self.CentreOnParent()

    def _klawisz(self, event):
        if event.GetKeyCode() != wx.WXK_ESCAPE:
            event.Skip()
        elif self.IsModal():
            self.EndModal(wx.ID_CANCEL)
        else:
            self.Hide()
