"""Jedno ćwiczenie pisania: co wpisano, błędy, czas i wynik.

Bez okna, dźwięku i plików, więc sprawdzają to zwykłe testy. Okno przekazuje
każdą zmianę tekstu i samo decyduje, co pokazać, powiedzieć i zapisać.
"""

from collections import namedtuple
import math
import time

import dyktando
import logika

# Powyżej tej liczby znaków dodanych na raz tekst to wklejenie, nie pisanie.
PROG_WKLEJENIA = 20
CO_ILE_PRZYPOMNIEC = 10

# Skutek zmiany tekstu. pozycja: pierwszy błąd albo -1, nowy_blad: w innym
# miejscu niż przedtem, koniec_tekstu: właśnie wpisano tyle znaków, ile trzeba.
Zmiana = namedtuple(
    "Zmiana", "pozycja przybylo nowy_blad przypomnij koniec_tekstu gotowe")


class Cwiczenie:
    """Stan od wczytania tekstu do wyniku. Następne ćwiczenie to nowy obiekt."""

    def __init__(self, wzorzec, dyktando=False, limit=0):
        self.wzorzec = wzorzec
        self.dyktando = dyktando
        self.limit = limit  # sekundy trybu na czas, zostają także po jego końcu
        self.ukonczone = False
        self.tekst = ""  # ostatnio przyjęty; po ukończeniu już się nie zmienia
        self.blad = -1  # miejsce pierwszego błędu w tym tekście
        self.bledy = {}  # {znak: pomyłki od początku}, także te poprawione
        self.wklejono = False
        self.start = None  # chwila pierwszego znaku, przesuwana o przerwy
        self.przerwa_od = None
        self._najdluzszy = ""
        self._poprzedni_start = None

    @property
    def ze_sluchu(self):
        """Dyktando trwa, więc niczym nie wolno zdradzić tekstu ani błędu."""
        return self.dyktando and not self.ukonczone

    @property
    def odliczanie(self):
        """Limit trybu na czas, dopóki trwa, inaczej 0."""
        return 0 if self.ukonczone else self.limit

    @property
    def biegnie(self):
        """Czy czas się teraz liczy."""
        return self.start is not None and self.przerwa_od is None

    def czas(self):
        """Sekundy od pierwszego znaku, bez przerw."""
        if self.start is None:
            return 0
        return (self.przerwa_od or time.monotonic()) - self.start

    def zostalo(self):
        """Pełne sekundy do końca trybu na czas."""
        return max(0, math.ceil(self.limit - self.czas()))

    def zatrzymaj(self):
        """Zegar stoi, gdy pisać się nie da: otwarte inne okno albo program."""
        if self.biegnie:
            self.przerwa_od = time.monotonic()

    def wznow(self):
        if self.start is not None and self.przerwa_od is not None:
            self.start += time.monotonic() - self.przerwa_od
        self.przerwa_od = None

    def wpisz(self, tekst, ignoruj=False):
        """Przyjmuje cały tekst z pola po każdej zmianie. Zwraca jej skutek.

        ignoruj: czy pomijać różnicę między małą a wielką literą.
        """
        dawny, dawny_blad = self.tekst, self.blad
        if tekst != dawny:
            self.wznow()  # kto pisze, ten nie ma już przerwy
        for znak, ile in logika.nowe_bledy(
                dawny, tekst, self.wzorzec, ignoruj).items():
            self.bledy[znak] = self.bledy.get(znak, 0) + ile
        if logika.ile_dodano(dawny, tekst) > PROG_WKLEJENIA:
            if self._najdluzszy.startswith(tekst):
                # Ctrl+Z oddał to, co już było wpisane. Czas liczy się od
                # tamtego początku, inaczej prędkość byłaby zawyżona.
                self.start = self.start or self._poprzedni_start
            else:
                self.wklejono = True
        self._najdluzszy = max(self._najdluzszy, tekst, key=len)
        self.tekst = tekst
        # Liczone zawsze od nowa, więc poprawiony błąd po prostu znika.
        self.blad = logika.pierwszy_blad(tekst, self.wzorzec, ignoruj)
        if not tekst:
            self._poprzedni_start = self.start or self._poprzedni_start
            self.start = None
        elif self.start is None:
            self.start = time.monotonic()

        przybylo = len(tekst) > len(dawny)
        nowy_blad = self.blad >= 0 and self.blad != dawny_blad
        # Kto przeoczył błąd, pisze na próżno, więc co jakiś czas przypominamy.
        przypomnij = (
            przybylo and not nowy_blad and 0 <= self.blad < len(self.wzorzec)
            and (len(tekst) - self.blad) // CO_ILE_PRZYPOMNIEC
            > (len(dawny) - self.blad) // CO_ILE_PRZYPOMNIEC)
        return Zmiana(
            self.blad, przybylo, nowy_blad, przypomnij,
            koniec_tekstu=len(dawny) < len(self.wzorzec) <= len(tekst),
            gotowe=(tekst.casefold() == self.wzorzec.casefold() if ignoruj
                    else tekst == self.wzorzec))

    def zakoncz(self, znaki, lekcja):
        """Kończy ćwiczenie i zwraca wpis do historii.

        znaki: ile dobrze przepisanych znaków się liczy.
        """
        czas = self.czas()
        self.ukonczone = True
        bledy = sum(self.bledy.values())
        celnosc, na_minute = logika.statystyki(czas, znaki, bledy)
        wpis = {
            "lekcja": lekcja,
            "czas_s": round(czas, 1),
            "znaki": znaki,
            "bledy": bledy,
            "bledy_znaki": dict(self.bledy),
            "celnosc": celnosc,
            "znaki_na_minute": na_minute,
        }
        if self.wklejono:
            wpis["wklejony"] = True
        return wpis

    def zakoncz_dyktando(self, tekst, lekcja, ignoruj=False):
        """Ocenia dyktando słowami. Zwraca (porównanie, wpis do historii)."""
        wpis = self.zakoncz(len(tekst), lekcja)  # najpierw czas
        porownanie = dyktando.porownaj(tekst, self.wzorzec, ignoruj)
        wzorzec = self.wzorzec
        if ignoruj:
            wzorzec, tekst = wzorzec.casefold(), tekst.casefold()
        self.bledy = dyktando.bledy_znakow(wzorzec, tekst)
        wpis.update(tryb="dyktando", bledy=sum(self.bledy.values()),
                    bledy_znaki=dict(self.bledy), celnosc=porownanie["celnosc"])
        return porownanie, wpis

    def na_zywo(self):
        """Wiersz z wynikiem widoczny podczas pisania."""
        wynik = "Celność: {}%, prędkość: {} znak/min | wpisano {} z {} znaków".format(
            *logika.statystyki(self.czas(), len(self.tekst), sum(self.bledy.values())),
            len(self.tekst), len(self.wzorzec))
        if self.odliczanie:
            wynik = "Tryb na czas: pozostało {} s | {}".format(self.zostalo(), wynik)
        return wynik

    def stan(self, tekst, ignoruj=False):
        """Odpowiedź na F4: ile wpisano, gdzie jest błąd i ile zostało czasu."""
        zdania = ["Wpisano {} z {} znaków.".format(len(tekst), len(self.wzorzec))]
        if not self.ze_sluchu:
            zdania.append(self.opis_bledu(tekst, ignoruj))
        if self.odliczanie:
            zdania.append("Czas: pozostało {} s.".format(self.zostalo()))
        return " ".join(filter(None, zdania))

    def opis_bledu(self, tekst, ignoruj=False):
        """Zdanie o pierwszym błędzie. Liczba błędów myli: po opuszczonej
        literze wszystkie następne znaki są przesunięte."""
        pozycja = logika.pierwszy_blad(tekst, self.wzorzec, ignoruj)
        if pozycja < 0:
            return "Bez błędu." if tekst else ""
        if pozycja >= len(self.wzorzec):
            return "Za dużo znaków. Ctrl+E usuwa nadmiar."
        return logika.komunikat_bledu_mowiony(
            pozycja, self.wzorzec[pozycja], tekst[pozycja]) + " Ctrl+E cofa do błędu."

    def nastepne_slowo(self, tekst, ignoruj=False):
        """Najbliższe słowo do wpisania, a po końcu tekstu ""."""
        if self.ze_sluchu:
            # Według liczby wpisanych słów, żeby nie zdradzić błędu.
            w_trakcie = tekst[-1:] not in ("", " ")
            slowa = self.wzorzec.split()[len(tekst.split()) - w_trakcie:]
            return slowa[0] if slowa else ""
        return logika.nastepne_slowo(tekst, self.wzorzec, ignoruj)
