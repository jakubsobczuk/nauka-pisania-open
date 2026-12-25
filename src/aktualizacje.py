"""Sprawdzanie wydania wyłącznie na żądanie użytkownika."""
import re
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from wersja_exe import WERSJA_PUBLICZNA

URL_WYDANIA = "https://github.com/jakubsobczuk/nauka-pisania-open/releases"
# Strona, a nie API. API liczy zapytania wspólnie dla całej sieci, więc w szkole
# odmawiało, gdy ktokolwiek wyczerpał limit 60 zapytań na godzinę.
URL_NAJNOWSZE = URL_WYDANIA + "/latest"


def numer(tag):
    m = re.fullmatch(r"v?(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", tag)
    if not m:
        raise ValueError("Nieprawidłowy numer wersji")
    return tuple(map(int, m.groups()))


def sprawdz(otworz=None):
    """Zwraca opis; nie pobiera ani nie uruchamia aktualizacji."""
    if otworz is None:
        otworz = urlopen
    try:
        req = Request(URL_NAJNOWSZE, method="HEAD",
                      headers={"User-Agent": "NaukaPisania/" + WERSJA_PUBLICZNA})
        with otworz(req, timeout=6) as odpowiedz:
            adres = odpowiedz.geturl()  # GitHub przekierowuje na stronę wydania
        poczatek, _, tag = adres.rpartition("/tag/")
        if poczatek != URL_WYDANIA:
            raise ValueError("Nie ma jeszcze wydania")
        if numer(tag) > numer(WERSJA_PUBLICZNA):
            return "Dostępna jest nowsza wersja " + tag + ". Otwórz wydania, aby pobrać ją samodzielnie."
        return "Używasz aktualnej wersji programu: " + WERSJA_PUBLICZNA + "."
    except HTTPError:
        return "GitHub nie odpowiedział poprawnie. Spróbuj później albo otwórz wydania w przeglądarce."
    except (URLError, OSError):
        return "Nie można połączyć się z GitHub. Sprawdź połączenie internetowe i spróbuj ponownie."
    except (ValueError, AttributeError):
        return "Nie można ustalić wersji wydania. Otwórz wydania w przeglądarce."
