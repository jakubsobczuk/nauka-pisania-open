# -*- coding: utf-8 -*-
"""Komunikaty o postępie pisania lekcji: czysta logika, bez wxPython.

Wydzielone z okno.py (zadanie L, Claude 23.12), żeby dało się je testować
bez okna. Zachowanie jest dokładnie takie samo jak wcześniej w sprawdz().
"""

import logika
import stan_klawiatury

KONIEC_Z_BLEDEM = ("Koniec tekstu, ale jest w nim błąd. {} Ctrl+E cofa do "
                   "błędu, Ctrl+R: od nowa.")


def komunikat_pisania(tekst, wzorzec, pozycja, nowy_blad, przypomnij):
    """Zwraca (komunikat na ekran i brajl, tekst do mowy albo None).

    pozycja to wynik logika.pierwszy_blad(tekst, wzorzec, ...): -1, gdy
    dotychczas wpisane jest zgodne, inaczej indeks pierwszego błędu.
    """
    do_mowy = None
    if pozycja >= len(wzorzec):
        msg = "Za dużo znaków, tekst lekcji się skończył."
    elif pozycja >= 0:
        msg = "{} Postęp: {} z {} znaków.".format(
            logika.komunikat_bledu(pozycja, wzorzec[pozycja], tekst[pozycja]),
            len(tekst), len(wzorzec),
        )
        do_mowy = logika.komunikat_bledu_mowiony(
            pozycja, wzorzec[pozycja], tekst[pozycja])
        if przypomnij and len(tekst) < len(wzorzec):
            do_mowy = "Nadal błąd na pozycji {}. Ctrl+E cofa do błędu.".format(
                pozycja + 1)
        rada = nowy_blad and stan_klawiatury.rada(
            wzorzec[pozycja], tekst[pozycja])
        if rada:  # przyczyna na początku: następny klawisz ucina mowę
            msg, do_mowy = rada + " " + msg, rada + " " + do_mowy
    else:
        msg = "Poprawnie, wpisano {} z {}.".format(len(tekst), len(wzorzec))
    if 0 <= pozycja < len(wzorzec) <= len(tekst):
        # Bez tego osoba niewidoma nie wie, że to już koniec.
        msg = KONIEC_Z_BLEDEM.format(msg)
        do_mowy = KONIEC_Z_BLEDEM.format(do_mowy)
    return msg, do_mowy
