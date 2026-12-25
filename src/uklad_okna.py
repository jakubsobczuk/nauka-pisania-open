"""Kontrolki głównego okna i ich ułożenie."""

import wx
from wx.lib.scrolledpanel import ScrolledPanel

import klawiatura_widok
import motyw
import podglad
from lekcje import nazwy_lekcji

BEZ_WYNIKU = "Celność: -, prędkość: - znak/min"


def zbuduj(okno):
    """Tworzy kontrolki jako pola okna."""
    panel = ScrolledPanel(okno)
    naglowek = wx.StaticText(panel, label="Ćwiczenie pisania")
    czcionka_naglowka = naglowek.GetFont()
    czcionka_naglowka.SetFractionalPointSize(16)
    czcionka_naglowka.SetWeight(wx.FONTWEIGHT_BOLD)
    naglowek.SetFont(czcionka_naglowka)
    # Kolejność tworzenia to kolejność Tab; etykieta statyczna tuż przed
    # kontrolką daje jej nazwę w czytniku ekranu (SetName jej nie daje).
    etykieta_lekcji = wx.StaticText(panel, label="Lekcja:")
    okno.wybor = wx.Choice(panel, choices=nazwy_lekcji())
    okno.wybor.SetName("Wybór lekcji")
    okno.ignoruj_check = wx.CheckBox(panel, label="Ignoruj wielkość liter")
    okno.ignoruj_check.SetName("Ignoruj wielkość liter")
    okno.etykieta_postepu = wx.StaticText(panel, label="Postęp lekcji:")
    okno.postep_lekcji = wx.Gauge(panel, range=100)
    okno.postep_lekcji.SetName("Postęp lekcji")
    etykieta_wzor = wx.StaticText(panel, label="Tekst do wpisania:")
    okno.wzor = wx.TextCtrl(
        panel, style=wx.TE_READONLY | wx.TE_MULTILINE | wx.TE_NO_VSCROLL
    )
    okno.wzor.SetName("Tekst do wpisania")
    okno.podglad = podglad.Podglad(panel)
    etykieta_we = wx.StaticText(panel, label="Twój tekst:")
    okno.wejscie = wx.TextCtrl(panel, style=wx.TE_PROCESS_ENTER)
    okno.wejscie.SetName("Pole do wpisywania")
    font = wx.Font(16, wx.FONTFAMILY_TELETYPE, wx.FONTSTYLE_NORMAL,
                   wx.FONTWEIGHT_NORMAL)
    okno.wejscie.SetFont(font)
    okno.wskazowka_klawisza = wx.StaticText(
        panel, label="", style=wx.ST_NO_AUTORESIZE)
    okno.klawiatura_widok = klawiatura_widok.WidokKlawiatury(panel)
    etykieta_kom = wx.StaticText(panel, label="Komunikat:")
    okno.komunikat_pole = wx.TextCtrl(
        panel, style=wx.TE_READONLY | wx.TE_MULTILINE
    )
    okno.komunikat_pole.SetName("Komunikaty programu")
    okno.statyki_etykieta = wx.StaticText(
        panel, label=BEZ_WYNIKU,
        style=wx.ST_NO_AUTORESIZE
    )
    okno.przycisk_start = wx.Button(panel, label="Ekran startowy")
    okno.przycisk_nast = wx.Button(panel, label="Następna lekcja (Ctrl+N)")
    okno.przycisk_powtorz = wx.Button(panel, label="Powtórz lekcję (Ctrl+R)")
    okno.przycisk_postepy = wx.Button(panel, label="Postępy (Ctrl+S)")
    okno.przycisk_koniec = wx.Button(panel, label="Zakończ (Ctrl+Q)")
    rzut = wx.BoxSizer(wx.VERTICAL)
    odstep = okno.FromDIP(6)
    rzut.Add(naglowek, 0, wx.EXPAND | wx.ALL, odstep)
    okno.wybor.SetMinSize(okno.FromDIP(wx.Size(200, -1)))
    linia = wx.BoxSizer(wx.HORIZONTAL)
    linia.Add(etykieta_lekcji, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 4)
    linia.Add(okno.wybor, 1, wx.ALL, 4)
    rzut.Add(linia, 0, wx.EXPAND)
    rzut.Add(okno.ignoruj_check, 0, wx.ALL, odstep)
    rzut.Add(okno.etykieta_postepu, 0, wx.LEFT, odstep)
    rzut.Add(okno.postep_lekcji, 0, wx.EXPAND | wx.ALL, odstep)
    rzut.Add(etykieta_wzor, 0, wx.LEFT | wx.TOP, 4)
    rzut.Add(okno.wzor, 0, wx.EXPAND | wx.ALL, 4)
    rzut.Add(okno.podglad, 1, wx.EXPAND | wx.ALL, 4)
    rzut.Add(etykieta_we, 0, wx.LEFT | wx.TOP, 4)
    rzut.Add(okno.wejscie, 0, wx.EXPAND | wx.ALL, odstep)
    rzut.Add(okno.wskazowka_klawisza, 0, wx.EXPAND | wx.ALL, odstep)
    rzut.Add(okno.klawiatura_widok, 0, wx.EXPAND | wx.ALL, odstep)
    rzut.Add(etykieta_kom, 0, wx.LEFT | wx.TOP, 4)
    rzut.Add(okno.komunikat_pole, 0, wx.EXPAND | wx.ALL, 4)
    rzut.Add(okno.statyki_etykieta, 0, wx.EXPAND | wx.ALL, 4)
    przyciski = wx.WrapSizer(wx.HORIZONTAL, wx.EXTEND_LAST_ON_EACH_LINE)
    for przycisk in (okno.przycisk_start, okno.przycisk_nast, okno.przycisk_powtorz,
                     okno.przycisk_postepy, okno.przycisk_koniec):
        przyciski.Add(przycisk, 1, wx.ALL, 4)
    rzut.Add(przyciski, 0, wx.EXPAND)
    panel.SetSizer(rzut)
    panel.SetupScrolling(scroll_x=False, scrollToTop=False)
    motyw.RamkaFokusu(panel)
    motyw.ustaw_linie(okno.wskazowka_klawisza, 3)
    motyw.ustaw_linie(okno.wzor, 2)
    motyw.ustaw_linie(okno.komunikat_pole, 3)
    motyw.ustaw_linie(okno.statyki_etykieta, 2)
