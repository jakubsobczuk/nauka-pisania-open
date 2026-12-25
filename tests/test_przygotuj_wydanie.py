"""Wydanie: numer, opis zmian i dokładnie te pliki, które przeszły testy."""

import hashlib
import json
from pathlib import Path

import pytest

import przygotuj_wydanie as pw

FOLDER = Path(__file__).resolve().parents[1]
WERSJA = pw.WERSJA_PUBLICZNA


def test_obecna_wersja_ma_opis_zmian():
    assert "- " in pw.sprawdz("v" + WERSJA)


@pytest.mark.parametrize("tag", ["v0.9.0", WERSJA, "v" + WERSJA + "-rc1", "main"])
def test_zly_tag_zatrzymuje_wydanie(tag):
    with pytest.raises(ValueError, match="nie pasuje do wersji programu"):
        pw.sprawdz(tag)


@pytest.mark.parametrize("changelog", [
    "# Historia\n", "## {}\n\n## 0.9.0\n\n- stare\n", "## {}1\n\n- inna\n"])
def test_brak_opisu_zatrzymuje_wydanie(changelog):
    with pytest.raises(ValueError, match="nie opisuje"):
        pw.sprawdz("v" + WERSJA, changelog.format(WERSJA))


def test_opis_dotyczy_tylko_jednej_wersji():
    changelog = "# Historia\n\n## {} (dziś)\n\n### Lekcje\n\n- nowe\n\n## 0.9.0\n\n- stare\n"
    assert pw.sprawdz("v" + WERSJA, changelog.format(WERSJA)) == "### Lekcje\n\n- nowe"


@pytest.fixture
def pakiet(tmp_path):
    folder = tmp_path / "pakiet"
    folder.mkdir()
    pliki = {}
    for nazwa in (*pw.WYDANIE, "NaukaPisania-test.msix"):
        (folder / nazwa).write_bytes(nazwa.encode())
        pliki[nazwa] = {"sha256": hashlib.sha256(nazwa.encode()).hexdigest()}
    (folder / "raport-wydania.json").write_text(json.dumps(
        {"wersja": WERSJA, "commit": "abc", "run_id": "7", "pliki": pliki}))
    return folder


def test_wydanie_ma_tylko_swoje_pliki_i_ich_sumy(pakiet, tmp_path):
    cel = tmp_path / "wydanie"
    pw.zloz(pakiet, cel, "abc", "7")
    assert {p.name for p in cel.iterdir()} == {*pw.WYDANIE, "SHA256SUMS.txt"}
    assert (cel / "SHA256SUMS.txt").read_bytes().decode("ascii") == "".join(
        "{}  {}\n".format(hashlib.sha256((cel / n).read_bytes()).hexdigest(), n)
        for n in pw.WYDANIE)


def test_inna_kompilacja_albo_podmieniony_plik(pakiet, tmp_path):
    for commit, run_id in (("inny", "7"), ("abc", "8")):
        with pytest.raises(ValueError, match="innej kompilacji"):
            pw.zloz(pakiet, tmp_path / "wydanie", commit, run_id)
    (pakiet / pw.SETUP).write_bytes(b"podmieniony")
    with pytest.raises(ValueError, match="inny niż w raporcie"):
        pw.zloz(pakiet, tmp_path / "wydanie", "abc", "7")


def test_polecenie_zapisuje_opis(pakiet, tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_SHA", "abc")
    monkeypatch.setenv("GITHUB_RUN_ID", "7")
    opis = tmp_path / "opis.md"
    pw.main(["zloz", "v" + WERSJA, str(pakiet), str(tmp_path / "wydanie"), str(opis)])
    tekst = opis.read_text(encoding="utf-8")
    assert "<zmiany>" not in tekst and pw.sprawdz("v" + WERSJA) in tekst
    assert all("`{}`".format(n) in tekst for n in (*pw.WYDANIE, "SHA256SUMS.txt"))


def test_nazwy_plikow_sa_wszedzie_takie_same():
    instalator = pw.SETUP.removesuffix(".exe")
    for plik, nazwy in {
            "store/publiczna.py": [pw.ZIP],
            "instalator/NaukaPisaniaPubliczna.iss": ["OutputBaseFilename=" + instalator + "\n"],
            "scripts/test_pakietu_e2e.py": [pw.ZIP, pw.SETUP],
            "store/pobierz-nvda.ps1": [pw.ZRODLA_NVDA],
            ".github/workflows/publiczny-test.yml": [
                "dist-publiczne/" + n for n in pw.WYDANIE] + ["name: NaukaPisania-pakiet"],
            ".github/workflows/testy-gotowego-programu.yml": ["name: NaukaPisania-pakiet"],
            }.items():
        tekst = (FOLDER / plik).read_text(encoding="utf-8-sig")
        assert [n for n in nazwy if n not in tekst] == [], plik
