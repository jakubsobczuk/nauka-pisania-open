"""Poznawanie klawiatury i gra "Znajdź klawisz". Czysta logika bez wx."""

import random

import cwiczenia_adaptacyjne as trening
import statystyki as zestawienia
import wymowa

# Zakresy w kolejności nauki: (nazwa mówiona, znaki).
ZAKRESY = (
    ("Klawisze f i j z wypustkami", "fj"),
    ("Rząd podstawowy", "asdfghjkl;"),
    ("Rząd górny", "qwertyuiop"),
    ("Rząd dolny", "zxcvbnm,."),
    ("Wszystkie litery", "abcdefghijklmnopqrstuvwxyz"),
    ("Polskie litery", "ąćęłńóśźż"),
    ("Cyfry", "1234567890"),
    ("Znaki przestankowe", ",.;:?!-'\"()"),
)

SPECJALNE = {
    "spacja": "Spacja: kciuk.",
    "enter": "Enter: prawy mały palec.",
    "backspace": "Backspace, kasowanie w lewo: prawy mały palec, "
                 "prawy górny róg.",
    "delete": "Delete, kasowanie w prawo.",
    "insert": "Insert.",
    "home": "Home, początek wiersza.",
    "end": "End, koniec wiersza.",
    "pageup": "Page Up, strona w górę.",
    "pagedown": "Page Down, strona w dół.",
    "lewo": "Strzałka w lewo.",
    "prawo": "Strzałka w prawo.",
    "gora": "Strzałka w górę.",
    "dol": "Strzałka w dół.",
    "capslock": "Caps Lock, blokada wielkich liter: lewy mały palec.",
    "lewy shift": "Lewy Shift: lewy mały palec. Trzymaj go, gdy prawa ręka "
                  "pisze wielką literę.",
    "prawy shift": "Prawy Shift: prawy mały palec. Trzymaj go, gdy lewa ręka "
                   "pisze wielką literę.",
    "lewy control": "Lewy Control: lewy mały palec, dolny róg.",
    "prawy control": "Prawy Control: prawy mały palec, dolny róg.",
    "lewy alt": "Lewy Alt: lewy kciuk. Otwiera menu programu.",
    "prawy alt": "Prawy Alt: prawy kciuk. Trzymaj go, żeby napisać polską "
                 "literę.",
    "windows": "Klawisz Windows.",
    "menu": "Klawisz menu kontekstowego.",
}
SPECJALNE.update({"f{}".format(i): "Klawisz F{}.".format(i)
                  for i in range(1, 13)})


def opis_klawisza(znak):
    """Zdanie o znaku lub klawiszu specjalnym (nazwy jak w SPECJALNE)."""
    if znak in SPECJALNE:
        return SPECJALNE[znak]
    opis = trening.jak_wpisac(znak)
    if opis:
        return opis
    nazwa = wymowa.nazwa_znaku(znak)
    return nazwa[0].upper() + nazwa[1:] + "."


class ZnajdzKlawisz:
    """Program mówi znak, użytkownik go szuka. Pomyłki wracają w tej grze."""

    def __init__(self, znaki, rundy=10, ziarno=None):
        znaki = list(dict.fromkeys(znaki))
        if not znaki:
            raise ValueError("Brak znaków do gry.")
        self._los = random.Random(ziarno)
        self._kolejka = []
        while len(self._kolejka) < rundy:
            porcja = znaki[:]
            self._los.shuffle(porcja)
            # Ten sam znak nie pada dwa razy z rzędu.
            if len(porcja) > 1 and self._kolejka \
                    and porcja[0] == self._kolejka[-1]:
                porcja.append(porcja.pop(0))
            self._kolejka.extend(porcja)
        del self._kolejka[rundy:]
        self.rundy = len(self._kolejka)
        self.trafione_od_razu = 0
        self.zadane = 0
        self.pomylki = 0  # przy bieżącym znaku
        self.bledy_znaki = {}
        self._powtorki = set()

    @property
    def cel(self):
        """Szukany znak albo "" po końcu gry."""
        return self._kolejka[0] if self._kolejka else ""

    @property
    def skonczone(self):
        return not self._kolejka

    def polecenie(self):
        if self.skonczone:
            return self.opis_wyniku()
        return "Naciśnij: {}.".format(wymowa.nazwa_znaku(self.cel))

    def odpowiedz(self, znak):
        """Zwraca (czy trafione, komunikat do powiedzenia)."""
        if self.skonczone:
            return False, self.opis_wyniku()
        cel = self.cel
        if znak != cel and znak.isupper() and znak.lower() == cel:
            # Zwykle włączony Caps Lock; to nie jest pomyłka palca.
            return False, "Wyszła duża litera. Sprawdź Caps Lock."
        if znak != cel:
            self.pomylki += 1
            self.bledy_znaki[cel] = self.bledy_znaki.get(cel, 0) + 1
            tekst = "To {}. Szukaj: {}.".format(
                wymowa.nazwa_znaku(znak), wymowa.nazwa_znaku(cel))
            if self.pomylki >= 2:
                tekst += " " + trening.jak_wpisac(cel)
            return False, tekst
        self._kolejka.pop(0)
        self.zadane += 1
        if not self.pomylki:
            self.trafione_od_razu += 1
        elif cel not in self._powtorki:
            # Trudny znak wraca raz, za dwa pytania.
            self._powtorki.add(cel)
            self._kolejka.insert(min(2, len(self._kolejka)), cel)
            self.rundy += 1
        self.pomylki = 0
        return True, "Dobrze. " + self.polecenie()

    def opis_wyniku(self):
        slowo = zestawienia.odmien(self.zadane, "pytanie", "pytania", "pytań")
        tekst = "Koniec gry. Za pierwszym razem: {} z {} {}.".format(
            self.trafione_od_razu, self.zadane, slowo)
        if self.bledy_znaki:
            najgorsze = sorted(self.bledy_znaki.items(),
                               key=lambda p: (-p[1], p[0]))[:3]
            tekst += " Poćwicz jeszcze: {}.".format(
                ", ".join(wymowa.nazwa_znaku(z) for z, _ in najgorsze))
        return tekst
