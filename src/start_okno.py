"""Ekran startowy i nawigacja po ćwiczeniach na natywnych kontrolkach Windows."""

import wx
from wx.lib.scrolledpanel import ScrolledPanel

import motyw
import plan_nauki
import statystyki as stat
import przewijanie


OPCJE_STARTU = (
    ("kontynuuj", "Kontynuuj naukę"),
    ("od_poczatku", "Rozpocznij od początku"),
    ("lekcje", "Wybierz lekcję"),
    ("plan", "Plan na dziś"),
    ("edukacja", "Centrum nauki i profile"),
    ("proba", "Próba pisania 60 sekund"),
    ("cwiczenia", "Ćwiczenia i gry"),
    ("postepy", "Moje postępy"),
    ("ustawienia", "Ustawienia"),
    ("pomoc", "Pomoc i skróty"),
)
OPCJE_CWICZEN = (
    ("klawiatura", "Poznaj klawiaturę"),
    ("pierwsze_kroki", "Pierwsze kroki"),
    ("gra", "Złap klawisz"),
    ("dyktando", "Dyktando"),
    ("dyktando_poziomy", "Dyktando z poziomami"),
    ("znaki", "Po jednym znaku"),
    ("slowa", "Po jednym słowie"),
    ("trening", "Trudne znaki"),
    ("skroty", "Trening skrótów"),
    ("numeryczna", "Klawiatura numeryczna"),
)


def dane_startu(historia, lekcje, biezaca, cel_minut, dzisiaj=None):
    """Podsumowanie jest wspólne dla czytnika i widoku graficznego."""
    historia = stat.migawka(historia)
    cel_minut = max(1, cel_minut)
    dzis = plan_nauki.sekundy_dzisiaj(historia, dzisiaj)
    procent = min(100, max(0, round(dzis * 100 / (cel_minut * 60))))
    ostatnia = plan_nauki.ostatnia_zaliczona(historia, lekcje)
    kroki = plan_nauki.plan(historia, lekcje, dzisiaj)
    linie = [
        "Bieżąca lekcja: {}.".format(biezaca or "brak"),
        "Ostatnia zaliczona: {}.".format(ostatnia or "jeszcze żadna"),
        plan_nauki.opis_postepu(historia, lekcje, dzisiaj, cel_minut),
        "Proponowane ćwiczenie: {}.".format(kroki[0].tytul)
        if kroki else "Nie ma jeszcze propozycji ćwiczeń.",
    ]
    return "\n".join(linie), procent


class OknoNawigacji(wx.Dialog):
    """Nawigacja przyciskami, bez ukrytych stref klikalnych i bez myszy."""

    def __init__(self, rodzic, tytul, opcje, wyglad, podsumowanie=None,
                 procent_dnia=None):
        super().__init__(rodzic, title=tytul,
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.wybrana = None
        self.przyciski = {}
        self.panel = ScrolledPanel(self)
        panel = self.panel
        naglowek = wx.StaticText(panel, label=tytul)
        czcionka = naglowek.GetFont()
        czcionka.SetFractionalPointSize(18)
        czcionka.SetWeight(wx.FONTWEIGHT_BOLD)
        naglowek.SetFont(czcionka)
        uklad = wx.BoxSizer(wx.VERTICAL)
        margines = self.FromDIP(12)
        uklad.Add(naglowek, 0, wx.ALL | wx.EXPAND, margines)
        self.podsumowanie = None
        if podsumowanie is not None:
            etykieta = wx.StaticText(panel, label="Twój plan i postępy:")
            self.podsumowanie = wx.TextCtrl(
                panel, value=podsumowanie, style=wx.TE_READONLY | wx.TE_MULTILINE)
            self.podsumowanie.SetName("Twój plan i postępy")
            self.podsumowanie.SetInsertionPoint(0)
            motyw.ustaw_linie(self.podsumowanie, 6)
            uklad.Add(etykieta, 0, wx.LEFT | wx.RIGHT, margines)
            uklad.Add(self.podsumowanie, 0, wx.EXPAND | wx.ALL, margines)
            etykieta_celu = wx.StaticText(panel, label="Dzienny cel: {}%".format(procent_dnia))
            self.cel = wx.Gauge(panel, range=100)
            self.cel.SetName("Dzienny cel")
            self.cel.SetValue(procent_dnia)
            uklad.Add(etykieta_celu, 0, wx.LEFT | wx.RIGHT, margines)
            uklad.Add(self.cel, 0, wx.EXPAND | wx.ALL, margines)
        instrukcja = wx.StaticText(panel, label="Tab wybiera, Enter uruchamia.")
        uklad.Add(instrukcja, 0, wx.EXPAND | wx.ALL, margines)
        # Przy większej czcionce jedna kolumna. Kolejność tworzenia zawsze
        # odpowiada kolejności przycisków czytanej przez NVDA.
        nazwa, skala = wyglad or ("systemowy", 100)
        ekran = wx.Display(max(0, wx.Display.GetFromWindow(rodzic or self))).GetClientArea()
        kolumny = 2 if skala <= 150 and ekran.width >= self.FromDIP(800) else 1
        siatka = wx.GridSizer(0, kolumny, self.FromDIP(8), self.FromDIP(8))
        for klucz, napis in opcje:
            przycisk = wx.Button(panel, label=napis)
            self.przyciski[klucz] = przycisk
            przycisk.Bind(wx.EVT_BUTTON, lambda event, k=klucz: self.wybierz(k))
            siatka.Add(przycisk, 0, wx.EXPAND)
        uklad.Add(siatka, 0, wx.EXPAND | wx.ALL, margines)
        panel.SetSizer(uklad)
        self.zamknij_btn = wx.Button(self, wx.ID_CANCEL, label="Wróć do pisania")
        self.zamknij_btn.Bind(wx.EVT_BUTTON, self._zamknij)
        calosc = wx.BoxSizer(wx.VERTICAL)
        calosc.Add(panel, 1, wx.EXPAND)
        calosc.Add(self.zamknij_btn, 0, wx.ALIGN_RIGHT | wx.ALL, margines)
        self.SetSizerAndFit(calosc)
        self.SetEscapeId(wx.ID_CANCEL)
        motyw.RamkaFokusu(panel)
        motyw.zastosuj(self, nazwa, skala)
        for przycisk in self.przyciski.values():
            minimum = self.FromDIP(wx.Size(220, 42))
            najlepszy = przycisk.GetBestSize()
            przycisk.SetMinSize(wx.Size(max(minimum.width, najlepszy.width),
                                        max(minimum.height, najlepszy.height)))
        przewijanie.dopasuj(self, panel)
        self.CentreOnParent()
        if self.przyciski:
            pierwszy = next(iter(self.przyciski.values()))
            pierwszy.SetDefault()
            # Podsumowanie jest dostępne jeden Shift+Tab przed przyciskami.
            pierwszy.SetFocus()

    def wybierz(self, klucz):
        if klucz not in self.przyciski:
            return
        self.wybrana = klucz
        self._zakoncz(wx.ID_OK)

    def _zamknij(self, event=None):
        self.wybrana = None
        self._zakoncz(wx.ID_CANCEL)

    def _zakoncz(self, kod):
        if self.IsModal():
            self.EndModal(kod)
        else:
            self.Hide()
