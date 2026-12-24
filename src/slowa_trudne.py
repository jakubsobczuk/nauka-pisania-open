"""Słowa trudne w polszczyźnie: para (słowo, krótka wskazówka).

Źródło wiedzy: ortografia, w której nawet dorośli robią błędy
(ó/ż/u, nie/wy, -ż-/-gs-). Wskazówka mówi regułą słowami,
żeby dało się to powiedzieć NVDA i zapamiętać.
"""

SLOWA = [
    ("furta", "furta się pisze przez U, bo od 'furta' (wiatr)."),
    ("gwar", "gwar: przez A, bo wymawiamy wyraźnie 'a'."),
    ("gwiazda", "gwiazda: piszemy 'gwi', nie 'kwi'."),
    ("przerazić", "przerazić: między 'r' i 'a' jest 'z', nie 'ż'."),
    ("zajączek", "zajączek: 'ą' na końcu pierwszej części, potem 'ę'."),
    ("miły", "miły: 'y' na końcu, nie 'i'."),
    ("piękny", "piękny: 'ę' z ogonkiem, nie 'e'."),
    ("serce", "serce: po 'r' idzie 'c', a nie 't'."),
    ("szkoła", "szkoła: 'sz' na początku, 'ó' w środku."),
    ("mrówka", "mrówka: 'ów' z ogonkiem, nie 'uw'."),
    ("krzak", "krzak: 'rz' w środku, wymowa jak 'ż'."),
    ("wróżka", "wróżka: 'ó' po 'w', nie 'u'."),
    ("twarz", "twarz: 'rz' na końcu, nie 'ż'."),
    ("mąż", "mąż: 'ąż' na końcu, ogonek nad 'a'."),
    ("dżdżownica", "dżdżownica: dwa 'żdż' obok siebie."),
    ("trzy", "trzy: 'trzy' przez 'tr', nie 'ć'."),
    ("cztery", "cztery: 'cz' na początku, nie 'ć'."),
    ("pięć", "pięć: 'ę' na końcu, ogonek."),
    ("dziewięć", "dziewięć: 'dw' po 'dzi', 'ę' na końcu."),
    ("jedenaście", "jedenaście: 'na' po 'jed', 'e' na końcu."),
]


def slowa():
    """Wszystkie pary (słowo, wskazówka), bez zmian."""
    return list(SLOWA)


def wskazowka(slowo):
    """Wskazówka dla słowa; None, jeśli słowa nie ma na liście."""
    for s, w in SLOWA:
        if s == slowo:
            return w
    return None