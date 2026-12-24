"""Okno "Dyktando z poziomami": program czyta po kawałku, Enter oddaje część.

Osobne okno, więc nie zmienia zwykłego dyktanda w oknie głównym. W trakcie
nie ma żadnych podpowiedzi, a dyktowany tekst nie pojawia się na ekranie.
F2 powtarza część, F3 ją literuje, Escape zamyka.
"""

import time

import wx

import dyktando
import teksty_dyktand
import wyglad_dialogu

WSTEP = ("Usłyszysz kilka krótkich części. Po każdej wpisz ją i naciśnij "
         "Enter. F2 powtarza, F3 literuje, Escape zamyka.")
AUTOMAT = "Według moich wyników"


class OknoDyktanda(wx.Dialog):
    """Dyktando z poziomami.

    powiedz(tekst) mówi przez czytnik ekranu, wczytaj_historie() zwraca listę
    wpisów, zapisz_wpis(słownik) dopisuje wynik. uzyte to lista ostatnich
    tekstów; okno ją uzupełnia, więc rodzic może unikać powtórek.
    """

    def __init__(self, rodzic, powiedz, wczytaj_historie, zapisz_wpis,
                 ignoruj_wielkosc=False, wyglad=None, uzyte=None,
                 ziarno=None, zegar=time.monotonic):
        super().__init__(rodzic, title="Dyktando z poziomami",
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.powiedz = powiedz
        self.wczytaj_historie = wczytaj_historie
        self.zapisz_wpis = zapisz_wpis
        self.ignoruj_wielkosc = ignoruj_wielkosc
        self.uzyte = [] if uzyte is None else uzyte
        self.ziarno = ziarno
        self.zegar = zegar
        self.dyktando = None
        self.poziom = 1
        self.poczatek = None
        self.wynik_tekst = ""
        # Kolejność tworzenia to kolejność Tab; etykieta tuż przed kontrolką.
        wstep = wx.StaticText(self, label=WSTEP)
        etykieta_poziomu = wx.StaticText(self, label="Poziom:")
        nazwy = ["{}. {}".format(i, n) for i, n in
                 enumerate(teksty_dyktand.nazwy_poziomow(), 1)]
        self.wybor = wx.Choice(self, choices=[AUTOMAT] + nazwy)
        self.wybor.SetSelection(0)
        self.start_btn = wx.Button(self, label="Zacznij &dyktando")
        etykieta_pola = wx.StaticText(self, label="Twój tekst:")
        self.pole = wx.TextCtrl(self, style=wx.TE_PROCESS_ENTER)
        etykieta_kom = wx.StaticText(self, label="Komunikat:")
        self.komunikat_pole = wx.TextCtrl(
            self, style=wx.TE_READONLY | wx.TE_MULTILINE)
        self.komunikat_pole.SetMinSize(self.FromDIP(wx.Size(520, 120)))
        self.zamknij_btn = wx.Button(self, wx.ID_CANCEL, label="Zamknij")
        uklad = wx.BoxSizer(wx.VERTICAL)
        for kontrolka in (wstep, etykieta_poziomu, self.wybor,
                          self.start_btn, etykieta_pola, self.pole,
                          etykieta_kom):
            uklad.Add(kontrolka, 0, wx.EXPAND | wx.ALL, 4)
        uklad.Add(self.komunikat_pole, 1, wx.EXPAND | wx.ALL, 4)
        uklad.Add(self.zamknij_btn, 0, wx.ALIGN_RIGHT | wx.ALL, 4)
        wstep.Wrap(self.FromDIP(520))
        self.SetSizerAndFit(uklad)
        self.SetEscapeId(wx.ID_CANCEL)
        self.start_btn.SetDefault()
        self.start_btn.Bind(wx.EVT_BUTTON, self.zacznij)
        self.pole.Bind(wx.EVT_TEXT_ENTER, self.zatwierdz)
        self.pole.Bind(wx.EVT_TEXT, self._pisanie)
        self.Bind(wx.EVT_CHAR_HOOK, self._klawisz_okna)
        self.id_powtorz, self.id_literuj = wx.NewIdRef(), wx.NewIdRef()
        self.Bind(wx.EVT_MENU, lambda e: self.powtorz(), id=self.id_powtorz)
        self.Bind(wx.EVT_MENU, lambda e: self.literuj(), id=self.id_literuj)
        self.SetAcceleratorTable(wx.AcceleratorTable([
            (wx.ACCEL_NORMAL, wx.WXK_F2, self.id_powtorz),
            (wx.ACCEL_NORMAL, wx.WXK_F3, self.id_literuj),
        ]))
        wyglad_dialogu.dopasuj(self, wyglad, zawijane=(wstep,))
        self.start_btn.SetFocus()
        self.CentreOnParent()

    @property
    def trwa(self):
        return self.dyktando is not None and not self.dyktando.skonczone

    def pokaz(self, tekst, mowa=None):
        """Wpisuje komunikat do pola i mówi go (albo osobny tekst mowa)."""
        self.komunikat_pole.SetValue(tekst)
        self.powiedz(tekst if mowa is None else mowa)

    def _czesc(self):
        return "Część {} z {}.".format(
            self.dyktando.numer, len(self.dyktando.fragmenty))

    def _dyktuj(self, wstep=""):
        # Na ekranie tylko numer części, sam tekst idzie wyłącznie do mowy.
        naglowek = " ".join(t for t in (wstep, self._czesc()) if t)
        self.pokaz(naglowek, naglowek + " " + self.dyktando.do_mowy())

    def zacznij(self, event=None):
        wybrany = self.wybor.GetSelection()
        if wybrany <= 0:
            self.poziom, zdanie = teksty_dyktand.dobierz_poziom(
                self.wczytaj_historie())
        else:
            self.poziom = wybrany
            zdanie = "Poziom {}: {}.".format(
                wybrany, teksty_dyktand.nazwy_poziomow()[wybrany - 1])
        tekst = teksty_dyktand.wybierz(self.poziom, self.uzyte, self.ziarno)
        self.uzyte.append(tekst)
        self.dyktando = dyktando.Dyktando(
            tekst, ignoruj_wielkosc=self.ignoruj_wielkosc)
        self.poczatek = None
        self.wynik_tekst = ""
        self.pole.SetValue("")
        self.pole.SetFocus()
        self._dyktuj(zdanie)

    def _pisanie(self, event):
        if self.trwa and self.poczatek is None and self.pole.GetValue():
            self.poczatek = self.zegar()
        event.Skip()

    def zatwierdz(self, event=None):
        """Enter w polu pisania."""
        if self.dyktando is None:
            self.zacznij()
        elif self.dyktando.skonczone:
            # Podwójny Enter po ostatniej części nie zaczyna od nowa.
            self.pokaz(self.wynik_tekst)
        elif self.dyktando.odpowiedz(self.pole.GetValue()) is None:
            self.powtorz()
        else:
            self.pole.SetValue("")
            if self.dyktando.skonczone:
                self._zakoncz()
            else:
                self._dyktuj()

    def _zakoncz(self):
        czas = 0 if self.poczatek is None else self.zegar() - self.poczatek
        wpis = self.dyktando.wpis_historii(
            teksty_dyktand.nazwa_wpisu(self.poziom), czas)
        linie = [self.dyktando.opis_wyniku()]
        try:
            self.zapisz_wpis(wpis)
        except OSError:
            linie.insert(0, "Nie udało się zapisać wyniku na dysku.")
        else:
            if self.wybor.GetSelection() <= 0:
                linie.append(teksty_dyktand.dobierz_poziom(
                    self.wczytaj_historie())[1])
        linie.append("Alt D zaczyna następne dyktando.")
        self.wynik_tekst = "\n".join(linie)
        self.pokaz(self.wynik_tekst)

    def powtorz(self):
        if self.trwa:
            self.powiedz(self.dyktando.powtorz())
        else:
            self.powiedz(self.wynik_tekst or WSTEP)

    def literuj(self):
        if self.trwa:
            self.powiedz(self.dyktando.literuj())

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
