"""Gra "Złap klawisz": szybkie znajdowanie pojedynczych klawiszy. Bez wx.

Program mówi znak, użytkownik go naciska. W rundzie jest 20 znaków; te, które
szły wolno albo z pomyłką, wracają częściej. Czas liczy się od chwili, gdy
program zaczął mówić (końca wypowiedzi nie zna), więc wynik podaje tylko
przybliżenie i porównanie z poprzednią rundą. Niczego nie zapisuje.
"""

import random
import statistics
import time

import cwiczenia_adaptacyjne as trening
import klawiatura
import statystyki as zestawienia
import wymowa

_NAZWY = ("Rząd podstawowy", "Rząd górny", "Rząd dolny", "Polskie litery",
          "Cyfry")
ZESTAWY = tuple(z for z in klawiatura.ZAKRESY if z[0] in _NAZWY)
DLUGOSC = 20
PRZERWA = 15.0  # dłuższy czas to odejście od komputera, nie szukanie klawisza


class Runda:
    """Jedna runda. poprzednia to typowy czas poprzedniej rundy albo None."""

    def __init__(self, zestaw=0, los=None, zegar=time.monotonic,
                 poprzednia=None):
        self.nazwa, znaki = ZESTAWY[zestaw]
        self.znaki = list(dict.fromkeys(znaki))
        self.poprzednia = poprzednia
        self._los = los or random.Random()
        self._zegar = zegar
        # Najpierw każdy znak raz, potem losowanie z wagami.
        self._pierwsze = self.znaki[:]
        self._los.shuffle(self._pierwsze)
        self.waga = dict.fromkeys(self.znaki, 1)
        self.zadane = 0
        self.bez_pomylki = 0
        self.czasy = {}
        self.cel = ""
        self._pomylki = 0
        # Pierwszy znak pada razem z powitaniem, więc nie ma mierzonego czasu.
        self._start = None
        self._nastepny()

    @property
    def skonczona(self):
        return not self.cel

    def _nastepny(self):
        if self.zadane >= DLUGOSC:
            self.cel = ""
        elif self._pierwsze:
            self.cel = self._pierwsze.pop()
        else:
            inne = [z for z in self.znaki if z != self.cel]
            self.cel = self._los.choices(
                inne, weights=[self.waga[z] for z in inne])[0]

    def polecenie(self):
        """Sam znak, krótko: długie zdanie zawyżałoby czas."""
        return self.wynik() if self.skonczona else wymowa.nazwa_znaku(self.cel)

    def powtorz(self):
        """Powtarza znak; czas liczy się od nowa."""
        if self._start is not None:
            self._start = self._zegar()
        return self.polecenie()

    def odpowiedz(self, znak):
        """Zwraca (czy trafione, komunikat do powiedzenia)."""
        if self.skonczona:
            return False, self.wynik()
        cel = self.cel
        if znak != cel and znak.isupper() and znak.lower() == cel:
            return False, "Wyszła duża litera. Sprawdź Caps Lock."
        if znak != cel:
            if not self._pomylki:
                self.waga[cel] += 3
            self._pomylki += 1
            tekst = "To {}. Szukaj: {}.".format(
                wymowa.nazwa_znaku(znak), wymowa.nazwa_znaku(cel))
            if self._pomylki >= 2:
                tekst += " " + trening.jak_wpisac(cel)
            return False, tekst
        teraz = self._zegar()
        czas = None if self._start is None else teraz - self._start
        self._start = teraz
        self.zadane += 1
        if not self._pomylki:
            self.bez_pomylki += 1
        if czas is not None and czas <= PRZERWA:
            self.czasy.setdefault(cel, []).append(czas)
            self._ocen_czas(cel, czas)
        self._pomylki = 0
        self._nastepny()
        return True, self.polecenie()

    def _ocen_czas(self, znak, czas):
        wszystkie = [c for lista in self.czasy.values() for c in lista]
        if len(wszystkie) < 4:
            return
        srodek = statistics.median(wszystkie)
        if czas > max(1.5 * srodek, srodek + 0.5):
            self.waga[znak] += 2
        elif czas <= srodek and self.waga[znak] > 1:
            self.waga[znak] -= 1

    def typowy_czas(self):
        """Mediana czasów w sekundach albo None, gdy nic nie zmierzono."""
        wszystkie = [c for lista in self.czasy.values() for c in lista]
        return statistics.median(wszystkie) if wszystkie else None

    def najwolniejsze(self, ile=3):
        return sorted(
            self.czasy,
            key=lambda z: (-statistics.median(self.czasy[z]), z))[:ile]

    def wynik(self):
        slowo = zestawienia.odmien(self.zadane, "znak", "znaki", "znaków")
        zdania = ["Koniec rundy: {} {}, bez pomyłki {}.".format(
            self.zadane, slowo, self.bez_pomylki)]
        czas = self.typowy_czas()
        if czas is not None:
            polowki = max(1, round(czas * 2)) / 2
            zdania.append("Typowy czas na klawisz w sekundach: około {}."
                          .format("{:g}".format(polowki).replace(".", ",")))
            if self.poprzednia:
                if czas < 0.9 * self.poprzednia:
                    zdania.append("Szybciej niż w poprzedniej rundzie.")
                elif czas > 1.1 * self.poprzednia:
                    zdania.append("Wolniej niż w poprzedniej rundzie.")
                else:
                    zdania.append("Podobnie jak w poprzedniej rundzie.")
            zdania.append("Najwolniej szły te klawisze. " + " ".join(
                klawiatura.opis_klawisza(z) for z in self.najwolniejsze()))
        zdania.append("Enter zaczyna następną rundę, Escape zamyka.")
        return " ".join(zdania)
