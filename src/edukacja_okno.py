"""Dostępne okna edukacyjne, natywne kontrolki i nawigacja klawiaturą."""

import time
from pathlib import Path

import wx
from wx.lib.scrolledpanel import ScrolledPanel

import edukacja as e
import logika
import motyw
import przewijanie
import ustawienia
import profile_ucznia
import start_okno
import statystyki as stat
import lekcje

OPCJE = (
    ("kurs", "Rozpocznij indywidualny kurs"),
    ("diagnoza", "Test poziomujący"),
    ("profil", "Zmień lub utwórz profil ucznia"),
    ("preferencje", "Ustaw kurs, rękę i cele"),
    ("pary", "Powtórz trudne kombinacje"),
    ("skroty", "Quiz skrótów Windows, NVDA, Word i Excel"),
    ("import", "Importuj kurs z pliku TXT"),
    ("edytor", "Edytor własnych lekcji"),
    ("raport", "Raport nauczyciela (wszystkie profile)"),
)


def wybor(rodzic, pytanie, tytul, opcje, domyslna=0):
    with wx.SingleChoiceDialog(rodzic, pytanie, tytul, list(opcje)) as dialog:
        dialog.SetSelection(domyslna)
        if dialog.ShowModal() == wx.ID_OK:
            return dialog.GetSelection()
    return None


def komunikat(rodzic, tresc, tytul="Centrum nauki"):
    wx.MessageBox(tresc, tytul, wx.OK, rodzic)


def quiz(rodzic):
    nazwy = list(e.QUIZ)
    idx = wybor(rodzic, "Wybierz temat", "Quiz skrótów", nazwy)
    if idx is None:
        return
    pytania = e.QUIZ[nazwy[idx]]
    poprawne = 0
    for i, (pytanie, prawidlowa, *reszta) in enumerate(pytania):
        opcje = [prawidlowa, *reszta]
        przes = (i+1) % len(opcje)
        opcje = opcje[przes:] + opcje[:przes]
        odp = wybor(rodzic, pytanie, "Pytanie {} z {}".format(i+1, len(pytania)), opcje)
        if odp is None:
            return
        dobrze = opcje[odp] == prawidlowa
        poprawne += dobrze
        komunikat(rodzic, ("Dobrze. " if dobrze else "Nie tym razem. ") +
                  "Właściwy skrót: " + prawidlowa, "Odpowiedź")
    komunikat(rodzic, "{} z {} poprawnych odpowiedzi.".format(poprawne, len(pytania)),
              "Wynik quizu")


def wybierz_profil(rodzic, profile):
    if profile.blad:
        komunikat(rodzic, profile.blad)
        return None
    ids = list(profile.nazwy)
    idx = wybor(rodzic, "Profile mają oddzielne postępy i ustawienia.",
                "Profile uczniów", [profile.nazwy[i] for i in ids] +
                ["Utwórz nowy profil"], ids.index(profile.aktywny))
    if idx is None:
        return None
    if idx < len(ids):
        return ids[idx]
    with wx.TextEntryDialog(rodzic, "Wpisz nazwę lub pseudonim ucznia.",
                            "Nowy profil") as dialog:
        if dialog.ShowModal() != wx.ID_OK:
            return None
        try:
            return profile.dodaj(dialog.GetValue())
        except profile_ucznia.BladProfilu as blad:
            komunikat(rodzic, str(blad))
            return None


class OknoPreferencji(wx.Dialog):
    POLA = (
        ("typ_ucznia", "Typ ucznia", e.TYPY),
        ("reka", "Sposób pisania", e.RECE),
        ("kurs_edukacyjny", "Indywidualny kurs", e.WYBORY_KURSOW),
        ("cel_tygodniowy", "Cel tygodniowy", tuple((n, "{} min".format(n)) for n in e.CELE_TYG)),
        ("cel_miesieczny", "Cel miesięczny", tuple((n, "{} min".format(n)) for n in e.CELE_MIES)),
    )

    def __init__(self, rodzic, u, wyglad):
        super().__init__(rodzic, title="Preferencje nauki",
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.wynik = None
        self.panel = ScrolledPanel(self)
        self.pola = {}
        s = wx.BoxSizer(wx.VERTICAL)
        for klucz, nazwa, opcje in self.POLA:
            etykieta = wx.StaticText(self.panel, label=nazwa + ":")
            lista = wx.Choice(self.panel, choices=[n for _, n in opcje])
            lista.SetSelection([k for k, _ in opcje].index(u[klucz]))
            self.pola[klucz] = lista
            s.Add(etykieta, 0, wx.ALL, 6)
            s.Add(lista, 0, wx.ALL | wx.EXPAND, 6)
        self.panel.SetSizer(s)
        calosc = wx.BoxSizer(wx.VERTICAL)
        calosc.Add(self.panel, 1, wx.EXPAND)
        przyciski = wx.BoxSizer(wx.HORIZONTAL)
        ok = wx.Button(self, wx.ID_OK, "Zapisz")
        esc = wx.Button(self, wx.ID_CANCEL, "Anuluj")
        for b in (ok, esc):
            przyciski.Add(b, 0, wx.ALL, 6)
        calosc.Add(przyciski, 0, wx.ALIGN_RIGHT)
        self.SetSizerAndFit(calosc)
        self.SetEscapeId(wx.ID_CANCEL)
        ok.Bind(wx.EVT_BUTTON, self.zapisz)
        motyw.zastosuj(self, *wyglad)
        przewijanie.dopasuj(self, self.panel)
        self.CentreOnParent()
        self.pola["typ_ucznia"].SetFocus()

    def zapisz(self, event=None):
        self.wynik = {k: opcje[self.pola[k].GetSelection()][0]
                      for k, _, opcje in self.POLA}
        if self.IsModal():
            self.EndModal(wx.ID_OK)


class OknoDiagnozy(wx.Dialog):
    def __init__(self, rodzic, wyglad, powiedz=lambda t: None, zegar=time.monotonic):
        super().__init__(rodzic, title="Test poziomujący",
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.powiedz, self.zegar = powiedz, zegar
        self.wyniki, self.wynik = [], None
        self.poczatek = None
        self.poprzedni = ""
        self.wklejono = False
        self.panel = ScrolledPanel(self)
        p = self.panel
        s = wx.BoxSizer(wx.VERTICAL)
        self.etap = wx.StaticText(p, label="Próba 1 z 3. Przepisz tekst i naciśnij Enter.",
                                 style=wx.ST_NO_AUTORESIZE)
        motyw.ustaw_linie(self.etap, 3)
        s.Add(self.etap, 0, wx.ALL | wx.EXPAND, 6)
        et = wx.StaticText(p, label="Tekst do przepisania:")
        self.wzor = wx.TextCtrl(p, style=wx.TE_READONLY | wx.TE_MULTILINE)
        self.wzor.SetMinSize(self.FromDIP(wx.Size(420, -1)))
        motyw.ustaw_linie(self.wzor, 3)
        s.Add(et, 0, wx.ALL, 6)
        s.Add(self.wzor, 0, wx.ALL | wx.EXPAND, 6)
        et = wx.StaticText(p, label="Twój tekst:")
        self.wejscie = wx.TextCtrl(p, style=wx.TE_PROCESS_ENTER)
        self.wejscie.SetMaxLength(200)
        s.Add(et, 0, wx.ALL, 6)
        s.Add(self.wejscie, 0, wx.ALL | wx.EXPAND, 6)
        et = wx.StaticText(p, label="Instrukcja:")
        self.info = wx.TextCtrl(p, style=wx.TE_READONLY | wx.TE_MULTILINE)
        self.info.SetValue("Czas od pierwszego znaku, bez wklejania. F2 czyta wzorzec. "
                           "Escape anuluje cały test. Nie jest to egzamin.")
        motyw.ustaw_linie(self.info, 3)
        s.Add(et, 0, wx.ALL, 6)
        s.Add(self.info, 0, wx.ALL | wx.EXPAND, 6)
        p.SetSizer(s)
        calosc = wx.BoxSizer(wx.VERTICAL)
        calosc.Add(p, 1, wx.EXPAND)
        przyciski = wx.BoxSizer(wx.HORIZONTAL)
        dalej = wx.Button(self, wx.ID_OK, "Zatwierdź próbę")
        anuluj = wx.Button(self, wx.ID_CANCEL, "Anuluj")
        for b in (dalej, anuluj):
            przyciski.Add(b, 0, wx.ALL, 6)
        calosc.Add(przyciski, 0, wx.ALIGN_RIGHT)
        self.SetSizerAndFit(calosc)
        self.SetEscapeId(wx.ID_CANCEL)
        self.wejscie.Bind(wx.EVT_TEXT, self.zmiana)
        self.wejscie.Bind(wx.EVT_TEXT_ENTER, self.dalej)
        self.wejscie.Bind(wx.EVT_TEXT_PASTE, self.pasta)
        dalej.Bind(wx.EVT_BUTTON, self.dalej)
        self.Bind(wx.EVT_CHAR_HOOK, self.klawisz)
        motyw.zastosuj(self, *wyglad)
        przewijanie.dopasuj(self, p)
        self.CentreOnParent()
        self.nastepna()

    def nastepna(self):
        self.poczatek = None
        self.wklejono = False
        self.poprzedni = ""
        self.wejscie.ChangeValue("")
        self.wzor.ChangeValue(e.PROBY[len(self.wyniki)])
        self.etap.SetLabel("Próba {} z {}. Przepisz tekst i naciśnij Enter.".format(
            len(self.wyniki)+1, len(e.PROBY)))
        self.wejscie.SetFocus()

    def pasta(self, event=None):
        self.info.SetValue("Wklejanie wyłączone w teście. Wpisz tekst klawiaturą.")
        self.powiedz(self.info.GetValue())

    def zmiana(self, event=None):
        tekst = self.wejscie.GetValue()
        if logika.ile_dodano(self.poprzedni, tekst) > 1:
            self.wklejono = True
        self.poprzedni = tekst
        if tekst and self.poczatek is None:
            self.poczatek = self.zegar()

    def klawisz(self, event):
        if event.GetKeyCode() == wx.WXK_F2:
            self.powiedz(self.wzor.GetValue())
        else:
            event.Skip()

    def dalej(self, event=None):
        tekst = self.wejscie.GetValue()
        if self.wklejono:
            self.nastepna()
            self.info.SetValue("Wykryto wklejenie. Powtórz tę próbę bez wklejania.")
            self.powiedz(self.info.GetValue())
            return
        if not tekst or self.poczatek is None:
            self.powiedz("Wpisz tekst przed zatwierdzeniem próby.")
            return
        self.wyniki.append(e.wynik_proby(self.wzor.GetValue(), tekst,
                                        self.zegar() - self.poczatek))
        if len(self.wyniki) == len(e.PROBY):
            self.wynik = e.diagnoza(self.wyniki)
            if self.IsModal():
                self.EndModal(wx.ID_OK)
        else:
            self.nastepna()
            self.powiedz(self.etap.GetLabel())


def raport_profili(profile):
    linie = ["Raport nauczyciela. Dane lokalne, bez udostępniania w sieci."]
    for ident, nazwa in profile.nazwy.items():
        try:
            katalog = profile.katalog(ident)
        except profile_ucznia.BladProfilu as blad:
            linie.append(nazwa + ": " + str(blad))
            continue
        historia = logika.wczytaj_historie(katalog / logika.NAZWA_PLIKU_HISTORII)
        u = logika.wczytaj_ustawienia(katalog / logika.NAZWA_PLIKU_USTAWIEN)
        lista = lekcje.moje_lekcje.polacz(lekcje.LEKCJE_PROGRAMU,
                                          katalog / lekcje.moje_lekcje.NAZWA_PLIKU)
        w = stat.poprawne_wpisy(historia)
        linie += ["", e.opis_ucznia(nazwa, historia, u, lista),
                  "Liczba sesji: {}.".format(len(w))]
        if w:
            linie.append("Średnia celność: {:.1f}%. Średnie tempo: {:.1f} znaków/min.".format(
                sum(x["celnosc"] for x in w)/len(w),
                sum(x["predkosc"] for x in w)/len(w)))
    return "\n".join(linie)


class OknoRaportuNauczyciela(wx.Dialog):
    def __init__(self, rodzic, tresc, wyglad):
        super().__init__(rodzic, title="Raport nauczyciela",
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        etykieta = wx.StaticText(self, label="Raport wszystkich lokalnych profili:")
        self.pole = wx.TextCtrl(self, value=tresc, style=wx.TE_READONLY | wx.TE_MULTILINE)
        self.pole.SetMinSize(self.FromDIP(wx.Size(420, 260)))
        self.pole.SetInsertionPoint(0)
        zapisz = wx.Button(self, label="Zapisz raport do TXT...")
        zamknij = wx.Button(self, wx.ID_CANCEL, "Zamknij")
        s = wx.BoxSizer(wx.VERTICAL)
        s.Add(etykieta, 0, wx.ALL, 6)
        s.Add(self.pole, 1, wx.ALL | wx.EXPAND, 6)
        s.Add(zapisz, 0, wx.ALL, 6)
        s.Add(zamknij, 0, wx.ALL | wx.ALIGN_RIGHT, 6)
        self.SetSizerAndFit(s)
        self.SetEscapeId(wx.ID_CANCEL)
        zapisz.Bind(wx.EVT_BUTTON, self.zapisz)
        motyw.zastosuj(self, *wyglad)
        motyw.rozmiar_okna(self, 700, 500)
        self.CentreOnParent()
        self.pole.SetFocus()

    def zapisz(self, event=None):
        with wx.FileDialog(self, "Zapisz raport nauczyciela",
                           defaultFile="raport_uczniow.txt", wildcard="Tekst (*.txt)|*.txt",
                           style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as dialog:
            if dialog.ShowModal() != wx.ID_OK:
                return
            sciezka = Path(dialog.GetPath())
        if sciezka.suffix.lower() != ".txt":
            sciezka = sciezka.with_suffix(".txt")
        udalo = logika.zapis_atomicski(sciezka, self.pole.GetValue())
        komunikat(self, "Zapisano raport." if udalo else "Nie udało się zapisać raportu.")
