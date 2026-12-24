"""CO-NOWEGO.md: jedna strona i tylko skróty, które program naprawdę ma."""

import pathlib
import re

FOLDER = pathlib.Path(__file__).resolve().parents[1]
SKROT = re.compile(
    r"\b(?:Ctrl|Shift|Alt)(?:\+(?:Ctrl|Shift|Alt))*"
    r"\+(?:F\d{1,2}|przecinek|[A-Z0-9]\b|[+,-])|\bF\d{1,2}\b")


def _czytaj(nazwa):
    return (FOLDER / nazwa).read_text(encoding="utf-8")


def _skroty(tekst):
    return {s.replace("Ctrl+,", "Ctrl+przecinek")
            for s in SKROT.findall(tekst)}


def test_kazdy_skrot_jest_w_menu_albo_w_podreczniku():
    # Po P45 podręcznik końcowy staje się zwykłym podręcznikiem.
    nazwa = "PODRECZNIK-KONCOWY.md"
    if not (FOLDER / nazwa).exists():
        nazwa = "PODRECZNIK.md"
    dzial = _czytaj(nazwa).split("## Skróty klawiszowe")[1]
    dzial = dzial.split("\n## ")[0]
    znane = _skroty(_czytaj("src/menu.py")) | _skroty(dzial)
    podane = _skroty(_czytaj("CO-NOWEGO.md"))
    assert len(podane) > 20
    assert not podane - znane


def test_miesci_sie_na_jednej_stronie():
    tekst = _czytaj("CO-NOWEGO.md")
    assert len(tekst) <= 2500
    assert len(tekst.splitlines()) <= 45


def test_konczy_sie_postepami():
    ostatni = _czytaj("CO-NOWEGO.md").split("\n## ")[-1]
    assert ostatni.startswith("Twoje postępy zostają")
