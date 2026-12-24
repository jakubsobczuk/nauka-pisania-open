"""K15: program po roku ćwiczeń (5000 wyników) nadal odpowiada od razu."""

import random
import time
from datetime import datetime, timedelta

import pytest

import cwiczenia_adaptacyjne
import lekcje
import osiagniecia
import plan_nauki
import raport_okno

ILE = 5000
LIMIT_SEKUND = 2.0
DZIS = datetime(2026, 12, 22, 12, 0)


def historia_z_roku(ile=ILE, ziarno=1):
    """Różne lekcje, tryby i daty, także gra "Znajdź klawisz" i błędy."""
    los = random.Random(ziarno)
    wpisy = []
    for numer in range(ile):
        nazwa, tekst = lekcje.LEKCJE[los.randrange(len(lekcje.LEKCJE))]
        tryb = los.choice(("", "", "", "czas", "dyktando", "trening",
                           "klawiatura"))
        kiedy = DZIS - timedelta(days=365) + timedelta(
            seconds=numer * 365 * 86400 // ile)
        bledy = {z: los.randint(1, 3) for z in los.sample(
            sorted(set(tekst) - {" "}), k=min(2, len(set(tekst) - {" "})))}
        wpisy.append({
            "data": kiedy.isoformat(timespec="seconds"),
            "lekcja": nazwa, "tryb": tryb,
            "celnosc": los.randint(70, 100),
            "znaki_na_minute": los.randint(20, 250),
            "znaki": len(tekst), "bledy": sum(bledy.values()),
            "bledy_znaki": bledy, "czas_s": los.randint(10, 300),
        })
    return wpisy


@pytest.fixture(scope="module")
def historia():
    return historia_z_roku()


def test_wszystko_po_roku_w_dwie_sekundy(historia):
    kroki = (
        ("raport", lambda: raport_okno.tekst_raportu(historia)),
        ("plan", lambda: plan_nauki.plan(historia, lekcje.LEKCJE,
                                         DZIS.date())),
        ("postęp", lambda: plan_nauki.opis_postepu(historia, lekcje.LEKCJE,
                                                   DZIS.date())),
        ("osiągnięcia", lambda: osiagniecia.opis(historia)),
        ("trudności", lambda: cwiczenia_adaptacyjne.trudnosci(
            historia, dict(lekcje.LEKCJE))),
    )
    czasy = {}
    for nazwa, krok in kroki:
        start = time.perf_counter()
        assert krok()
        czasy[nazwa] = time.perf_counter() - start
    print(", ".join("{} {:.2f} s".format(n, c) for n, c in czasy.items()))
    assert sum(czasy.values()) < LIMIT_SEKUND, czasy
