"""Odczyt pliku, który inny program może przez chwilę blokować.

Antywirus albo OneDrive trzymają czasem plik przez ułamek sekundy. Odczyt
się wtedy nie udaje, choć plik jest cały. Kto uzna go za pusty i zapisze
od nowa, skasuje ustawienia, rekordy albo zakładki.
"""

import time
from pathlib import Path

PROBY = 4
PRZERWA_S = 0.05


def tekst(sciezka, bledy="strict"):
    """Treść pliku UTF-8, także z BOM.

    FileNotFoundError wychodzi od razu, bo brak pliku to nie blokada. Inny
    OSError dopiero po kilku próbach: wtedy pliku nie wolno nadpisywać.
    """
    for proba in range(1, PROBY + 1):
        try:
            return Path(sciezka).read_text(encoding="utf-8-sig", errors=bledy)
        except FileNotFoundError:
            raise
        except OSError:
            if proba == PROBY:
                raise
            time.sleep(PRZERWA_S)
