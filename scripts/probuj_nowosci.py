"""Okienko do wypróbowania nowych okien z NVDA przed wpięciem do programu.

Uruchom: python scripts/probuj_nowosci.py. Wyniki dyktanda zostają tylko w pamięci,
prawdziwa historia ćwiczeń się nie zmienia.
"""

import sys
import tempfile
from pathlib import Path

import wx

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import dyktando_okno
import gra_klawisze_okno
import klawiatura_okno
import lekcje
import logika
import moje_lekcje
import moje_lekcje_okno
import numeryczna_okno
import pierwsze_kroki_okno
import po_kawalku_okno
import skroty_trening_okno
import plan_nauki
import plan_okno
import ustawienia
import pomoc_okno
import raport_okno
import tekst_z_pliku_okno

WSTEP = ("Nowe funkcje do wypróbowania. Próbne lekcje i dyktanda znikną. "
         "Escape zamyka każde okno.")
ETYKIETA_LEKCJI = "Lekcja po słowie i po znaku:"


def powiedz(tekst):
    """Mówi przez czytnik ekranu i przerywa poprzednią wypowiedź."""
    from mowa import Mowca
    Mowca().powiedz(tekst)


class OknoNowosci(wx.Frame):
    def __init__(self):
        super().__init__(None, title="Nowości do wypróbowania")
        self.historia = []
        # Próbne lekcje trafiają do katalogu, który znika razem z oknem.
        self.tymczasowy = tempfile.TemporaryDirectory()
        self.plik_lekcji = Path(self.tymczasowy.name) / moje_lekcje.NAZWA_PLIKU
        panel = wx.Panel(self)
        wstep = wx.StaticText(panel, label=WSTEP)
        wstep.Wrap(self.FromDIP(420))
        uklad = wx.BoxSizer(wx.VERTICAL)
        uklad.Add(wstep, 0, wx.ALL, 8)
        self.przyciski = []
        for etykieta, akcja in (
                ("Pierwsze kr&oki", self.pierwsze_kroki),
                ("Poznaj &klawiaturę", self.klawiatura),
                ("Ćwicz po &słowie", self.po_slowie),
                ("Ćwicz po &znaku", self.po_znaku),
                ("Trening skrótó&w", self.skroty),
                ("Klawiatura &numeryczna", self.numeryczna),
                ("Złap kl&awisz", self.zlap_klawisz),
                ("&Dyktando z poziomami", self.dyktando),
                ("&Moje lekcje", self.lekcje),
                ("&Co dalej?", self.plan),
                ("&Tekst z pliku", self.z_pliku),
                ("&Raport postępów", self.raport),
                ("&Pomoc", self.pomoc)):
            if akcja == self.po_slowie:
                # Lista tuż przed przyciskami, których dotyczy; etykieta tuż
                # przed listą, bo z niej NVDA bierze nazwę.
                uklad.Add(wx.StaticText(panel, label=ETYKIETA_LEKCJI), 0,
                          wx.LEFT | wx.TOP, 4)
                self.lekcja = wx.Choice(
                    panel, choices=[nazwa for nazwa, _ in lekcje.LEKCJE])
                self.lekcja.SetSelection(0)
                uklad.Add(self.lekcja, 0, wx.EXPAND | wx.ALL, 4)
            przycisk = wx.Button(panel, label=etykieta)
            przycisk.Bind(wx.EVT_BUTTON, akcja)
            uklad.Add(przycisk, 0, wx.EXPAND | wx.ALL, 4)
            self.przyciski.append(przycisk)
        panel.SetSizer(uklad)
        uklad.Fit(panel)
        self.SetClientSize(panel.GetSize())
        self.przyciski[0].SetFocus()
        self.Centre()

    def _pokaz(self, dialog):
        with dialog as okno:
            okno.ShowModal()

    def pierwsze_kroki(self, event=None):
        self._pokaz(pierwsze_kroki_okno.OknoPierwszychKrokow(self, powiedz))

    def _po_kawalku(self, tryb):
        self._pokaz(po_kawalku_okno.OknoPoKawalku(
            self, lekcje.LEKCJE[self.lekcja.GetSelection()][1], powiedz,
            tryb=tryb))

    def po_slowie(self, event=None):
        self._po_kawalku("slowo")

    def po_znaku(self, event=None):
        self._po_kawalku("znak")

    def skroty(self, event=None):
        self._pokaz(skroty_trening_okno.OknoTreninguSkrotow(self, powiedz))

    def numeryczna(self, event=None):
        self._pokaz(numeryczna_okno.OknoKlawiaturyNumerycznej(self, powiedz))

    def zlap_klawisz(self, event=None):
        self._pokaz(gra_klawisze_okno.OknoGry(self, powiedz))

    def klawiatura(self, event=None):
        self._pokaz(klawiatura_okno.OknoKlawiatury(self, powiedz))

    def dyktando(self, event=None):
        self._pokaz(dyktando_okno.OknoDyktanda(
            self, powiedz, lambda: list(self.historia), self.historia.append))

    def lekcje(self, event=None):
        self._pokaz(moje_lekcje_okno.OknoMoichLekcji(
            self, powiedz, self.plik_lekcji))

    def plan(self, event=None):
        historia = logika.wczytaj_historie() + self.historia
        with plan_okno.OknoPlanu(
                self, plan_nauki.plan(historia, lekcje.LEKCJE),
                plan_nauki.opis_postepu(
                    historia, lekcje.LEKCJE, cel_minut=ustawienia.cel_minut(
                        logika.wczytaj_ustawienia()))) as okno:
            okno.ShowModal()
            wybrany = okno.wybrany
        if wybrany:
            # Próbne okienko nie ma lekcji, więc tylko mówi, co by zrobiło.
            powiedz("W programie otworzy się: " + wybrany.tytul)

    def z_pliku(self, event=None):
        # Zakładki próbne trafiają do katalogu, który znika razem z oknem.
        sesja = tekst_z_pliku_okno.wybierz_fragment(self, self.tymczasowy.name)
        if sesja:
            powiedz("W programie zacznie się {}: {}".format(
                sesja.numer(), sesja.tekst))

    def raport(self, event=None):
        # Prawdziwa historia plus próbne dyktanda, tylko do odczytu.
        self._pokaz(raport_okno.OknoRaportu(
            self, logika.wczytaj_historie() + self.historia))

    def pomoc(self, event=None):
        self._pokaz(pomoc_okno.OknoPomocy(self))


def main():
    app = wx.App()
    OknoNowosci().Show()
    app.MainLoop()


if __name__ == "__main__":
    main()
