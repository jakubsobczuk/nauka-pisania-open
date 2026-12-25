"""Okno ustawień: dźwięki, mowa, ignorowanie wielkości.

Kontrakt z testami U1: UstawieniaOkno(okno, callback) — callback dostaje
dialog. Przyciski: zapisz_btn, anuluj_btn. Kontrolki: dzwieki_check,
kazdy_znak_check, mowa_check, ignoruj_check, tryb_radio (Domyślny tryb).
Metody: zapisz(), odczytaj(), zamknij(kod).
Zapis przez ustawienia.zmien — scalany z plikiem, nie kasuje innych
ustawień (ostatnia_lekcja itp.).
"""

import wx

import glosy
import logika
import motyw
import mowa_publiczna
import przewijanie
import ustawienia as ust
import wyglad_dialogu
from wx.lib.scrolledpanel import ScrolledPanel

TRYBY = (0, 60, 120)  # wartości domyslny_tryb, w kolejności RadioBoxa
OGLASZANIE = (("bledy", "Tylko błędy"), ("znaki", "Błędy i każdy następny znak"),
              ("nic", "Nic podczas pisania"))
SKALE = (100, 125, 150, 175, 200, 250, 300)


class UstawieniaOkno(wx.Dialog):
    def __init__(self, parent=None, callback=None):
        # style dialogu, nie ramy: Escape zamyka, brak paska powiększania
        super().__init__(parent, style=wx.DEFAULT_DIALOG_STYLE)
        self.callback = callback
        self.problemy = []  # zdania o tym, czego nie udało się zapisać
        self.SetTitle("Ustawienia")
        self.SetEscapeId(wx.ID_CANCEL)
        ustawienia, _ = ust.wczytaj(logika.sciezka_ustawien())
        # focus na pierwszym checku: od razu czytelne klawiaturą
        panel = ScrolledPanel(self)
        main_sizer = wx.BoxSizer(wx.VERTICAL)

        self.dzwieki_check = wx.CheckBox(panel, label="Dźwięki włączone")
        self.kazdy_znak_check = wx.CheckBox(panel, label="Dźwięk przy każdym znaku")
        self.mowa_check = wx.CheckBox(panel, label="Mowa (czytanie komunikatów)")
        self.ignoruj_check = wx.CheckBox(panel, label="Ignoruj wielkość liter")
        self.ekran_startowy_check = wx.CheckBox(panel, label="Pokazuj ekran startowy")
        self.wizualna_klawiatura_check = wx.CheckBox(panel, label="Pokazuj klawiaturę na ekranie")
        self.tryb_radio = wx.RadioBox(
            panel, label="Domyślny tryb", choices=["Zwykły", "60 s", "120 s"])

        # Etykieta tuż przed polem, bo z niej NVDA bierze nazwę.
        etykieta_ogl = wx.StaticText(panel, label="Co mówić podczas pisania:")
        self.oglaszanie_wybor = wx.Choice(panel, choices=[n for _, n in OGLASZANIE])
        etykieta_glosu = wx.StaticText(panel, label="Głos, gdy NVDA nie działa:")
        self.glosy = [("", "Automatycznie, polski")] + [
            (g.ident, g.nazwa) for g in glosy.spis()]
        self.glos_wybor = wx.Choice(panel, choices=[n for _, n in self.glosy])
        etykieta_tempa = wx.StaticText(panel, label="Tempo mowy, gdy NVDA nie działa:")
        self.tempo_wybor = wx.Choice(panel, choices=[t[1] for t in glosy.TEMPA])
        self.posluchaj_btn = wx.Button(panel, label="&Posłuchaj tego głosu")
        etykieta_motywu = wx.StaticText(panel, label="Kolory:")
        self.motyw_wybor = wx.Choice(panel, choices=[n for _, n in motyw.NAZWY])
        etykieta_skali = wx.StaticText(panel, label="Wielkość czcionki:")
        self.skala_wybor = wx.Choice(
            panel, choices=["{} procent".format(s) for s in SKALE])
        etykieta_celu = wx.StaticText(panel, label="Cel na dzień:")
        self.cel_wybor = wx.Choice(
            panel, choices=["{} minut".format(m) for m in ust.CELE_MINUT])
        self._wypelnij(ustawienia)
        # Poza panelem: przyciski widać zawsze, przewijają się tylko pola.
        self.zapisz_btn = wx.Button(self, wx.ID_OK, "Zapisz")
        self.anuluj_btn = wx.Button(self, wx.ID_CANCEL, "Anuluj")
        self.zapisz_btn.SetDefault()

        button_sizer = wx.BoxSizer(wx.HORIZONTAL)
        button_sizer.AddStretchSpacer()
        button_sizer.Add(self.zapisz_btn, 0, wx.ALL, 6)
        button_sizer.Add(self.anuluj_btn, 0, wx.ALL, 6)

        for kontrolka in (self.dzwieki_check, self.kazdy_znak_check,
                          self.mowa_check, self.ignoruj_check,
                          self.ekran_startowy_check, self.wizualna_klawiatura_check,
                         self.tryb_radio, etykieta_ogl, self.oglaszanie_wybor,
                         etykieta_glosu, self.glos_wybor, etykieta_tempa,
                         self.tempo_wybor, self.posluchaj_btn,
                         etykieta_motywu, self.motyw_wybor, etykieta_skali,
                         self.skala_wybor, etykieta_celu, self.cel_wybor):
            main_sizer.Add(kontrolka, 0, wx.ALL | wx.EXPAND, 6)
        panel.SetSizer(main_sizer)
        calosc = wx.BoxSizer(wx.VERTICAL)
        calosc.Add(panel, 1, wx.EXPAND)
        calosc.Add(button_sizer, 0, wx.EXPAND)
        self.SetSizerAndFit(calosc)
        wyglad_dialogu.dopasuj(self, (ustawienia["motyw"], ustawienia["skala"]))
        przewijanie.dopasuj(self, panel)
        self.CentreOnParent()
        self.dzwieki_check.SetFocus()

        self.zapisz_btn.Bind(wx.EVT_BUTTON, self._zapisz)
        self.anuluj_btn.Bind(wx.EVT_BUTTON, self._anuluj)
        self.posluchaj_btn.Bind(wx.EVT_BUTTON, self.posluchaj)

    def _wypelnij(self, ustawienia):
        """Ustawia kontrolki ze słownika ustawień; brak klucza -> domyślny."""
        self.dzwieki_check.SetValue(bool(ustawienia.get("dzwieki", True)))
        self.kazdy_znak_check.SetValue(
            bool(ustawienia.get("dzwieki_kazdy_znak", False)))
        self.mowa_check.SetValue(ustawienia.get("mowa", True) is not False)
        self.ignoruj_check.SetValue(bool(ustawienia.get("ignoruj_wielkosc", False)))
        self.ekran_startowy_check.SetValue(ustawienia["ekran_startowy"])
        self.wizualna_klawiatura_check.SetValue(ustawienia["wizualna_klawiatura"])
        self.tryb_radio.SetSelection(TRYBY.index(ustawienia["domyslny_tryb"]))
        self.oglaszanie_wybor.SetSelection(
            [k for k, _ in OGLASZANIE].index(ustawienia["oglaszanie"]))
        idents = [ident for ident, _ in self.glosy]
        glos = ustawienia["glos_windows"]
        self.glos_wybor.SetSelection(idents.index(glos) if glos in idents else 0)
        self.tempo_wybor.SetSelection(
            [t[0] for t in glosy.TEMPA].index(ustawienia["tempo_mowy"]))
        self.motyw_wybor.SetSelection(
            [k for k, _ in motyw.NAZWY].index(ustawienia["motyw"]))
        self.skala_wybor.SetSelection(SKALE.index(ustawienia["skala"]))
        self.cel_wybor.SetSelection(
            ust.CELE_MINUT.index(ustawienia["cel_minut"]))

    def odczytaj(self):
        """Zwraca ustawienia z kontrolkami, jako słownik do zapisu."""
        return {
            "dzwieki": self.dzwieki_check.GetValue(),
            "dzwieki_kazdy_znak": self.kazdy_znak_check.GetValue(),
            "mowa": self.mowa_check.GetValue(),
            "ignoruj_wielkosc": self.ignoruj_check.GetValue(),
            "ekran_startowy": self.ekran_startowy_check.GetValue(),
            "wizualna_klawiatura": self.wizualna_klawiatura_check.GetValue(),
            "domyslny_tryb": TRYBY[self.tryb_radio.GetSelection()],
            "oglaszanie": OGLASZANIE[self.oglaszanie_wybor.GetSelection()][0],
            "glos_windows": self.glosy[self.glos_wybor.GetSelection()][0],
            "tempo_mowy": glosy.TEMPA[self.tempo_wybor.GetSelection()][0],
            "motyw": motyw.NAZWY[self.motyw_wybor.GetSelection()][0],
            "skala": SKALE[self.skala_wybor.GetSelection()],
            "cel_minut": ust.CELE_MINUT[self.cel_wybor.GetSelection()],
        }

    def posluchaj(self, event=None):
        """Próbka wybranego głosu, także wtedy, gdy działa NVDA."""
        wybrane = self.odczytaj()
        try:
            # W polu obiektu, bo mowa trwa jeszcze po wyjściu z tej funkcji.
            self.probka = mowa_publiczna.sapi(
                wybrane["glos_windows"], wybrane["tempo_mowy"])
            self.probka.output(glosy.PROBKA, interrupt=True)
        except Exception:  # com_error: brak głosów albo urządzenia dźwiękowego
            wx.MessageBox("Nie udało się użyć tego głosu. Sprawdź, czy dźwięk "
                          "w Windows działa.", "Ustawienia", wx.OK, self)

    def zapisz(self):
        """Zapisuje ustawienia i woła callback; działa też dla P15."""
        _, self.problemy = ust.zmien(logika.sciezka_ustawien(), **self.odczytaj())
        if self.callback is not None:
            self.callback(self)

    def _zapisz(self, event):
        self.zapisz()
        self.zamknij(wx.ID_OK)

    def _anuluj(self, event):
        self.zamknij(wx.ID_CANCEL)

    def zamknij(self, kod):
        """Zamyka okno: EndModal w ShowModal, Hide w trybie Show."""
        if self.IsModal():
            self.EndModal(kod)
        else:
            self.Hide()
