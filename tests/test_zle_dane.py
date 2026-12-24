"""Test Z2: pliki danych potrafią być uszkodzone, a program i tak wstaje.

Przypadki z `fuzz_uszkodzone.py` Claude'a: pusty plik, same zera, urwany
JSON, losowe śmieci, BOM ze śmieciami, złe UTF-8, tablica zamiast obiektu,
liczba, null, 5000 nawiasów, pół linii JSONL, 2 MB „x”. Każdy przypadek
działa w osobnym, świeżym katalogu danych: `naprawa_danych.sprawdz()` nie
może rzucić wyjątkiem, `logika.wczytaj_ustawienia()` też nie, a plik albo
znika wraz z kopią, albo zostaje along z rozszerzeniem `.uszkodzony`.
"""
import os
import tempfile
from pathlib import Path

import pytest

import logika
import naprawa_danych as nd

PLIKI = ["ustawienia.json", "wyniki.json", "postepy.jsonl", "wyniki.jsonl"]

USZKODZENIA = {
    "pusty": b"",
    "zera": b"\x00" * 64,
    "urwany_json": b'{"motyw": "cie',
    "smieci": os.urandom(50),
    "bom_i_smieci": b"\xef\xbb\xbf\xff\xfe\x00",
    "zly_utf8": b'{"motyw": "\xff\xfe"}',
    "tablica_zamiast_obiektu": b"[1, 2, 3]",
    "liczba": b"42",
    "null": b"null",
    "zagniezdzenie": b"[" * 5000,
    "pol_linii_jsonl": b'{"lekcja": "A", "celnosc": 9\n{"lekcja": "B"}\n',
    "wielki_plik": b"x" * 2_000_000,
}


def _jeden(plik, opis, dane):
    """Jeden przypadek w osobnym katalogu; zwraca (blad, nazwy_plikow)."""
    with tempfile.TemporaryDirectory() as t:
        katalog = Path(t)
        logika.ustaw_katalog_danych(katalog)
        try:
            (katalog / plik).write_bytes(dane)
            nd.sprawdz()
            logika.wczytaj_ustawienia()
            return None, sorted(p.name for p in katalog.iterdir())
        finally:
            logika.ustaw_katalog_danych(None)


@pytest.mark.parametrize("plik", PLIKI)
@pytest.mark.parametrize("opis,dane", list(USZKODZENIA.items()))
def test_uszkodzony_plik_nie_rzuca_i_nie_znika_bez_sladu(plik, opis, dane):
    blad, zostalo = _jeden(plik, opis, dane)
    assert blad is None, "naprawa/wczytanie rzuciło wyjątkiem: {}".format(blad)
    # Uszkodzony plik albo zniknął, albo został z oznaczeniem .uszkodzony.
    assert plik in zostalo or any(
        n.startswith(plik) for n in zostalo
    ), "plik {} ({}) zniknął bez śladu: {}".format(plik, opis, zostalo)
