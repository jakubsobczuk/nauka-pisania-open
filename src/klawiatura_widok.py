"""Wizualna mapa polskiej klawiatury QWERTY. Nie przechwytuje fokusu."""

import wx

from cwiczenia_adaptacyjne import kombinacja_klawiszy, jak_wpisac

# Szerokości klawiszy podane w jednostkach zwykłego klawisza.
def _litery(tekst):
    return tuple((znak, znak.upper(), 1) for znak in tekst)


RZEDY = (
    _litery("`1234567890-="),
    _litery("qwertyuiop[]\\"),
    _litery("asdfghjkl;'"),
    (("lewy Shift", "Shift", 1.6),) + _litery("zxcvbnm,./")
    + (("prawy Shift", "Shift", 1.6),),
    ((" ", "Spacja", 5.5), ("prawy Alt", "Alt Gr", 1.8)),
)


def wskazowka(znak, ukryty=False, reka="obie"):
    if ukryty:
        return "Dyktando: wskazówki klawiszy są ukryte."
    if not znak:
        return "Koniec tekstu."
    if reka in ("lewa", "prawa"):
        import wymowa
        klawisz, mod = kombinacja_klawiszy(znak)
        if klawisz:
            modyfikatory = ["Shift" if "Shift" in m else m for m in mod]
            return "Klawisz: {}. {}Przesuń dłoń swobodnie; wybierz wygodny palec.".format(
                wymowa.nazwa_znaku(klawisz),
                ("Modyfikatory: " + ", ".join(modyfikatory) + ". ") if mod else "")
    return jak_wpisac(znak) or "Brak wskazówki dla tego znaku."


def aktywne_klawisze(znak, ukryty=False, reka="obie"):
    if ukryty or not znak:
        return frozenset()
    klawisz, modyfikatory = kombinacja_klawiszy(znak)
    wynik = frozenset((klawisz, *modyfikatory)) if klawisz else frozenset()
    if reka in ("lewa", "prawa") and any("Shift" in m for m in modyfikatory):
        wynik = wynik | {"lewy Shift", "prawy Shift"}
    return wynik


class WidokKlawiatury(wx.Window):
    def __init__(self, rodzic):
        super().__init__(rodzic, style=wx.BORDER_NONE | wx.FULL_REPAINT_ON_RESIZE)
        self.aktywne = frozenset()
        self.ukryty = False
        self.blad = False
        self.kolory = None
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        self.SetOwnFont(wx.Font(wx.FontInfo(11).Family(wx.FONTFAMILY_SWISS)))
        self.Bind(wx.EVT_PAINT, self._rysuj)

    def AcceptsFocus(self):
        return False

    def AcceptsFocusFromKeyboard(self):
        return False

    def DoGetBestClientSize(self):
        return wx.Size(self.FromDIP(140), max(self.FromDIP(116), 5 * self.GetCharHeight() + 16))

    def ustaw(self, znak, ukryty=False, blad=False, reka="obie"):
        stan = (aktywne_klawisze(znak, ukryty, reka), bool(ukryty), bool(blad and not ukryty))
        if stan == (self.aktywne, self.ukryty, self.blad):
            return
        self.aktywne, self.ukryty, self.blad = stan
        self.Refresh()

    def motyw_zmieniony(self, kolory):
        self.kolory = kolory
        self.InvalidateBestSize()
        self.Refresh()

    def _barwy(self):
        if self.kolory:
            p = self.kolory
            return tuple(wx.Colour(*c) for c in (
                p.tlo, p.pole_tlo, p.pole_tekst, p.fokus,
                p.wyroznienie_tlo, p.wyroznienie_tekst))
        kolor = wx.SystemSettings.GetColour
        return (kolor(wx.SYS_COLOUR_WINDOW), kolor(wx.SYS_COLOUR_BTNFACE),
                kolor(wx.SYS_COLOUR_BTNTEXT), kolor(wx.SYS_COLOUR_WINDOWTEXT),
                kolor(wx.SYS_COLOUR_HIGHLIGHT), kolor(wx.SYS_COLOUR_HIGHLIGHTTEXT))

    def _rysuj(self, event):
        dc = wx.AutoBufferedPaintDC(self)
        tlo, pole, tekst, ramka, aktywne_tlo, aktywne_tekst = self._barwy()
        dc.SetBackground(wx.Brush(tlo))
        dc.Clear()
        if self.ukryty:
            return
        w, h = self.GetClientSize()
        m = self.FromDIP(4)
        szerokosc_jednostki = max(1.0, (w - 2*m) / max(
            sum(k[2] for k in rzad) for rzad in RZEDY))
        wysokosc = max(1.0, (h - 2*m) / len(RZEDY))
        # Przy wąskim oknie napisy klawiszy mieszczą się dzięki krótkim nazwom
        # i ograniczeniu czcionki w samym rysunku. Tekstowa wskazówka obok
        # zawsze zachowuje skalę wybraną przez użytkownika.
        czcionka = wx.Font(self.GetFont())
        czcionka.SetFractionalPointSize(max(6, min(
            czcionka.GetFractionalPointSize(), szerokosc_jednostki * 0.43,
            wysokosc * 0.43)))
        dc.SetFont(czcionka)
        for nr, rzad in enumerate(RZEDY):
            x = (w - szerokosc_jednostki * sum(k[2] for k in rzad)) / 2
            y = m + nr * wysokosc
            for klawisz, etykieta, jednostki in rzad:
                szer = max(1, round(jednostki * szerokosc_jednostki) - m)
                wys = max(1, int(wysokosc) - m)
                rx, ry = round(x + m/2), round(y)
                wybrany = klawisz in self.aktywne
                dc.SetPen(wx.Pen(ramka, 3 if wybrany else 1))
                dc.SetBrush(wx.Brush(aktywne_tlo if wybrany else pole))
                dc.DrawRoundedRectangle(rx, ry, szer, wys, min(5, szer//2, wys//2))
                dc.SetTextForeground(aktywne_tekst if wybrany else tekst)
                tw, th = dc.GetTextExtent(etykieta)
                dc.DrawText(etykieta, rx + max(0, (szer-tw)//2),
                            ry + max(0, (wys-th)//2))
                if wybrany:
                    # Podwójne podkreślenie oznacza cel także bez koloru.
                    dc.SetPen(wx.Pen(aktywne_tekst, 2))
                    dc.DrawLine(rx+2, ry+max(2, wys-4), rx+szer-2, ry+max(2, wys-4))
                    if self.blad:
                        dc.DrawLine(rx, ry+wys, rx+szer, ry)
                x += jednostki * szerokosc_jednostki
