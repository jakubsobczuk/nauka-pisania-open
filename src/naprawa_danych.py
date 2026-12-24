"""Sprawdza pliki z postępami przy starcie i ratuje, co się da.

Czysta logika bez wx. Program po uszkodzonym pliku zaczyna od wartości
domyślnych i zaraz zapisuje je na dysk, więc najpierw robimy tu kopię
starego pliku. Rekordy odtwarzamy z historii ćwiczeń.
"""

import json
from pathlib import Path

import logika
import plan_nauki
import teksty_z_plikow
import ustawienia
from statystyki import odmien

KOPIA = ".uszkodzony"
NAJWIECEJ_KOPII = 20


def zachowaj(sciezka):
    """Kopia pliku obok niego. Zwraca jej ścieżkę albo None.

    Wcześniejszej kopii nie nadpisuje, a takiej samej nie robi drugi raz.
    """
    sciezka = Path(sciezka)
    try:
        tresc = sciezka.read_bytes()
        if not tresc.strip():
            return None  # w pustym pliku nie ma czego ratować
        for numer in range(1, NAJWIECEJ_KOPII + 1):
            dopisek = KOPIA if numer == 1 else "{}{}".format(KOPIA, numer)
            kopia = sciezka.with_name(sciezka.name + dopisek)
            if not kopia.exists():
                kopia.write_bytes(tresc)
                return kopia
            if kopia.read_bytes() == tresc:
                return kopia
    except OSError:
        pass
    return None


def rekordy_z_historii(historia):
    """Najlepsze wyniki lekcji policzone od nowa: nazwa -> (celność, tempo)."""
    rekordy = {}
    for wpis in historia:
        nazwa = wpis.get("lekcja")
        wynik = (wpis.get("celnosc"), wpis.get("znaki_na_minute"))
        if (not isinstance(nazwa, str) or not logika._poprawny_rekord(wynik)
                or wpis.get("tryb") not in (None, "", "lekcja")
                or wpis.get("wklejony") or max(wynik) <= 0):
            continue
        rekordy[nazwa] = max(wynik, rekordy.get(nazwa, wynik))
    return rekordy


def _uszkodzony(sciezka):
    try:
        return not isinstance(
            json.loads(sciezka.read_text(encoding="utf-8-sig")), dict)
    except OSError:
        return False  # brak pliku albo chwilowa blokada to nie uszkodzenie
    except (ValueError, RecursionError):
        return True


def przenies_rekordy(nazwy):
    """Rekord lekcji o zmienionej nazwie przechodzi pod nową nazwę."""
    rekordy = logika.wczytaj_wyniki()
    dawne = [n for n in rekordy if n not in nazwy
             and plan_nauki.DAWNE_NAZWY.get(n) in nazwy]
    for dawna in dawne:
        nowa, wynik = plan_nauki.DAWNE_NAZWY[dawna], rekordy.pop(dawna)
        rekordy[nowa] = max(wynik, rekordy.get(nowa, wynik))
    if dawne:
        logika._zapisz_calosc(logika.sciezka_wynikow(),
                              json.dumps(rekordy, ensure_ascii=False))


def sprawdz(nazwy=()):
    """Ratuje uszkodzone pliki. Zwraca zdania do powiedzenia, zwykle żadnego.

    nazwy: obecne nazwy lekcji, żeby rekordy przeszły pod nowe nazwy.

    Wywołaj na samym początku, zanim program cokolwiek zapisze.
    """
    uwagi = []
    _, problemy = ustawienia.wczytaj(logika.sciezka_ustawien())
    if ustawienia.USZKODZONY in problemy:
        kopia = zachowaj(logika.sciezka_ustawien())
        uwagi.append("Plik ustawień był uszkodzony, ustawienia są domyślne.")
        if kopia:
            uwagi.append("Stary plik zachowałem.")
    else:
        uwagi += problemy
    sciezka = logika.sciezka_wynikow()
    if _uszkodzony(sciezka):
        zachowaj(sciezka)
        rekordy = rekordy_z_historii(logika.wczytaj_historie())
        logika._zapisz_calosc(sciezka, json.dumps(rekordy, ensure_ascii=False))
        zdanie = "Plik z rekordami był uszkodzony."
        if rekordy:
            zdanie += " Z historii {} {} {}.".format(
                odmien(len(rekordy), "wrócił", "wróciły", "wróciło"),
                len(rekordy), odmien(len(rekordy), "rekord", "rekordy", "rekordów"))
        uwagi.append(zdanie)
    przenies_rekordy(nazwy)
    sciezka = sciezka.with_name(teksty_z_plikow.PLIK_ZAKLADEK)
    if _uszkodzony(sciezka):
        zachowaj(sciezka)
        logika._zapisz_calosc(sciezka, "{}")
        uwagi.append("Plik z zakładkami był uszkodzony, teksty z pliku "
                     "zaczniesz od początku.")
    return uwagi


def ostatnia_lekcja(zapisana, historia, nazwy):
    """Nazwa lekcji na start albo "", gdy nie da się jej ustalić.

    Dawny program zapisywał tylko numer, a po dodaniu lekcji numery
    wskazują co innego. Wtedy liczy się ostatnia lekcja z historii.
    """
    ostatnie = [zapisana]
    if not zapisana:
        ostatnie += [wpis.get("lekcja") for wpis in reversed(historia)]
    for nazwa in ostatnie:
        if not isinstance(nazwa, str):
            continue
        if nazwa not in nazwy:
            nazwa = plan_nauki.DAWNE_NAZWY.get(nazwa)
        if nazwa in nazwy:
            return nazwa
    return ""
