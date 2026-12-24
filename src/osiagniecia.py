"""Osiągnięcia: co już zdobyte i jaki jest następny cel.

Liczone za każdym razem z historii wyników, więc niczego dodatkowo nie
trzeba zapisywać. Czysta logika bez wxPython.
"""

from datetime import timedelta

import statystyki as zestawienia

TEMPO_OD_CELNOSCI = 95  # szybkie, ale niedokładne pisanie się nie liczy
NAJKROTSZE = 20  # znaków; kilka znaków w trybie na czas to nie wynik


def _ile(liczba, jeden, kilka, wiele):
    return "{} {}".format(liczba, zestawienia.odmien(liczba, jeden, kilka,
                                                     wiele))


def najdluzsza_seria(historia):
    """Najdłuższy kiedykolwiek ciąg dni z ćwiczeniami."""
    dni = sorted({w["data"].date()
                  for w in zestawienia.poprawne_wpisy(historia, z_gra=True)
                  if w["data"]})
    najdluzsza = biezaca = 0
    poprzedni = None
    for dzien in dni:
        dalej = poprzedni is not None and dzien - poprzedni == timedelta(days=1)
        biezaca = biezaca + 1 if dalej else 1
        najdluzsza = max(najdluzsza, biezaca)
        poprzedni = dzien
    return najdluzsza


def _kategorie(historia):
    """Trójki (obecna wartość, progi, funkcje opisu progu i postępu)."""
    historia = zestawienia.migawka(historia)
    wpisy = zestawienia.poprawne_wpisy(historia)
    wszystkie = zestawienia.poprawne_wpisy(historia, z_gra=True)
    tempo = max((w["predkosc"] for w in wpisy
                 if w["celnosc"] >= TEMPO_OD_CELNOSCI
                 and (not w["znaki"] or w["znaki"] >= NAJKROTSZE)), default=0)
    bez_bledu = sum(1 for w in wpisy
                    if w["celnosc"] == 100 and not w["bledy"]
                    and w["znaki"] >= NAJKROTSZE)
    godziny = sum(w["czas_s"] for w in wszystkie) / 3600
    return (
        (len(wpisy), (1, 10, 50, 200, 1000),
         lambda p: _ile(p, "ukończone ćwiczenie", "ukończone ćwiczenia",
                        "ukończonych ćwiczeń"),
         lambda v: "masz {}".format(v)),
        (bez_bledu, (1, 10, 50),
         lambda p: _ile(p, "ćwiczenie bez błędu", "ćwiczenia bez błędu",
                        "ćwiczeń bez błędu"),
         lambda v: "masz {}".format(v)),
        (tempo, (50, 100, 150, 200, 300),
         lambda p: "Tempo {} na minutę".format(
             _ile(p, "znak", "znaki", "znaków")),
         lambda v: "Twój najlepszy wynik: {}".format(int(v))),
        (najdluzsza_seria(historia), (3, 7, 30, 100),
         lambda p: _ile(p, "dzień z rzędu", "dni z rzędu", "dni z rzędu"),
         lambda v: "najdłuższa seria: {}".format(v)),
        (godziny, (1, 5, 20, 100),
         lambda p: _ile(p, "godzina ćwiczeń", "godziny ćwiczeń",
                        "godzin ćwiczeń"),
         lambda v: "masz {}".format(zestawienia.czas_po_polsku(v * 3600))),
    )


def zdobyte_i_cele(historia):
    """Zwraca (zdobyte, następne cele) jako dwie listy napisów.

    Z każdej kategorii pokazuje najwyższy zdobyty próg i jeden następny.
    """
    zdobyte, cele = [], []
    for wartosc, progi, nazwa, postep in _kategorie(historia):
        osiagniete = [p for p in progi if wartosc >= p]
        dalsze = [p for p in progi if wartosc < p]
        if osiagniete:
            zdobyte.append(nazwa(osiagniete[-1]))
        if dalsze:
            cele.append("{} ({})".format(nazwa(dalsze[0]), postep(wartosc)))
    return zdobyte, cele


def opis(historia):
    """Tekst do raportu: po jednej pozycji w linii."""
    zdobyte, cele = zdobyte_i_cele(historia)
    linie = ["Zdobyte:"] + zdobyte if zdobyte else ["Jeszcze nic, ale blisko."]
    if cele:
        linie += ["Następne cele:"] + cele
    return "\n".join(linie)
