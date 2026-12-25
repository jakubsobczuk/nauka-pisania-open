r"""Treści lekcji nauki pisania.

Lekcje są w plikach tekstowych w folderze lekcje\ (nazwa|tekst, jedna
lekcja w linii). O kolejności kursu decyduje numer na początku nazwy pliku.
Korzystają z niej Ctrl+N i „Co dalej?”, więc plik z nowymi lekcjami musi mieć
numer większy niż lekcje, które uczą jego znaków.

Wbudowana lista poniżej to zapas na wypadek, gdy folderu brakuje albo plik
jest uszkodzony. Te same lekcje są w plikach, we właściwym miejscu kursu.
"""

import moje_lekcje
import odczyt
import re
import sys
from pathlib import Path

# Lekcje wbudowane - zapas, gdy folderu lekcje\ nie ma albo jest pusty.
_ZAPAS = [
    (
        "Rząd podstawowy",
        "aaa sss ddd fff ggg hhh jjj kkk lll | "
        "asdf jkl; asdf jkl; | fdsa lkj; asdf jkl;",
    ),
    (
        "Górny rząd",
        "qwer tyui op qwer tyui op | "
        "qwerty uiop qwerty uiop | wr ut yo ip",
    ),
    (
        "Dolny rząd",
        "zxcv bnm zxcv bnm | zxcb nmm zxcv bnm | vbn m zx cv bn",
    ),
    (
        "Cyfry",
        "1234567890 1234567890 | 019 283 746 501 | 111 222 333 444 555",
    ),
    (
        "Polskie znaki",
        "ą ć ę ł ń ó ś ź ż | ą ć ę ł ń ó ś ź ż | Zażółć gęślą jaźń.",
    ),
    (
        "Wielkie litery",
        "AAA SSS DDD FFF | QWER TYUI OP | ZASD FGH JKL",
    ),
    (
        "Słowa",
        "dom kot oko las nos dom | kot ma sok | oko widzi kot",
    ),
    (
        "Zdania",
        "Jan idzie do domu. | Kot i pies spały. | Łódź płynie w dół.",
    ),
    (
        "Test mikst",
        "Ada ma 3 koty i 2 psy. | Czy lubisz żółty ser? | AAA zzz QQQ 999",
    ),
    (
        "Słowa z ogonkami",
        "gęś | żagiel | ręka | wąż | książka | łąka | mąka | mrówka",
    ),
    (
        "Zdania z ogonkami",
        "Żółw śpi na łące. | Mrówki niosły źdźbło. | Węzeł był ciasny.",
    ),
    (
        "Cyfry w zdaniach",
        "W sali jest 30 krzeseł. | Ula ma 16 lat. | 5 żab i 15 mrówek.",
    ),
]


def _czytaj_plik_lekcji(sciezka):
    """Zwraca listę krotek (nazwa, tekst) z pliku; pusta lista gdy plik zły.

    Format: jedna lekcja na linię, "nazwa|tekst". Linia bez "|", pusta albo
    z pustą nazwą/tekstem jest pomijana. Obsługiwane kodowania: utf-8,
    potem cp1250 (legacy z Windows).
    """
    try:
        dane = odczyt.bajty(sciezka)
    except OSError:
        return []
    for kodowanie in ("utf-8-sig", "cp1250"):
        try:
            tresc = dane.decode(kodowanie)
            break
        except UnicodeDecodeError:
            continue
    else:
        return []
    lekcje = []
    for linia in tresc.splitlines():
        linia = linia.strip()
        if not linia or "|" not in linia:
            continue
        nazwa, _, tekst = linia.partition("|")
        nazwa = nazwa.strip()
        tekst = tekst.strip()
        if nazwa and tekst:
            lekcje.append((nazwa, tekst))
    return lekcje


def _kolejnosc(sciezka):
    """Numer z początku nazwy pliku jako liczba, żeby 10 było przed 100."""
    numer = re.match(r"\d+", sciezka.name)
    return (int(numer.group()) if numer else 10 ** 6, sciezka.name)


def wczytaj_lekcje_z_katalogu(katalog=None):
    """Lista par (nazwa, tekst) z folderow lekcji, na koncu zapas."""
    lekcje = {}
    for folder in [Path(katalog)] if katalog else _katalogi_lekcji():
        z_folderu = {}
        if folder.is_dir():
            for sciezka in sorted(folder.glob("*.txt"), key=_kolejnosc):
                for nazwa, tekst in _czytaj_plik_lekcji(sciezka):
                    z_folderu.setdefault(nazwa, tekst)
        lekcje.update(z_folderu)
    for nazwa, tekst in _ZAPAS:
        lekcje.setdefault(nazwa, tekst)
    return list(lekcje.items())


def tekst_do_wpisania(tekst):
    """Łączy ćwiczenia rozdzielone "|" w jeden tekst, z jedną spacją."""
    return " ".join(tekst.replace("|", " ").split())


def _katalogi_lekcji():
    """Foldery lekcji; w exe najpierw paczka, potem folder obok programu."""
    if not getattr(sys, "frozen", False):
        return [Path(__file__).resolve().parents[1] / "lekcje"]
    obok = Path(sys.executable).parent
    return [Path(getattr(sys, "_MEIPASS", obok)) / "lekcje", obok / "lekcje"]


def dolacz_wlasne(sciezka):
    """Lekcje programu i po nich własne z pliku sciezka."""
    # Podmiana w miejscu: okno.py trzyma tę samą listę.
    LEKCJE[:] = moje_lekcje.polacz(LEKCJE_PROGRAMU, sciezka)


LEKCJE = [(nazwa, tekst_do_wpisania(tekst))
          for nazwa, tekst in wczytaj_lekcje_z_katalogu()]
LEKCJE_PROGRAMU = tuple(LEKCJE)


def nazwy_lekcji():
    """Zwraca listę nazw lekcji w kolejności."""
    return [nazwa for nazwa, _ in LEKCJE]


def tekst_lekcji(indeks):
    """Zwraca tekst do wpisania dla lekcji o danym indeksie."""
    return LEKCJE[indeks][1]
