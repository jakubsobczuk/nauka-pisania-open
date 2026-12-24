"""Duży podgląd tekstu lekcji dla słabowidzących.

Pokazuje wzorzec bardzo dużą czcionką i zaznacza znak, który trzeba teraz
wpisać. Panel jest tylko do patrzenia: nie bierze fokusu, nie ma go w
kolejności Tab i nic nie mówi, więc nie przeszkadza czytnikowi ekranu.
"""

import wx

import logika


def podziel(tekst, szerokosc):
    """Dzieli tekst na wiersze po najwyżej szerokosc znaków.

    Zwraca listę par (początek, koniec), które razem pokrywają cały tekst.
    Łamie po spacji, a zbyt długie słowo w dowolnym miejscu.
    """
    szerokosc = max(1, szerokosc)
    wiersze = []
    poczatek = 0
    while poczatek < len(tekst):
        koniec = min(len(tekst), poczatek + szerokosc)
        if koniec < len(tekst):
            spacja = tekst.rfind(" ", poczatek, koniec)
            if spacja >= poczatek:
                koniec = spacja + 1
        wiersze.append((poczatek, koniec))
        poczatek = koniec
    return wiersze


def polozenie(wpisane, wzorzec, ignoruj_wielkosc=False):
    """Zwraca (numer znaku do wpisania lub poprawienia, czy to błąd)."""
    blad = logika.pierwszy_blad(wpisane, wzorzec, ignoruj_wielkosc)
    if blad >= 0:
        return min(blad, len(wzorzec)), True
    return len(wpisane), False


class Podglad(wx.Window):
    CZCIONKA = 26  # punkty przy skali 100%
    MARGINES = 8

    def __init__(self, rodzic):
        super().__init__(rodzic, style=wx.BORDER_NONE | wx.FULL_REPAINT_ON_RESIZE)
        self.wzorzec = ""
        self.pozycja = 0
        self.blad = False
        self.ukryty = False
        self.kolory = None
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        self.SetOwnFont(wx.Font(wx.FontInfo(self.CZCIONKA).FaceName("Consolas")
                                .Family(wx.FONTFAMILY_TELETYPE)))
        self.Bind(wx.EVT_PAINT, self._rysuj)

    def AcceptsFocus(self):
        return False

    def AcceptsFocusFromKeyboard(self):
        return False

    def ustaw(self, wzorzec, wpisane="", ignoruj_wielkosc=False, ukryty=False):
        """Odświeża podgląd. ukryty=True w dyktandzie: nie zdradza tekstu."""
        self.wzorzec = wzorzec
        self.ukryty = ukryty
        self.pozycja, self.blad = polozenie(wpisane, wzorzec, ignoruj_wielkosc)
        self.Refresh()

    def motyw_zmieniony(self, kolory):
        """Wołane przez motyw.zastosuj; None oznacza kolory systemu."""
        self.kolory = kolory
        self.Refresh()

    def DoGetBestClientSize(self):
        return wx.Size(self.FromDIP(200),
                       2 * self.GetCharHeight() + 2 * self.MARGINES)

    def _barwy(self):
        if self.kolory is not None:
            k = self.kolory
            return [wx.Colour(*c) for c in (k.pole_tlo, k.pole_tekst,
                                            k.wyroznienie_tlo, k.wyroznienie_tekst)]
        return [wx.SystemSettings.GetColour(c) for c in (
            wx.SYS_COLOUR_WINDOW, wx.SYS_COLOUR_WINDOWTEXT,
            wx.SYS_COLOUR_HIGHLIGHT, wx.SYS_COLOUR_HIGHLIGHTTEXT)]

    def wiersze_na_ekranie(self, kolumny, ile):
        """Wiersze do narysowania: bieżący jest zawsze widoczny."""
        wiersze = podziel(self.wzorzec, kolumny)
        biezacy = next((i for i, (_, koniec) in enumerate(wiersze)
                        if self.pozycja < koniec), len(wiersze) - 1)
        # Jeden wiersz wcześniej zostaje dla orientacji, jeśli jest miejsce.
        pierwszy = max(0, biezacy - 1) if ile > 1 else max(0, biezacy)
        pierwszy = max(0, min(pierwszy, len(wiersze) - ile))
        return wiersze[pierwszy:pierwszy + ile]

    def _rysuj(self, event):
        dc = wx.AutoBufferedPaintDC(self)
        tlo, tekst, wyroznienie, na_wyroznieniu = self._barwy()
        dc.SetBackground(wx.Brush(tlo))
        dc.Clear()
        dc.SetFont(self.GetFont())
        dc.SetTextForeground(tekst)
        szerokosc, wysokosc = self.GetClientSize()
        if self.ukryty:
            dc.DrawText("Dyktando", self.MARGINES, self.MARGINES)
            return
        znak_sz, znak_wys = dc.GetTextExtent("M")
        kolumny = (szerokosc - 2 * self.MARGINES) // max(1, znak_sz)
        ile = max(1, (wysokosc - 2 * self.MARGINES) // max(1, znak_wys))
        kreska = max(2, znak_wys // 12)
        y = self.MARGINES
        for poczatek, koniec in self.wiersze_na_ekranie(kolumny, ile):
            dc.SetTextForeground(tekst)
            dc.DrawText(self.wzorzec[poczatek:koniec], self.MARGINES, y)
            # Wpisane już znaki mają podkreślenie.
            gotowe = max(0, min(self.pozycja, koniec) - poczatek)
            dc.SetPen(wx.TRANSPARENT_PEN)
            dc.SetBrush(wx.Brush(tekst))
            if gotowe:
                dc.DrawRectangle(self.MARGINES, y + znak_wys - kreska,
                                 gotowe * znak_sz, kreska)
            if poczatek <= self.pozycja < koniec:
                x = self.MARGINES + (self.pozycja - poczatek) * znak_sz
                znak = self.wzorzec[self.pozycja]
                dc.SetBrush(wx.Brush(wyroznienie))
                dc.DrawRectangle(x, y, znak_sz, znak_wys)
                dc.SetTextForeground(na_wyroznieniu)
                dc.DrawText(znak, x, y)
                if znak == " ":
                    # Spacja jako leżący nawias; Consolas nie ma takiego znaku.
                    dc.SetBrush(wx.Brush(na_wyroznieniu))
                    odstep, dol = max(1, znak_sz // 6), y + znak_wys * 5 // 6
                    ucho = znak_wys // 5
                    dc.DrawRectangle(x + odstep, dol - kreska, znak_sz - 2 * odstep, kreska)
                    dc.DrawRectangle(x + odstep, dol - ucho, kreska, ucho)
                    dc.DrawRectangle(x + znak_sz - odstep - kreska, dol - ucho, kreska, ucho)
                if self.blad:
                    # Błąd: przekreślenie na ukos, czyli kształt, nie sam kolor.
                    dc.SetPen(wx.Pen(na_wyroznieniu, kreska))
                    dc.DrawLine(x, y + znak_wys, x + znak_sz, y)
            y += znak_wys
