"""Okno "Moje lekcje": dodawanie, poprawianie i usuwanie własnych lekcji.

Strzałki na liście tylko wybierają lekcję i nie ruszają pól, więc nie da się
nimi niechcący skasować wpisywanego tekstu. Enter na liście albo "Popraw"
wczytuje lekcję do pól. Przed usunięciem i przed porzuceniem niezapisanego
tekstu okno pyta, a domyślna odpowiedź to "Nie". Ctrl+S zapisuje.
"""

import wx
from wx.lib.scrolledpanel import ScrolledPanel

import moje_lekcje
import wyglad_dialogu

WSTEP = ("Dodaj własne lekcje. Wpisz nazwę i tekst, potem naciśnij Ctrl+S. "
         "Escape zamyka.")


class OknoMoichLekcji(wx.Dialog):
    """Własne lekcje w pliku sciezka.

    powiedz(tekst) mówi przez czytnik ekranu, zajete to nazwy lekcji
    programu. Po zamknięciu zmieniono mówi, czy trzeba odświeżyć listę.
    """

    def __init__(self, rodzic, powiedz, sciezka, zajete=(), wyglad=None):
        super().__init__(rodzic, title="Moje lekcje",
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.powiedz = powiedz
        self.sciezka = sciezka
        self.zajete = tuple(zajete)
        self.zmieniono = False
        self.edytowana = None
        self._zapisane = ("", "")
        self.lekcje = []
        # Kolejność tworzenia to kolejność Tab; etykieta tuż przed kontrolką.
        # Panel przewija się za fokusem, gdy przy dużej czcionce okno nie
        # mieści się na ekranie.
        self.panel = panel = ScrolledPanel(self)
        wstep = wx.StaticText(panel, label=WSTEP)
        etykieta_listy = wx.StaticText(panel, label="Moje lekcje:")
        self.lista = wx.ListBox(panel)
        self.lista.SetMinSize(self.FromDIP(wx.Size(520, 90)))
        self.popraw_btn = wx.Button(panel, label="&Popraw")
        self.usun_btn = wx.Button(panel, label="&Usuń")
        etykieta_nazwy = wx.StaticText(panel, label="Nazwa lekcji:")
        self.nazwa = wx.TextCtrl(panel)
        etykieta_tekstu = wx.StaticText(panel, label="Tekst do przepisania:")
        self.tekst = wx.TextCtrl(panel, style=wx.TE_MULTILINE)
        self.tekst.SetMinSize(self.FromDIP(wx.Size(520, 90)))
        self.zapisz_btn = wx.Button(panel, label="&Zapisz lekcję")
        self.nowa_btn = wx.Button(panel, label="&Nowa lekcja")
        etykieta_kom = wx.StaticText(panel, label="Komunikat:")
        self.komunikat_pole = wx.TextCtrl(
            panel, style=wx.TE_READONLY | wx.TE_MULTILINE)
        self.komunikat_pole.SetMinSize(self.FromDIP(wx.Size(520, 60)))
        self.zamknij_btn = wx.Button(panel, wx.ID_CANCEL, label="Zamknij")

        uklad = wx.BoxSizer(wx.VERTICAL)
        for kontrolka in (wstep, etykieta_listy):
            uklad.Add(kontrolka, 0, wx.EXPAND | wx.ALL, 4)
        uklad.Add(self.lista, 1, wx.EXPAND | wx.ALL, 4)
        uklad.Add(self._rzad(self.popraw_btn, self.usun_btn))
        for kontrolka in (etykieta_nazwy, self.nazwa, etykieta_tekstu):
            uklad.Add(kontrolka, 0, wx.EXPAND | wx.ALL, 4)
        uklad.Add(self.tekst, 1, wx.EXPAND | wx.ALL, 4)
        uklad.Add(self._rzad(self.zapisz_btn, self.nowa_btn))
        uklad.Add(etykieta_kom, 0, wx.EXPAND | wx.ALL, 4)
        uklad.Add(self.komunikat_pole, 0, wx.EXPAND | wx.ALL, 4)
        uklad.Add(self.zamknij_btn, 0, wx.ALIGN_RIGHT | wx.ALL, 4)
        wstep.Wrap(self.FromDIP(520))
        panel.SetSizer(uklad)
        zewnetrzny = wx.BoxSizer(wx.VERTICAL)
        zewnetrzny.Add(panel, 1, wx.EXPAND)
        self.SetSizer(zewnetrzny)
        self.SetEscapeId(wx.ID_CANCEL)

        self.popraw_btn.Bind(wx.EVT_BUTTON, self.popraw)
        self.usun_btn.Bind(wx.EVT_BUTTON, self.usun)
        self.zapisz_btn.Bind(wx.EVT_BUTTON, self.zapisz)
        self.nowa_btn.Bind(wx.EVT_BUTTON, self.nowa)
        self.lista.Bind(wx.EVT_LISTBOX_DCLICK, self.popraw)
        self.lista.Bind(wx.EVT_LISTBOX, lambda e: self._stan_przyciskow())
        self.Bind(wx.EVT_CHAR_HOOK, self._klawisz_okna)
        # Escape, Alt+F4 i przycisk Zamknij trafiają tutaj.
        self.Bind(wx.EVT_BUTTON, self._zamykanie, id=wx.ID_CANCEL)
        id_zapisz = wx.NewIdRef()
        self.Bind(wx.EVT_MENU, self.zapisz, id=id_zapisz)
        self.SetAcceleratorTable(wx.AcceleratorTable(
            [(wx.ACCEL_CTRL, ord("S"), id_zapisz)]))

        self._odswiez()
        wyglad_dialogu.dopasuj(self, wyglad, zawijane=(wstep,))
        self._rozmiar_z_przewijaniem()
        (self.lista if self.lekcje else self.nazwa).SetFocus()
        self.CentreOnParent()

    def _rozmiar_z_przewijaniem(self):
        """Okno wielkości zawartości, ale nie większe niż ekran."""
        for pole in (self.lista, self.tekst):
            szer, wys = pole.GetMinSize()
            pole.SetMinSize(wx.Size(szer, max(wys, 3 * pole.GetCharHeight())))
        potrzeba = self.panel.GetSizer().GetMinSize()
        ekran = wx.Display(
            max(0, wx.Display.GetFromWindow(self))).GetClientArea()
        ramka = self.GetSize() - self.GetClientSize()
        pasek = wx.SystemSettings.GetMetric(wx.SYS_VSCROLL_X, self)
        wysokosc = ekran.height - ramka.height
        if potrzeba.height > wysokosc:
            potrzeba.width += max(0, pasek)
        self.SetClientSize(wx.Size(
            min(potrzeba.width, ekran.width - ramka.width),
            min(potrzeba.height, wysokosc)))
        self.Layout()
        self.panel.SetupScrolling(scrollToTop=False)

    def _rzad(self, *przyciski):
        rzad = wx.BoxSizer(wx.HORIZONTAL)
        for przycisk in przyciski:
            rzad.Add(przycisk, 0, wx.ALL, 4)
        return rzad

    # --- pomocnicze -------------------------------------------------------

    def pokaz(self, tekst):
        """Wpisuje komunikat do pola i mówi go."""
        self.komunikat_pole.SetValue(tekst)
        self.powiedz(tekst)

    def potwierdz(self, pytanie):
        """Pytanie Tak albo Nie; domyślnie Nie. Escape (Anuluj) to też Nie."""
        with wx.MessageDialog(
                self, pytanie, "Moje lekcje",
                wx.YES_NO | wx.CANCEL | wx.NO_DEFAULT | wx.ICON_QUESTION) as okno:
            return okno.ShowModal() == wx.ID_YES

    @property
    def niezapisane(self):
        teraz = (self.nazwa.GetValue().strip(), self.tekst.GetValue().strip())
        return teraz != ("", "") and teraz != self._zapisane

    def _odswiez(self, wybrana=None):
        try:
            self.lekcje = moje_lekcje.wczytaj(self.sciezka)
        except moje_lekcje.BladPliku:
            self.lekcje = []
            self.pokaz("Nie mogę odczytać pliku z lekcjami.")
        nazwy = [n for n, _ in self.lekcje]
        self.lista.Set(nazwy)
        if nazwy:
            self.lista.SetSelection(
                nazwy.index(wybrana) if wybrana in nazwy else 0)
        self._stan_przyciskow()

    def _stan_przyciskow(self):
        jest = self.lista.GetSelection() != wx.NOT_FOUND
        self.popraw_btn.Enable(jest)
        self.usun_btn.Enable(jest)

    def _wybrana(self):
        numer = self.lista.GetSelection()
        if numer == wx.NOT_FOUND:
            self.pokaz("Najpierw wybierz lekcję z listy.")
            return None
        return self.lekcje[numer]

    def _wstaw(self, nazwa, tekst):
        self.nazwa.ChangeValue(nazwa)
        self.tekst.ChangeValue(tekst)
        self._zapisane = (nazwa, tekst)

    def _porzucic(self):
        return not self.niezapisane or self.potwierdz(
            "Wpisana lekcja nie jest zapisana. Porzucić ją?")

    # --- działania --------------------------------------------------------

    def popraw(self, event=None):
        para = self._wybrana()
        if para is None or not self._porzucic():
            return
        self.edytowana = para[0]
        self._wstaw(*para)
        self.nazwa.SetFocus()
        self.pokaz("Poprawiasz lekcję {}.".format(para[0]))

    def nowa(self, event=None):
        if not self._porzucic():
            return
        self.edytowana = None
        self._wstaw("", "")
        self.nazwa.SetFocus()
        self.pokaz("Nowa lekcja. Wpisz nazwę.")

    def zapisz(self, event=None):
        udane, komunikat, para = moje_lekcje.dodaj(
            self.sciezka, self.nazwa.GetValue(), self.tekst.GetValue(),
            zajete=self.zajete, zamiast=self.edytowana)
        if udane:
            self.zmieniono = True
            self.edytowana = para[0]
            self._wstaw(*para)
            self._odswiez(para[0])
        self.pokaz(komunikat)

    def usun(self, event=None):
        para = self._wybrana()
        if para is None or not self.potwierdz(
                "Usunąć lekcję {}? Tego nie da się cofnąć.".format(para[0])):
            return
        udane, komunikat = moje_lekcje.usun(self.sciezka, para[0])
        if udane:
            self.zmieniono = True
            if self.edytowana == para[0]:
                # Tekst zostaje w polach, można go zapisać od nowa.
                self.edytowana = None
                self._zapisane = ("", "")
            self._odswiez()
            (self.lista if self.lekcje else self.nazwa).SetFocus()
        self.pokaz(komunikat)

    # --- klawiatura i zamykanie -------------------------------------------

    def _klawisz_okna(self, event):
        enter = event.GetKeyCode() in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER)
        if enter and wx.Window.FindFocus() is self.lista:
            self.popraw()
            return
        event.Skip()

    def _zamykanie(self, event):
        if self._porzucic():
            event.Skip()
