"""Trening skrótów klawiszowych: program mówi czynność, osoba naciska skrót.

Czysta logika bez wx. Skrót to napis typu "ctrl+shift+lewo"; kolejność
modyfikatorów jest zawsze ctrl, alt, shift, a nazwy klawiszy specjalnych są
takie jak w klawiatura.SPECJALNE.
"""

import klawiatura
import statystyki as zestawienia
import wymowa

# Zestawy: (nazwa, ((czynność, skrót), ...)). Najwyżej 8 skrótów w zestawie.
# Tylko takie, które okno może przechwycić (bez klawisza Windows, Alt+Tab,
# Alt+F4 i skrótów czytnika ekranu).
ZESTAWY = (
    ("Edycja", (
        ("Kopiuj", "ctrl+c"),
        ("Wytnij", "ctrl+x"),
        ("Wklej", "ctrl+v"),
        ("Cofnij", "ctrl+z"),
        ("Zaznacz wszystko", "ctrl+a"),
        ("Zapisz", "ctrl+s"),
    )),
    ("Poruszanie się po tekście", (
        ("Na początek wiersza", "home"),
        ("Na koniec wiersza", "end"),
        ("O słowo w lewo", "ctrl+lewo"),
        ("O słowo w prawo", "ctrl+prawo"),
        ("Na początek tekstu", "ctrl+home"),
        ("Na koniec tekstu", "ctrl+end"),
    )),
    ("Zaznaczanie", (
        ("Zaznacz znak w lewo", "shift+lewo"),
        ("Zaznacz znak w prawo", "shift+prawo"),
        ("Zaznacz słowo w lewo", "ctrl+shift+lewo"),
        ("Zaznacz słowo w prawo", "ctrl+shift+prawo"),
        ("Zaznacz do początku wiersza", "shift+home"),
        ("Zaznacz do końca wiersza", "shift+end"),
        ("Zaznacz o wiersz wyżej", "shift+gora"),
        ("Zaznacz o wiersz niżej", "shift+dol"),
    )),
    ("Pliki i programy", (
        ("Otwórz plik", "ctrl+o"),
        ("Nowy dokument", "ctrl+n"),
        ("Drukuj", "ctrl+p"),
        ("Znajdź w tekście", "ctrl+f"),
        ("Znajdź następne", "f3"),
        ("Zmień nazwę pliku", "f2"),
        ("Nowa karta w przeglądarce", "ctrl+t"),
        ("Zamknij kartę w przeglądarce", "ctrl+w"),
    )),
)

_MODYFIKATORY = {"ctrl": "Ctrl", "alt": "Alt", "shift": "Shift"}


def nazwa_klawisza(klawisz):
    if klawisz in klawiatura.SPECJALNE:
        opis = klawiatura.SPECJALNE[klawisz].split(",")[0].split(":")[0]
        opis = opis.rstrip(".")
        if opis.startswith("Strzałka"):
            return "s" + opis[1:]
        return opis[len("Klawisz "):] if opis.startswith("Klawisz F") else opis
    if len(klawisz) == 1 and klawisz.isalpha():
        return klawisz.upper()
    return wymowa.nazwa_znaku(klawisz)


def nazwa_skrotu(skrot):
    """"Ctrl+Shift+strzałka w lewo" z "ctrl+shift+lewo"."""
    *modyfikatory, klawisz = skrot.split("+")
    return "+".join([_MODYFIKATORY[m] for m in modyfikatory]
                    + [nazwa_klawisza(klawisz)])


class Trening:
    """Czynność z błędem wraca po dwóch następnych, aż pójdzie bez błędu."""

    def __init__(self, zestaw=0):
        self.nazwa, self.pozycje = ZESTAWY[zestaw]
        self.kolejka = list(range(len(self.pozycje)))
        self.blad = False  # przy bieżącym podejściu
        self.z_bledem = []  # numery pozycji, które warto powtórzyć

    def ukonczone(self):
        return not self.kolejka

    @property
    def czynnosc(self):
        return "" if self.ukonczone() else self.pozycje[self.kolejka[0]][0]

    @property
    def cel(self):
        return "" if self.ukonczone() else self.pozycje[self.kolejka[0]][1]

    def zadanie(self):
        if self.ukonczone():
            return self.podsumowanie()
        return self.czynnosc + "."

    def powitanie(self):
        ile = len(self.pozycje)
        # Czynność na początku: monitor brajlowski pokazuje około 40 znaków.
        return "Naciśnij: {} Zestaw {}, {} {}.".format(
            self.zadanie(), self.nazwa, ile,
            zestawienia.odmien(ile, "skrót", "skróty", "skrótów"))

    def podpowiedz(self):
        if self.ukonczone():
            return self.podsumowanie()
        return "Skrót {}: {}.".format(nazwa_skrotu(self.cel), self.czynnosc)

    def nacisnij(self, skrot):
        """Zwraca (czy dobrze, komunikat)."""
        if self.ukonczone():
            return False, self.podsumowanie()
        numer = self.kolejka[0]
        if skrot != self.cel:
            self.blad = True
            if numer not in self.z_bledem:
                self.z_bledem.append(numer)
            return False, "To {}. {}".format(
                nazwa_skrotu(skrot), self.podpowiedz())
        del self.kolejka[0]
        if self.blad:
            self.kolejka.insert(2, numer)
        self.blad = False
        if self.ukonczone():
            return True, "Dobrze. " + self.podsumowanie()
        return True, "Dobrze. " + self.zadanie()

    def podsumowanie(self):
        if not self.z_bledem:
            wynik = "Wszystkie skróty za pierwszym razem bez błędu."
        else:
            wynik = "Warto powtórzyć: {}.".format(", ".join(
                "{} {}".format(self.pozycje[n][0], nazwa_skrotu(
                    self.pozycje[n][1])) for n in self.z_bledem))
        return "Koniec. {} Enter zamyka.".format(wynik)
