"""B=K51: twardy koniec w trakcie zapisu i symulowany brak miejsca na dysku.

Symulacja: monkeypatch os.replace/os.fsync/open rzuca OSError (twardy
brak miejsca, odmowa dostępu) i sprawdzamy, że program dalej wstaje z
komunikatem, a nie milknie. TerminateProcess w trakcie pisania jest
niemożliwe do odtworzenia bez prawdziwego procesu, więc testy udają
skutek: plik pozostaje stary albo znika, a naprawa_danych.sprawdz
ratuje resztę.
"""

import json
import os
from pathlib import Path

import pytest

import logika
import naprawa_danych
import ustawienia


def _ustaw_dane(tmp_path, monkeypatch):
    monkeypatch.setenv("NAUKA_PISANIA_KATALOG", str(tmp_path))
    logika.ustaw_katalog_danych(tmp_path)


def test_zapis_atomicski_brak_miejsca(tmp_path, monkeypatch):
    """OSError z fsync/open: zapis nie wywala, zwraca False, plik główny całości."""
    sciezka = tmp_path / "ustawienia.json"
    sciezka.write_text('{"a": 1}', encoding="utf-8")

    def zly_fsync(fd):
        raise OSError("brak miejsca")

    monkeypatch.setattr(os, "fsync", zly_fsync)
    assert logika.zapis_atomicski(sciezka, '{"a": 2}') is False
    # Stary plik nietknięty, .tmp posprzątany.
    assert sciezka.read_text(encoding="utf-8") == '{"a": 1}'
    assert not sciezka.with_name(sciezka.name + ".tmp").exists()


def test_zapis_atomicski_os_replace_rzuca(tmp_path, monkeypatch):
    """OSError z os.replace (odmowa dostępu): False, plik główny stary."""
    sciezka = tmp_path / "ustawienia.json"
    sciezka.write_text('{"a": 1}', encoding="utf-8")

    def zly_replace(a, b):
        raise OSError("odmowa dostępu")

    monkeypatch.setattr(os, "replace", zly_replace)
    assert logika.zapis_atomicski(sciezka, '{"a": 2}') is False
    assert sciezka.read_text(encoding="utf-8") == '{"a": 1}'


def test_uszkodzone_ustawienia_wstaja_z_domyslnymi(tmp_path, monkeypatch):
    """Ucięty JSON ustawień: naprawa ratuje i program mówi jednym zdaniem."""
    _ustaw_dane(tmp_path, monkeypatch)
    sciezka = logika.sciezka_ustawien()
    sciezka.write_text('{"klucz": "warto', encoding="utf-8")
    uwagi = naprawa_danych.sprawdz()
    assert uwagi, "program powinien powiedzieć, że był uszkodzony"
    komunikat = " ".join(uwagi)
    assert "uszkodzony" in komunikat.lower()
    assert "None" not in komunikat
    # Stary plik zachowano jako kopię, a program dalej wstaje na
    # wartościach domyślnych (wczytaj zwraca je razem z komunikatem).
    kopia = sciezka.with_name(sciezka.name + naprawa_danych.KOPIA)
    assert kopia.exists()
    assert kopia.read_text(encoding="utf-8") == '{"klucz": "warto'
    domyslne, problemy = ustawienia.wczytaj(sciezka)
    assert ustawienia.USZKODZONY in problemy
    assert domyslne == ustawienia.domyslne()


def test_uszkodzone_rekordy_odzysk_z_historii(tmp_path, monkeypatch):
    """Ucięty plik rekordów: rekordy wracają z historii, komunikat jest."""
    _ustaw_dane(tmp_path, monkeypatch)
    sciezka_wynikow = logika.sciezka_wynikow()
    logika._dopisz_jsonl(logika.sciezka_historii(),
                          {"lekcja": "Ala ma kota", "celnosc": 90.0,
                           "znaki_na_minute": 500.0, "tryb": "lekcja"})
    sciezka_wynikow.write_text('{"Ala', encoding="utf-8")
    uwagi = naprawa_danych.sprawdz(["Ala ma kota"])
    komunikat = " ".join(uwagi).lower()
    assert "rekord" in komunikat
    rekordy = logika.wczytaj_wyniki()
    assert rekordy.get("Ala ma kota") == (90.0, 500.0)


def test_puste_pliki_nie_wybychaja(tmp_path, monkeypatch):
    """Puste pliki ustawień/postępów: brak wyjątku, program mówi i startuje."""
    _ustaw_dane(tmp_path, monkeypatch)
    logika.sciezka_ustawien().write_text("", encoding="utf-8")
    logika.sciezka_postepow().write_text("", encoding="utf-8")
    logika.sciezka_wynikow().write_text("", encoding="utf-8")
    uwagi = naprawa_danych.sprawdz()  # nie może rzucić
    komunikat = " ".join(uwagi)
    assert "None" not in komunikat
    # Program mówi, że pliki są uszkodzone, i wstaje na domyślnych.
    _, problemy = ustawienia.wczytaj(logika.sciezka_ustawien())
    assert ustawienia.USZKODZONY in problemy
    assert logika.wczytaj_wyniki() == {}


def test_zapis_kopii_blokowany_mowi(tmp_path, monkeypatch):
    """Kopia postępów na zablokowanym dysku: False + komunikat, nie wyjątek."""
    import kopia_postepow
    _ustaw_dane(tmp_path, monkeypatch)
    logika._dopisz_jsonl(logika.sciezka_historii(),
                          {"lekcja": "x", "celnosc": 50.0,
                           "znaki_na_minute": 100.0})
    zly = tmp_path / "zablokowany.zip"

    def zly_replace(a, b):
        raise OSError("brak miejsca")

    monkeypatch.setattr(os, "replace", zly_replace)
    udalo, komunikat = kopia_postepow.zapisz(tmp_path, zly)
    assert udalo is False
    assert komunikat and "None" not in komunikat


_SKRYPT_PISZACY = """
import sys
projekt, katalog = sys.argv[1], sys.argv[2]
sys.path.insert(0, projekt)
import logika
logika.ustaw_katalog_danych(katalog)
wpis = {"lekcja": "Ala ma kota", "celnosc": 90.0,
        "znaki_na_minute": 500.0, "tryb": "lekcja"}
while True:
    logika.dodaj_rekord_historii(wpis)
"""


@pytest.mark.parametrize("cykl", range(5))
def test_terminate_process_w_trakcie_zapisu(tmp_path, cykl):
    """Z7: prawdziwy podproces zabity TerminateProcessem w trakcie zapisu.

    Program po takim twardym końcu musi wstać: naprawa niczego nie
    wywraca, złe linie historii są pomijane, a kolejno dopisywana
    linia naprawia urwany koniec pliku.
    """
    import subprocess
    import sys
    import time

    projekt = Path(__file__).resolve().parents[1] / "src"
    skrypt = tmp_path / "pisze.py"
    skrypt.write_text(_SKRYPT_PISZACY, encoding="utf-8")
    proc = subprocess.Popen(
        [sys.executable, str(skrypt), str(projekt), str(tmp_path)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    sciezka = tmp_path / "wyniki.jsonl"
    koniec = time.monotonic() + 10
    while time.monotonic() < koniec:
        try:
            if sciezka.exists() and sciezka.stat().st_size > 4096:
                break
        except OSError:
            pass
        time.sleep(0.005)
    proc.terminate()  # TerminateProcess
    proc.wait(timeout=15)

    # Program wstaje z danych po twardym końcu: nic nie wywraca się,
    # komunikaty są zdaniami bez "None".
    logika.ustaw_katalog_danych(tmp_path)
    try:
        uwagi = naprawa_danych.sprawdz()
        assert isinstance(uwagi, list)
        for zdanie in uwagi:
            assert isinstance(zdanie, str) and zdanie
            assert "None" not in zdanie
        historia = logika.wczytaj_historie()
        assert isinstance(historia, list)
        # Kolejny zapis domyka urwaną linię i działa dalej.
        assert logika.dodaj_rekord_historii(
            {"lekcja": "po śmiertelnym końcu", "celnosc": 1.0,
             "znaki_na_minute": 1.0, "tryb": "lekcja"}) is True
        assert logika.wczytaj_historie()
    finally:
        logika.ustaw_katalog_danych(None)