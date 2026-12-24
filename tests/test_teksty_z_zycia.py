"""K22, K26: dziesięć lekcji "z życia", przed i po przeniesieniu do lekcje."""

import string
from pathlib import Path

import pytest

import lekcje

PROJEKT = Path(__file__).resolve().parents[1]
NOWY = PROJEKT / "lekcje" / "60_teksty_z_zycia.txt"  # po P38
PLIK = (NOWY if NOWY.exists()
        else PROJEKT / "lekcje_dodatkowe" / "10_teksty_z_zycia.txt")
LEKCJE = lekcje._czytaj_plik_lekcji(PLIK)
# Znaki dostępne na polskiej klawiaturze programisty, bez pionowej kreski.
DOZWOLONE = (set(string.ascii_letters + string.digits + string.punctuation
                 + " ąćęłńóśźżĄĆĘŁŃÓŚŹŻ") - {"|"})


def test_dziesiec_lekcji_i_zadna_linia_nie_ginie():
    assert len(LEKCJE) == 10
    assert len(PLIK.read_text(encoding="utf-8").strip().splitlines()) == 10


@pytest.mark.parametrize("nazwa, tekst", LEKCJE,
                         ids=[nazwa for nazwa, _ in LEKCJE])
def test_dlugosc_i_znaki(nazwa, tekst):
    assert 150 <= len(tekst) <= 400
    assert not set(tekst) - DOZWOLONE
    assert "  " not in tekst


def test_nazwy_nie_powtarzaja_sie_i_nie_ma_ich_w_kursie():
    nazwy = [nazwa.casefold() for nazwa, _ in LEKCJE]
    assert len(set(nazwy)) == len(nazwy)
    inne = {nazwa.casefold() for nazwa, _ in lekcje._ZAPAS}
    for plik in (*PROJEKT.glob("lekcje/*.txt"),
                 *PROJEKT.glob("lekcje_dodatkowe/*.txt")):
        if plik != PLIK:
            inne |= {n.casefold() for n, _ in lekcje._czytaj_plik_lekcji(plik)}
    assert not set(nazwy) & inne
