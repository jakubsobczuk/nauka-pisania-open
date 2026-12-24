"""Wspólne dla wszystkich testów: wyjątek w obsłudze zdarzenia wx to błąd testu.

wx tylko wypisuje taki wyjątek i idzie dalej, więc test był zielony, a program
u użytkownika milczał. Tu trafia do sys.excepthook i zatrzymuje test.
"""

import os
import sys
import traceback

import pytest


@pytest.fixture(autouse=True)
def wyjatki_w_zdarzeniach(monkeypatch):
    zebrane = []
    monkeypatch.setattr(sys, "excepthook", lambda typ, blad, slad:
                        zebrane.append("".join(
                            traceback.format_exception(typ, blad, slad))))
    yield
    if zebrane:
        pytest.fail("Wyjątek w obsłudze zdarzenia:\n" + zebrane[0],
                    pytrace=False)


@pytest.fixture(autouse=True)
def zwykla_klawiatura(monkeypatch):
    """Wynik testów nie zależy od Caps Lock i układu na tym komputerze."""
    try:
        import stan_klawiatury
    except ImportError:
        return
    monkeypatch.setattr(stan_klawiatury, "caps_lock", lambda: False)
    monkeypatch.setattr(stan_klawiatury, "uklad_polski", lambda: True)


@pytest.fixture(autouse=True)
def mowa_testowa(monkeypatch, request):
    """Testy nie odtwarzają mowy ani nie korzystają z lokalnego NVDA."""
    import mowa
    class Cicha:
        def output(self, tekst, interrupt=False):
            pass
        def braille(self, tekst):
            pass
    # Explicit UI speech mocks are installed in the tests that require them.
    if not any(n in request.node.fspath.basename for n in ("test_publiczna", "test_bez_mowy", "test_brajl", "test_konstruktor")):
        monkeypatch.setattr(mowa, "_domyslna_fabryka", Cicha)
