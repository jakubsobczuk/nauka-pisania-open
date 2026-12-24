"""Eksport wyników do CSV (arkusz kalkulacyjny) i TXT (do czytania).

Czysta logika bez wx. Wejściem jest historia z wyniki.jsonl.

CSV jest przygotowany dla polskiego Excela: średnik między kolumnami,
przecinek dziesiętny i UTF-8 z BOM, żeby nie zgubić polskich liter.
TXT nie ma tabel ani ramek, bo czytnik ekranu czyta je znak po znaku.
"""

import csv
import io
import os
import tempfile
from datetime import datetime
from pathlib import Path

import statystyki as zestawienia
import wymowa

KOLUMNY = (
    "Data", "Godzina", "Lekcja", "Tryb", "Czas w sekundach", "Znaki", "Błędy",
    "Celność w procentach", "Znaki na minutę", "Wklejony tekst",
    "Błędne znaki",
)

FORMATY = ("csv", "txt")


def _bezpieczna_komorka(tekst):
    """Excel traktuje komórkę od =, +, - lub @ jak formułę."""
    if tekst.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + tekst
    return tekst


def _bledne_znaki(bledy):
    pary = sorted(bledy.items(), key=lambda p: (-p[1], p[0]))
    return ", ".join("{} {}".format(wymowa.nazwa_znaku(z), n) for z, n in pary)


def do_csv(historia):
    """Tekst CSV: nagłówek i po wierszu na sesję."""
    bufor = io.StringIO()
    pisarz = csv.writer(bufor, delimiter=";", lineterminator="\r\n")
    pisarz.writerow(KOLUMNY)
    for w in zestawienia.poprawne_wpisy(historia, z_wklejonymi=True, z_gra=True):
        kiedy = w["data"]
        pisarz.writerow([
            kiedy.strftime("%Y-%m-%d") if kiedy else "",
            kiedy.strftime("%H:%M:%S") if kiedy else "",
            _bezpieczna_komorka(w["lekcja"]),
            _bezpieczna_komorka(w["tryb"] or "lekcja"),
            zestawienia.liczba(w["czas_s"]),
            w["znaki"],
            w["bledy"],
            zestawienia.liczba(w["celnosc"]),
            zestawienia.liczba(w["predkosc"]),
            "tak" if w["wklejony"] else "nie",
            _bezpieczna_komorka(_bledne_znaki(w["bledy_znaki"])),
        ])
    return bufor.getvalue()


def do_txt(historia, dzisiaj=None):
    """Raport do czytania: podsumowanie, lekcje i lista sesji."""
    wpisy = zestawienia.poprawne_wpisy(historia, z_wklejonymi=True, z_gra=True)
    linie = ["Wyniki nauki pisania.", "",
             zestawienia.opis_podsumowania(historia, dzisiaj)]
    lekcje = zestawienia.wedlug_lekcji(historia)
    if lekcje:
        linie += ["", "Według lekcji."]
        linie += [zestawienia.opis_zestawu(z) for z in lekcje]
    if wpisy:
        linie += ["", "Wszystkie sesje, od najstarszej."]
        for numer, w in enumerate(wpisy, 1):
            linia = "{}. {}, {}: celność {}%, {}, czas {}.".format(
                numer, zestawienia.data_po_polsku(w["data"]), w["lekcja"],
                zestawienia.liczba(w["celnosc"]),
                zestawienia.tempo(w["predkosc"]),
                zestawienia.czas_po_polsku(w["czas_s"]))
            if w["tryb"]:
                linia += " Tryb: {}.".format(w["tryb"])
            if w["wklejony"]:
                linia += " Tekst wklejony."
            linie.append(linia)
    return "\n".join(linie) + "\n"


def domyslna_nazwa(format="csv", kiedy=None):
    """Na przykład "wyniki-2026-12-21-2212.csv"."""
    kiedy = kiedy or datetime.now()
    return "wyniki-{}.{}".format(kiedy.strftime("%Y-%m-%d-%H%M"), format)


def zapisz(historia, sciezka, format=None):
    """Zapisuje eksport. Zwraca (udalo_sie, komunikat do przeczytania).

    format "csv" albo "txt"; domyślnie z końcówki pliku. Nigdy nie rzuca
    wyjątku z powodu dysku. Istniejący plik jest zastępowany, więc pytanie
    o nadpisanie należy do okna wyboru pliku.
    """
    sciezka = Path(sciezka)
    format = (format or sciezka.suffix.lstrip(".")).lower()
    if format not in FORMATY:
        return False, "Nieznany format. Wybierz plik CSV albo TXT."
    ile = len(zestawienia.poprawne_wpisy(historia, z_wklejonymi=True, z_gra=True))
    if not ile:
        return False, "Nie ma jeszcze wyników do zapisania."
    import logika
    if format == "csv":
        tresc = do_csv(historia)
    else:
        tresc = do_txt(historia).replace("\n", "\r\n")
    if not logika.zapis_atomicski(sciezka, tresc, kodowanie="utf-8-sig"):
        return False, ("Nie mogę zapisać pliku {}. Sprawdź, czy nie jest "
                       "otwarty w innym programie.".format(sciezka.name))
    return True, "Zapisano {} {} do pliku {}.".format(
        ile, zestawienia.odmien(ile, "wynik", "wyniki", "wyników"),
        sciezka.name)
