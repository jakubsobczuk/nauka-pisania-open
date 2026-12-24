"""Motyw i skala czcionek dla dodatkowych okien Konstruktora."""

import wx

import motyw

SZEROKOSC_ZAWIJANIA = 520


def dopasuj(okno, wyglad, zawijane=()):
    """Nakłada wygląd i dopasowuje rozmiar okna.

    wyglad: para (motyw, skala) z ustawień albo None (zostaw jak jest).
    zawijane: etykiety z długim tekstem do ponownego zawinięcia.
    Okno nie wychodzi poza ekran.
    """
    if wyglad is None:
        return
    nazwa, skala = wyglad
    # Zawijanie wpisuje znaki nowej linii w etykietę, więc pamiętamy tekst.
    teksty = [" ".join(e.GetLabel().split()) for e in zawijane]
    motyw.zastosuj(okno, nazwa, skala)
    ekran = wx.Display(max(0, wx.Display.GetFromWindow(okno))).GetClientArea()
    szerokosc = min(
        okno.FromDIP(SZEROKOSC_ZAWIJANIA) * motyw.popraw_skale(skala) // 100,
        ekran.width - okno.FromDIP(60))
    for etykieta, tekst in zip(zawijane, teksty):
        etykieta.SetLabel(tekst)
        etykieta.Wrap(szerokosc)
    okno.SetMinSize(wx.DefaultSize)
    okno.GetSizer().Fit(okno)
    rozmiar = okno.GetSize()
    okno.SetSize(wx.Size(min(rozmiar.width, ekran.width),
                         min(rozmiar.height, ekran.height)))
    # motyw.zastosuj woła FitInside, po którym układ liczyłby się dla
    # obszaru większego niż widoczny i kontrolki wystawałyby z okna.
    okno.SetVirtualSize(okno.GetClientSize())
    okno.Layout()
