"""Gdzie exe zapisuje postępy: obok programu albo w profilu użytkownika.

Zwykle dane leżą obok pliku exe, więc cały folder można przenieść na
pendrive. Są jednak dwa miejsca, w których zapis by przepadł:
- program uruchomiony prosto z zipa działa z folderu tymczasowego,
  który Windows później usuwa,
- do Program Files nie wolno zapisywać bez uprawnień administratora.
Wtedy dane trafiają do %APPDATA%\\NaukaPisaniaPubliczna. Tam zapisuje
też program z instalatora.
"""

import os
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

NAZWA_FOLDERU = "NaukaPisania"
PLIKI_DANYCH = ("ustawienia.json", "wyniki.json", "wyniki.jsonl",
                "postepy.jsonl", "moje_lekcje.txt", "zakladki.json", "profile_uczniow.json")


def _ma_dane(katalog):
    return any((katalog / nazwa).is_file() for nazwa in PLIKI_DANYCH)


def _tymczasowy(katalog):
    folder = Path(tempfile.gettempdir()).resolve()
    return Path(katalog).resolve().is_relative_to(folder)


def _da_sie_zapisac(katalog):
    """Sprawdza próbą: uprawnienia w Windows trudno odczytać inaczej."""
    try:
        with tempfile.TemporaryFile(dir=katalog):
            return True
    except OSError:
        return False


def wybierz(obok, profil):
    """Folder danych: `obok` programu albo `profil` użytkownika."""
    obok, profil = Path(obok), Path(profil)
    if _tymczasowy(obok) or not _da_sie_zapisac(obok):
        return profil
    if (obok / "zainstalowany.flag").is_file() and not _ma_dane(obok):
        return profil
    # Ktoś zaczął ćwiczyć prosto z zipa, a potem go rozpakował:
    # nie może stracić tego, co już zapisał w profilu.
    if _ma_dane(profil) and not _ma_dane(obok):
        return profil
    return obok


@lru_cache(maxsize=1)
def katalog_programu():
    """Folder danych dla uruchomionego exe, wybierany raz na uruchomienie."""
    profil = Path(os.environ.get("APPDATA") or Path.home())
    nazwa = NAZWA_FOLDERU + 'Publiczna'
    return wybierz(Path(sys.executable).parent, profil / nazwa)
