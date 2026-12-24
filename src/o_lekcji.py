"""Zapowiedź lekcji: długość i nowe klawisze z podpowiedzią palca.

"Nowe" znaczy: nie było ich w żadnej wcześniejszej lekcji na liście.
Czysta logika bez wxPython; lekcje to pary (nazwa, tekst).
"""

import cwiczenia_adaptacyjne
import statystyki as zestawienia
import wymowa

NAJWIECEJ_PODPOWIEDZI = 6


def nowe_znaki(lekcje, indeks):
    """Zwraca (lista nowych znaków, czy to pierwsze wielkie litery).

    Znaki są w kolejności pojawiania się w tekście, litery jako małe,
    bez odstępów i bez znaków spoza klawiatury.
    """
    wczesniej = "".join(tekst for _, tekst in lekcje[:indeks])
    znane = set(wczesniej.lower())
    tekst = lekcje[indeks][1]
    nowe = []
    for znak in tekst.lower():
        if (znak.isspace() or znak in znane or znak in nowe
                or not cwiczenia_adaptacyjne.jak_wpisac(znak)):
            continue
        nowe.append(znak)
    pierwsze_wielkie = (any(z.isupper() for z in tekst)
                        and not any(z.isupper() for z in wczesniej))
    return nowe, pierwsze_wielkie


def opis(lekcje, indeks):
    """Kilka linii o lekcji, po jednej informacji w linii."""
    nazwa, tekst = lekcje[indeks]
    ile = len(tekst)
    # Nowe klawisze są ważniejsze niż długość, więc idą przed nią.
    linie = ["Lekcja {} z {}: {}.".format(indeks + 1, len(lekcje), nazwa)]
    nowe, pierwsze_wielkie = nowe_znaki(lekcje, indeks)
    if nowe:
        linie.append("Nowe klawisze: {}.".format(
            ", ".join(wymowa.nazwa_znaku(z) for z in nowe)))
        linie.extend(cwiczenia_adaptacyjne.jak_wpisac(z)
                     for z in nowe[:NAJWIECEJ_PODPOWIEDZI])
        reszta = len(nowe) - NAJWIECEJ_PODPOWIEDZI
        if reszta > 0:
            linie.append("Pozostałe nowe klawisze sprawdzisz w trybie "
                         "Poznaj klawiaturę.")
    else:
        linie.append("Bez nowych klawiszy, ćwiczysz te, które już były.")
    if pierwsze_wielkie:
        linie.append("Pierwsze wielkie litery: trzymaj Shift małym palcem "
                     "drugiej ręki niż ta, która pisze literę.")
    linie.append("Do wpisania: {} {}.".format(ile, zestawienia.odmien(
        ile, "znak", "znaki", "znaków")))
    return "\n".join(linie)
