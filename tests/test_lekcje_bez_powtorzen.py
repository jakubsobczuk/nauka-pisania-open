"""Po pierwszych ćwiczeniach palców lekcje mają zwykły tekst.

Dawniej 190 lekcji powtarzało każde słowo albo zdanie od razu po sobie,
na przykład „tramwaj tramwaj metro metro”. Przepisuje się to bez czytania.
"""

import re

import lekcje

# Wcześniej powtórzenia są potrzebne: palce uczą się pojedynczych klawiszy.
PIERWSZE_ZDANIA = "Cyfry"


def _powtorzone(tekst):
    slowa = [s.strip('.,!?"').lower() for s in tekst.split()]
    zdania = re.split(r"(?<=[.!?]) ", tekst)
    return ([a for a, b in zip(slowa, slowa[1:]) if a == b and len(a) > 2]
            + [a for a, b in zip(zdania, zdania[1:]) if a == b and len(a) > 6])


def test_wykrywa_powtorzenia():
    assert _powtorzone("tramwaj tramwaj metro") == ["tramwaj"]
    assert _powtorzone("Kot śpi. Kot śpi. Pies nie.") == ["Kot śpi."]
    assert _powtorzone("Kot, który śpi, to mój kot.") == []


def test_lekcje_nie_powtarzaja_slow_ani_zdan():
    nazwy = [nazwa for nazwa, _ in lekcje.LEKCJE_PROGRAMU]
    od = nazwy.index(PIERWSZE_ZDANIA) + 1
    zle = {nazwa: _powtorzone(tekst)
           for nazwa, tekst in lekcje.LEKCJE_PROGRAMU[od:] if _powtorzone(tekst)}
    assert zle == {}
