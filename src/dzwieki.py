"""Dźwięki zwrotne (winsound).

Ustawienia (logika.wczytaj_ustawienia):
- "dzwieki": przełącznik główny (domyślnie True),
- "dzwieki_kazdy_znak": True = signal przy każdym poprawnym znaku,
  False (domyślnie) = sygnał tylko przy błędzie.

Na platformach bez winsound (lub bez karty dźwiękowej) wszystkie
funkcje po prostu nic nie robią — ćwiczenie pisania nie zależy
od dźwięku. Flaga WYCISZ wycisza wszystko (używana w testach).
"""

import threading
from functools import lru_cache

import logika

try:
    import winsound
except ImportError:  # platforma bez winsound
    winsound = None

WYCISZ = False

# Parametry dźwięku: częstotliwość w Hz, czas trwania w ms.
CZESTOTLIWOSC_POPRAWNY = 1047  # wysoki sygnał: poprawny znak
CZAS_POPRAWNY = 40
CZESTOTLIWOSC_BLEDNY = 200     # niski sygnał: błąd
CZAS_BLEDNY = 80
TONY_UKONCZENIA = ((659, 90), (831, 90), (1047, 180))  # rosnąco przy końcu
_nowy_sygnal = threading.Condition()
_czeka = None  # najwyżej jeden czekający sygnał: (winsound, tony)
_watek = None


def _odegraj(*tony):
    """Zleca sygnał (pary: częstotliwość, czas) i od razu wraca."""
    global _czeka, _watek
    if WYCISZ or winsound is None:
        return
    with _nowy_sygnal:
        # Krótki sygnał sukcesu nie może wyprzeć błędu ani końca lekcji.
        if (_czeka is not None
                and tony == ((CZESTOTLIWOSC_POPRAWNY, CZAS_POPRAWNY),)
                and _czeka[1] != tony):
            return
        _czeka = (winsound, tony)
        if _watek is None:
            _watek = threading.Thread(target=_graj, daemon=True)
            _watek.start()
        _nowy_sygnal.notify()


@lru_cache(maxsize=8)
def _wczytane_ustawienia(sciezka, sygnatura):
    # sygnatura jest częścią klucza: zapis atomowy zmienia metadane pliku.
    return logika.wczytaj_ustawienia(sciezka)


def _ustawienia():
    try:
        sciezka = logika.sciezka_ustawien()
        try:
            dane = sciezka.stat()
            sygnatura = (dane.st_mtime_ns, dane.st_ctime_ns, dane.st_size)
        except FileNotFoundError:
            sygnatura = None
        return _wczytane_ustawienia(sciezka, sygnatura)
    except Exception:
        return {}


def dzwieki_wlaczone():
    """Główny przełącznik dźwięków z ustawień."""
    return bool(_ustawienia().get("dzwieki", True))


def kazdy_znak_dzwieki():
    """True = sygnał przy każdym znaku, False = tylko przy błędzie."""
    return bool(_ustawienia().get("dzwieki_kazdy_znak", False))


def poprawny_znak():
    """Krótki wysoki sygnał poprawnego znaku (gdy dźwięki włączone)."""
    if dzwieki_wlaczone():
        _odegraj((CZESTOTLIWOSC_POPRAWNY, CZAS_POPRAWNY))


def bledny_znak():
    """Niski sygnał błędu (gdy dźwięki włączone)."""
    if dzwieki_wlaczone():
        _odegraj((CZESTOTLIWOSC_BLEDNY, CZAS_BLEDNY))


def ukonczenie():
    """Trzy rosnące tony przy ukończeniu lekcji (gdy dźwięki włączone)."""
    if dzwieki_wlaczone():
        _odegraj(*TONY_UKONCZENIA)


def _graj():
    """Pętla wątku w tle: gra ostatni zlecony sygnał."""
    global _czeka
    while True:
        with _nowy_sygnal:
            while _czeka is None:
                _nowy_sygnal.wait()
            (odtwarzacz, tony), _czeka = _czeka, None
        try:
            for czestotliwosc, czas_ms in tony:
                odtwarzacz.Beep(czestotliwosc, czas_ms)
        except Exception:
            pass  # brak karty dźwiękowej nie kończy wątku
