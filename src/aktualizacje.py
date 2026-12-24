"""Sprawdzanie wydania wyłącznie na żądanie użytkownika."""
import json
import re
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from wersja_exe import WERSJA_PUBLICZNA

URL_WYDANIA = "https://github.com/jakubsobczuk/nauka-pisania-open/releases"
URL_API = "https://api.github.com/repos/jakubsobczuk/nauka-pisania-open/releases/latest"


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
        req = Request(URL_API, headers={"User-Agent": "NaukaPisania/" + WERSJA_PUBLICZNA,
                                       "Accept": "application/vnd.github+json"})
        with otworz(req, timeout=6) as odpowiedz:
            dane = json.loads(odpowiedz.read(262144))
        if dane.get("draft") or dane.get("prerelease"):
            raise ValueError("Nie jest to wydanie stabilne")
        tag = dane["tag_name"]
        if numer(tag) > numer(WERSJA_PUBLICZNA):
            return "Dostępna jest nowsza wersja " + tag + ". Otwórz wydania, aby pobrać ją samodzielnie."
        return "Używasz aktualnej wersji programu: " + WERSJA_PUBLICZNA + "."
    except HTTPError as blad:
        if blad.code in (401, 403, 404):
            return "Nie można odczytać wydania. Repozytorium może być prywatne lub GitHub ograniczył dostęp. Otwórz wydania w przeglądarce."
        return "GitHub nie odpowiedział poprawnie. Spróbuj później."
    except (URLError, OSError):
        return "Nie można połączyć się z GitHub. Sprawdź połączenie internetowe i spróbuj ponownie."
    except (ValueError, KeyError, TypeError, AttributeError):
        return "Nie można ustalić wersji wydania. Otwórz wydania w przeglądarce."
