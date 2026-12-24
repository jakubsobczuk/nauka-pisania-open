"""Tekst ćwiczenia zamieniony tak, żeby dało się go napisać ze słuchu.

Zwykłe zdania zostają zdaniami. Zbitki liter bez sensu ("fjf", "aaa")
czytnik wymawia niewyraźnie, więc idą litera po literze. Znaki, które czytnik
zwykle pomija (nawias, cudzysłów, małpa), dostają nazwy. Bez wx.
"""

import re

import wymowa

_SAMOGLOSKI = set("aąeęioóuy")
_ZDANIOWE = ".,;:!?"
_SKROTY = {"zł", "gr", "dr", "nr", "np", "tj", "str", "mgr", "km", "kg", "cm", "tv"}
# Liczba z kropką w środku ("12.05", "9:30") jest całością, "_" to znak.
_CZESCI = re.compile(r"\d+(?:[.,:]\d+)+|[^\W_]+|.")


def zbitka(slowo):
    """Czy słowa nie da się zrozumieć ze słuchu, więc trzeba je przeliterować."""
    rdzen = slowo.rstrip(_ZDANIOWE + ")\"”").lstrip("(\"„").lower()
    if any(z.isdigit() for z in rdzen):
        return False  # "12.05" i "9:30" czytnik powie
    if not any(z.isalpha() for z in rdzen):
        return True  # same znaki czytnik pomija
    if any(z in _ZDANIOWE for z in rdzen):
        return True  # ";a" i "k,k": znaku w środku nie byłoby słychać
    if len(rdzen) == 1:
        return slowo[-1] in _ZDANIOWE
    if rdzen in _SKROTY:
        return False
    return (not _SAMOGLOSKI & set(rdzen) or len(set(rdzen)) == 1
            or any(a == b == c for a, b, c in zip(rdzen, rdzen[1:], rdzen[2:])))


def _literuj(slowo):
    return " ".join(map(wymowa.nazwa_znaku, slowo))


def _slowo(slowo):
    """Słowo do powiedzenia i czy oddzielić je pauzą.

    "ola_k@example.com" to "ola podkreślnik k małpa example kropka com".
    Bez zmian zostaje tylko interpunkcja na końcu słowa.
    """
    rdzen = slowo.rstrip(_ZDANIOWE)
    czesci = _CZESCI.findall(rdzen)
    if len(czesci) > 1 and any(z.isalnum() for z in rdzen):
        return " ".join(
            _literuj(c) if len(c) == 1 or zbitka(c) else c for c in czesci
        ) + slowo[len(rdzen):], True
    if zbitka(slowo):
        return _literuj(slowo), True
    return slowo, False


def do_sluchania(tekst):
    """Zbitki po literach, znaki z nazwy, zwykłe słowa bez zmian.

    Zbitki i słowa ze znakami oddziela krótka pauza.
    """
    wynik = ""
    poprzednia = False
    for slowo in tekst.split():
        mowa, teraz = _slowo(slowo)
        if wynik:
            pauza = teraz or poprzednia
            wynik += ", " if pauza and wynik[-1] not in _ZDANIOWE else " "
        wynik += mowa
        poprzednia = teraz
    return wynik


def kawalek(tekst):
    """Najbliższe słowo ze spacją przed nim: " fjf" to "spacja, f j f"."""
    if tekst.strip() and zbitka(tekst.strip()):
        spacja = "spacja, " if tekst[0] == " " else ""
        return spacja + do_sluchania(tekst)
    return wymowa.opisz_tekst(tekst)
