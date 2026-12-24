"""Okno dialogowe, które przy dużej czcionce przewija się, zamiast uciekać z ekranu.

Pola leżą w ScrolledPanel (sam jedzie za fokusem), a przyciski pod nim,
więc „Zapisz” i „Anuluj” widać zawsze.
"""

import wx


def dopasuj(okno, panel):
    """Okno wielkości zawartości, ale nie większe niż ekran.

    okno: dialog, którego sizer ma w środku panel z proporcją 1.
    panel: ScrolledPanel z własnym sizerem. Wołać po nałożeniu czcionki.
    """
    pola = panel.GetSizer().GetMinSize()
    okno.SetMinSize(wx.DefaultSize)
    panel.SetMinSize(pola)
    potrzeba = okno.GetSizer().GetMinSize()
    ekran = wx.Display(max(0, wx.Display.GetFromWindow(okno))).GetClientArea()
    ramka = okno.GetSize() - okno.GetClientSize()
    miejsce = wx.Size(ekran.width - ramka.width, ekran.height - ramka.height)
    if potrzeba.height > miejsce.height:  # pasek przewijania zabiera szerokość
        potrzeba.width += max(0, wx.SystemSettings.GetMetric(
            wx.SYS_VSCROLL_X, okno))
    # Bez tego panel domagałby się całej wysokości i wypchnął przyciski.
    panel.SetMinSize(wx.Size(1, 1))
    okno.SetClientSize(wx.Size(min(potrzeba.width, miejsce.width),
                               min(potrzeba.height, miejsce.height)))
    okno.SetVirtualSize(okno.GetClientSize())
    okno.Layout()
    panel.SetupScrolling(scrollToTop=False)
