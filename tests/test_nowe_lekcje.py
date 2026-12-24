"""Weryfikacja wszystkich nowych kategorii i ich widoczności w programie."""
from pathlib import Path
import pytest
import lekcje
ROOT = Path(__file__).resolve().parents[1]
PLIKI = sorted(f for f in (ROOT / "lekcje").glob("*.txt") if int(f.stem.split("_")[0]) >= 128)

@pytest.mark.parametrize("plik", PLIKI, ids=lambda p: p.stem)
def test_lekcja_jest_w_programie(plik):
    rekordy = lekcje._czytaj_plik_lekcji(plik)
    assert len(rekordy) == 4
    assert len({n for n, _ in rekordy}) == 4
    for nazwa, tekst in rekordy:
        assert ": " in nazwa and nazwa.split(": ", 1)[1].strip()
        assert 10 <= len(tekst) <= 400 and tekst.isprintable()
        assert "  " not in tekst and "|" not in tekst
        assert (nazwa, tekst) in lekcje.LEKCJE_PROGRAMU

def test_komplet_nowych_lekcji():
    assert len(PLIKI) == 48
    assert len(lekcje.LEKCJE_PROGRAMU) == 582
    assert len({n for n, _ in lekcje.LEKCJE_PROGRAMU}) == 582
