"""Nazwy znaków dla mowy, żeby czytnik ekranu nie zjadał spacji i wielkości liter.

Syntezator mowy zwykle milczy przy spacji i interpunkcji, a "A" i "a" mówi
tak samo. Ten moduł zamienia takie znaki na słowa. Bez wx, tylko biblioteka
standardowa.
"""

_NAZWY = {
    " ": "spacja",
    "\u00a0": "spacja nierozdzielająca",
    "\t": "tabulator",
    "\n": "enter",
    "\r": "enter",
    "!": "wykrzyknik",
    '"': "cudzysłów",
    "#": "krzyżyk",
    "$": "dolar",
    "%": "procent",
    "&": "znak i",
    "'": "apostrof",
    "(": "nawias otwierający",
    ")": "nawias zamykający",
    "*": "gwiazdka",
    "+": "plus",
    ",": "przecinek",
    "-": "minus",
    ".": "kropka",
    "/": "ukośnik",
    ":": "dwukropek",
    ";": "średnik",
    "<": "znak mniejszości",
    "=": "znak równości",
    ">": "znak większości",
    "?": "pytajnik",
    "@": "małpa",
    "[": "nawias kwadratowy otwierający",
    "\\": "ukośnik wsteczny",
    "]": "nawias kwadratowy zamykający",
    "^": "daszek",
    "_": "podkreślnik",
    "`": "grawis",
    "{": "klamra otwierająca",
    "|": "pionowa kreska",
    "}": "klamra zamykająca",
    "~": "tylda",
    "„": "cudzysłów dolny",
    "”": "cudzysłów górny",
    "–": "półpauza",
    "—": "pauza",
    "…": "wielokropek",
    "ą": "a z ogonkiem",
    "ć": "c z kreską",
    "ę": "e z ogonkiem",
    "ł": "l z kreską",
    "ń": "n z kreską",
    "ó": "o z kreską",
    "ś": "s z kreską",
    "ź": "z z kreską",
    "ż": "z z kropką",
}


def nazwa_znaku(znak):
    """Zwraca nazwę znaku do przeczytania na głos.

    Zwykłe litery i cyfry wracają bez zmian, wielkie litery jako "duże a",
    pusty tekst jako "nic", a nieznany znak jako on sam.
    """
    if not znak:
        return "nic"
    if znak in _NAZWY:
        return _NAZWY[znak]
    if znak.isupper():
        maly = znak.lower()
        return "duże " + _NAZWY.get(maly, maly)
    return znak


def _opisz_slowo(slowo):
    """Słowo z samych liter i cyfr; dopowiada, że ma wielkie litery."""
    if not slowo:
        return []
    if len(slowo) == 1:
        # Pojedynczy znak: ogonek też trzeba nazwać, inaczej go nie słychać.
        return [nazwa_znaku(slowo)]
    litery = [z for z in slowo if z.isalpha()]
    if not any(z.isupper() for z in litery):
        return [slowo]
    if all(z.isupper() for z in litery):
        return [slowo + " dużymi literami"]
    if slowo[0].isupper() and not any(z.isupper() for z in slowo[1:]):
        return [slowo + " z dużej litery"]
    # Wielkość wymieszana w środku słowa: tylko literowanie nie gubi informacji.
    return [nazwa_znaku(z) for z in slowo]


def opisz_tekst(tekst):
    """Zamienia fragment tekstu na zdanie do przeczytania.

    Słowa zostają słowami, a interpunkcja oraz spacje na początku, na końcu
    i podwójne są nazwane. Części łączy ", ".
    """
    if not tekst:
        return ""
    czesci = []
    slowo = ""
    for i, znak in enumerate(tekst):
        if znak.isalnum():
            slowo += znak
            continue
        czesci.extend(_opisz_slowo(slowo))
        slowo = ""
        if znak == " ":
            # Pojedyncza spacja między słowami wynika z samego podziału.
            w_srodku = 0 < i < len(tekst) - 1
            podwojna = (i > 0 and tekst[i - 1] == " ") or (
                i + 1 < len(tekst) and tekst[i + 1] == " ")
            if w_srodku and not podwojna:
                continue
        czesci.append(nazwa_znaku(znak))
    czesci.extend(_opisz_slowo(slowo))
    return ", ".join(czesci)
