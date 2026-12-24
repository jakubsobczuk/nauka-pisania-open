# -*- coding: utf-8 -*-
"""Przecinki: zasady interpunkcyjne w formie czytelnej dla NVDA.

Każda zasada to krotka (nazwa, treść, przykład). Treść mówi krótko,
kiedy stawia się przecinek; przykład jest pełnym zdaniem do
przepisania w dyktandzie. Nazwy zmiennych i funkcji są w ASCII,
żeby nie mieszać form Unicode litery "ó".
"""

ZASADY = [
    ("Wyliczenie",
     "Przecinek stawiamy między elementami wyliczenia w zdaniu.",
     "Kupiłem chleb, masło i jajka."),
    ("Przed spójnikiem ale",
     "Przecinek przed 'ale' stawiamy zawsze.",
     "Jest zimno, ale świeci słońce."),
    ("Przed spójnikiem i",
     "Przed 'i' zwykle nie stawiamy przecinka.",
     "Ala ma kota, psa i chomika."),
    ("Zdanie podrzędne",
     "Przecinek oddziela zdanie podrzędne od reszty zdania.",
     "Wiem, że napiszesz to dobrze."),
    ("Wołacz",
     "Przecinek przed słowem zwroconym do kogoś (wołaczem).",
     "Jasiu, pisz powoli."),
    ("Imiesłów",
     "Przecinek oddziela człon z imiesłowem od reszty zdania.",
     "Umywając ręce, nie brudź blatu."),
    ("Pytanie podrzędne",
     "Przecinek oddziela zdanie podrzędne zależne od reszty.",
     "Nie wiem, czy zdążysz."),
]


def zasady():
    """Wszystkie krotki (nazwa, treść, przykład), bez zmian."""
    return list(ZASADY)


def tresc(nazwa):
    """Treść zasady o danej nazwie; None, gdy nie ma takiej zasady."""
    for n, t, _ in ZASADY:
        if n == nazwa:
            return t
    return None


def nazwy_zasad():
    """Posortowana lista nazw zasad, do list i menu."""
    return sorted(n for n, _, _ in ZASADY)