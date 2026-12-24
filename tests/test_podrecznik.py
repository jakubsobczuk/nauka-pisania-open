"""Podręcznik zgodny z programem (Konstruktor, K9).

Sprawdza tylko jeden kierunek: skrót opisany w sekcji "Skróty klawiszowe"
musi być w menu. Skrótów z menu nieopisanych w podręczniku nie wymaga, bo
Programista dopiero je dodaje.
"""

from pathlib import Path

import pytest
import wx

import dzwieki
import logika
import okno as okno_mod

PODRECZNIK = Path(__file__).resolve().parents[1] / "PODRECZNIK.md"


@pytest.fixture
def app():
    return wx.App.Get() or wx.App(False)


def skroty_z_podrecznika(tekst):
    """Skróty z listy w sekcji "Skróty klawiszowe", zapisane jak w menu."""
    skroty, w_sekcji = [], False
    for linia in tekst.splitlines():
        if linia.startswith("## "):
            w_sekcji = linia.strip() == "## Skróty klawiszowe"
        elif w_sekcji and linia.startswith("- "):
            skrot = linia[2:].split(":", 1)[0].strip()
            skroty.append(skrot.replace("przecinek", ","))
    return skroty


def test_skroty_z_podrecznika_sa_w_menu(app, tmp_path, monkeypatch):
    monkeypatch.setattr(okno_mod, "MOWIE", False)
    monkeypatch.setattr(dzwieki, "WYCISZ", True)
    logika.ustaw_katalog_danych(tmp_path)
    try:
        ramka = okno_mod.GlowneOkno()
        try:
            w_menu = {
                pozycja.GetItemLabel().split("\t")[1]
                for menu, _ in ramka.GetMenuBar().GetMenus()
                for pozycja in menu.GetMenuItems()
                if "\t" in pozycja.GetItemLabel()
            }
        finally:
            ramka.timer.Stop()
            ramka.Destroy()
            wx.Yield()
    finally:
        logika.ustaw_katalog_danych(None)
    opisane = skroty_z_podrecznika(PODRECZNIK.read_text(encoding="utf-8"))
    assert opisane, "brak listy w sekcji Skróty klawiszowe"
    assert [s for s in opisane if s not in w_menu] == []


def test_czytanie_sekcji():
    tekst = ("## Skróty klawiszowe\n\n- Ctrl+przecinek: ustawienia\n"
             "- Ctrl+N: następna\n\n## W przygotowaniu\n\n- F1: pomoc\n")
    assert skroty_z_podrecznika(tekst) == ["Ctrl+,", "Ctrl+N"]


def test_p45_podrecznik_opisuje_caly_program():
    import menu
    tekst = PODRECZNIK.read_text(encoding="utf-8")
    assert "W przygotowaniu" not in tekst
    w_menu = [p[1].split("\t")[1] for _, lista in menu.MENU for p in lista if p]
    assert sorted(skroty_z_podrecznika(tekst)) == sorted(w_menu)
