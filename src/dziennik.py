"""Dziennik błędów programu bez danych wrażliwych.

Zapisuje datę, typ wyjątku i miejsca w kodzie. Nigdy nie zapisuje treści
wyjątku, bo może w niej być tekst wpisany przez użytkownika.
"""

import os
import sys
import traceback
from datetime import datetime
from pathlib import Path

NAZWA = "dziennik.log"
NAZWA_STAREGO = "dziennik.old.log"
LIMIT_BAJTOW = 200 * 1024


def zapisz_wyjatek(typ, wartosc, slad, katalog):
    """Dopisuje wyjątek do dziennik.log. Zwraca True/False, nigdy nie rzuca.

    wartosc jest celowo pomijana.
    """
    try:
        linie = ["{} {}".format(datetime.now().isoformat(timespec="seconds"),
                                getattr(typ, "__name__", "Wyjatek"))]
        # walk_tb nie czyta kodu źródłowego, więc do dziennika nie trafi
        # nic poza nazwą pliku, funkcją i numerem linii.
        for ramka, numer in traceback.walk_tb(slad):
            kod = ramka.f_code
            linie.append("  {}, funkcja {}, linia {}".format(
                os.path.basename(kod.co_filename), kod.co_name, numer))
        plik = Path(katalog) / NAZWA
        plik.parent.mkdir(parents=True, exist_ok=True)
        if plik.exists() and plik.stat().st_size > LIMIT_BAJTOW:
            plik.replace(plik.with_name(NAZWA_STAREGO))
        with plik.open("a", encoding="utf-8") as uchwyt:
            uchwyt.write("\n".join(linie) + "\n")
        return True
    except Exception:
        return False


def zapisz_zdarzenie(opis, katalog):
    """Dopisuje jedna linie z data i krotkim opisem. Nigdy nie rzuca.

    opis to stala nazwa zdarzenia (np. typ bledu), bez tresci wpisanej
    przez uzytkownika. Zwraca True/False.
    """
    try:
        linia = "{} {}\n".format(datetime.now().isoformat(timespec="seconds"),
                                 " ".join(str(opis).split())[:120])
        plik = Path(katalog) / NAZWA
        plik.parent.mkdir(parents=True, exist_ok=True)
        if plik.exists() and plik.stat().st_size > LIMIT_BAJTOW:
            plik.replace(plik.with_name(NAZWA_STAREGO))
        with plik.open("a", encoding="utf-8") as uchwyt:
            uchwyt.write(linia)
        return True
    except Exception:
        return False


def zainstaluj(katalog, powiadom=None):
    """Ustawia sys.excepthook zapisujący wyjątki.

    powiadom() jest wołane po każdym zapisanym błędzie; jego awaria jest
    ignorowana. Zwraca funkcję przywracającą poprzedni hook.
    """
    poprzedni = sys.excepthook

    def hook(typ, wartosc, slad):
        if issubclass(typ, KeyboardInterrupt):
            poprzedni(typ, wartosc, slad)
            return
        zapisz_wyjatek(typ, wartosc, slad, katalog)
        if powiadom is not None:
            try:
                powiadom()
            except Exception:
                pass

    def przywroc():
        sys.excepthook = poprzedni

    sys.excepthook = hook
    return przywroc
