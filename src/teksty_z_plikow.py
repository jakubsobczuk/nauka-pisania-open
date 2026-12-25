"""Teksty z własnych plików (.txt i .docx) dzielone na krótkie fragmenty.

Program pamięta, ile danego tekstu jest już przepisane, więc długi tekst
można przepisywać po kawałku i wracać do niego kiedy indziej. Zakładki leżą
w pliku zakladki.json obok wyników. Sam tekst nie jest nigdzie kopiowany.
"""

import datetime
import hashlib
import json
import re
import zipfile
import zlib
from pathlib import Path
from xml.etree import ElementTree

import odczyt
import tekst_wlasny

NAJWIECEJ_BAJTOW = 5 * 1024 * 1024
NAJWIECEJ_XML = 20 * 1024 * 1024
DLUGOSC_FRAGMENTU = 200
NAJMNIEJ_ZNAKOW = 40
PLIK_ZAKLADEK = "zakladki.json"
NAJWIECEJ_ZAKLADEK = 100
ROZSZERZENIA = (".txt", ".docx")

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_ZASTEPCZY = ("{http://schemas.openxmlformats.org/markup-compatibility/2006}"
              "Fallback")


class BladTekstu(Exception):
    """Pliku nie da się użyć; treść błędu jest gotowym komunikatem."""


def _zbierz_akapity(element, akapity, biezacy):
    if element.tag == _ZASTEPCZY:
        return  # Word zapisuje tu drugi raz to samo dla starszych programów
    if element.tag == _W + "p":
        biezacy = []
        akapity.append(biezacy)
    elif biezacy is not None:
        if element.tag == _W + "t":
            biezacy.append(element.text or "")
        elif element.tag in (_W + "tab", _W + "br", _W + "cr"):
            biezacy.append(" ")
    for dziecko in element:
        _zbierz_akapity(dziecko, akapity, biezacy)


def _z_docx(sciezka):
    try:
        with zipfile.ZipFile(sciezka) as archiwum:
            opis = archiwum.getinfo("word/document.xml")
            if opis.file_size > NAJWIECEJ_XML:
                raise BladTekstu("Ten dokument jest za duży.")
            korzen = ElementTree.fromstring(archiwum.read(opis))
        akapity = []
        _zbierz_akapity(korzen, akapity, None)
    except (zipfile.BadZipFile, zlib.error, KeyError, ElementTree.ParseError,
            RuntimeError, NotImplementedError, EOFError, ValueError):
        raise BladTekstu("To nie jest dokument Worda albo jest uszkodzony.")
    return "\n".join("".join(akapit) for akapit in akapity)


def _z_txt(dane):
    if dane.startswith((b"\xff\xfe", b"\xfe\xff")):  # Notatnik, "Unicode"
        tekst = dane.decode("utf-16", errors="replace")
    else:
        try:
            tekst = dane.decode("utf-8-sig")
        except UnicodeDecodeError:
            tekst = dane.decode("cp1250", errors="replace")
    if "\x00" in tekst:
        raise BladTekstu("To nie wygląda na plik tekstowy.")
    return tekst


def wczytaj(sciezka):
    """Zwraca tekst pliku .txt albo .docx. Przy kłopocie rzuca BladTekstu."""
    sciezka = Path(sciezka)
    rozszerzenie = sciezka.suffix.lower()
    if rozszerzenie not in ROZSZERZENIA:
        raise BladTekstu("Program czyta tylko pliki .txt i .docx.")
    try:
        if sciezka.stat().st_size > NAJWIECEJ_BAJTOW:
            raise BladTekstu("Ten plik jest za duży, najwięcej 5 megabajtów.")
        if rozszerzenie == ".docx":
            return _z_docx(sciezka)
        return _z_txt(sciezka.read_bytes())
    except OSError:
        raise BladTekstu("Nie udało się otworzyć pliku.")


def _potnij(zdanie, dlugosc):
    """Dzieli zbyt długie zdanie na spacjach, a zbyt długie słowo na siłę."""
    kawalek = ""
    for slowo in zdanie.split():
        while len(slowo) > dlugosc:
            if kawalek:
                yield kawalek
                kawalek = ""
            yield slowo[:dlugosc]
            slowo = slowo[dlugosc:]
        if kawalek and len(kawalek) + 1 + len(slowo) > dlugosc:
            yield kawalek
            kawalek = ""
        kawalek = slowo if not kawalek else kawalek + " " + slowo
    if kawalek:
        yield kawalek


def podziel(tekst, dlugosc=DLUGOSC_FRAGMENTU):
    """Lista fragmentów gotowych do przepisania, cięta na końcach zdań."""
    dlugosc = max(NAJMNIEJ_ZNAKOW, dlugosc)
    fragmenty, biezacy = [], ""
    for akapit in tekst.splitlines():
        czysty = tekst_wlasny.oczysc(akapit)[0]
        for zdanie in re.split(r"(?<=[.!?])\s+", czysty):
            for kawalek in _potnij(zdanie, dlugosc):
                if biezacy and len(biezacy) + 1 + len(kawalek) > dlugosc:
                    fragmenty.append(biezacy)
                    biezacy = ""
                biezacy = kawalek if not biezacy else biezacy + " " + kawalek
        # Koniec akapitu zamyka fragment, jeśli nie jest on zbyt krótki.
        if len(biezacy) >= dlugosc // 2:
            fragmenty.append(biezacy)
            biezacy = ""
    if biezacy:
        fragmenty.append(biezacy)
    return fragmenty


def _bez_spacji(tekst):
    return len(tekst) - tekst.count(" ")


def klucz_tekstu(fragmenty):
    """Ten sam tekst daje ten sam klucz przy każdej długości fragmentu."""
    ciag = "".join("".join(fragmenty).split())
    return hashlib.sha256(ciag.encode("utf-8")).hexdigest()[:16]


def pierwszy_niezrobiony(fragmenty, przepisane):
    """Numer (od 0) pierwszego fragmentu; len(fragmenty), gdy całość gotowa."""
    suma = 0
    for numer, fragment in enumerate(fragmenty):
        suma += _bez_spacji(fragment)
        if suma > przepisane:
            return numer
    return len(fragmenty)


class Zakladki:
    """Miejsca, w których skończyliśmy przepisywać poszczególne teksty."""

    def __init__(self, katalog):
        self.sciezka = Path(katalog) / PLIK_ZAKLADEK

    def _czytaj(self, do_zapisu=False):
        """do_zapisu: przy zablokowanym pliku rzuca OSError zamiast udawać pusty."""
        try:
            dane = json.loads(odczyt.tekst(self.sciezka))
        except (FileNotFoundError, ValueError, RecursionError):
            return {}
        except OSError:
            if do_zapisu:
                raise
            return {}
        if not isinstance(dane, dict):
            return {}
        return {k: v for k, v in dane.items()
                if isinstance(v, dict) and type(v.get("przepisane")) is int}

    def przepisane(self, klucz):
        """Ile znaków (bez spacji) tego tekstu jest już przepisane."""
        return self._czytaj().get(klucz, {}).get("przepisane", 0)

    def zapisz(self, klucz, plik, przepisane, kiedy=None):
        """Zapisuje miejsce; cofnięcie się do starego fragmentu go nie psuje."""
        try:
            dane = self._czytaj(do_zapisu=True)
        except OSError:
            return False  # zapis skasowałby zakładki innych tekstów
        kiedy = kiedy or datetime.datetime.now()
        dane[klucz] = {
            "plik": str(plik),
            "przepisane": max(przepisane,
                              dane.get(klucz, {}).get("przepisane", 0)),
            "kiedy": kiedy.isoformat(timespec="seconds"),
        }
        najnowsze = sorted(dane, key=lambda k: str(dane[k].get("kiedy")),
                           reverse=True)[:NAJWIECEJ_ZAKLADEK]
        import logika
        return logika.zapis_atomicski(
            self.sciezka,
            json.dumps({k: dane[k] for k in najnowsze},
                       ensure_ascii=False, indent=1))

    def ostatni_plik(self):
        """Ścieżka ostatnio przepisywanego pliku albo None."""
        dane = self._czytaj()
        if not dane:
            return None
        ostatni = max(dane.values(), key=lambda v: str(v.get("kiedy")))
        plik = ostatni.get("plik")
        return Path(plik) if isinstance(plik, str) and plik else None


class Sesja:
    """Jeden otwarty plik: fragmenty, bieżący numer i zakładka."""

    def __init__(self, sciezka, fragmenty, zakladki):
        self.sciezka = Path(sciezka)
        self.fragmenty = list(fragmenty)
        self.zakladki = zakladki
        self.klucz = klucz_tekstu(self.fragmenty)
        self.indeks = min(self._niezrobiony(), len(self.fragmenty) - 1)

    def _niezrobiony(self):
        return pierwszy_niezrobiony(self.fragmenty,
                                    self.zakladki.przepisane(self.klucz))

    @property
    def nazwa(self):
        return self.sciezka.name

    @property
    def tekst(self):
        return self.fragmenty[self.indeks]

    def zrobione(self):
        """Ile fragmentów od początku jest już przepisanych."""
        return self._niezrobiony()

    def numer(self):
        return "fragment {} z {}".format(self.indeks + 1, len(self.fragmenty))

    def zalicz(self, kiedy=None):
        """Oznacza bieżący fragment i przechodzi dalej. False, gdy to ostatni.

        Fragment przepisany "z przeskoku" nie oznacza tych przed nim jako
        zrobionych: zakładka rośnie tylko po kolei.
        """
        if self.indeks <= self._niezrobiony():
            przepisane = sum(map(_bez_spacji,
                                 self.fragmenty[:self.indeks + 1]))
            self.zakladki.zapisz(self.klucz, self.sciezka, przepisane, kiedy)
        if self.indeks + 1 >= len(self.fragmenty):
            return False
        self.indeks += 1
        return True


def otworz(sciezka, katalog, dlugosc=DLUGOSC_FRAGMENTU):
    """Sesja przepisywania pliku; BladTekstu, gdy nie ma czego przepisywać."""
    fragmenty = podziel(wczytaj(sciezka), dlugosc)
    if not fragmenty:
        raise BladTekstu("W tym pliku nie ma tekstu do przepisania.")
    return Sesja(sciezka, fragmenty, Zakladki(katalog))
