import plan_nauki
from tekst_ukonczenia import tekst_ukonczenia

ZAL = plan_nauki.PROG_ZALICZENIA


def test_zaliczona_lekcja():
    t = tekst_ukonczenia(ZAL + 1, 120, rekord=False)
    assert t.startswith("Lekcja ukończona i zaliczona!")


def test_niezaliczona_lekcja_podaje_prog_na_poczatku():
    t = tekst_ukonczenia(ZAL - 10, 120, rekord=False)
    assert t.startswith("Koniec.")
    assert "do zaliczenia {}%".format(ZAL) in t


def test_nowy_rekord_tylko_gdy_nie_pierwszy():
    assert "Nowy rekord" in tekst_ukonczenia(ZAL + 1, 100, rekord=True)
    assert "Nowy rekord" not in tekst_ukonczenia(
        ZAL + 1, 100, rekord=True, pierwszy=True)


def test_brak_rekordu_podaje_najlepszy_wynik():
    t = tekst_ukonczenia(ZAL + 1, 100, rekord=False, najlepsze=(99.0, 150.0))
    assert "najlepszy wynik" in t
    assert "Nowy rekord" not in t


def test_wklejony_tekst_nie_liczy_sie_do_rekordu():
    t = tekst_ukonczenia(100.0, 300.0, wklejono=True)
    assert "wklejony" in t
    assert "zaliczona" not in t and "Koniec." not in t


def test_tryb_na_czas_nie_zmienia_rekordu():
    t = tekst_ukonczenia(ZAL - 20, 100, limit_sesji=True)
    assert t.startswith("Lekcja ukończona!")
    assert "rekord" not in t and "najlepszy" not in t


def test_komunikat_to_pelne_zdanie_bez_podwojnych_spacji():
    for kwargs in ({"rekord": True}, {"rekord": False, "najlepsze": (90.0, 100.0)},
                   {"wklejono": True}, {"limit_sesji": True}):
        t = tekst_ukonczenia(ZAL + 2, 111.0, **kwargs)
        assert t.endswith((".", "!")), t
        assert "  " not in t and t.isprintable()
