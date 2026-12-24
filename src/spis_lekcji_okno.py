"""Okno „Znajdź lekcję”: lista lekcji z filtrem i stanem każdej z nich.

Okno niczego samo nie uruchamia: po zamknięciu program czyta atrybut
wybrana (nazwa lekcji albo None).
"""

import unicodedata

import wx

import plan_nauki
import statystyki
import wyglad_dialogu

PRZERWA_MS = 600  # tyle ciszy w polu, zanim padnie liczba znalezionych
BRAK = "Nie ma takiej lekcji."
ZALICZONA = ". Zaliczona"


def pozycje(historia, lekcje):
    """Krotki (nazwa, tekst na liście) w kolejności lekcji.

    Liczą się tylko przepisane lekcje: nie trening, dyktando, próba na czas
    ani wklejony tekst.
    """
    proste = [w for w in historia or []
              if isinstance(w, dict) and w.get("tryb") in (None, "", "lekcja")]
    zdane = plan_nauki.zaliczone(proste, lekcje)
    najlepsze = {}
    nazwy = {nazwa for nazwa, _ in lekcje}
    for wpis in plan_nauki._wpisy_lekcji(statystyki.poprawne_wpisy(proste),
                                         nazwy):
        wynik = (wpis["celnosc"], wpis["predkosc"])
        najlepsze[wpis["lekcja"]] = max(wynik,
                                        najlepsze.get(wpis["lekcja"], wynik))
    return [(nazwa, _opis(nazwa, nazwa in zdane, najlepsze.get(nazwa)))
            for nazwa, _ in lekcje]


def _opis(nazwa, zdana, wynik):
    """Nazwa zawsze na początku: po niej szuka się na liście i w brajlu."""
    if wynik is None:
        return nazwa + ". Nowa."
    celnosc = statystyki.liczba(wynik[0])
    if zdana:
        return "{}{}, najlepiej {}%, {}.".format(
            nazwa, ZALICZONA, celnosc, statystyki.tempo(wynik[1]))
    return "{}. Jeszcze nie zaliczona, najlepiej {}%.".format(nazwa, celnosc)


def _uprosc(tekst):
    """Małe litery bez polskich znaków: „Żółw” i „zolw” to to samo."""
    rozlozone = unicodedata.normalize("NFKD", tekst.casefold())
    return "".join(z for z in rozlozone
                   if not unicodedata.combining(z)).replace("ł", "l")


def filtruj(spis, szukane, tylko_nowe):
    """Pozycje, których nazwa zawiera każde z wpisanych słów.

    tylko_nowe: bez zaliczonych. Kolejność lekcji się nie zmienia.
    """
    slowa = _uprosc(szukane).split()
    return [(nazwa, tekst) for nazwa, tekst in spis
            if all(s in _uprosc(nazwa) for s in slowa)
            and not (tylko_nowe and tekst.startswith(nazwa + ZALICZONA))]


def zdanie_o_wyniku(widoczne):
    """Co powiedzieć po zmianie filtra."""
    if not widoczne:
        return BRAK
    ile = len(widoczne)
    forma = statystyki.odmien(ile, "lekcję", "lekcje", "lekcji")
    if ile == 1:
        return "Znaleziono 1 {}: {}".format(forma, widoczne[0][1])
    return "Znaleziono {} {}. Pierwsza: {}".format(ile, forma, widoczne[0][1])


class OknoSpisuLekcji(wx.Dialog):
    """Użycie: with OknoSpisuLekcji(...) as o: o.ShowModal(); o.wybrana"""

    def __init__(self, rodzic, powiedz, historia, lekcje, biezaca=None,
                 wyglad=None):
        super().__init__(rodzic, title="Znajdź lekcję",
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.powiedz = powiedz
        self.spis = pozycje(historia, lekcje)
        self.widoczne = []
        self.wybrana = None
        # Etykieta musi powstać przed polem: z niej NVDA bierze nazwę.
        etykieta_szukania = wx.StaticText(self, label="Szukaj:")
        self.szukaj = wx.TextCtrl(self)
        self.tylko_nowe = wx.CheckBox(self, label="Tylko niezaliczone")
        etykieta_listy = wx.StaticText(self, label="Lekcje:")
        self.lista = wx.ListBox(self, style=wx.LB_SINGLE | wx.LB_HSCROLL)
        self.lista.SetMinSize(self.FromDIP(wx.Size(560, 240)))
        self.zacznij_btn = wx.Button(self, wx.ID_OK, label="&Zacznij")
        self.zamknij_btn = wx.Button(self, wx.ID_CANCEL, label="Zamknij")
        przyciski = wx.BoxSizer(wx.HORIZONTAL)
        przyciski.Add(self.zacznij_btn, 0, wx.ALL, 4)
        przyciski.Add(self.zamknij_btn, 0, wx.ALL, 4)
        uklad = wx.BoxSizer(wx.VERTICAL)
        uklad.Add(etykieta_szukania, 0, wx.LEFT | wx.TOP, 8)
        uklad.Add(self.szukaj, 0, wx.EXPAND | wx.ALL, 8)
        uklad.Add(self.tylko_nowe, 0, wx.LEFT | wx.BOTTOM, 8)
        uklad.Add(etykieta_listy, 0, wx.LEFT, 8)
        uklad.Add(self.lista, 1, wx.EXPAND | wx.ALL, 8)
        uklad.Add(przyciski, 0, wx.ALIGN_RIGHT | wx.ALL, 4)
        self.SetSizerAndFit(uklad)
        self.SetEscapeId(wx.ID_CANCEL)
        self.zacznij_btn.SetDefault()
        self.zegar = wx.Timer(self)
        self._odswiez(biezaca)
        self.Bind(wx.EVT_TIMER, self._powiedz_wynik, self.zegar)
        self.szukaj.Bind(wx.EVT_TEXT, self._zmiana_filtra)
        self.szukaj.Bind(wx.EVT_KEY_DOWN, self._klawisz_w_polu)
        self.tylko_nowe.Bind(wx.EVT_CHECKBOX, self._zmiana_filtra)
        self.zacznij_btn.Bind(wx.EVT_BUTTON, self.zacznij)
        self.zamknij_btn.Bind(wx.EVT_BUTTON, self.zamknij)
        self.lista.Bind(wx.EVT_LISTBOX_DCLICK, self.zacznij)
        self.Bind(wx.EVT_CLOSE, self.zamknij)
        self.Bind(wx.EVT_CHAR_HOOK, self._klawisz)
        wyglad_dialogu.dopasuj(self, wyglad)
        self.szukaj.SetFocus()
        self.CentreOnParent()

    def _odswiez(self, zaznacz=None):
        """Lista według filtra; zaznacza lekcję `zaznacz`, jeśli ją widać."""
        self.widoczne = filtruj(self.spis, self.szukaj.GetValue(),
                                self.tylko_nowe.GetValue())
        self.lista.Freeze()  # bez tego 500 pozycji wypełnia się 2 sekundy
        self.lista.Set([tekst for _, tekst in self.widoczne])
        self.lista.Thaw()
        if self.widoczne:
            nazwy = [nazwa for nazwa, _ in self.widoczne]
            numer = nazwy.index(zaznacz) if zaznacz in nazwy else 0
            self.lista.SetSelection(numer)
            self.lista.EnsureVisible(numer)
        self.zacznij_btn.Enable(bool(self.widoczne))

    def _zaznaczona(self):
        numer = self.lista.GetSelection()
        return None if numer == wx.NOT_FOUND else self.widoczne[numer][0]

    def _zmiana_filtra(self, event=None):
        self._odswiez(self._zaznaczona())
        self.zegar.StartOnce(PRZERWA_MS)  # każda litera liczy czas od nowa

    def _powiedz_wynik(self, event=None):
        self.powiedz(zdanie_o_wyniku(self.widoczne))

    def _zakoncz(self, wynik):
        self.zegar.Stop()
        if self.IsModal():
            self.EndModal(wynik)
        else:
            self.Hide()

    def zacznij(self, event=None):
        nazwa = self._zaznaczona()
        if nazwa is None:
            self.zegar.Stop()
            self.powiedz(BRAK)
            return
        self.wybrana = nazwa
        self._zakoncz(wx.ID_OK)

    def zamknij(self, event=None):
        self._zakoncz(wx.ID_CANCEL)

    def _klawisz(self, event):
        kod = event.GetKeyCode()
        skad = event.GetEventObject()
        if kod == wx.WXK_ESCAPE:
            self.zamknij()
        elif (kod in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER)
              and skad in (self.szukaj, self.lista, self.tylko_nowe)):
            self.zacznij()
        else:
            event.Skip()

    def _klawisz_w_polu(self, event):
        if (event.GetKeyCode() in (wx.WXK_DOWN, wx.WXK_NUMPAD_DOWN)
                and self.widoczne):
            self.lista.SetFocus()
        else:
            event.Skip()
