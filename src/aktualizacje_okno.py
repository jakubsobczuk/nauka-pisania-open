"""Natywne okno aktualizacji, bez operacji sieciowych przy otwarciu."""
import threading
import webbrowser
import wx
import aktualizacje
from wersja_exe import WERSJA_PUBLICZNA


class OknoAktualizacji(wx.Dialog):
    def __init__(self, rodzic):
        super().__init__(rodzic, title="Aktualizacje programu",
                         size=(560, 300), style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        samozamkniete = threading.Event()
        self.Bind(wx.EVT_WINDOW_DESTROY,
                  lambda e: (samozamkniete.set() if e.GetEventObject() is self else None, e.Skip()))
        panel = wx.Panel(self)
        s = wx.BoxSizer(wx.VERTICAL)
        s.Add(wx.StaticText(panel, label="Zainstalowana wersja: " + WERSJA_PUBLICZNA), 0, wx.ALL, 12)
        s.Add(wx.StaticText(panel, label="Wynik sprawdzenia:"), 0, wx.LEFT, 12)
        poczatek = "Wybierz Sprawdź, aby połączyć się z GitHub."
        wynik = wx.TextCtrl(panel, value=poczatek,
                            style=wx.TE_MULTILINE | wx.TE_READONLY)
        wynik.SetName("Wynik sprawdzenia aktualizacji")
        s.Add(wynik, 1, wx.EXPAND | wx.ALL, 12)
        przyciski = wx.BoxSizer(wx.HORIZONTAL)
        sprawdz = wx.Button(panel, label="&Sprawdź")
        wydania = wx.Button(panel, label="Otwórz &wydania")
        zamknij = wx.Button(panel, wx.ID_CANCEL, "Zamknij")
        for b in (sprawdz, wydania, zamknij):
            przyciski.Add(b, 0, wx.ALL, 4)
        s.Add(przyciski, 0, wx.ALIGN_RIGHT | wx.ALL, 8)
        panel.SetSizer(s)
        zew = wx.BoxSizer(wx.VERTICAL)
        zew.Add(panel, 1, wx.EXPAND)
        self.SetSizer(zew)
        def zakoncz(opis):
            if not samozamkniete.is_set() and self:
                wynik.SetValue(opis)
                sprawdz.Enable()
                # Nie odbieraj fokusu użytkownikowi, który w czasie pobierania
                # przeszedł do „Otwórz wydania” albo „Zamknij”.
                if self.FindFocus() in (wynik, sprawdz):
                    wynik.SetFocus()
        def praca():
            try:
                opis = aktualizacje.sprawdz()
            except Exception:
                opis = "Nie udało się sprawdzić aktualizacji. Spróbuj ponownie."
            if not samozamkniete.is_set():
                wx.CallAfter(zakoncz, opis)
        def rozpocznij(event):
            sprawdz.Disable()
            wynik.SetValue("Sprawdzanie aktualizacji. Proszę czekać.")
            wynik.SetFocus()
            threading.Thread(target=praca, daemon=True).start()
        sprawdz.Bind(wx.EVT_BUTTON, rozpocznij)
        wydania.Bind(wx.EVT_BUTTON, lambda e: webbrowser.open(aktualizacje.URL_WYDANIA))
        zamknij.Bind(wx.EVT_BUTTON, lambda e: self.EndModal(wx.ID_CANCEL))
        self.SetEscapeId(wx.ID_CANCEL)
        sprawdz.SetFocus()
