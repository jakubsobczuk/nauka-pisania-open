"""Ćwiczenie klawiatury numerycznej: cyfry, przecinek i działania.

Czysta logika bez wx. Prawa ręka: wskazujący na 4, środkowy na 5 (tam jest
wypustka), serdeczny na 6, kciuk na zerze, mały na plusie i Enterze.
"""

import random
import time

import statystyki as zestawienia
import wymowa

ILE_PRZYKLADOW = 10

# (nazwa etapu, wstęp)
ETAPY = (
    ("Rząd podstawowy: 4, 5, 6",
     "Wskazujący na 4, środkowy na 5 z wypustką, serdeczny na 6."),
    ("Dolny rząd: 1, 2, 3", "Te same palce schodzą rząd niżej."),
    ("Górny rząd: 7, 8, 9", "Te same palce idą rząd wyżej."),
    ("Zero i przecinek",
     "Zero naciska kciuk, przecinek serdeczny palec."),
    ("Działania", "Plus, minus, gwiazdka i ukośnik, jak w kalkulatorze."),
    ("Liczby z życia", "Numery telefonów i kwoty."),
)

PALCE = {}
for _palec, _znaki in (("wskazujący", "147"), ("środkowy", "258/"),
                       ("serdeczny", "369,*"), ("kciuk", "0"),
                       ("mały", "+-")):
    PALCE.update({znak: _palec for znak in _znaki})


def _cyfry(los, pula, nowe, ile):
    """Ciąg z puli, w którym jest przynajmniej jeden nowy znak."""
    znaki = [los.choice(pula) for _ in range(ile)]
    znaki[los.randrange(ile)] = los.choice(nowe)
    return "".join(znaki)


def _przyklad(etap, los):
    if etap == 0:
        return _cyfry(los, "456", "456", 3)
    if etap == 1:
        return _cyfry(los, "123456", "123", 3)
    if etap == 2:
        return _cyfry(los, "123456789", "789", 4)
    calkowita = str(los.randint(1, 99))
    if etap == 3:
        if los.random() < 0.5:
            return "{},{}0".format(calkowita, los.randint(0, 9))
        return "{}0{}".format(los.randint(1, 9), los.randint(0, 9))
    if etap == 4:
        return calkowita + los.choice("+-*/") + str(los.randint(2, 99))
    if los.random() < 0.5:  # zmyślony numer telefonu, zawsze od zer
        return "000" + _cyfry(los, "0123456789", "123456789", 6)
    return "{},{:02d}".format(los.randint(1, 999), los.randrange(0, 100, 5))


def przyklady(etap, los=None, ile=ILE_PRZYKLADOW):
    los = los or random.Random()
    wynik = []
    while len(wynik) < ile:
        nowy = _przyklad(etap, los)
        if not wynik or nowy != wynik[-1]:
            wynik.append(nowy)
    return wynik


def po_znakach(tekst):
    """"4, 5, przecinek": czytnik nie zrobi z tego jednej wielkiej liczby."""
    return ", ".join(wymowa.nazwa_znaku(z) for z in tekst)


class Cwiczenie:
    """Dziesięć przykładów; każdy trzeba przepisać i zatwierdzić Enterem."""

    def __init__(self, etap=0, los=None, zegar=time.monotonic):
        self.etap = etap
        self.lista = przyklady(etap, los)
        self.numer = 0
        self.za_pierwszym = 0
        self.pomylek = 0
        self.znaki = 0
        self.zegar = zegar
        self.start = None
        self.czas = 0.0

    def ukonczone(self):
        return self.numer >= len(self.lista)

    @property
    def cel(self):
        return "" if self.ukonczone() else self.lista[self.numer]

    def rozpocznij(self):
        """Zacznij mierzyć czas (pierwsza cyfra)."""
        if self.start is None:
            self.start = self.zegar()

    def zadanie(self):
        if self.ukonczone():
            return self.podsumowanie()
        return "Przykład {} z {}: {}.".format(
            self.numer + 1, len(self.lista), po_znakach(self.cel))

    def powitanie(self):
        nazwa, wstep = ETAPY[self.etap]
        return "{}. {} Wpisz i naciśnij Enter. {}".format(
            nazwa, wstep, self.zadanie())

    def palce(self):
        """Którym palcem który znak bieżącego przykładu."""
        if self.ukonczone():
            return self.podsumowanie()
        kolejne = dict.fromkeys(self.cel)  # bez powtórek, w kolejności
        return "; ".join("{}: {}".format(wymowa.nazwa_znaku(z), PALCE[z])
                         for z in kolejne) + "."

    def zatwierdz(self, wpisane):
        """Zwraca (czy dobrze, komunikat)."""
        # Przecinek na klawiaturze numerycznej w niektórych układach to kropka.
        wpisane = wpisane.strip().replace(".", ",")
        if self.ukonczone() or not wpisane:
            return False, self.zadanie()
        self.rozpocznij()
        if wpisane != self.cel:
            self.pomylek += 1
            return False, "Źle, wyszło {}. {}".format(
                po_znakach(wpisane), self.zadanie())
        self.za_pierwszym += not self.pomylek
        self.pomylek = 0
        self.znaki += len(self.cel) + 1  # z Enterem
        self.numer += 1
        if self.ukonczone():
            self.czas = self.zegar() - self.start
        return True, "Dobrze. " + self.zadanie()

    def podsumowanie(self):
        ile = len(self.lista)
        tempo = round(self.znaki * 60 / self.czas) if self.czas > 0 else 0
        return ("Koniec: {} {}, za pierwszym razem {}. {} {} na minutę. "
                "Enter zamyka.").format(
            ile, zestawienia.odmien(ile, "przykład", "przykłady",
                                    "przykładów"),
            self.za_pierwszym, tempo,
            zestawienia.odmien(tempo, "znak", "znaki", "znaków"))
