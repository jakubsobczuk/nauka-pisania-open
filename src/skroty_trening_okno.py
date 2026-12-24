"""Okno treningu skrótów. F5 powtarza czynność, F6 podpowiada skrót.

Żaden ćwiczony skrót nic nie robi naprawdę: pole przechwytuje klawisz, zanim
dostanie go Windows, więc schowek i tekst zostają bez zmian. Tab działa
zwyczajnie.
"""

import wx

import skroty_trening
import wyglad_dialogu

WSTEP = ("Usłyszysz czynność i naciśniesz jej skrót. F5 powtarza, "
         "F6 podpowiada, Escape zamyka. Zestaw zmienisz po Shift+Tab.")

_KLAWISZE = {
    wx.WXK_LEFT: "lewo", wx.WXK_RIGHT: "prawo", wx.WXK_UP: "gora",
    wx.WXK_DOWN: "dol", wx.WXK_HOME: "home", wx.WXK_END: "end",
    wx.WXK_PAGEUP: "pageup", wx.WXK_PAGEDOWN: "pagedown",
    wx.WXK_DELETE: "delete", wx.WXK_BACK: "backspace",
    wx.WXK_RETURN: "enter", wx.WXK_NUMPAD_ENTER: "enter",
    wx.WXK_SPACE: "spacja",
    wx.WXK_NUMPAD_LEFT: "lewo", wx.WXK_NUMPAD_RIGHT: "prawo",
    wx.WXK_NUMPAD_UP: "gora", wx.WXK_NUMPAD_DOWN: "dol",
    wx.WXK_NUMPAD_HOME: "home", wx.WXK_NUMPAD_END: "end",
}
_KLAWISZE.update({wx.WXK_F1 + i: "f{}".format(i + 1) for i in range(12)})


def skrot_z_klawisza(kod, ctrl, alt, shift):
    """Napis jak w skroty_trening albo "" dla samych modyfikatorów i reszty."""
    if kod in _KLAWISZE:
        klawisz = _KLAWISZE[kod]
    elif 32 < kod < 127:
        klawisz = "plus" if chr(kod) == "+" else chr(kod).lower()
    else:
        return ""
    czesci = [nazwa for nazwa, wcisniety in
              (("ctrl", ctrl), ("alt", alt), ("shift", shift)) if wcisniety]
    return "+".join(czesci + [klawisz])


class OknoTreninguSkrotow(wx.Dialog):
    """powiedz(tekst) mówi przez czytnik; dzwieki to moduł dzwieki."""

    def __init__(self, rodzic, powiedz, wyglad=None, dzwieki=None):
        super().__init__(rodzic, title="Trening skrótów",
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.powiedz = powiedz
        self.dzwieki = dzwieki
        self.trening = skroty_trening.Trening()
        self._nowy_zestaw = False
        wstep = wx.StaticText(self, label=WSTEP)
        # Etykiety tuż przed kontrolkami: z nich NVDA bierze nazwy.
        etykieta_zestawu = wx.StaticText(self, label="Zestaw:")
        self.zestaw = wx.Choice(
            self, choices=[nazwa for nazwa, _ in skroty_trening.ZESTAWY])
        self.zestaw.SetSelection(0)
        etykieta_pola = wx.StaticText(self, label="Zadanie:")
        self.pole = wx.TextCtrl(self, style=wx.TE_READONLY)
        etykieta_kom = wx.StaticText(self, label="Komunikat:")
        self.komunikat_pole = wx.TextCtrl(
            self, style=wx.TE_READONLY | wx.TE_MULTILINE)
        self.komunikat_pole.SetMinSize(self.FromDIP(wx.Size(520, 80)))
        self.zamknij_btn = wx.Button(self, wx.ID_CANCEL, label="Zamknij")
        uklad = wx.BoxSizer(wx.VERTICAL)
        for kontrolka in (wstep, etykieta_zestawu, self.zestaw, etykieta_pola,
                          self.pole, etykieta_kom):
            uklad.Add(kontrolka, 0, wx.EXPAND | wx.ALL, 4)
        uklad.Add(self.komunikat_pole, 1, wx.EXPAND | wx.ALL, 4)
        uklad.Add(self.zamknij_btn, 0, wx.ALIGN_RIGHT | wx.ALL, 4)
        wstep.Wrap(self.FromDIP(520))
        self.SetSizerAndFit(uklad)
        self.SetEscapeId(wx.ID_CANCEL)
        self.zestaw.Bind(wx.EVT_CHOICE, self._zmien_zestaw)
        self.pole.Bind(wx.EVT_KEY_DOWN, self._klawisz_w_dol)
        self.pole.Bind(wx.EVT_SET_FOCUS, self._fokus_w_polu)
        self.Bind(wx.EVT_CHAR_HOOK, self._klawisz_okna)
        wyglad_dialogu.dopasuj(self, wyglad, zawijane=(wstep,))
        self._ustaw_zadanie(self.trening.zadanie())
        self.pole.SetFocus()
        self.CentreOnParent()
        # Po otwarciu czytnik czyta tytuł i pole; powitanie mówimy po nim.
        wx.CallAfter(self._powitaj)

    def _powitaj(self):
        if self:
            self.pokaz(self.trening.powitanie())

    def _ustaw_zadanie(self, tekst):
        # Kursor na końcu: gdy NVDA po strzałce lub Home czyta miejsce
        # kursora, mówi najwyżej "puste", a nie początek nowego zadania.
        self.pole.SetValue(tekst)
        self.pole.SetInsertionPointEnd()

    def pokaz(self, tekst):
        self.komunikat_pole.SetValue(tekst)
        self.powiedz(tekst)

    def _zmien_zestaw(self, event=None):
        # Bez mówienia: czytnik właśnie czyta nazwę zestawu na liście.
        self.trening = skroty_trening.Trening(self.zestaw.GetSelection())
        self._ustaw_zadanie(self.trening.zadanie())
        self.komunikat_pole.SetValue("")
        self._nowy_zestaw = True

    def _fokus_w_polu(self, event):
        event.Skip()
        if self._nowy_zestaw:
            self._nowy_zestaw = False
            wx.CallAfter(self._powitaj)

    def nacisnieto(self, skrot):
        if self.trening.ukonczone() and skrot == "enter":
            self.zamknij()
            return
        skonczone = self.trening.ukonczone()
        dobrze, komunikat = self.trening.nacisnij(skrot)
        self._ustaw_zadanie("Koniec." if self.trening.ukonczone()
                            else self.trening.zadanie())
        self.pokaz(komunikat)
        if skonczone or not self.dzwieki:
            return
        if not dobrze:
            self.dzwieki.bledny_znak()
        elif self.trening.ukonczone():
            self.dzwieki.ukonczenie()
        elif self.dzwieki.kazdy_znak_dzwieki():
            self.dzwieki.poprawny_znak()

    def _klawisz_w_dol(self, event):
        kod = event.GetKeyCode()
        skrot = skrot_z_klawisza(kod, event.ControlDown(), event.AltDown(),
                                 event.ShiftDown())
        # Tab i Shift+Tab chodzą po oknie, reszta zostaje tutaj: bez Skip
        # Windows nie kopiuje, nie wkleja i nie rusza kursora.
        if kod == wx.WXK_TAB or (event.AltDown() and not event.ControlDown()):
            event.Skip()
        elif skrot:
            self.nacisnieto(skrot)

    def _klawisz_okna(self, event):
        kod = event.GetKeyCode()
        if kod == wx.WXK_ESCAPE:
            self.zamknij()
        elif kod in (wx.WXK_F5, wx.WXK_F6):
            if not self.pole.HasFocus():
                self._nowy_zestaw = False
                self.pole.SetFocus()
            self.pokaz(self.trening.zadanie() if kod == wx.WXK_F5
                       else self.trening.podpowiedz())
        elif (kod in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER)
                and self.zestaw.HasFocus()):
            self.pole.SetFocus()
        else:
            event.Skip()

    def zamknij(self):
        if self.IsModal():
            self.EndModal(wx.ID_CANCEL)
        else:
            self.Hide()
