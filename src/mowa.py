"""Mowa przez czytnik ekranu: jeden obiekt na okno, bez wyjątków."""

import time

RAZEM_S = 2  # dopowiedzenie później niż po tylu sekundach stoi samo


def _domyslna_fabryka():
    from mowa_publiczna import PublicznaMowa
    return PublicznaMowa()


class Mowca:
    """Tworzy wyjście mowy raz, przy pierwszym użyciu."""

    def __init__(self, fabryka=None, zapisz_blad=None):
        self._fabryka = fabryka or _domyslna_fabryka
        self._wyjscie = None
        # zapisz_blad(nazwa_typu) dostaje tylko nazwe typu wyjatku, bez tresci
        self._zapisz_blad = zapisz_blad
        self.ostatni_blad = None  # nazwa typu ostatniego bledu mowy albo None
        self.liczba_bledow = 0
        self.liczba_bledow_brajla = 0
        self.na_brajl = True
        self._pokazane, self._kiedy = "", 0.0

    def powiedz(self, tekst, przerwij=True):
        """Mówi tekst i pokazuje go na monitorze brajlowskim.

        Zwraca False, gdy nie ma czego lub czym mówić.
        """
        if not tekst:
            return False
        try:
            if self._wyjscie is None:
                self._wyjscie = self._fabryka()
            self._wyjscie.output(tekst, interrupt=przerwij)
        except Exception as wyjatek:
            # Po utracie połączenia z czytnikiem następna próba tworzy nowe wyjście.
            self._wyjscie = None
            self._zanotuj(wyjatek)
            return False
        self.ostatni_blad = None
        if self.na_brajl:
            self._pokaz_brajlem(tekst, przerwij)
        return True

    def _pokaz_brajlem(self, tekst, przerwij):
        """Auto.output tylko mówi, więc brajl trzeba wysłać osobno.

        Tekst dopowiadany zaraz po poprzednim dopisuje się do niego,
        żeby go nie zasłonił.
        """
        teraz = time.monotonic()
        if not przerwij and self._pokazane and teraz - self._kiedy < RAZEM_S:
            tekst = self._pokazane + " " + tekst
        self._pokazane, self._kiedy = " ".join(tekst.split()), teraz
        try:
            self._wyjscie.braille(self._pokazane)
        except Exception:
            # brak monitora albo wyjscie bez brajla: to normalne, tylko liczymy
            self.liczba_bledow_brajla += 1

    def _zanotuj(self, wyjatek):
        """Zapamietuje blad mowy i (jesli podano) zapisuje go, nie rzucajac dalej."""
        self.ostatni_blad = type(wyjatek).__name__
        self.liczba_bledow += 1
        if self._zapisz_blad is not None:
            try:
                self._zapisz_blad(self.ostatni_blad)
            except Exception:
                pass

    def odswiez(self):
        """Następny komunikat użyje nowych ustawień głosu."""
        self._wyjscie = None

    def glos_windows(self):
        """Głos Windows użyty zamiast NVDA; None, gdy mówi NVDA albo nic."""
        pobierz = getattr(self._wyjscie, "glos_windows", None)
        return pobierz() if pobierz else None

    def zapisuj_bledy(self, zapisz_blad):
        """Przekazuje tylko nazwę typu błędu, nigdy treść wypowiedzi."""
        self._zapisz_blad = zapisz_blad

    def mowa_niedostepna(self):
        """True, gdy ostatnia proba mowy sie nie udala (okno moze pokazac tekst)."""
        return self.ostatni_blad is not None
