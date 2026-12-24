"""Okno "Pierwsze kroki": całość da się przejść bez Taba i bez myszy.

Fokus stoi w polu ćwiczenia, w którym jest bieżące polecenie, więc czytnik
czyta je już przy otwarciu. F5 powtarza, Escape zamyka.
"""

import wx

import pierwsze_kroki
import wyglad_dialogu

WSTEP = "Poznaj, gdzie położyć palce. F5 powtarza polecenie, Escape zamyka."

_SPECJALNE = {
    wx.WXK_RETURN: "enter", wx.WXK_NUMPAD_ENTER: "enter",
    wx.WXK_BACK: "backspace", wx.WXK_DELETE: "delete",
    wx.WXK_INSERT: "insert", wx.WXK_HOME: "home", wx.WXK_END: "end",
    wx.WXK_PAGEUP: "pageup", wx.WXK_PAGEDOWN: "pagedown",
    wx.WXK_LEFT: "lewo", wx.WXK_RIGHT: "prawo", wx.WXK_UP: "gora",
    wx.WXK_DOWN: "dol", wx.WXK_CAPITAL: "capslock",
    wx.WXK_WINDOWS_LEFT: "windows", wx.WXK_WINDOWS_RIGHT: "windows",
    wx.WXK_WINDOWS_MENU: "menu",
}
_SPECJALNE.update({wx.WXK_F1 + i: "f{}".format(i + 1) for i in range(12)})
_MODYFIKATORY = (wx.WXK_SHIFT, wx.WXK_CONTROL, wx.WXK_ALT)


class OknoPierwszychKrokow(wx.Dialog):
    """powiedz(tekst) to funkcja mówiąca przez czytnik ekranu."""

    def __init__(self, rodzic, powiedz, wyglad=None):
        super().__init__(rodzic, title="Pierwsze kroki",
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.powiedz = powiedz
        self.kroki = pierwsze_kroki.PierwszeKroki()
        wstep = wx.StaticText(self, label=WSTEP)
        # Etykieta tuż przed polem: z niej NVDA bierze nazwę.
        etykieta_pola = wx.StaticText(self, label="Pole ćwiczenia:")
        self.pole = wx.TextCtrl(
            self, style=wx.TE_READONLY | wx.TE_PROCESS_ENTER
            | wx.TE_MULTILINE)
        self.pole.SetMinSize(self.FromDIP(wx.Size(520, 70)))
        etykieta_kom = wx.StaticText(self, label="Komunikat:")
        self.komunikat_pole = wx.TextCtrl(
            self, style=wx.TE_READONLY | wx.TE_MULTILINE)
        self.komunikat_pole.SetMinSize(self.FromDIP(wx.Size(520, 70)))
        self.zamknij_btn = wx.Button(self, wx.ID_CANCEL, label="Zamknij")
        uklad = wx.BoxSizer(wx.VERTICAL)
        for kontrolka in (wstep, etykieta_pola, self.pole, etykieta_kom):
            uklad.Add(kontrolka, 0, wx.EXPAND | wx.ALL, 4)
        uklad.Add(self.komunikat_pole, 1, wx.EXPAND | wx.ALL, 4)
        uklad.Add(self.zamknij_btn, 0, wx.ALIGN_RIGHT | wx.ALL, 4)
        wstep.Wrap(self.FromDIP(520))
        self.SetSizerAndFit(uklad)
        self.SetEscapeId(wx.ID_CANCEL)
        self.pole.Bind(wx.EVT_KEY_DOWN, self._klawisz_w_dol)
        self.pole.Bind(wx.EVT_CHAR, self._znak)
        self.Bind(wx.EVT_CHAR_HOOK, self._klawisz_okna)
        wyglad_dialogu.dopasuj(self, wyglad, zawijane=(wstep,))
        self.pole.SetValue(self.kroki.polecenie())
        self.pole.SetFocus()
        self.CentreOnParent()

    def ukonczone(self):
        return self.kroki.ukonczone()

    def pokaz(self, tekst):
        self.komunikat_pole.SetValue(tekst)
        self.powiedz(tekst)

    def nacisnieto(self, znak):
        """Znak albo nazwa klawisza specjalnego z klawiatura.SPECJALNE."""
        if znak == "f5":
            self.pokaz(self.kroki.polecenie())
        elif self.ukonczone() and znak == "enter":
            self.zamknij()
        else:
            _, komunikat = self.kroki.nacisnij(znak)
            self.pole.SetValue(self.kroki.polecenie())
            self.pokaz(komunikat)

    def _klawisz_w_dol(self, event):
        kod = event.GetKeyCode()
        # Alt Gr to jednocześnie Control i Alt: ma dać polską literę.
        skrot = event.ControlDown() != event.AltDown()
        if kod in _MODYFIKATORY or kod in (wx.WXK_TAB, wx.WXK_ESCAPE) \
                or skrot:
            event.Skip()
        elif kod in _SPECJALNE:
            self.nacisnieto(_SPECJALNE[kod])
        else:
            event.Skip()  # zwykły znak przyjdzie jako EVT_CHAR

    def _znak(self, event):
        kod = event.GetUnicodeKey()
        if kod >= 32 and kod != 127:
            self.nacisnieto(chr(kod))
        else:
            event.Skip()

    def _klawisz_okna(self, event):
        kod = event.GetKeyCode()
        if kod == wx.WXK_ESCAPE:
            self.zamknij()
        elif kod == wx.WXK_F5:
            # Działa też, gdy Tab przeniósł fokus gdzie indziej: wracamy
            # do pola ćwiczenia, żeby klawisze znów były sprawdzane.
            if not self.pole.HasFocus():
                self.pole.SetFocus()
            self.nacisnieto("f5")
        else:
            event.Skip()

    def zamknij(self):
        if self.IsModal():
            self.EndModal(wx.ID_CANCEL)
        else:
            self.Hide()
