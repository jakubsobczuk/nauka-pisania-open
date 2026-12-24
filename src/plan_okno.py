"""Okno "Co dalej?": plan na dziś jako lista kroków do wyboru.

Fokus stoi na liście, strzałki wybierają krok, Enter go zaczyna, Escape
zamyka. Okno niczego samo nie uruchamia: po zamknięciu program czyta
atrybut wybrany i otwiera lekcję albo trening.
"""

import wx

import wyglad_dialogu


def tekst_kroku(numer, krok):
    """Jedna pozycja listy, tak jak usłyszy ją czytnik ekranu."""
    return "{}. {}. {}".format(numer, krok.tytul, krok.powod)


class OknoPlanu(wx.Dialog):
    """Użycie: with OknoPlanu(self, kroki, postep) as o: o.ShowModal()"""

    def __init__(self, rodzic, kroki, postep, wyglad=None):
        super().__init__(rodzic, title="Co dalej?",
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.kroki = list(kroki)
        self.wybrany = None
        # Etykieta musi powstać przed polem: z niej NVDA bierze nazwę.
        etykieta_planu = wx.StaticText(self, label="Plan na dziś:")
        self.lista = wx.ListBox(self, choices=[
            tekst_kroku(i, krok) for i, krok in enumerate(self.kroki, 1)])
        self.lista.SetMinSize(self.FromDIP(wx.Size(560, 120)))
        etykieta_postepu = wx.StaticText(self, label="Twoje postępy:")
        self.postep = wx.TextCtrl(self,
                                  style=wx.TE_MULTILINE | wx.TE_READONLY)
        self.postep.SetMinSize(self.FromDIP(wx.Size(560, 90)))
        self.postep.SetValue(postep)
        self.postep.SetInsertionPoint(0)
        self.zacznij_btn = wx.Button(self, wx.ID_OK, label="&Zacznij")
        self.zamknij_btn = wx.Button(self, wx.ID_CANCEL, label="Zamknij")
        przyciski = wx.BoxSizer(wx.HORIZONTAL)
        przyciski.Add(self.zacznij_btn, 0, wx.ALL, 4)
        przyciski.Add(self.zamknij_btn, 0, wx.ALL, 4)
        uklad = wx.BoxSizer(wx.VERTICAL)
        uklad.Add(etykieta_planu, 0, wx.LEFT | wx.TOP, 8)
        uklad.Add(self.lista, 1, wx.EXPAND | wx.ALL, 8)
        uklad.Add(etykieta_postepu, 0, wx.LEFT, 8)
        uklad.Add(self.postep, 0, wx.EXPAND | wx.ALL, 8)
        uklad.Add(przyciski, 0, wx.ALIGN_RIGHT | wx.ALL, 4)
        self.SetSizerAndFit(uklad)
        self.SetEscapeId(wx.ID_CANCEL)
        self.zacznij_btn.SetDefault()
        if self.kroki:
            self.lista.SetSelection(0)
        else:
            self.zacznij_btn.Disable()
        self.zacznij_btn.Bind(wx.EVT_BUTTON, self.zacznij)
        self.lista.Bind(wx.EVT_LISTBOX_DCLICK, self.zacznij)
        self.Bind(wx.EVT_CHAR_HOOK, self._klawisz)
        wyglad_dialogu.dopasuj(self, wyglad)
        self.lista.SetFocus()
        self.CentreOnParent()

    def _zakoncz(self, wynik):
        if self.IsModal():
            self.EndModal(wynik)
        else:
            self.Hide()

    def zacznij(self, event=None):
        indeks = self.lista.GetSelection()
        if indeks == wx.NOT_FOUND:
            return
        self.wybrany = self.kroki[indeks]
        self._zakoncz(wx.ID_OK)

    def _klawisz(self, event):
        kod = event.GetKeyCode()
        if kod == wx.WXK_ESCAPE:
            self._zakoncz(wx.ID_CANCEL)
        elif (kod in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER)
              and event.GetEventObject() in (self.lista, self.postep)):
            # Lista i pole tekstowe potrafią zatrzymać Enter u siebie.
            self.zacznij()
        else:
            event.Skip()
