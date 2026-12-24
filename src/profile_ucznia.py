"""Lokalne profile. Stare dane pozostają w głównym katalogu, bez migracji."""

import json
import re
import uuid
from pathlib import Path

import logika

PLIK = "profile_uczniow.json"
DOMYSLNY = "domyslny"
NAZWA_DOMYSLNA = "Mój profil"
LIMIT = 100


class BladProfilu(ValueError):
    pass


def _nazwa(nazwa):
    if not isinstance(nazwa, str):
        raise BladProfilu("Wpisz nazwę profilu.")
    nazwa = " ".join(nazwa.split())
    if not 1 <= len(nazwa) <= 60 or any(ord(z) < 32 for z in nazwa):
        raise BladProfilu("Nazwa profilu musi mieć od 1 do 60 znaków.")
    return nazwa


class Profile:
    def __init__(self, baza):
        self.baza = Path(baza)
        self.plik = self.baza / PLIK
        self.aktywny = DOMYSLNY
        self.nazwy = {DOMYSLNY: NAZWA_DOMYSLNA}
        self.blad = None
        try:
            dane = json.loads(self.plik.read_text(encoding="utf-8-sig"))
            if not isinstance(dane, dict) or dane.get("wersja") != 1:
                raise BladProfilu("Nieznany format profili.")
            nazwy = dane["profile"]
            if (not isinstance(nazwy, dict) or not 1 <= len(nazwy) <= LIMIT
                    or DOMYSLNY not in nazwy
                    or dane["aktywny"] not in nazwy):
                raise BladProfilu("Niepoprawna lista profili.")
            poprawne = {}
            for ident, nazwa in nazwy.items():
                if ident != DOMYSLNY and not re.fullmatch(r"[a-f0-9]{32}", ident):
                    raise BladProfilu("Niepoprawny identyfikator profilu.")
                poprawne[ident] = _nazwa(nazwa)
            if len({n.casefold() for n in poprawne.values()}) != len(poprawne):
                raise BladProfilu("Powtórzone nazwy profili.")
            self.nazwy = poprawne
            self.aktywny = dane["aktywny"]
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError, KeyError, RecursionError):
            self.blad = ("Nie można odczytać listy profili. Używam profilu "
                         "domyślnego; nie nadpisuję uszkodzonej listy.")

    def katalog(self, ident=None):
        ident = self.aktywny if ident is None else ident
        if ident not in self.nazwy:
            raise BladProfilu("Nie ma takiego profilu.")
        if ident == DOMYSLNY:
            return self.baza
        katalog = self.baza / "profile" / ident
        # Identyfikator nie pochodzi od nazwy. Nie wychodzimy poza bazę,
        # nawet jeżeli ktoś utworzył dowiązanie w katalogu danych.
        if not katalog.resolve().is_relative_to(self.baza.resolve()):
            raise BladProfilu("Katalog profilu jest poza katalogiem danych.")
        return katalog

    def _zapisz(self, nazwy, aktywny):
        if self.blad:
            raise BladProfilu(self.blad)
        dane = {"wersja": 1, "profile": nazwy, "aktywny": aktywny}
        if not logika.zapis_atomicski(self.plik, json.dumps(
                dane, ensure_ascii=False, indent=2)):
            raise BladProfilu("Nie udało się zapisać listy profili.")
        self.nazwy, self.aktywny = nazwy, aktywny

    def dodaj(self, nazwa):
        nazwa = _nazwa(nazwa)
        if len(self.nazwy) >= LIMIT:
            raise BladProfilu("Osiągnięto limit profili.")
        if nazwa.casefold() in {n.casefold() for n in self.nazwy.values()}:
            raise BladProfilu("Taki profil już istnieje.")
        ident = uuid.uuid4().hex
        self._zapisz(dict(self.nazwy, **{ident: nazwa}), self.aktywny)
        return ident

    def wybierz(self, ident):
        self.katalog(ident)
        self._zapisz(dict(self.nazwy), ident)
