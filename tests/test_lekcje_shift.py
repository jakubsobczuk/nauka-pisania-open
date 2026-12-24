"""Lekcje z wielkimi literami i znakami specjalnymi (K31).

Pliki leżą w lekcje_dodatkowe\\, a po przeniesieniu w lekcje\\. Test działa
w obu miejscach.

W lekcjach nie ma pionowej kreski (rozdziela pola w pliku) ani ^, ~ i grawisu:
na układzie polskim bywają martwymi klawiszami, czyli pojawiają się dopiero po
następnym klawiszu i program uznałby to za błąd.
"""

import collections
from pathlib import Path

import pytest

import cwiczenia_adaptacyjne
import lekcje
import o_lekcji
import wymowa

TUTAJ = Path(__file__).resolve().parents[1]
NAZWY_PLIKOW = ("35_wielkie_litery.txt", "55_znaki_specjalne.txt")
ZNAKI = "\"#$&'*<>[]\\_{}@-/()=+%"
ZAKAZANE = "|^~`"
POLSKIE = "ĄĆĘŁŃÓŚŹŻ"
# Nazwa lekcji i znaki, których ona uczy.
NOWE_W_LEKCJI = {
    "Cudzysłów i apostrof": "\"'",
    "Małpa, podkreślnik i łącznik": "@_-",
    "Krzyżyk, gwiazdka i znak and": "#*&",
    "Ukośniki i ścieżki plików": "/\\",
    "Nawiasy okrągłe i kwadratowe": "()[]",
    "Nawiasy klamrowe i ostre": "{}<>",
    "Równa się, plus, procent i dolar": "=+%$",
}


def _miejsce(nazwa):
    w_kursie = TUTAJ / "lekcje" / nazwa
    return w_kursie if w_kursie.exists() else TUTAJ / "lekcje_dodatkowe" / nazwa


def _nowe_lekcje():
    return [para for nazwa in NAZWY_PLIKOW
            for para in lekcje._czytaj_plik_lekcji(_miejsce(nazwa))]


def _kurs():
    """Wszystkie pliki lekcji po kolei, bez powtórzeń przy przenoszeniu."""
    pliki = {p.name: p for katalog in ("lekcje_dodatkowe", "lekcje")
             for p in (TUTAJ / katalog).glob("*.txt")}
    kurs = [para for nazwa in sorted(pliki)
            for para in lekcje._czytaj_plik_lekcji(pliki[nazwa])]
    nazwy = {n for n, _ in kurs}
    return kurs + [p for p in lekcje._ZAPAS if p[0] not in nazwy]


def test_pliki_maja_po_kilka_lekcji_dobrej_dlugosci():
    for nazwa in NAZWY_PLIKOW:
        wiersze = _miejsce(nazwa).read_text(encoding="utf-8").splitlines()
        lekcje_pliku = lekcje._czytaj_plik_lekcji(_miejsce(nazwa))
        # Żadna lekcja nie zginęła przez zły wiersz.
        assert len(lekcje_pliku) == len(
            [w for w in wiersze if w.strip() and not w.startswith("# ")])
        assert len(lekcje_pliku) >= 6
    for nazwa, tekst in _nowe_lekcje():
        assert 40 <= len(tekst) <= 120, (nazwa, len(tekst))
        assert tekst == " ".join(tekst.split()), nazwa
        assert not set(tekst) & set(ZAKAZANE), nazwa


def test_nazwy_w_calym_kursie_sie_nie_powtarzaja():
    nazwy = collections.Counter(n for n, _ in _kurs())
    assert [n for n, ile in nazwy.items() if ile > 1] == []


@pytest.mark.parametrize("znaki, ile", [
    ("ABCDEFGHIJKLMNOPRSTUWYZ", 5), ("QVX", 3), (POLSKIE, 3), (ZNAKI, 5)])
def test_znaki_padaja_dosc_czesto_w_kursie(znaki, ile):
    licznik = collections.Counter("".join(t for _, t in _kurs()))
    assert {z: licznik[z] for z in znaki if licznik[z] < ile} == {}


def test_nowy_znak_pada_w_swojej_lekcji_co_najmniej_5_razy():
    teksty = dict(_nowe_lekcje())
    assert set(NOWE_W_LEKCJI) <= set(teksty)
    for nazwa, znaki in NOWE_W_LEKCJI.items():
        for znak in znaki:
            assert teksty[nazwa].count(znak) >= 5, (nazwa, znak)
    # Każdy znak z listy ma lekcję, która go uczy.
    assert set("".join(NOWE_W_LEKCJI.values())) == set(ZNAKI)


def test_program_umie_opisac_kazda_lekcje_i_kazdy_znak():
    kurs = _kurs()
    nowe = dict(_nowe_lekcje())
    for numer, (nazwa, tekst) in enumerate(kurs):
        if nazwa in nowe:
            assert o_lekcji.opis(kurs, numer)
    for znak in set("".join(nowe.values())) - {" "}:
        assert cwiczenia_adaptacyjne.jak_wpisac(znak), znak
        if not znak.isalnum():
            assert len(wymowa.nazwa_znaku(znak)) > 1, znak
