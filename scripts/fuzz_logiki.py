"""Fuzzer czystej logiki: rzuca śmieciowe dane na funkcje bez GUI.

Użycie: python scripts/fuzz_logiki.py [liczba prób]
Każda funkcja dostaje losowe, złośliwe dane; jeśli któraś wywali
nieobsłużony wyjątek, to kandydat na błąd. Wynik: lista znalezisk.
"""

import math
import random
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import cwiczenia_adaptacyjne
import czytanie
import dyktando
import generator
import lekcje
import numeryczna
import plan_nauki
import statystyki
import teksty_dyktand
import tekst_wlasny
import wymowa

# Złośliwe "wartości" do podstawiania argumentów.
SCALARY = [
    None, 0, -1, 1, 0.0, -0.5, 1e308, -1e308, math.nan, math.inf, -math.inf,
    "", " ", "abc", "12", "12.5", "-3", "nan", "inf", "2026-12-22",
    "2026-13-45", "0000-00-00", "xxxx", "22.12.2026", "\u00a0", "\u202f",
    "1 234", "1,5", True, False, b"bytes", object(),
]


def _smietnik(rng, gleboka=2):
    """Losowy brud: scalary, słowniki, listy, mix."""
    if gleboka <= 0:
        return rng.choice(SCALARY)
    wybor = rng.randrange(6)
    if wybor == 0:
        return rng.choice(SCALARY)
    if wybor == 1:
        return [_smietnik(rng, gleboka - 1) for _ in range(rng.randrange(5))]
    if wybor == 2:
        return {rng.choice(SCALARY) if rng.randrange(4) == 0 else _klucz(rng):
                _smietnik(rng, gleboka - 1) for _ in range(rng.randrange(5))}
    if wybor == 3:
        return [_smietnik(rng, gleboka - 1) for _ in range(rng.randrange(8))]
    return rng.choice(SCALARY)


def _klucz(rng):
    return rng.choice(["data", "czas", "cele", "blad", "poprawne", "bledne",
                       "nazwa", "lekcja", "tekst", "znaki", "gra", "wklejone",
                       "", "Klucz", 1, None])


def _wpis(rng):
    """Jeden wpis historii jako słownik albo śmieć."""
    if rng.randrange(6) == 0:
        return rng.choice(SCALARY)
    wpis = {}
    for klucz in ("data", "czas", "cele", "blad", "poprawne", "bledne",
                  "nazwa", "lekcja", "tekst", "znaki", "gra", "wklejone",
                  "trudne", "srednio", "minuta"):
        if rng.randrange(3) == 0:
            wpis[rng.choice([_klucz(rng), klucz])] = _smietnik(rng)
        elif rng.randrange(2) == 0:
            wpis[klucz] = _smietnik(rng)
    return wpis


def _historia(rng, ile):
    return [_wpis(rng) for _ in range(ile)]


def _lekcje(rng):
    nazwy = ["Alfa", "Beta", "Gamma", "", "   ", "a", "A", None, 1, "dluga nazwa"]
    ile = rng.randrange(6)
    if rng.randrange(3) == 0:
        return [(rng.choice(nazwy), rng.choice(["", "ala ma kota", None, 5,
                                                "a" * rng.randrange(500)]))
                for _ in range(ile)]
    return [rng.choice(nazwy) for _ in range(ile)]


def _run(name, fn, args_gen):
    """Woła fn z losowymi argumentami; zwraca (opis błędu | None)."""
    try:
        fn(*args_gen())
        return None
    except Exception as exc:  # noqa: BLE001 - tu właśnie celowo łapiemy wszystko
        tb = traceback.format_exc().strip().splitlines()
        return f"{name}: {type(exc).__name__}: {exc}\n    {tb[-3]}"


def main():
    ile_prob = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    rng = random.Random(20261222)
    znaleziska = []
    próby = 0

    def fuzz(etykieta, fn, args_gen):
        nonlocal próby
        for _ in range(ile_prob):
            próby += 1
            blad = _run(etykieta, fn, args_gen)
            if blad:
                znaleziska.append(blad)
                if len(znaleziska) > 40:
                    return

    # statystyki
    fuzz("poprawne_wpisy", statystyki.poprawne_wpisy,
         lambda: (_historia(rng, rng.randrange(6)), rng.choice([True, False])))
    fuzz("poprawne_wpisy z_gra", statystyki.poprawne_wpisy,
         lambda: (_historia(rng, rng.randrange(6)), False, True))
    fuzz("podsumowanie", statystyki.podsumowanie, lambda: (_historia(rng, rng.randrange(8)),))
    fuzz("opis_podsumowania", statystyki.opis_podsumowania,
         lambda: (_historia(rng, rng.randrange(8)), rng.choice(SCALARY)))
    fuzz("opis_tygodnia", statystyki.opis_tygodnia,
         lambda: (_historia(rng, rng.randrange(8)), rng.choice(SCALARY)))
    fuzz("dni_z_rzedu", statystyki.dni_z_rzedu,
         lambda: (_historia(rng, rng.randrange(8)), rng.choice(SCALARY)))
    fuzz("trudne_znaki", statystyki.trudne_znaki,
         lambda: (_historia(rng, rng.randrange(6)), rng.randrange(8), rng.choice(SCALARY)))
    fuzz("opis_lekcji", statystyki.opis_lekcji,
         lambda: (_historia(rng, rng.randrange(6)), rng.choice(SCALARY)))
    fuzz("sekcje_raportu", statystyki.sekcje_raportu,
         lambda: (_historia(rng, rng.randrange(6)), rng.choice(SCALARY), rng.randrange(-2, 15)))
    fuzz("czas_po_polsku", statystyki.czas_po_polsku,
         lambda: (rng.choice(SCALARY),))
    fuzz("liczba", statystyki.liczba, lambda: (rng.choice(SCALARY),))
    fuzz("tempo", statystyki.tempo, lambda: (rng.choice(SCALARY),))
    fuzz("odmien", statystyki.odmien,
         lambda: (rng.choice(SCALARY),) * 4)
    fuzz("data_po_polsku", statystyki.data_po_polsku,
         lambda: (rng.choice(SCALARY), rng.choice([True, False])))
    fuzz("opis_trudnych_znakow", statystyki.opis_trudnych_znakow,
         lambda: (_smietnik(rng),))
    fuzz("opis_zestawu", statystyki.opis_zestawu, lambda: (_smietnik(rng),))
    fuzz("wykres_tekstowy", statystyki.wykres_tekstowy,
         lambda: (_smietnik(rng), _smietnik(rng), _smietnik(rng)))
    fuzz("wedlug_dni", statystyki.wedlug_dni, lambda: (_historia(rng, rng.randrange(6)),))
    fuzz("wedlug_lekcji", statystyki.wedlug_lekcji, lambda: (_historia(rng, rng.randrange(6)),))

    # plan_nauki
    fuzz("plan", plan_nauki.plan,
         lambda: (_historia(rng, rng.randrange(8)), _lekcje(rng), rng.choice(SCALARY)))
    fuzz("zaliczone", plan_nauki.zaliczone,
         lambda: (_historia(rng, rng.randrange(6)), _lekcje(rng)))
    fuzz("opis_postepu", plan_nauki.opis_postepu,
         lambda: (_historia(rng, rng.randrange(6)), _lekcje(rng), rng.choice(SCALARY), rng.randrange(-5, 60)))
    fuzz("sekundy_dzisiaj", plan_nauki.sekundy_dzisiaj,
         lambda: (_historia(rng, rng.randrange(6)), rng.choice(SCALARY)))

    # cwiczenia_adaptacyjne
    fuzz("trudnosci", cwiczenia_adaptacyjne.trudnosci,
         lambda: (_historia(rng, rng.randrange(6)), rng.choice([None, _smietnik(rng)]),
                  rng.choice([0.85, 0.0, -1.0, math.nan, 1.5, None])))
    fuzz("plan_cwiczen", cwiczenia_adaptacyjne.plan_cwiczen,
         lambda: (_smietnik(rng), rng.choice([None, 0, 5, -1]), rng.choice([3, 0, -1])))
    fuzz("opis_planu", cwiczenia_adaptacyjne.opis_planu, lambda: (_smietnik(rng),))
    fuzz("jak_wpisac", cwiczenia_adaptacyjne.jak_wpisac, lambda: (rng.choice(SCALARY),))
    fuzz("podobny_znak", cwiczenia_adaptacyjne.podobny_znak, lambda: (rng.choice(SCALARY),))

    # tekst_wlasny
    fuzz("oczysc", tekst_wlasny.oczysc, lambda: (rng.choice(SCALARY),))

    # dyktando
    fuzz("podziel_na_fragmenty", dyktando.podziel_na_fragmenty,
         lambda: (rng.choice(SCALARY), rng.choice([0, 1, 3, -2, None, "3"]),
                  rng.choice([0, 30, -5, None, "30"])))
    fuzz("porownaj", dyktando.porownaj,
         lambda: (rng.choice(SCALARY), rng.choice(SCALARY),
                  rng.choice([True, False]), rng.choice([True, False])))
    fuzz("bledy_znakow", dyktando.bledy_znakow,
         lambda: (rng.choice(SCALARY), rng.choice(SCALARY)))
    fuzz("opis_roznicy", dyktando.opis_roznicy,
         lambda: (rng.choice(SCALARY), rng.choice(SCALARY)))

    # teksty_dyktand
    fuzz("popraw_poziom", teksty_dyktand.popraw_poziom, lambda: (rng.choice(SCALARY),))
    fuzz("nazwa_wpisu", teksty_dyktand.nazwa_wpisu, lambda: (rng.choice(SCALARY),))
    fuzz("wybierz", teksty_dyktand.wybierz,
         lambda: (rng.choice(SCALARY), [_smietnik(rng) for _ in range(rng.randrange(3))],
                  rng.choice([None, 0, 5, "5"])))
    fuzz("dobierz_poziom", teksty_dyktand.dobierz_poziom,
         lambda: (_historia(rng, rng.randrange(6)),))

    # wymowa
    fuzz("nazwa_znaku", wymowa.nazwa_znaku, lambda: (rng.choice(SCALARY),))
    fuzz("opisz_tekst", wymowa.opisz_tekst, lambda: (rng.choice(SCALARY),))

    # generator
    fuzz("generuj_cwiczenie", generator.generuj_cwiczenie,
         lambda: (_smietnik(rng), [_smietnik(rng) for _ in range(rng.randrange(4))],
                  rng.choice([0, 10, 60, -1, None]), rng.choice([None, 0, 5])))

    # numeryczna
    fuzz("przyklady", numeryczna.przyklady,
         lambda: (rng.choice(SCALARY), None, rng.choice([0, 5, 10, -1])))
    fuzz("po_znakach", numeryczna.po_znakach, lambda: (rng.choice(SCALARY),))

    # lekcje
    fuzz("tekst_do_wpisania", lekcje.tekst_do_wpisania, lambda: (rng.choice(SCALARY),))

    # czytanie
    fuzz("zbitka", czytanie.zbitka, lambda: (rng.choice(SCALARY),))
    fuzz("do_sluchania", czytanie.do_sluchania, lambda: (rng.choice(SCALARY),))
    fuzz("kawalek", czytanie.kawalek, lambda: (rng.choice(SCALARY),))

    unikalne = {}
    for z in znaleziska:
        naglowek = z.splitlines()[0]
        unikalne[naglowek] = unikalne.get(naglowek, 0) + 1
    print(f"próby: {próby}, znaleziska: {len(znaleziska)}")
    for naglowek, ile in sorted(unikalne.items(), key=lambda p: -p[1]):
        print(f"{ile}x {naglowek}")
    return 1 if znaleziska else 0


if __name__ == "__main__":
    sys.exit(main())
