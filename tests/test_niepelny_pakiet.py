"""Sam plik EXE bez biblioteki NVDA mówi innym głosem i nie pisze na brajlu.

Kto pobrał tylko EXE, ma się o tym dowiedzieć, zanim zacznie ćwiczyć.
"""

import random

import pytest

import edukacja
import main
import wariant_publiczny


def _exe(monkeypatch, folder):
    monkeypatch.setattr(wariant_publiczny.sys, "frozen", True, raising=False)
    monkeypatch.setattr(wariant_publiczny.sys, "executable",
                        str(folder / "NaukaPisania.exe"))


def test_brak_biblioteki_tylko_w_gotowym_programie(tmp_path, monkeypatch):
    assert not wariant_publiczny.brakuje_dll()  # uruchomienie ze źródeł
    _exe(monkeypatch, tmp_path)
    assert wariant_publiczny.brakuje_dll()
    (tmp_path / "nvdaControllerClient.dll").write_bytes(b"MZ")
    assert not wariant_publiczny.brakuje_dll()


@pytest.mark.parametrize("brak, czytnik, ile", [
    (True, True, 1), (True, False, 0), (False, True, 0)])
def test_ostrzezenie_przed_ekranem_startowym(monkeypatch, brak, czytnik, ile):
    kolejno = []

    class Okno:
        def pokaz_start(self, start_programu):
            kolejno.append("start")

    monkeypatch.setattr(wariant_publiczny, "brakuje_dll", lambda: brak)
    monkeypatch.setattr(wariant_publiczny, "czytnik_ekranu", lambda: czytnik)
    monkeypatch.setattr(main.wx, "MessageBox",
                        lambda tekst, *a: kolejno.append(tekst))
    main.otworz_start(Okno())
    assert kolejno == [wariant_publiczny.BRAK_DLL] * ile + ["start"]


def test_ostrzezenie_mowi_co_zrobic():
    assert "nvdaControllerClient.dll" in wariant_publiczny.BRAK_DLL
    assert "brajlowskim" in wariant_publiczny.BRAK_DLL
    assert "Pobierz instalator" in wariant_publiczny.BRAK_DLL


@pytest.mark.parametrize("temat", edukacja.QUIZ)
def test_quizu_nie_da_sie_zdac_z_pamieci_miejsc(temat):
    miejsca, pierwsze = set(), set()
    for ziarno in range(40):
        quiz = edukacja.losowy_quiz(temat, random.Random(ziarno))
        assert {(p, d) for p, d, _ in quiz} == {q[:2] for q in edukacja.QUIZ[temat]}
        pierwsze.add(quiz[0][0])
        for pytanie, dobra, odpowiedzi in quiz:
            wzor = next(q for q in edukacja.QUIZ[temat] if q[0] == pytanie)
            assert sorted(odpowiedzi) == sorted(wzor[1:])
            miejsca.add(odpowiedzi.index(dobra))
    assert miejsca == {0, 1, 2}
    assert len(pierwsze) > 1
