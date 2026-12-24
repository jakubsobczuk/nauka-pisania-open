"""Test Z1: atomowy zapis z fsync — save zwraca True, treść jest, brak .tmp.

Sprawdza trzy gwarancje `logika.zapis_atomicski` i `zapis_atomicski_bytes`:
1. Zwraca True przy poprawnych danych.
2. Plik docelowy ma pełną treść (nie pół).
3. Nie zostawia pliku .tmp po zapisie.
"""
from pathlib import Path

import logika


def test_zapis_atomicski_text(tmp_path):
    sciezka = tmp_path / "dane.json"
    tresc = '{"klucz": "wartość zaćma żółć"}'
    assert logika.zapis_atomicski(sciezka, tresc) is True
    assert sciezka.read_text(encoding="utf-8") == tresc
    assert not list(tmp_path.glob("*.tmp"))


def test_zapis_atomicski_bytes(tmp_path):
    sciezka = tmp_path / "dane.bin"
    dane = b"\x00\x01\x02\xff\xfe"
    assert logika.zapis_atomicski_bytes(sciezka, dane) is True
    assert sciezka.read_bytes() == dane
    assert not list(tmp_path.glob("*.tmp"))


def test_zapis_atomicski_bom(tmp_path):
    sciezka = tmp_path / "wyniki.csv"
    assert logika.zapis_atomicski(sciezka, "a;b\nc;d", kodowanie="utf-8-sig")
    assert sciezka.read_bytes().startswith(b"\xef\xbb\xbf")


def test_zapis_atomicski_nowy_katalog(tmp_path):
    """Tworzy brakujące katalogi rodziców."""
    sciezka = tmp_path / "pod" / "katalog" / "plik.txt"
    assert logika.zapis_atomicski(sciezka, "treść") is True
    assert sciezka.read_text(encoding="utf-8") == "treść"


def test_zapis_atomicski_zly_katalog_zwraca_false(tmp_path):
    """Nie może zapisać w złej lokalizacji — zwraca False, nie rzuca."""
    # Plik zamiast katalogu rodzica daje deterministyczny błąd na każdym systemie.
    rodzic = tmp_path / "plik"
    rodzic.write_text("x", encoding="utf-8")
    sciezka = rodzic / "pod" / "plik.txt"
    assert logika.zapis_atomicski(sciezka, "x") is False
