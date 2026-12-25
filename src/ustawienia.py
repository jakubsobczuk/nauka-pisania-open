"""Zapis i odczyt ustawień (JSON) ze sprawdzaniem każdej wartości.

Czysta logika bez wx. Zły plik albo zła wartość nigdy nie wywraca programu:
dostajesz wartości domyślne i zdanie, które można przeczytać użytkownikowi.
Nieznane klucze są zachowywane. Plik jest ten sam co w logika.py
(ustawienia.json); ścieżkę podaje wywołujący, np. logika.sciezka_ustawien().
"""

import json
import math
from pathlib import Path

import glosy
import odczyt


def _logiczna(wartosc):
    # Napis "false" to nie False, więc tylko prawdziwe wartości logiczne i 0/1.
    if isinstance(wartosc, int) and wartosc in (0, 1):
        return bool(wartosc)
    raise ValueError


def _calkowita(wartosc):
    if isinstance(wartosc, bool) or not isinstance(wartosc, (int, float)):
        raise ValueError
    if not math.isfinite(wartosc) or wartosc != int(wartosc) or wartosc < 0:
        raise ValueError
    return int(wartosc)


def _wybor(*dozwolone):
    def sprawdz(wartosc):
        if isinstance(wartosc, bool) or wartosc not in dozwolone:
            raise ValueError
        return dozwolone[dozwolone.index(wartosc)]
    return sprawdz


def _napis(wartosc):
    if not isinstance(wartosc, str):
        raise ValueError
    return wartosc


CELE_MINUT = (5, 10, 15, 20, 30, 45, 60)  # dzienny cel do wyboru

# klucz: (wartość domyślna, sprawdzenie, nazwa do przeczytania)
POLA = {
    "ostatnia_lekcja": (0, _calkowita, "ostatnia lekcja"),
    "ostatnia_lekcja_nazwa": ("", _napis, "nazwa ostatniej lekcji"),
    "ignoruj_wielkosc": (False, _logiczna, "ignorowanie wielkości liter"),
    "dzwieki": (True, _logiczna, "dźwięki"),
    "dzwieki_kazdy_znak": (False, _logiczna, "dźwięk przy każdym znaku"),
    "mowa": (True, _logiczna, "mówienie komunikatów"),
    "oglaszanie": ("bledy", _wybor("bledy", "znaki", "nic"),
                   "co ogłaszać"),
    "glos_windows": ("", _napis, "głos bez NVDA"),
    "tempo_mowy": ("systemowe", _wybor(*[t[0] for t in glosy.TEMPA]), "tempo mowy"),
    "domyslny_tryb": (0, _wybor(0, 60, 120), "domyślny tryb"),
    "ekran_startowy": (True, _logiczna, "ekran startowy"),
    "wizualna_klawiatura": (True, _logiczna, "wizualna klawiatura"),
    "motyw": ("systemowy", _wybor("systemowy", "jasny", "ciemny", "zolty"),
              "motyw kolorów"),
    "skala": (100, _wybor(100, 125, 150, 175, 200, 250, 300),
              "wielkość czcionki"),
    "cel_minut": (15, _wybor(*CELE_MINUT), "cel na dzień"),
    "typ_ucznia": ("dorosly", _wybor("dziecko", "dorosly", "zaawansowany"), "typ ucznia"),
    "reka": ("obie", _wybor("obie", "lewa", "prawa"), "sposób pisania"),
    "kurs_edukacyjny": ("auto", _wybor("auto", "palce", "dziecko", "dorosly", "zaawansowany", "kod", "lewa", "prawa"), "kurs"),
    "poziom_edukacyjny": ("brak", _wybor("brak", "podstawowy", "sredni", "zaawansowany"), "poziom"),
    "cel_tygodniowy": (75, _wybor(15, 30, 45, 60, 75, 90, 120, 150, 210, 300, 420), "cel tygodniowy"),
    "cel_miesieczny": (300, _wybor(60, 120, 180, 240, 300, 360, 480, 600, 840, 1200, 1800), "cel miesięczny"),
}

USZKODZONY = ("Plik ustawień jest uszkodzony, używam ustawień domyślnych.")
NIEDOSTEPNY = ("Nie mogę teraz odczytać pliku ustawień, bo blokuje go inny "
               "program. Niczego w nim nie zmieniam.")

_ostatnie = {}  # ścieżka: ustawienia z ostatniego udanego odczytu albo zapisu
_nieodczytane = set()  # tych plików nie wolno nadpisać do udanego odczytu


def domyslne():
    """Świeża kopia ustawień domyślnych."""
    return {klucz: pole[0] for klucz, pole in POLA.items()}


def waliduj(dane):
    """Zwraca (ustawienia, problemy).

    ustawienia mają wszystkie klucze z POLA z poprawnymi wartościami oraz
    nieznane klucze z dane. problemy to lista zdań po polsku.
    """
    wynik = domyslne()
    if not isinstance(dane, dict):
        return wynik, [USZKODZONY]
    problemy = []
    for klucz, wartosc in dane.items():
        if klucz not in POLA:
            wynik[klucz] = wartosc
            continue
        try:
            wynik[klucz] = POLA[klucz][1](wartosc)
        except (ValueError, TypeError, OverflowError):
            problemy.append(
                "Zła wartość w ustawieniu: {}. Przywracam domyślną.".format(
                    POLA[klucz][2]))
    return wynik, problemy


def cel_minut(dane):
    """Dzienny cel w minutach; brak albo zła wartość daje 15."""
    return waliduj(dane)[0]["cel_minut"]


def wczytaj(sciezka):
    """Zwraca (ustawienia, problemy). Brak pliku to nie problem.

    Czyta też pliki z BOM, które zapisuje Notatnik w Windows. Gdy pliku nie
    da się teraz odczytać, zwraca ustawienia, które ostatnio w nim były,
    a zapisz() odmawia, dopóki odczyt się nie uda.
    """
    sciezka = Path(sciezka)
    try:
        dane = json.loads(odczyt.tekst(sciezka))
    except FileNotFoundError:
        wynik = domyslne(), []
    except OSError:
        _nieodczytane.add(sciezka)
        return dict(_ostatnie.get(sciezka) or domyslne()), [NIEDOSTEPNY]
    except (ValueError, RecursionError):
        wynik = domyslne(), [USZKODZONY]
    else:
        wynik = waliduj(dane)
    _nieodczytane.discard(sciezka)
    _ostatnie[sciezka] = dict(wynik[0])
    return wynik


def zapisz(ustawienia, sciezka):
    """Zapisuje sprawdzone ustawienia. Zwraca True/False, nigdy nie rzuca.

    Najpierw plik tymczasowy, potem podmiana, więc przerwany zapis nie
    zostawia połowy pliku.
    """
    sciezka = Path(sciezka)
    if sciezka in _nieodczytane:
        return False  # nie wiemy, co jest w pliku, więc zapis by to skasował
    try:
        poprawne, _ = waliduj(ustawienia)
        tresc = json.dumps(poprawne, ensure_ascii=False, indent=2)
        import logika  # lokalny import: logika importuje ustawienia (cykl)
        if not logika.zapis_atomicski(sciezka, tresc):
            return False
    except (OSError, TypeError, ValueError, RecursionError):
        return False
    _ostatnie[sciezka] = poprawne
    return True


def zmien(sciezka, **zmiany):
    """Wczytuje, zmienia podane klucze i zapisuje.

    Zwraca (ustawienia po zmianie, problemy). Złe zmiany są odrzucane
    i zostaje poprzednia wartość. Jeśli plik był uszkodzony, jego kopia
    zostaje obok z końcówką ".uszkodzony".
    """
    sciezka = Path(sciezka)
    obecne, problemy = wczytaj(sciezka)
    if USZKODZONY in problemy:
        try:
            sciezka.with_name(sciezka.name + ".uszkodzony").write_bytes(
                sciezka.read_bytes())
        except OSError:
            pass
    for klucz, wartosc in zmiany.items():
        if klucz in POLA:
            try:
                wartosc = POLA[klucz][1](wartosc)
            except (ValueError, TypeError, OverflowError):
                problemy.append("Nie zmieniam ustawienia: {}.".format(
                    POLA[klucz][2]))
                continue
        obecne[klucz] = wartosc
    if not zapisz(obecne, sciezka):
        problemy.append("Nie udało się zapisać ustawień.")
    return obecne, problemy


def opis(ustawienia):
    """Stan ustawień do przeczytania, po zdaniu w linii."""
    u, _ = waliduj(ustawienia)

    def tak(wartosc):
        return "włączone" if wartosc else "wyłączone"

    oglaszanie = {"bledy": "tylko błędy", "znaki": "każdy znak",
                  "nic": "nic"}
    tryb = ("zwykły" if not u["domyslny_tryb"]
            else "na czas {} sekund".format(u["domyslny_tryb"]))
    return "\n".join([
        "Dźwięki: {}.".format(tak(u["dzwieki"])),
        "Dźwięk przy każdym znaku: {}.".format(tak(u["dzwieki_kazdy_znak"])),
        "Mówienie komunikatów: {}.".format(tak(u["mowa"])),
        "Ogłaszanie: {}.".format(oglaszanie[u["oglaszanie"]]),
        "Ignorowanie wielkości liter: {}.".format(tak(u["ignoruj_wielkosc"])),
        "Domyślny tryb: {}.".format(tryb),
        "Wielkość czcionki: {} procent.".format(u["skala"]),
        "Cel na dzień: {} minut.".format(u["cel_minut"]),
    ])
