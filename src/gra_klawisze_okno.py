"""Okno gry "Złap klawisz". F5 powtarza znak, Escape zamyka.

Układ i obsługa klawiszy są z okna "Poznaj klawiaturę"; tutaj tylko przebieg
rundy. Nie ma limitu czasu ani dźwięku, który by popędzał.
"""

import time

import wx

import gra_klawisze
import klawiatura
import klawiatura_okno
import wymowa

WSTEP = ("Usłyszysz znak i naciśniesz go. Enter zaczyna rundę, F5 powtarza, "
         "Escape zamyka. Zestaw zmienisz po Tab.")
_POWTORZ = (" ", "spacja", "enter", "f5")
# Typowy czas ostatniej rundy każdego zestawu, do zamknięcia programu.
_OSTATNIE = {}


class OknoGry(klawiatura_okno.OknoKlawiatury):
    """powiedz(tekst) mówi przez czytnik; dzwieki to moduł dzwieki."""

    TYTUL = "Złap klawisz"
    WSTEP = WSTEP
    ZAKRESY = gra_klawisze.ZESTAWY
    ETYKIETA_ZAKRESU = "Zestaw:"
    ETYKIETA_STARTU = "Zacznij &rundę"

    def __init__(self, rodzic, powiedz, wyglad=None, dzwieki=None, los=None,
                 zegar=time.monotonic, poprzednie=None):
        super().__init__(rodzic, powiedz, wyglad=wyglad)
        self.dzwieki = dzwieki
        self.los = los
        self.zegar = zegar
        self.poprzednie = _OSTATNIE if poprzednie is None else poprzednie
        self.runda = None
        self.ostatni_wynik = ""
        self.zakres.Bind(wx.EVT_CHOICE, self._zmien_zestaw)
        # Po otwarciu czytnik czyta tytuł i pole; powitanie mówimy po nim.
        wx.CallAfter(self._powitaj)

    def powitanie(self):
        return "Zestaw: {}. Enter zaczyna rundę.".format(
            self.ZAKRESY[self.zakres.GetSelection()][0])

    def _powitaj(self):
        if self and self.runda is None:
            self.pokaz(self.powitanie())

    def _zmien_zestaw(self, event=None):
        # Bez mówienia: czytnik właśnie czyta nazwę zestawu na liście.
        self.runda = None
        self.ostatni_wynik = ""
        self.komunikat_pole.SetValue("")

    def zacznij_gre(self, event=None):
        numer = self.zakres.GetSelection()
        self.runda = gra_klawisze.Runda(
            numer, self.los, self.zegar, self.poprzednie.get(numer))
        self.ostatni_wynik = ""
        self.pole.SetFocus()
        self.pokaz("{}, {} znaków. {}".format(
            self.runda.nazwa, gra_klawisze.DLUGOSC, self.runda.polecenie()))

    def powtorz(self):
        if self.runda is not None:
            self.pokaz(self.runda.powtorz())
        else:
            self.pokaz(self.ostatni_wynik or self.powitanie())

    def nacisnieto(self, znak):
        if self.runda is None:
            if znak in ("enter", " ", "spacja"):
                self.zacznij_gre()
            elif znak == "f5" or not self.ostatni_wynik:
                # Po rundzie zapędzone klawisze nie przerywają wyniku.
                self.powtorz()
        elif znak in _POWTORZ:
            self.powtorz()
        elif znak in klawiatura.SPECJALNE:
            self.pokaz("{} Szukaj: {}.".format(
                klawiatura.opis_klawisza(znak),
                wymowa.nazwa_znaku(self.runda.cel)))
        else:
            self._odpowiedz(znak)

    def nazwij_modyfikator(self, nazwa):
        """Cisza: w tej grze Shift i Alt tylko pomagają napisać znak."""

    def _odpowiedz(self, znak):
        runda = self.runda
        cel = runda.cel
        dobrze, komunikat = runda.odpowiedz(znak)
        if runda.skonczona:
            numer = self.zakres.GetSelection()
            if runda.typowy_czas() is not None:
                self.poprzednie[numer] = runda.typowy_czas()
            self.ostatni_wynik = komunikat
            self.runda = None
        self.pokaz(komunikat)
        # Caps Lock to nie pomyłka palca, więc bez sygnału błędu.
        if not self.dzwieki or (not dobrze and znak.lower() == cel):
            return
        if not dobrze:
            self.dzwieki.bledny_znak()
        elif runda.skonczona:
            self.dzwieki.ukonczenie()
        elif self.dzwieki.kazdy_znak_dzwieki():
            self.dzwieki.poprawny_znak()

    def _klawisz_okna(self, event):
        kod = event.GetKeyCode()
        if kod == wx.WXK_F5 and not self.pole.HasFocus():
            self.pole.SetFocus()
            self.powtorz()
        elif (kod in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER)
                and self.zakres.HasFocus()):
            self.zacznij_gre()
        else:
            super()._klawisz_okna(event)
