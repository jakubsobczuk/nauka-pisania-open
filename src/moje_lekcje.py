"""Własne lekcje użytkownika: sprawdzanie, zapis i usuwanie. Bez wx.

Plik moje_lekcje.txt ma ten sam format co folder lekcje: "nazwa|tekst",
jedna lekcja w linii, UTF-8. Leży w katalogu danych, a nie w folderze
lekcje, więc nie przesłania lekcji dołączonych do programu.
"""

import os
import tempfile
from pathlib import Path

import tekst_wlasny

NAZWA_PLIKU = "moje_lekcje.txt"
NAJDLUZSZA_NAZWA = 60
NAJDLUZSZY_TEKST = 2000


class BladPliku(Exception):
    """Plik z lekcjami istnieje, ale nie da się go odczytać."""


def _odczytaj(sciezka):
    """Treść pliku w UTF-8 albo w cp1250 (stary Notatnik)."""
    dane = Path(sciezka).read_bytes()
    try:
        return dane.decode("utf-8-sig")
    except UnicodeDecodeError as blad:
        # Plik urwany w środku polskiej litery: odczyt jako cp1250 zepsułby
        # wtedy wszystkie polskie znaki, więc pomijamy tylko urwany koniec.
        if (blad.reason == "unexpected end of data"
                and any(bajt > 127 for bajt in dane[:blad.start])):
            return dane[:blad.start].decode("utf-8-sig")
    return dane.decode("cp1250")


def wczytaj(sciezka):
    """Lista par (nazwa, tekst). Brak pliku daje pustą listę.

    Rzuca BladPliku, gdy pliku nie da się przeczytać, żeby zapis nie
    nadpisał lekcji, których program nie widzi.
    """
    try:
        tresc = _odczytaj(sciezka)
    except FileNotFoundError:
        return []
    except UnicodeDecodeError:
        raise BladPliku("Plik lekcji ma nieznane kodowanie.") from None
    except OSError as blad:
        raise BladPliku(str(blad)) from blad
    lekcje, nazwy = [], set()
    for linia in tresc.splitlines():
        nazwa, kreska, tekst = linia.strip().partition("|")
        nazwa, tekst = nazwa.strip(), tekst.strip()
        if kreska and nazwa and tekst and nazwa.casefold() not in nazwy:
            lekcje.append((nazwa, tekst))
            nazwy.add(nazwa.casefold())
    return lekcje


def _zapisz_plik(sciezka, lekcje):
    """Zapis atomowy (flush+fsync+replace): awaria nie zostawia połowy."""
    import logika
    dane = "".join("{}|{}\r\n".format(n, t) for n, t in lekcje)
    return logika.zapis_atomicski(Path(sciezka), dane)


def przygotuj(nazwa, tekst):
    """Zwraca (nazwa, tekst, czy zmieniono znaki w tekście).

    tekst_wlasny.oczysc zostawia tylko znaki, które są na klawiaturze.
    """
    nazwa = " ".join(nazwa.split())
    tekst, zmieniony = tekst_wlasny.oczysc(tekst)
    return nazwa, tekst, zmieniony


def blad(nazwa, tekst, zajete=()):
    """Komunikat o pierwszym błędzie albo None. Dane po przygotuj().

    zajete to nazwy lekcji, których nie wolno powtórzyć.
    """
    if not nazwa:
        return "Wpisz nazwę lekcji."
    if "|" in nazwa:
        return "Nazwa nie może mieć pionowej kreski."
    if len(nazwa) > NAJDLUZSZA_NAZWA:
        return "Nazwa jest za długa, najwyżej {} znaków.".format(
            NAJDLUZSZA_NAZWA)
    if nazwa.casefold() in {z.casefold() for z in zajete}:
        return "Nazwa zajęta: {}. Wybierz inną.".format(nazwa)
    if not tekst:
        return ("Wpisz tekst do przepisania. Musi mieć znaki, które są "
                "na klawiaturze.")
    if len(tekst) > NAJDLUZSZY_TEKST:
        return "Tekst za długi: {} znaków, najwyżej {}.".format(
            len(tekst), NAJDLUZSZY_TEKST)
    return None


def dodaj(sciezka, nazwa, tekst, zajete=(), zamiast=None):
    """Zapisuje lekcję. Zwraca (udalo_sie, komunikat, para albo None).

    zamiast to nazwa poprawianej lekcji; wtedy nowa wersja zajmuje jej
    miejsce na liście.
    """
    nazwa, tekst, zmieniony = przygotuj(nazwa, tekst)
    try:
        lekcje = wczytaj(sciezka)
    except BladPliku:
        return False, _nieczytelny(sciezka), None
    stare = zamiast.casefold() if zamiast else None
    inne = [n for n, _ in lekcje if n.casefold() != stare]
    komunikat = blad(nazwa, tekst, list(zajete) + inne)
    if komunikat:
        return False, komunikat, None
    para = (nazwa, tekst)
    for numer, (istniejaca, _) in enumerate(lekcje):
        if istniejaca.casefold() == stare:
            lekcje[numer] = para
            break
    else:
        lekcje.append(para)
    if not _zapisz_plik(sciezka, lekcje):
        return False, "Nie udało się zapisać pliku z lekcjami.", None
    komunikat = "Zapisano lekcję {}.".format(nazwa)
    if zmieniony:
        komunikat += " Część znaków zamieniłem na takie, które są na klawiaturze."
    return True, komunikat, para


def usun(sciezka, nazwa):
    """Usuwa lekcję. Zwraca (udalo_sie, komunikat)."""
    try:
        lekcje = wczytaj(sciezka)
    except BladPliku:
        return False, _nieczytelny(sciezka)
    zostaja = [p for p in lekcje if p[0].casefold() != nazwa.casefold()]
    if len(zostaja) == len(lekcje):
        return False, "Nie ma takiej lekcji."
    if not _zapisz_plik(sciezka, zostaja):
        return False, "Nie udało się zapisać pliku z lekcjami."
    return True, "Usunięto lekcję {}.".format(nazwa)


def _nieczytelny(sciezka):
    return ("Nie mogę odczytać pliku {}. Niczego nie zmieniam."
            .format(Path(sciezka).name))


def polacz(wbudowane, sciezka):
    """Lekcje programu, a po nich własne; numery lekcji programu bez zmian."""
    wynik = list(wbudowane)
    zajete = {n.casefold() for n, _ in wynik}
    try:
        moje = wczytaj(sciezka)
    except BladPliku:
        return wynik
    for nazwa, tekst in moje:
        if nazwa.casefold() not in zajete:
            wynik.append((nazwa, tekst))
    return wynik
