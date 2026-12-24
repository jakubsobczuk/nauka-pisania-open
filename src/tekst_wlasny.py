"""Przygotowuje wklejony tekst tak, żeby dało się go przepisać z klawiatury.

Tekst ze strony albo z Worda ma znaki, których nie ma na polskiej
klawiaturze: „cudzysłowy”, pauzy, wielokropek, twarde spacje, é, emoji.
Bez zamiany ćwiczenia nie dałoby się ukończyć.
"""
import string
import unicodedata

DOZWOLONE = set(string.ascii_letters + string.digits + string.punctuation
                + "ąćęłńóśźżĄĆĘŁŃÓŚŹŻ€")
ZAMIANY = {
    "„": '"', "”": '"', "“": '"', "«": '"', "»": '"',
    "‚": "'", "‘": "'", "’": "'", "´": "'",
    "–": "-", "—": "-", "‒": "-", "―": "-", "−": "-", "‐": "-", "‑": "-",
    "•": "-", "×": "x", "⁄": "/", "→": "->", "≠": "!=", "≤": "<=", "≥": ">=",
    "ß": "ss", "ø": "o", "Ø": "O", "đ": "d", "Đ": "D", "æ": "ae", "Æ": "AE",
    "œ": "oe", "Œ": "OE",
}


def _na_klawiature(znak):
    if znak in DOZWOLONE:
        return znak
    if znak in ZAMIANY:
        return ZAMIANY[znak]
    if znak.isspace():
        return " "
    if unicodedata.category(znak) in ("Cf", "Cc"):
        return ""  # znaki niewidoczne, np. miękki łącznik
    rozlozony = unicodedata.normalize("NFKD", znak)
    return "".join(ZAMIANY.get(z, z) for z in rozlozony
                   if z in DOZWOLONE or z in ZAMIANY) or " "


def oczysc(tekst):
    """Zwraca (tekst do ćwiczenia, czy zmieniono jakiś widoczny znak)."""
    zlozony = unicodedata.normalize("NFC", tekst)
    wynik = " ".join("".join(map(_na_klawiature, zlozony)).split())
    widoczne = "".join(z for z in zlozony if not z.isspace()
                       and unicodedata.category(z) not in ("Cf", "Cc"))
    return wynik, wynik.replace(" ", "") != widoczne
