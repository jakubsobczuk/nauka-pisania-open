"""Kopia postępów w jednym pliku zip i jej przywracanie.

Do przenoszenia na inny komputer i na wszelki wypadek. Do kopii trafiają
tylko znane pliki programu; przy wczytywaniu nic innego z archiwum nie jest
brane, a przed nadpisaniem obecne pliki są odkładane do osobnego zipa.
Bez wxPython (okienka są w kopia_okienka.py).
"""

import json
import logging
import os
import zipfile
import zlib
from datetime import datetime
from pathlib import Path

import logika
import moje_lekcje
import statystyki as zestawienia
import teksty_z_plikow

_logger = logging.getLogger(__name__)

PLIKI = (teksty_z_plikow.PLIK_ZAKLADEK,
         logika.NAZWA_PLIKU_POSTEPOW, logika.NAZWA_PLIKU_WYNIKOW,
         logika.NAZWA_PLIKU_HISTORII, logika.NAZWA_PLIKU_USTAWIEN,
         moje_lekcje.NAZWA_PLIKU)
ZNACZNIK = "kopia_postepow.json"
NAJWIECEJ_BAJTOW = 20 * 1024 * 1024  # na jeden plik

_BLEDY_ZIPA = (OSError, ValueError, KeyError, EOFError, RuntimeError,
               NotImplementedError, zipfile.BadZipFile, zlib.error)


class BladKopii(Exception):
    """Plik nie jest dobrą kopią postępów; komunikat jest dla użytkownika."""


def domyslna_nazwa(kiedy=None):
    return "postepy-{:%Y-%m-%d}.zip".format(kiedy or datetime.now())


def _zapisz_zip(sciezka, dane, kiedy):
    """Zapis przez plik tymczasowy, żeby nie zostawić urwanego zipa."""
    sciezka = Path(sciezka)
    tymczasowy = sciezka.with_name(sciezka.name + ".tmp")
    try:
        with zipfile.ZipFile(tymczasowy, "w", zipfile.ZIP_DEFLATED) as zip_:
            zip_.writestr(ZNACZNIK, json.dumps({
                "program": "NaukaPisania",
                "data": kiedy.isoformat(timespec="seconds")}))
            for nazwa, tresc in dane.items():
                zip_.writestr(nazwa, tresc)
        if not logika.fsync_sciezki(tymczasowy):  # Z4: dane na dysku przed replace
            _logger.warning("fsync nie powiódł się (%s); podmieniam plik "
                            "mimo to (H1).", tymczasowy)
        os.replace(tymczasowy, sciezka)
    finally:
        if tymczasowy.exists():
            tymczasowy.unlink()


def _pliki_z_katalogu(katalog):
    katalog = Path(katalog)
    return {nazwa: (katalog / nazwa).read_bytes()
            for nazwa in PLIKI if (katalog / nazwa).is_file()}


def zapisz(katalog, sciezka, kiedy=None):
    """Zapisuje kopię. Zwraca (udalo_sie, komunikat)."""
    try:
        dane = _pliki_z_katalogu(katalog)
        if not dane:
            return False, "Nie ma jeszcze postępów do zapisania."
        _zapisz_zip(sciezka, dane, kiedy or datetime.now())
    except OSError:
        return False, ("Nie udało się zapisać kopii. Wybierz inne miejsce "
                       "i spróbuj ponownie.")
    return True, "Kopia postępów zapisana w pliku {}.".format(
        Path(sciezka).name)


def wczytaj(sciezka):
    """Zwraca (pliki: nazwa -> bajty, data zapisu albo None) z kopii."""
    try:
        with zipfile.ZipFile(sciezka) as zip_:
            nazwy = set(zip_.namelist())
            if ZNACZNIK not in nazwy:
                raise BladKopii("To nie jest kopia postępów z tego programu.")
            dane = {}
            for nazwa in (ZNACZNIK,) + PLIKI:
                if nazwa not in nazwy:
                    continue
                if zip_.getinfo(nazwa).file_size > NAJWIECEJ_BAJTOW:
                    raise BladKopii("Kopia jest za duża, nie wczytuję jej.")
                dane[nazwa] = zip_.read(nazwa)
    except _BLEDY_ZIPA:
        raise BladKopii("Nie da się odczytać tego pliku. Kopia jest "
                        "uszkodzona albo to inny rodzaj pliku.") from None
    try:
        opis = json.loads(dane.pop(ZNACZNIK).decode("utf-8"))
        data = datetime.fromisoformat(opis["data"])
    except (ValueError, KeyError, TypeError, RecursionError):
        data = None
    if not dane:
        raise BladKopii("W tej kopii nie ma żadnych postępów.")
    return dane, data


def opis_kopii(data):
    if data is None:
        return "kopia bez daty"
    return "kopia z {} {}".format(
        zestawienia.data_po_polsku(data, z_godzina=False), data.year)


def przywroc(sciezka, katalog, kiedy=None):
    """Zastępuje pliki w katalogu tymi z kopii. Zwraca (udalo_sie, komunikat).

    Plików, których w kopii nie ma, nie rusza.
    """
    try:
        dane, data = wczytaj(sciezka)
    except BladKopii as blad:
        return False, str(blad)
    katalog = Path(katalog)
    kiedy = kiedy or datetime.now()
    zapas = katalog / "przed-wczytaniem-{:%Y%m%d-%H%M%S}.zip".format(kiedy)
    numer = 2
    while zapas.exists():  # nie nadpisujemy wcześniej odłożonych postępów
        zapas = katalog / "przed-wczytaniem-{:%Y%m%d-%H%M%S}-{}.zip".format(
            kiedy, numer)
        numer += 1
    try:
        katalog.mkdir(parents=True, exist_ok=True)
        obecne = _pliki_z_katalogu(katalog)
        if obecne:
            _zapisz_zip(zapas, obecne, kiedy)
    except OSError:
        return False, ("Nie udało się odłożyć obecnych postępów, więc niczego "
                       "nie zmieniam.")
    zmienione = []
    try:
        for nazwa, tresc in dane.items():
            if not logika.zapis_atomicski_bytes(katalog / nazwa, tresc):
                raise OSError("nie zapisano {}".format(nazwa))
            zmienione.append(nazwa)
    except OSError:
        # Awaria w połowie importu nie powinna pozostawić mieszanki profili.
        cofniecie = True
        for nazwa in reversed(zmienione):
            try:
                if nazwa in obecne:
                    if not logika.zapis_atomicski_bytes(katalog / nazwa, obecne[nazwa]):
                        cofniecie = False
                else:
                    (katalog / nazwa).unlink(missing_ok=True)
            except OSError:
                cofniecie = False
        komunikat = "Wczytywanie przerwane: nie da się zapisać plików."
        if cofniecie:
            komunikat += " Przywrócono stan sprzed wczytywania."
        else:
            komunikat += " Nie udało się cofnąć wszystkich zmian."
        if obecne:
            komunikat += " Poprzednie postępy są w pliku {}.".format(zapas.name)
        return False, komunikat
    komunikat = "Wczytana {}.".format(
        opis_kopii(data))
    if obecne:
        komunikat += " Poprzednie postępy są w pliku {}.".format(zapas.name)
    return True, komunikat
