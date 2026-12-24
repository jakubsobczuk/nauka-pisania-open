"""Wygląd programu dla słabowidzących: motywy kontrastowe i skala czcionek.

Zasady:
- Motyw "systemowy" nie narzuca żadnych kolorów. Gdy w Windows jest włączony
  motyw kontrastowy, obowiązuje on zawsze, niezależnie od wyboru w programie.
- W pozostałych motywach tekst ma kontrast co najmniej 7:1 (WCAG AAA),
  a ramka fokusu co najmniej 3:1.
- Kolor nigdy nie jest jedyną informacją, wszystko mówią też komunikaty.

Użycie: motyw.zastosuj(okno, "ciemny", 150). Można wołać wiele razy.
"""

import ctypes
from collections import namedtuple

import wx

# tlo i tekst: okno, etykiety, przyciski. pole_*: pola tekstowe i listy.
# fokus: ramka wokół aktywnej kontrolki. wyroznienie_*: bieżący znak wzorca.
Paleta = namedtuple("Paleta", "tlo tekst pole_tlo pole_tekst fokus "
                              "wyroznienie_tlo wyroznienie_tekst blad ciemna")

CZARNY, BIALY, ZOLTY = (0, 0, 0), (255, 255, 255), (255, 255, 0)

MOTYWY = {
    "systemowy": None,
    "jasny": Paleta(BIALY, CZARNY, BIALY, CZARNY, (0, 60, 200),
                    (0, 40, 140), BIALY, (160, 0, 0), False),
    "ciemny": Paleta((18, 18, 18), BIALY, CZARNY, BIALY, (90, 200, 255),
                     BIALY, CZARNY, (255, 160, 160), True),
    "zolty": Paleta(CZARNY, ZOLTY, CZARNY, ZOLTY, BIALY,
                    ZOLTY, CZARNY, (255, 170, 120), True),
}

# Kolejność i nazwy dla menu oraz okna Ustawień.
NAZWY = (
    ("systemowy", "Jak w systemie Windows"),
    ("jasny", "Czarny tekst na białym tle"),
    ("ciemny", "Biały tekst na czarnym tle"),
    ("zolty", "Żółty tekst na czarnym tle"),
)

SKALE = (100, 125, 150, 175, 200, 250, 300)


def popraw_motyw(wartosc):
    """Zwraca znany klucz motywu, a dla złej wartości z pliku "systemowy"."""
    return wartosc if isinstance(wartosc, str) and wartosc in MOTYWY else "systemowy"


def popraw_skale(wartosc):
    """Zwraca najbliższą dozwoloną skalę, a dla złej wartości 100."""
    if isinstance(wartosc, bool) or not isinstance(wartosc, (int, float)):
        return 100
    if wartosc != wartosc:  # NaN
        return 100
    return min(SKALE, key=lambda s: abs(s - wartosc))


def zmien_skale(skala, krok):
    """Następna (krok=1) albo poprzednia (krok=-1) skala, bez wychodzenia poza zakres."""
    indeks = SKALE.index(popraw_skale(skala)) + krok
    return SKALE[max(0, min(len(SKALE) - 1, indeks))]


def _jasnosc(kolor):
    skladowe = []
    for wartosc in kolor[:3]:
        c = wartosc / 255
        skladowe.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * skladowe[0] + 0.7152 * skladowe[1] + 0.0722 * skladowe[2]


def kontrast(kolor_a, kolor_b):
    """Współczynnik kontrastu WCAG, od 1.0 (brak) do 21.0 (czerń i biel)."""
    jasniejszy, ciemniejszy = sorted((_jasnosc(kolor_a), _jasnosc(kolor_b)),
                                     reverse=True)
    return (jasniejszy + 0.05) / (ciemniejszy + 0.05)


class _HighContrast(ctypes.Structure):
    _fields_ = [("rozmiar", ctypes.c_uint), ("flagi", ctypes.c_uint),
                ("schemat", ctypes.c_void_p)]


def kontrast_windows():
    """Czy w Windows jest włączony motyw kontrastowy."""
    try:
        dane = _HighContrast(rozmiar=ctypes.sizeof(_HighContrast))
        # 0x0042 = SPI_GETHIGHCONTRAST, bit 1 = HCF_HIGHCONTRASTON
        udalo_sie = ctypes.windll.user32.SystemParametersInfoW(
            0x0042, dane.rozmiar, ctypes.byref(dane), 0)
        return bool(udalo_sie and dane.flagi & 1)
    except (AttributeError, OSError):
        return False


def paleta(motyw):
    """Paleta motywu albo None, gdy kolory ma ustalać Windows."""
    if kontrast_windows():
        return None
    return MOTYWY[popraw_motyw(motyw)]


def przygotuj_aplikacje(app, motyw):
    """Ciemne menu, listy i paski przewijania dla ciemnych motywów.

    Wołać raz, po wx.App(), a przed pierwszym oknem. Zmiana motywu w trakcie
    pracy przemalowuje okno od razu, ale menu dopiero po ponownym starcie.
    """
    kolory = paleta(motyw)
    if kolory is None or not kolory.ciemna:
        return False
    try:
        return bool(app.MSWEnableDarkMode(wx.App.DarkMode_Always))
    except (AttributeError, NotImplementedError):
        return False


def ostre_czcionki():
    """Zgłasza Windows obsługę skalowania ekranu, żeby nie rozmazywał okna.

    Wołać jako pierwszą rzecz w programie, przed wx.App().
    """
    try:
        # Najpierw Per Monitor V2. Starsze systemy zachowują tryb systemowy.
        ustaw = ctypes.windll.user32.SetProcessDpiAwarenessContext
        return bool(ustaw(ctypes.c_void_p(-4)) or ustaw(ctypes.c_void_p(-2)))
    except (AttributeError, OSError):
        return False


def rozmiar_okna(okno, szerokosc, wysokosc):
    """Ustawia rozmiar w jednostkach niezależnych od skali ekranu.

    Okno nigdy nie jest większe niż miejsce na ekranie bez paska zadań,
    bo przy skali 300% dolne przyciski wychodziłyby poza ekran.
    """
    numer = max(0, wx.Display.GetFromWindow(okno))
    miejsce = wx.Display(numer).GetClientArea().GetSize()
    rozmiar = okno.FromDIP(wx.Size(szerokosc, wysokosc))
    okno.SetSize(wx.Size(min(rozmiar.width, miejsce.width),
                         min(rozmiar.height, miejsce.height)))


def _okna(korzen):
    """Korzeń i wszystkie jego kontrolki, bez osobnych okien i dialogów."""
    yield korzen
    for dziecko in korzen.GetChildren():
        if not isinstance(dziecko, wx.TopLevelWindow):
            yield from _okna(dziecko)


def _pasek_tytulu(okno, ciemny):
    """Ciemny pasek tytułu (Windows 10 i 11). Brak obsługi nie szkodzi."""
    try:
        wartosc = ctypes.c_int(1 if ciemny else 0)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            ctypes.c_void_p(okno.GetHandle()), 20, ctypes.byref(wartosc), 4)
    except (AttributeError, OSError):
        pass


def _kolory(kontrolka, kolory):
    if kolory is None:
        tlo = tekst = wx.NullColour
    elif isinstance(kontrolka, (wx.TextCtrl, wx.Choice, wx.ListBox)):
        tlo, tekst = wx.Colour(*kolory.pole_tlo), wx.Colour(*kolory.pole_tekst)
    else:
        tlo, tekst = wx.Colour(*kolory.tlo), wx.Colour(*kolory.tekst)
    # Warianty "Own": nowe okna potomne nie dziedziczą kolorów ani skali.
    kontrolka.SetOwnBackgroundColour(tlo)
    kontrolka.SetOwnForegroundColour(tekst)


def _wysokosc_pola(pole):
    linie = getattr(pole, "_motyw_linie", 0)
    if linie:
        ramka = pole.GetSize().height - pole.GetClientSize().height
        # Etykieta ma się zawijać, a nie poszerzać okno.
        szerokosc = pole.FromDIP(100) if isinstance(pole, wx.StaticText) else -1
        pole.SetMinSize((szerokosc, linie * pole.GetCharHeight() + max(ramka, 4) + 4))


def ustaw_linie(pole, linie):
    """Pole wielowierszowe ma mieścić tyle linii przy każdej skali.

    Dla etykiety wx.StaticText: utwórz ją ze stylem wx.ST_NO_AUTORESIZE i dodaj
    do układu z wx.EXPAND, wtedy długi tekst zawija się zamiast ucinać.
    """
    pole._motyw_linie = linie
    _wysokosc_pola(pole)


def zastosuj(okno, motyw="systemowy", skala=100):
    """Nakłada kolory i wielkość czcionek na okno oraz jego kontrolki.

    Skala liczy się zawsze od pierwotnej czcionki, więc wielokrotne wywołanie
    niczego nie kumuluje. Fokus i treść pól się nie zmieniają.
    """
    kolory = paleta(motyw)
    skala = popraw_skale(skala)
    kontrolki = list(_okna(okno))
    for kontrolka in kontrolki:
        if not hasattr(kontrolka, "_motyw_czcionka"):
            kontrolka._motyw_czcionka = kontrolka.GetFont().GetFractionalPointSize()
    for kontrolka in kontrolki:
        czcionka = kontrolka.GetFont()
        czcionka.SetFractionalPointSize(kontrolka._motyw_czcionka * skala / 100)
        kontrolka.SetOwnFont(czcionka)
        _kolory(kontrolka, kolory)
        _wysokosc_pola(kontrolka)
        # Kontrolka rysowana samodzielnie może chcieć całej palety.
        if hasattr(kontrolka, "motyw_zmieniony"):
            kontrolka.motyw_zmieniony(kolory)
        ramka = getattr(kontrolka, "_motyw_ramka", None)
        if ramka is not None:
            ramka.ustaw_kolor(kolory)
    if isinstance(okno, wx.TopLevelWindow):
        _pasek_tytulu(okno, bool(kolory and kolory.ciemna))
    for kontrolka in reversed(kontrolki):
        if kontrolka.GetSizer() is not None:
            kontrolka.Layout()
            if hasattr(kontrolka, "FitInside"):
                kontrolka.FitInside()
    okno.Refresh()


class RamkaFokusu:
    """Gruba ramka wokół aktywnej kontrolki, rysowana na panelu.

    Użycie: motyw.RamkaFokusu(panel). Kontrolki w układzie potrzebują
    odstępu co najmniej GRUBOSC + 1 pikseli.
    """

    GRUBOSC = 3

    def __init__(self, panel):
        self.panel = panel
        self.ustaw_kolor(None)
        panel._motyw_ramka = self
        panel.Bind(wx.EVT_CHILD_FOCUS, self._zmiana)
        panel.Bind(wx.EVT_PAINT, self._rysuj)
        panel.Bind(wx.EVT_SIZE, self._zmiana)

    def ustaw_kolor(self, kolory):
        self.kolor = (wx.Colour(*kolory.fokus) if kolory else
                      wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT))

    def prostokat(self):
        """Prostokąt ramki we współrzędnych panelu albo None."""
        aktywna = wx.Window.FindFocus()
        if aktywna is None or aktywna is self.panel:
            return None
        if not self.panel.IsDescendant(aktywna):
            return None
        # GetPosition, bo GetScreenPosition pola tekstowego jest przesunięte
        # o grubość jego obramowania.
        rog = aktywna.GetPosition()
        rodzic = aktywna.GetParent()
        while rodzic is not self.panel:
            rog += rodzic.GetPosition()
            rodzic = rodzic.GetParent()
        return wx.Rect(rog, aktywna.GetSize()).Inflate(self.GRUBOSC, self.GRUBOSC)

    def _zmiana(self, event):
        self.panel.Refresh()
        event.Skip()

    def _rysuj(self, event):
        dc = wx.PaintDC(self.panel)
        prostokat = self.prostokat()
        if prostokat is not None:
            dc.SetPen(wx.TRANSPARENT_PEN)
            dc.SetBrush(wx.Brush(self.kolor))
            x, y, szerokosc, wysokosc = prostokat
            g = self.GRUBOSC
            dc.DrawRectangle(x, y, szerokosc, g)
            dc.DrawRectangle(x, y + wysokosc - g, szerokosc, g)
            dc.DrawRectangle(x, y, g, wysokosc)
            dc.DrawRectangle(x + szerokosc - g, y, g, wysokosc)
