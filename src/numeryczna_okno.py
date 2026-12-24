"""Okno ćwiczenia klawiatury numerycznej. F5 powtarza, F6 mówi palce.

Cyfry z górnego rzędu nie wchodzą do pola, żeby ćwiczyła się prawa strona
klawiatury. Gdy NumLock jest wyłączony, okno o tym mówi: w powitaniu, po F5
i po Enterze, bo z włączonym NVDA klawisze bloku należą wtedy do czytnika
i do okna nie dochodzą.
"""

import wx

import numeryczna
import wyglad_dialogu

WSTEP = ("Prawa ręka na klawiaturze numerycznej, NumLock włączony. "
         "Enter zatwierdza, F5 powtarza, F6 mówi, którym palcem, "
         "Escape zamyka. Etap zmienisz po Shift+Tab.")
NUMLOCK = "NumLock jest wyłączony. Naciśnij NumLock."
GORNY_RZAD = "To cyfra z górnego rzędu. Użyj klawiatury po prawej."

_CYFRY = set(range(wx.WXK_NUMPAD0, wx.WXK_NUMPAD9 + 1))
_DZIALANIA = {wx.WXK_NUMPAD_ADD, wx.WXK_NUMPAD_SUBTRACT,
              wx.WXK_NUMPAD_MULTIPLY, wx.WXK_NUMPAD_DIVIDE,
              wx.WXK_NUMPAD_DECIMAL, wx.WXK_NUMPAD_SEPARATOR}
# Te kody przychodzą z klawiatury numerycznej przy wyłączonym NumLock.
_BEZ_NUMLOCK = {
    wx.WXK_NUMPAD_HOME, wx.WXK_NUMPAD_UP, wx.WXK_NUMPAD_PAGEUP,
    wx.WXK_NUMPAD_LEFT, wx.WXK_NUMPAD_BEGIN, wx.WXK_NUMPAD_RIGHT,
    wx.WXK_NUMPAD_END, wx.WXK_NUMPAD_DOWN, wx.WXK_NUMPAD_PAGEDOWN,
    wx.WXK_NUMPAD_INSERT, wx.WXK_NUMPAD_DELETE,
}


def numlock_wlaczony():
    """Stan NumLocka; osobno, żeby test mógł go podmienić."""
    return wx.GetKeyState(wx.WXK_NUMLOCK)


def z_numlockiem(tekst):
    """Tekst, a przy wyłączonym NumLocku z ostrzeżeniem na początku."""
    return tekst if numlock_wlaczony() else NUMLOCK + " " + tekst


def rodzaj_klawisza(kod):
    """"numeryczny", "gorny" (cyfra z góry), "bez_numlock" albo "inny"."""
    if kod in _CYFRY or kod in _DZIALANIA:
        return "numeryczny"
    if ord("0") <= kod <= ord("9"):
        return "gorny"
    if kod in _BEZ_NUMLOCK:
        return "bez_numlock"
    return "inny"


class OknoKlawiaturyNumerycznej(wx.Dialog):
    """powiedz(tekst) mówi przez czytnik; dzwieki to moduł dzwieki."""

    def __init__(self, rodzic, powiedz, wyglad=None, dzwieki=None):
        super().__init__(rodzic, title="Klawiatura numeryczna",
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.powiedz = powiedz
        self.dzwieki = dzwieki
        self.cwiczenie = numeryczna.Cwiczenie()
        self._nowy_etap = False
        wstep = wx.StaticText(self, label=WSTEP)
        # Etykiety tuż przed kontrolkami: z nich NVDA bierze nazwy.
        etykieta_etapu = wx.StaticText(self, label="Etap:")
        self.etap = wx.Choice(
            self, choices=[nazwa for nazwa, _ in numeryczna.ETAPY])
        self.etap.SetSelection(0)
        etykieta_pola = wx.StaticText(self, label="Wpisz:")
        self.pole = wx.TextCtrl(self, style=wx.TE_PROCESS_ENTER)
        etykieta_kom = wx.StaticText(self, label="Komunikat:")
        self.komunikat_pole = wx.TextCtrl(
            self, style=wx.TE_READONLY | wx.TE_MULTILINE)
        self.komunikat_pole.SetMinSize(self.FromDIP(wx.Size(520, 80)))
        zamknij_btn = wx.Button(self, wx.ID_CANCEL, label="Zamknij")
        uklad = wx.BoxSizer(wx.VERTICAL)
        for kontrolka in (wstep, etykieta_etapu, self.etap, etykieta_pola,
                          self.pole, etykieta_kom):
            uklad.Add(kontrolka, 0, wx.EXPAND | wx.ALL, 4)
        uklad.Add(self.komunikat_pole, 1, wx.EXPAND | wx.ALL, 4)
        uklad.Add(zamknij_btn, 0, wx.ALIGN_RIGHT | wx.ALL, 4)
        wstep.Wrap(self.FromDIP(520))
        self.SetSizerAndFit(uklad)
        self.SetEscapeId(wx.ID_CANCEL)
        self.etap.Bind(wx.EVT_CHOICE, self._zmien_etap)
        self.pole.Bind(wx.EVT_KEY_DOWN, self._klawisz_w_dol)
        self.pole.Bind(wx.EVT_SET_FOCUS, self._fokus_w_polu)
        self.Bind(wx.EVT_CHAR_HOOK, self._klawisz_okna)
        wyglad_dialogu.dopasuj(self, wyglad, zawijane=(wstep,))
        self.pole.SetFocus()
        self.CentreOnParent()
        # Po otwarciu czytnik czyta tytuł i pole; powitanie mówimy po nim.
        wx.CallAfter(self._powitaj)

    def _powitaj(self):
        if self:
            self.pokaz(z_numlockiem(self.cwiczenie.powitanie()))

    def pokaz(self, tekst):
        self.komunikat_pole.SetValue(tekst)
        self.powiedz(tekst)

    def _zmien_etap(self, event=None):
        # Bez mówienia: czytnik właśnie czyta nazwę etapu na liście.
        self.cwiczenie = numeryczna.Cwiczenie(self.etap.GetSelection())
        self.pole.ChangeValue("")
        self.komunikat_pole.SetValue("")
        self._nowy_etap = True

    def _fokus_w_polu(self, event):
        event.Skip()
        if self._nowy_etap:
            self._nowy_etap = False
            wx.CallAfter(self._powitaj)

    def zatwierdz(self):
        if self.cwiczenie.ukonczone():
            self.zamknij()
            return
        dobrze, komunikat = self.cwiczenie.zatwierdz(self.pole.GetValue())
        puste = not self.pole.GetValue().strip()
        self.pole.ChangeValue("")
        self.pokaz(z_numlockiem(komunikat))
        if puste or not self.dzwieki:
            return
        if not dobrze:
            self.dzwieki.bledny_znak()
        elif self.cwiczenie.ukonczone():
            self.dzwieki.ukonczenie()
        else:
            self.dzwieki.poprawny_znak()

    def _klawisz_w_dol(self, event):
        kod = event.GetKeyCode()
        if kod in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            self.zatwierdz()
            return
        # Ctrl i Alt to skróty (także Ctrl+1 w innych miejscach), nie cyfry.
        if event.ControlDown() or event.AltDown():
            event.Skip()
            return
        rodzaj = rodzaj_klawisza(kod)
        if rodzaj == "gorny" and not event.ShiftDown():
            self.pokaz(GORNY_RZAD)
        elif rodzaj == "bez_numlock":
            self.pokaz(NUMLOCK)
        else:
            if rodzaj == "numeryczny":
                self.cwiczenie.rozpocznij()
            event.Skip()

    def _klawisz_okna(self, event):
        kod = event.GetKeyCode()
        if kod == wx.WXK_ESCAPE:
            self.zamknij()
        elif kod in (wx.WXK_F5, wx.WXK_F6):
            if not self.pole.HasFocus():
                self._nowy_etap = False
                self.pole.SetFocus()
            self.pokaz(z_numlockiem(self.cwiczenie.zadanie())
                       if kod == wx.WXK_F5 else self.cwiczenie.palce())
        elif (kod in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER)
                and self.etap.HasFocus()):
            self.pole.SetFocus()
        else:
            event.Skip()

    def zamknij(self):
        if self.IsModal():
            self.EndModal(wx.ID_CANCEL)
        else:
            self.Hide()
