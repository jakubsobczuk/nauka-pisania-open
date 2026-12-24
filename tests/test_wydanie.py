"""Testy składania wydania. Exe jest udawany, nic nie jest budowane."""

import zipfile
from html.parser import HTMLParser
from pathlib import Path

import pytest

import wydanie

PODRECZNIK = Path(__file__).resolve().parents[1] / "PODRECZNIK.md"
CO_NOWEGO = Path(__file__).resolve().parents[1] / "CO-NOWEGO.md"


class Struktura(HTMLParser):
    """Sprawdza domknięcie znaczników i zbiera nagłówki oraz tekst."""

    def __init__(self, strona):
        super().__init__()
        self.stos, self.naglowki, self.tekst, self.ile = [], [], "", {}
        self.feed(strona)
        self.close()

    def handle_starttag(self, znacznik, atrybuty):
        self.ile[znacznik] = self.ile.get(znacznik, 0) + 1
        if znacznik != "meta":
            self.stos.append(znacznik)

    def handle_endtag(self, znacznik):
        assert self.stos.pop() == znacznik

    def handle_data(self, dane):
        if self.stos and self.stos[-1] in ("h1", "h2", "h3"):
            self.naglowki.append((self.stos[-1], dane))
        if "body" in self.stos:
            self.tekst += dane


def test_numeracja_nie_zaczyna_sie_od_nowa_po_przykladzie():
    strona = wydanie.na_html("1. Raz:\n\n       A|b <c>\n\n2. Dwa\n\nKoniec.")
    assert strona.count("<ol>") == 1
    assert "<li>Raz:\n<pre>A|b &lt;c&gt;</pre>\n</li>\n<li>Dwa" in strona
    assert "</ol>\n<p>Koniec.</p>" in strona


def test_znaki_specjalne_pogrubienie_i_kod():
    strona = wydanie.na_html("# A & B\n\nPlik `a<b.txt` i **ważne**.")
    assert "<title>A &amp; B</title>" in strona
    assert "<code>a&lt;b.txt</code> i <strong>ważne</strong>." in strona


@pytest.mark.parametrize("plik", [PODRECZNIK, CO_NOWEGO], ids=lambda p: p.stem)
def test_strona_bez_sladow_markdown(plik):
    tekst = plik.read_text(encoding="utf-8")
    s = Struktura(wydanie.na_html(tekst))
    assert s.stos == []
    wzor = [("h" + str(len(p[0])), p[1]) for p in
            (w.split(" ", 1) for w in tekst.splitlines() if w.startswith("#"))]
    assert s.naglowki == wzor
    assert [n for n, _ in wzor].count("h1") == 1
    for slad in ("**", "`", "\n- ", "]("):
        assert slad not in s.tekst
    punkty = [w for w in tekst.splitlines()
              if w.startswith("- ") or w.split(". ")[0].isdigit()]
    assert s.ile["li"] == len(punkty)


def test_zip_ma_tylko_exe_i_teksty(tmp_path):
    exe = tmp_path / "NaukaPisania.exe"
    exe.write_bytes(b"MZ")
    (tmp_path / "wyniki.jsonl").write_text("prywatne", encoding="utf-8")
    cel = wydanie.zloz(exe, [PODRECZNIK, CO_NOWEGO], tmp_path / "w.zip")
    with zipfile.ZipFile(cel) as paczka:
        assert sorted(paczka.namelist()) == [
            "NaukaPisania/CO-NOWEGO.html", "NaukaPisania/NaukaPisania.exe",
            "NaukaPisania/PODRECZNIK.html"]
    assert not list(tmp_path.glob("*.tmp"))


def test_publiczny_spec_zawiera_lekcje_podrecznik_i_znacznik():
    tekst = (PODRECZNIK.parent / "NaukaPisaniaPubliczna.spec").read_text("utf-8")
    assert "('lekcje', 'lekcje')" in tekst
    assert "('PODRECZNIK.md', '.')" in tekst
    assert "('store/publiczny.flag', '.')" in tekst
