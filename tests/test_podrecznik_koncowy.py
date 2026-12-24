"""Końcowy podręcznik (K34) zgodny z menu i czytelny po zamianie na stronę.

Gdy zadanie P45 przeniesie plik na miejsce PODRECZNIK.md, testy są pomijane,
a pilnują go test_podrecznik.py i test_wydanie.py.
"""
import html
import re
from pathlib import Path

import pytest

import menu
import podrecznik

PLIK = Path(__file__).with_name("PODRECZNIK-KONCOWY.md")

pytestmark = pytest.mark.skipif(
    not PLIK.exists(), reason="P45 przeniósł podręcznik końcowy")


@pytest.fixture(scope="module")
def tekst():
    return PLIK.read_text(encoding="utf-8")


def skroty_z_menu():
    return [etykieta.split("\t")[1]
            for _, pozycje in menu.MENU
            for pozycja in pozycje if pozycja
            for etykieta in [pozycja[1]] if "\t" in etykieta]


def skroty_z_podrecznika(tekst):
    dzial = tekst.split("\n## Skróty klawiszowe\n")[1].split("\n## ")[0]
    return [linia[2:].split(":")[0].replace("przecinek", ",")
            for linia in dzial.splitlines() if linia.startswith("- ")]


def test_kazdy_skrot_z_menu_jest_w_dziale_skrotow(tekst):
    assert set(skroty_z_menu()) - set(skroty_z_podrecznika(tekst)) == set()


def test_dzial_skrotow_nie_wymysla_skrotow(tekst):
    assert set(skroty_z_podrecznika(tekst)) - set(skroty_z_menu()) == set()


def test_jeden_skrot_w_linii_i_bez_powtorek(tekst):
    skroty = skroty_z_podrecznika(tekst)
    assert len(skroty) == len(set(skroty)) == len(skroty_z_menu())


def test_nie_ma_dzialu_w_przygotowaniu(tekst):
    assert "w przygotowaniu" not in tekst.lower()


def test_podrecznik_nazywa_wszystkie_czesci_menu(tekst):
    for tytul, _ in menu.MENU:
        assert tytul.replace("&", "") in tekst


def test_kolejnosc_dzialow(tekst):
    naglowki = [linia[3:] for linia in tekst.splitlines()
                if linia.startswith("## ")]
    assert naglowki[0] == "Pierwsze 10 minut"
    kolejnosc = [
        "Ułożenie palców", "Zwykła lekcja", "Trudne znaki", "Dyktando",
        "Własne teksty", "Postępy i kopia", "Skróty klawiszowe",
        "Gdzie są pliki", "Częste kłopoty"]
    miejsca = [naglowki.index(nazwa) for nazwa in kolejnosc]
    assert miejsca == sorted(miejsca)


def test_moje_lekcje_przed_sposobem_z_folderem(tekst):
    assert tekst.index("### Moje lekcje") < tekst.index(
        "### Sposób z folderem")


def test_strona_bez_sladow_markdown(tekst):
    strona = podrecznik.na_html(tekst)
    tresc = re.sub(r"<style>.*?</style>", "", strona, flags=re.S)
    tresc = html.unescape(re.sub(r"<[^>]+>", "\n", tresc))
    for slad in ("**", "`", "\n## ", "\n# ", "\n- ", "]("):
        assert slad not in tresc, slad
    assert strona.count("<h1") == 1
    punkty = [l for l in tekst.splitlines()
              if l.startswith("- ") or l.split(". ")[0].isdigit()]
    assert strona.count("<li>") == len(punkty)
    naglowki = [l for l in tekst.splitlines() if re.match(r"#{1,3} ", l)]
    assert len(re.findall(r"<h[1-3]", strona)) == len(naglowki)


def test_bez_tabel_obrazkow_i_nazw_plikow_z_kodem(tekst):
    assert "![" not in tekst
    assert not any(linia.startswith("|") for linia in tekst.splitlines())
    assert not re.search(r"\b\w+\.(py|spec)\b", tekst)
