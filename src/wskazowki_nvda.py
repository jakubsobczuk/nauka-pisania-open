# -*- coding: utf-8 -*-
"""Skróty NVDA, które uczą pisania: co który klawisz robi i kiedy go używać.

Każdy skrót to krotka (skrót, opis). Opis mówi krótko, po co służy,
żeby dało się to powiedzieć NVDA i zapamiętać.
"""

SKROTY = [
    ("NVDA+spacja", "czytaca litera po literze; używany przy wstawaniu znaków."),
    ("NVDA+strzalka w lewo", "powtarza ostatnią literę lub znak."),
    ("NVDA+strzalka w prawo", "czyta dalej, do przodu."),
    ("NVDA+a", "czyta całą stronę od nowa; przydatne po zmianie okna."),
    ("przycisk NVDA+spacja", "włącza i wyłącza tryb wstęgowania (przewijanie literami)."),
    ("NVDA+B", "czyta od miejsca, gdzie jest tryb wstęgowania."),
    ("NVDA+strzalka w dół", "czyta od góry aktualnego okna."),
    ("Enter w polu edycji", "zatwierdza wpis; w tym programie zaczyna lekcję."),
    ("Esc", "zamyka okno dialogowe bez zapisywania zmian."),
    ("Tab", "przechodzi między polami; kolejność jest stała."),
]


def skroty():
    """Wszystkie pary (skrót, opis), bez zmian."""
    return list(SKROTY)


def opis(skrót):
    """Opis skrótu; None, jeśli skrótu nie ma na liście."""
    for s, o in SKROTY:
        if s == skrót:
            return o
    return None


def nazwy_skrotow():
    """Posortowana lista skrótów, do list i menu."""
    return sorted(s for s, _ in SKROTY)
