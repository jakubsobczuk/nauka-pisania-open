"""Okno "Poznaj klawiaturę": nazwy klawiszy i gra "Znajdź klawisz".

W polu ćwiczenia każdy klawisz jest nazywany na głos. Tab, Shift+Tab, Escape
i skróty z Alt albo Control działają normalnie, więc z pola zawsze da się
wyjść. Sam Shift, Control albo Alt jest nazywany dopiero po puszczeniu, bo
wtedy wiadomo, że nie był częścią skrótu ani wielkiej litery.
"""

import wx

import klawiatura
import wyglad_dialogu

WSTEP = ("Naciśnij dowolny klawisz, a usłyszysz jego nazwę i palec. "
         "Tab przechodzi do gry, Escape zamyka.")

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
_PRAWY_SHIFT = 0x36  # kod klawisza na klawiaturze, lewy to 0x2A


def modyfikator(event):
    """"lewy shift", "prawy alt" i tak dalej, a dla innych klawiszy ""."""
    nazwa = {wx.WXK_SHIFT: "shift", wx.WXK_CONTROL: "control",
             wx.WXK_ALT: "alt"}.get(event.GetKeyCode())
    if not nazwa:
        return ""
    # Windows podaje w bitach 16-23 numer klawisza, a w 24, czy jest z prawej.
    flagi = event.GetRawKeyFlags()
    prawy = ((flagi >> 16) & 0xFF == _PRAWY_SHIFT if nazwa == "shift"
             else flagi >> 24 & 1)
    return ("prawy " if prawy else "lewy ") + nazwa


class OknoKlawiatury(wx.Dialog):
    """powiedz(tekst) to funkcja mówiąca przez czytnik ekranu."""

    # Okno gry "Złap klawisz" dziedziczy układ i podmienia te napisy.
    TYTUL = "Poznaj klawiaturę"
    WSTEP = WSTEP
    ZAKRESY = klawiatura.ZAKRESY
    ETYKIETA_ZAKRESU = "Zakres gry:"
    ETYKIETA_STARTU = "Zacznij &grę"

    def __init__(self, rodzic, powiedz, ziarno=None, wyglad=None):
        super().__init__(rodzic, title=self.TYTUL,
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.powiedz = powiedz
        self.ziarno = ziarno
        self.gra = None
        self.sam_modyfikator = ""  # wciśnięty i na razie bez innego klawisza
        # Kolejność tworzenia to kolejność Tab; etykieta tuż przed kontrolką.
        wstep = wx.StaticText(self, label=self.WSTEP)
        etykieta_pola = wx.StaticText(self, label="Pole ćwiczenia:")
        self.pole = wx.TextCtrl(
            self, style=wx.TE_READONLY | wx.TE_PROCESS_ENTER)
        etykieta_zakresu = wx.StaticText(self, label=self.ETYKIETA_ZAKRESU)
        self.zakres = wx.Choice(
            self, choices=[nazwa for nazwa, _ in self.ZAKRESY])
        self.zakres.SetSelection(0)
        self.start_btn = wx.Button(self, label=self.ETYKIETA_STARTU)
        etykieta_kom = wx.StaticText(self, label="Komunikat:")
        self.komunikat_pole = wx.TextCtrl(
            self, style=wx.TE_READONLY | wx.TE_MULTILINE)
        self.komunikat_pole.SetMinSize(self.FromDIP(wx.Size(520, 90)))
        self.zamknij_btn = wx.Button(self, wx.ID_CANCEL, label="Zamknij")
        uklad = wx.BoxSizer(wx.VERTICAL)
        for kontrolka in (wstep, etykieta_pola, self.pole, etykieta_zakresu,
                          self.zakres, self.start_btn, etykieta_kom):
            uklad.Add(kontrolka, 0, wx.EXPAND | wx.ALL, 4)
        uklad.Add(self.komunikat_pole, 1, wx.EXPAND | wx.ALL, 4)
        uklad.Add(self.zamknij_btn, 0, wx.ALIGN_RIGHT | wx.ALL, 4)
        wstep.Wrap(self.FromDIP(520))
        self.SetSizerAndFit(uklad)
        self.SetEscapeId(wx.ID_CANCEL)
        self.pole.Bind(wx.EVT_KEY_DOWN, self._klawisz_w_dol)
        self.pole.Bind(wx.EVT_KEY_UP, self._klawisz_w_gore)
        self.pole.Bind(wx.EVT_SET_FOCUS, self._fokus_w_polu)
        self.pole.Bind(wx.EVT_CHAR, self._znak)
        self.start_btn.Bind(wx.EVT_BUTTON, self.zacznij_gre)
        self.Bind(wx.EVT_CHAR_HOOK, self._klawisz_okna)
        wyglad_dialogu.dopasuj(self, wyglad, zawijane=(wstep,))
        self.pole.SetFocus()
        self.CentreOnParent()

    def pokaz(self, tekst):
        """Wpisuje komunikat do pola i mówi go."""
        self.komunikat_pole.SetValue(tekst)
        self.powiedz(tekst)

    def zacznij_gre(self, event=None):
        nazwa, znaki = klawiatura.ZAKRESY[self.zakres.GetSelection()]
        self.gra = klawiatura.ZnajdzKlawisz(znaki, ziarno=self.ziarno)
        self.pole.SetFocus()
        self.pokaz("{} Gra: {}. Spacja powtarza polecenie.".format(
            self.gra.polecenie(), nazwa))

    def nacisnieto(self, znak):
        """Znak albo nazwa klawisza specjalnego z klawiatura.SPECJALNE."""
        if self.gra is None:
            self.pokaz(klawiatura.opis_klawisza(znak))
        elif znak in (" ", "spacja", "enter"):
            self.pokaz(self.gra.polecenie())
        elif znak in klawiatura.SPECJALNE:
            self.pokaz(klawiatura.opis_klawisza(znak) + " "
                       + self.gra.polecenie())
        else:
            _, komunikat = self.gra.odpowiedz(znak)
            if self.gra.skonczone:
                self.gra = None
            self.pokaz(komunikat)

    def nazwij_modyfikator(self, nazwa):
        """Sam Shift, Control albo Alt. W grze cisza, bo szuka się znaku."""
        if self.gra is None:
            self.pokaz(klawiatura.opis_klawisza(nazwa))

    def _fokus_w_polu(self, event):
        self.sam_modyfikator = ""  # puszczony już poza polem
        event.Skip()

    def _klawisz_w_gore(self, event):
        nazwa = modyfikator(event)
        if nazwa and nazwa == self.sam_modyfikator:
            # Bez Skip, bo sam Alt otworzyłby menu okna i pole by zamilkło.
            self.sam_modyfikator = ""
            self.nazwij_modyfikator(nazwa)
        else:
            event.Skip()

    def _klawisz_w_dol(self, event):
        kod = event.GetKeyCode()
        self.sam_modyfikator = modyfikator(event)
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
        if event.GetKeyCode() == wx.WXK_ESCAPE:
            self.zamknij()
        else:
            event.Skip()

    def zamknij(self):
        if self.IsModal():
            self.EndModal(wx.ID_CANCEL)
        else:
            self.Hide()
