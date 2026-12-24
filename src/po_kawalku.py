"""Ćwiczenie po kawałku: program mówi jedno słowo (albo jeden znak) naraz.

Dla osoby, która nie widzi: nie trzeba pamiętać całego tekstu lekcji ani
szukać w nim miejsca. Czysta logika bez wx.
"""

import time

import czytanie
import statystyki as zestawienia
import tekst_wlasny
import wymowa


def slowa(tekst):
    """Słowa lekcji bez pionowych kresek, które tylko rozdzielają części.

    Znaki, których nie ma na klawiaturze (np. długi myślnik z książki),
    zamieniamy, bo inaczej nie dałoby się przejść dalej.
    """
    return [s for s in tekst_wlasny.oczysc(tekst)[0].split() if s != "|"]


def przeliteruj(slowo):
    return ", ".join(wymowa.nazwa_znaku(z) for z in slowo)


def mowa(slowo):
    """Jak powiedzieć słowo, żeby dało się je napisać ze słuchu.

    Zbitki typu "fj" czy "aaa" czytnik czytałby niewyraźnie, więc je
    literujemy. Znaki na końcu słowa nazywamy, bo czytnik je połyka.

    Celowo literujemy więcej niż czytanie.zbitka: liczby, skróty ("zł",
    "km"), słowa ze znakiem w środku i z dużą literą w środku. Tu słowo
    pada bez zdania i trzeba je wpisać co do znaku.
    """
    rdzen = slowo.rstrip(".,;:!?")
    koncowka = slowo[len(rdzen):]
    male = rdzen.lower()
    literowac = (not rdzen.isalpha()
                 or not czytanie._SAMOGLOSKI & set(male)  # także "zł", "nr"
                 or any(z.isupper() for z in rdzen[1:])
                 or czytanie.zbitka(rdzen))  # potrójna litera, "aa"
    if literowac:
        return przeliteruj(slowo)
    czesci = [rdzen]
    if rdzen[0].isupper():
        czesci.append("od dużej litery")
    czesci.extend(wymowa.nazwa_znaku(z) for z in koncowka)
    return ", ".join(czesci)


def _znakow_na_minute(znaki, sekundy):
    return round(znaki * 60 / sekundy) if sekundy > 0 else 0


class PoSlowie:
    """Po słowie: wpisane słowo zatwierdza spacja albo Enter."""

    def __init__(self, tekst, zegar=time.monotonic):
        self.slowa = slowa(tekst)
        self.numer = 0
        self.za_pierwszym = 0
        self.pomylek = 0  # przy bieżącym słowie
        self.znaki = 0
        self.zegar = zegar
        self.start = None
        self.czas = 0.0

    def ukonczone(self):
        return self.numer >= len(self.slowa)

    @property
    def cel(self):
        return "" if self.ukonczone() else self.slowa[self.numer]

    def rozpocznij(self):
        """Zacznij mierzyć czas (pierwszy naciśnięty klawisz)."""
        if self.start is None:
            self.start = self.zegar()

    def powtorz(self):
        if self.ukonczone():
            return self.podsumowanie()
        return "Słowo {} z {}: {}.".format(
            self.numer + 1, len(self.slowa), mowa(self.cel))

    def litery(self):
        return "" if self.ukonczone() else "Litery: {}.".format(
            przeliteruj(self.cel))

    def zatwierdz(self, wpisane):
        """Zwraca (czy dobrze, komunikat)."""
        wpisane = wpisane.strip()
        if self.ukonczone() or not wpisane:
            return False, self.powtorz()
        self.rozpocznij()
        if wpisane != self.cel:
            self.pomylek += 1
            return False, "Źle, wyszło „{}”. Jeszcze raz: {}. {}".format(
                wpisane, mowa(self.cel), self.litery())
        self.za_pierwszym += not self.pomylek
        self.pomylek = 0
        self.znaki += len(self.cel) + (self.numer > 0)  # ze spacją przed
        self.numer += 1
        if self.ukonczone():
            self.czas = self.zegar() - self.start
            return True, "Dobrze. " + self.podsumowanie()
        return True, mowa(self.cel)

    def podsumowanie(self):
        ile = len(self.slowa)
        return ("Koniec: {} {}, za pierwszym razem {}. "
                "{} znaków na minutę. Enter zamyka.".format(
                    ile, zestawienia.odmien(ile, "słowo", "słowa", "słów"),
                    self.za_pierwszym,
                    _znakow_na_minute(self.znaki, self.czas)))


class PoZnaku:
    """Po znaku: każdy klawisz sprawdzany od razu."""

    def __init__(self, tekst, zegar=time.monotonic):
        self.tekst = " ".join(slowa(tekst))
        self.numer = 0
        self.bledy = 0
        self.zegar = zegar
        self.start = None
        self.czas = 0.0

    def ukonczone(self):
        return self.numer >= len(self.tekst)

    @property
    def cel(self):
        return "" if self.ukonczone() else self.tekst[self.numer]

    def powtorz(self):
        if self.ukonczone():
            return self.podsumowanie()
        return "Znak {} z {}: {}.".format(
            self.numer + 1, len(self.tekst), wymowa.nazwa_znaku(self.cel))

    def nacisnij(self, znak):
        """Zwraca (czy dobrze, komunikat). Dobry znak: tylko następny."""
        if self.ukonczone():
            return False, self.podsumowanie()
        if self.start is None:
            self.start = self.zegar()
        if znak != self.cel:
            self.bledy += 1
            return False, "To {}. Napisz {}.".format(
                wymowa.nazwa_znaku(znak), wymowa.nazwa_znaku(self.cel))
        self.numer += 1
        if self.ukonczone():
            self.czas = self.zegar() - self.start
            return True, self.podsumowanie()
        return True, wymowa.nazwa_znaku(self.cel)

    def podsumowanie(self):
        ile = len(self.tekst)
        return ("Koniec: {} {}, błędów: {}. {} znaków na minutę. "
                "Enter zamyka.").format(
            ile, zestawienia.odmien(ile, "znak", "znaki", "znaków"),
            self.bledy, _znakow_na_minute(ile, self.czas))
