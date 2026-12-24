"""Okno ćwiczenia po słowie albo po znaku. F5 powtarza, F6 literuje."""

import wx

import po_kawalku
import wyglad_dialogu

WSTEP = {
    "slowo": "Usłyszysz słowo, napisz je i naciśnij spację. "
             "F5 powtarza, F6 literuje, Escape zamyka.",
    "znak": "Usłyszysz znak i go naciśnij. F5 powtarza, Escape zamyka.",
}
TYTULY = {"slowo": "Ćwiczenie po słowie", "znak": "Ćwiczenie po znaku"}


class OknoPoKawalku(wx.Dialog):
    """tryb to "slowo" albo "znak"; powiedz(tekst) mówi przez czytnik.

    dzwieki to moduł dzwieki z programu; bez niego okno jest ciche.
    """

    def __init__(self, rodzic, tekst, powiedz, tryb="slowo", wyglad=None,
                 dzwieki=None):
        super().__init__(rodzic, title=TYTULY[tryb],
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.powiedz = powiedz
        self.dzwieki = dzwieki
        self.tryb = tryb
        klasa = po_kawalku.PoSlowie if tryb == "slowo" else po_kawalku.PoZnaku
        self.cwiczenie = klasa(tekst)
        wstep = wx.StaticText(self, label=WSTEP[tryb])
        # Etykieta tuż przed polem: z niej NVDA bierze nazwę.
        etykieta_pola = wx.StaticText(self, label="Pisz tutaj:")
        self.pole = wx.TextCtrl(self, style=wx.TE_PROCESS_ENTER)
        etykieta_kom = wx.StaticText(self, label="Komunikat:")
        self.komunikat_pole = wx.TextCtrl(
            self, style=wx.TE_READONLY | wx.TE_MULTILINE)
        self.komunikat_pole.SetMinSize(self.FromDIP(wx.Size(520, 80)))
        self.zamknij_btn = wx.Button(self, wx.ID_CANCEL, label="Zamknij")
        uklad = wx.BoxSizer(wx.VERTICAL)
        for kontrolka in (wstep, etykieta_pola, self.pole, etykieta_kom):
            uklad.Add(kontrolka, 0, wx.EXPAND | wx.ALL, 4)
        uklad.Add(self.komunikat_pole, 1, wx.EXPAND | wx.ALL, 4)
        uklad.Add(self.zamknij_btn, 0, wx.ALIGN_RIGHT | wx.ALL, 4)
        wstep.Wrap(self.FromDIP(520))
        self.SetSizerAndFit(uklad)
        self.SetEscapeId(wx.ID_CANCEL)
        self.pole.Bind(wx.EVT_CHAR, self._znak)
        self.Bind(wx.EVT_CHAR_HOOK, self._klawisz_okna)
        wyglad_dialogu.dopasuj(self, wyglad, zawijane=(wstep,))
        self.pole.SetFocus()
        self.CentreOnParent()
        # Po otwarciu okna czytnik czyta tytuł i pole; polecenie mówimy po nim.
        wx.CallAfter(self._zacznij)

    def _zacznij(self):
        if self:
            self.pokaz(self.cwiczenie.powtorz())

    def pokaz(self, tekst):
        self.komunikat_pole.SetValue(tekst)
        self.powiedz(tekst)

    def zatwierdz(self):
        """Tryb po słowie: sprawdź to, co jest w polu."""
        wpisane = self.pole.GetValue().strip()
        dobrze, komunikat = self.cwiczenie.zatwierdz(wpisane)
        self.pole.SetValue("")
        self.pokaz(komunikat)
        if wpisane:
            self._sygnal(dobrze)

    def nacisnieto(self, znak):
        """Tryb po znaku: sprawdź jeden znak."""
        if self.cwiczenie.ukonczone():
            self.pokaz(self.cwiczenie.podsumowanie())
            return
        dobrze, komunikat = self.cwiczenie.nacisnij(znak)
        if dobrze:
            self.pole.AppendText(znak)
        self.pokaz(komunikat)
        self._sygnal(dobrze)

    def _sygnal(self, dobrze):
        """Po wypowiedzi, żeby sygnał nie opóźniał jej początku."""
        if not self.dzwieki:
            return
        if not dobrze:
            self.dzwieki.bledny_znak()
        elif self.cwiczenie.ukonczone():
            self.dzwieki.ukonczenie()
        elif self.tryb == "znak" and self.dzwieki.kazdy_znak_dzwieki():
            self.dzwieki.poprawny_znak()

    def _znak(self, event):
        kod = event.GetUnicodeKey()
        enter = event.GetKeyCode() in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER)
        if self.tryb == "slowo":
            if enter or kod == wx.WXK_SPACE:
                # Po końcu zamyka tylko Enter, żeby odruchowa spacja nie
                # ucięła wyniku.
                if enter and self.cwiczenie.ukonczone():
                    self.zamknij()
                else:
                    self.zatwierdz()
                return
            if kod >= 32:
                self.cwiczenie.rozpocznij()
        elif enter:
            if self.cwiczenie.ukonczone():
                self.zamknij()
            return
        elif kod in (wx.WXK_BACK, 127):
            # Błędny znak nie trafia do pola, więc kasowanie usunęłoby
            # dobry i pole przestałoby się zgadzać z ćwiczeniem.
            self.pokaz("Nie trzeba poprawiać. " + self.cwiczenie.powtorz())
            return
        elif kod >= 32:
            self.nacisnieto(chr(kod))
            return
        event.Skip()

    def _klawisz_okna(self, event):
        kod = event.GetKeyCode()
        if kod == wx.WXK_ESCAPE:
            self.zamknij()
        elif kod == wx.WXK_F5:
            self._wroc_do_pola()
            self.pokaz(self.cwiczenie.powtorz())
        elif kod == wx.WXK_F6 and self.tryb == "slowo":
            self._wroc_do_pola()
            self.pokaz(self.cwiczenie.litery() or self.cwiczenie.powtorz())
        else:
            event.Skip()

    def _wroc_do_pola(self):
        """Po Tabie pisanie nic by nie robiło, więc F5 i F6 wracają do pola."""
        if not self.pole.HasFocus():
            self.pole.SetFocus()

    def zamknij(self):
        if self.IsModal():
            self.EndModal(wx.ID_CANCEL)
        else:
            self.Hide()
