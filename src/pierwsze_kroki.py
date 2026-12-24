"""Pierwsze kroki: gdzie położyć palce, zanim zacznie się pierwsza lekcja.

Czysta logika bez wx. Każdy krok to jedno polecenie i klawisze, na które
program czeka. Po złym klawiszu program mówi, co to było i w którą stronę
szukać właściwego.
"""

import unicodedata

import klawiatura
import statystyki as zestawienia
import wymowa

# (polecenie, klawisze po kolei). Nazwy klawiszy specjalnych jak w
# klawiatura.SPECJALNE.
KROKI = (
    ("Naciśnij F: klawisz z wypustką pod lewym palcem wskazującym.",
     ("f",)),
    ("Naciśnij J: druga wypustka, pod prawym palcem wskazującym.",
     ("j",)),
    ("Naciśnij D, S, A. Leżą na lewo od F, po jednym palcu.",
     ("d", "s", "a")),
    ("Naciśnij K, L, średnik. Leżą na prawo od J.",
     ("k", "l", ";")),
    ("Naciśnij spację kciukiem. To długi klawisz na samym dole.",
     (" ",)),
    ("Prawym małym palcem naciśnij Enter, dwa klawisze w prawo od średnika.",
     ("enter",)),
    ("Naciśnij Backspace, który kasuje. Prawy mały palec, prawy górny róg.",
     ("backspace",)),
    ("Napisz słowo fala. Palce wracają najpierw na wypustki.",
     ("f", "a", "l", "a")),
)

KONIEC = ("Koniec pierwszych kroków. Palce wracają na F i J. "
          "Enter zamyka okno.")

# Położenie klawiszy: rząd od góry i kolumna według palców (q, a, z to 0).
_RZEDY = (("`1234567890-=", -1), ("qwertyuiop[]\\", 0),
          ("asdfghjkl;'", 0), ("zxcvbnm,./", 0))
_MIEJSCA = {znak: (rzad, start + kolumna)
            for rzad, (znaki, start) in enumerate(_RZEDY)
            for kolumna, znak in enumerate(znaki)}
_MIEJSCA.update({"backspace": (0, 12), "enter": (2, 11)})


def _miejsce(znak):
    if znak in _MIEJSCA:
        return _MIEJSCA[znak]
    if len(znak) != 1:
        return None
    # Polska litera leży tam, gdzie litera bez ogonka.
    goly = "l" if znak.lower() == "ł" else \
        unicodedata.normalize("NFKD", znak.lower())[0]
    return _MIEJSCA.get(goly)


def nazwa(znak):
    """Nazwa klawisza w środku zdania."""
    if znak == "enter":
        return "Enter"
    if znak == "backspace":
        return "Backspace"
    if len(znak) == 1 and znak.isalpha() and znak.isascii():
        return znak.upper()
    return wymowa.nazwa_znaku(znak)


def kierunek(z, do):
    """"rząd niżej i 2 klawisze w lewo" albo "" gdy nie da się powiedzieć."""
    skad, dokad = _miejsce(z), _miejsce(do)
    if not skad or not dokad:
        return ""
    czesci = []
    rzedy = dokad[0] - skad[0]
    if rzedy:
        strona = "niżej" if rzedy > 0 else "wyżej"
        ile = abs(rzedy)
        czesci.append("rząd " + strona if ile == 1 else "{} {} {}".format(
            ile, zestawienia.odmien(ile, "rząd", "rzędy", "rzędów"), strona))
    kolumny = dokad[1] - skad[1]
    if kolumny:
        strona = "w prawo" if kolumny > 0 else "w lewo"
        ile = abs(kolumny)
        czesci.append("jeden klawisz " + strona if ile == 1 else
                      "{} {} {}".format(ile, zestawienia.odmien(
                          ile, "klawisz", "klawisze", "klawiszy"), strona))
    return " i ".join(czesci)


def czy_zapytac(ustawienia, historia):
    """Czy przy starcie zaproponować pierwsze kroki: tylko nowej osobie i raz."""
    return not ustawienia.get("pierwsze_kroki") and not historia


class PierwszeKroki:
    def __init__(self):
        self.krok = 0
        self.pozycja = 0  # który klawisz w bieżącym kroku

    def ukonczone(self):
        return self.krok >= len(KROKI)

    @property
    def cel(self):
        """Oczekiwany klawisz albo "" po ostatnim kroku."""
        return "" if self.ukonczone() else KROKI[self.krok][1][self.pozycja]

    def polecenie(self):
        """Pełne polecenie bieżącego kroku (to powtarza F5)."""
        if self.ukonczone():
            return KONIEC
        tekst = KROKI[self.krok][0]
        if self.pozycja:
            tekst = "Teraz {}. {}".format(nazwa(self.cel), tekst)
        return tekst

    def _pomylka(self, znak):
        cel = self.cel
        if znak != cel and len(znak) == 1 and znak.lower() == cel:
            return "Wyszła duża litera. Sprawdź Caps Lock."
        if znak in klawiatura.SPECJALNE:
            opis = klawiatura.opis_klawisza(znak).split(":")[0].rstrip(".")
            co = "To {}.".format(opis.split(",")[0])
        else:
            co = "To {}.".format(nazwa(znak))
        gdzie = kierunek(znak, cel)
        if gdzie:
            return "{} {} jest: {}.".format(co, _z_duzej(nazwa(cel)), gdzie)
        if cel == " ":
            return co + " Spacja to długi klawisz na samym dole, pod kciukami."
        return "{} Naciśnij {}.".format(co, nazwa(cel))

    def nacisnij(self, znak):
        """Zwraca (czy dobrze, komunikat do powiedzenia)."""
        if self.ukonczone():
            return False, KONIEC
        if znak != self.cel:
            return False, self._pomylka(znak)
        self.pozycja += 1
        if self.pozycja < len(KROKI[self.krok][1]):
            return True, "Dobrze. Teraz {}.".format(nazwa(self.cel))
        self.krok += 1
        self.pozycja = 0
        return True, "Dobrze. " + self.polecenie()


def _z_duzej(tekst):
    return tekst[0].upper() + tekst[1:]
