"""Podpowiedzi o Caps Lock i układzie klawiatury (stan_klawiatury.py)."""

import pytest

import stan_klawiatury as sk

# conftest.py podmienia te funkcje na czas testów, a tu potrzebne są prawdziwe.
PRAWDZIWE = sk.caps_lock, sk.uklad_polski


@pytest.fixture
def ustaw(monkeypatch):
    def zrob(caps=False, polski=True):
        monkeypatch.setattr(sk, "caps_lock", lambda: caps)
        monkeypatch.setattr(sk, "uklad_polski", lambda: polski)
    return zrob


@pytest.mark.parametrize("oczekiwany, wpisany", [
    ("a", "A"), ("A", "a"), ("ż", "Ż")])
def test_odwrotna_wielkosc_przy_caps_lock(ustaw, oczekiwany, wpisany):
    ustaw(caps=True)
    assert sk.rada(oczekiwany, wpisany) == sk.CAPS
    ustaw(caps=False)  # to pomyłka z Shiftem, Caps Lock jest niewinny
    assert sk.rada(oczekiwany, wpisany) == ""


@pytest.mark.parametrize("oczekiwany, wpisany", [
    ("a", "s"), ("a", "S"), (";", ":"), ("1", "2"), (" ", "a")])
def test_zwykla_pomylka_bez_rady(ustaw, oczekiwany, wpisany):
    ustaw(caps=True, polski=False)
    assert sk.rada(oczekiwany, wpisany) == ""


@pytest.mark.parametrize("oczekiwany, wpisany", [
    ("ą", "a"), ("Ż", "Z"), ("ó", "0"), ("y", "z"), ("Z", "Y")])
def test_zly_uklad(ustaw, oczekiwany, wpisany):
    ustaw(polski=False)
    assert sk.rada(oczekiwany, wpisany) == sk.UKLAD
    ustaw(polski=True)
    assert sk.rada(oczekiwany, wpisany) == ""


def test_rada_na_start_tylko_przy_polskich_literach(ustaw):
    ustaw(polski=False)
    assert sk.rada_na_start("mąka i ser") == sk.UKLAD
    assert sk.rada_na_start("fff jjj") == ""
    ustaw(polski=True)
    assert sk.rada_na_start("mąka i ser") == ""


@pytest.mark.parametrize("kod, polski", [
    (0x0641, True), (-0x10000 + 0x0641, True), (0x00BA, False), (-1, False)])
def test_rozpoznanie_ukladu(monkeypatch, kod, polski):
    class Klawiatura:
        @staticmethod
        def VkKeyScanW(znak):
            return kod
    monkeypatch.setattr(sk.ctypes.windll, "user32", Klawiatura)
    assert PRAWDZIWE[1]() is polski


def test_prawdziwe_funkcje_daja_tak_albo_nie(monkeypatch):
    assert isinstance(PRAWDZIWE[1](), bool)
    monkeypatch.setattr(sk.wx, "GetKeyState", lambda klawisz: True)
    assert PRAWDZIWE[0]() is True
