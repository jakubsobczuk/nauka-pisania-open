import pytest

from tekst_wlasny import oczysc


@pytest.mark.parametrize("wejscie, wyjscie, zmiana", [
    ("Ala ma kota.", "Ala ma kota.", False),
    ("„Tak” – rzekł…", '"Tak" - rzekł...', True),
    ("to\u00a0jest\tto\r\n\r\ntu", "to jest to tu", False),
    ("nie\u00adwi\u200bdoczne\ufeff", "niewidoczne", False),
    ("super 😀👍🏽 dzień ❤️", "super dzień", True),
    ("zażółć GĘŚLĄ jaźń", "zażółć GĘŚLĄ jaźń", False),
    ("z\u0307o\u0301", "żó", False),
    ("café über Ångström", "cafe uber Angstrom", True),
    ("½ → ﬁlm ≠ § 5", "1/2 -> film != 5", True),
    ("привет", "", True),
    ("cena 5 € + 2% = @#$^&*[]{}|\\", "cena 5 € + 2% = @#$^&*[]{}|\\", False),
    ("", "", False),
    (" \n ", "", False),
    ("😀", "", True),
])
def test_oczysc(wejscie, wyjscie, zmiana):
    assert oczysc(wejscie) == (wyjscie, zmiana)


def test_drugie_czyszczenie_nic_nie_zmienia():
    raz, _ = oczysc("„a”  —  ’b’ … 😀 «c»")
    assert oczysc(raz) == (raz, False)


def test_kazdy_znak_da_sie_wpisac():
    from tekst_wlasny import DOZWOLONE
    for numer in range(0x3000):
        wynik, _ = oczysc("a" + chr(numer) + "b")
        assert set(wynik) <= DOZWOLONE | {" "}, hex(numer)
