import sys

import dziennik
import main


class Okno:
    def __init__(self):
        self.komunikaty = []

    def komunikat(self, tekst, mow=False):
        self.komunikaty.append((tekst, mow))


def test_p18_powiadomienie_najwyzej_raz_na_minute():
    okno, czas = Okno(), [100.0]
    powiadom = main.powiadamiacz(lambda: okno, zegar=lambda: czas[0])
    powiadom()
    czas[0] = 130.0
    powiadom()
    assert len(okno.komunikaty) == 1
    assert okno.komunikaty[0][1] is True
    assert "zapisałem go w dzienniku" in okno.komunikaty[0][0]
    czas[0] = 161.0
    powiadom()
    assert len(okno.komunikaty) == 2


def test_p18_bez_okna_pokazuje_okienko(monkeypatch):
    pokazane = []
    monkeypatch.setattr(main.wx, "MessageBox", lambda *a, **k: pokazane.append(a[0]))
    main.powiadamiacz(lambda: None)()
    assert len(pokazane) == 1 and "dziennik.log" in pokazane[0]


def test_p18_dwa_bledy_jeden_komunikat(tmp_path):
    okno = Okno()
    przywroc = dziennik.zainstaluj(tmp_path, main.powiadamiacz(lambda: okno))
    try:
        for _ in range(2):
            try:
                raise ValueError("x")
            except ValueError:
                sys.excepthook(*sys.exc_info())
    finally:
        przywroc()
    tresc = (tmp_path / "dziennik.log").read_text(encoding="utf-8")
    assert tresc.count("ValueError") == 2
    assert len(okno.komunikaty) == 1


import jedna_kopia
import pytest


class _RuszylP39(Exception):
    pass


def _p39_bez_okna(monkeypatch, uchwyt):
    def start(*_):
        raise _RuszylP39

    pokazane = []
    monkeypatch.setattr(jedna_kopia, "zajmij", lambda: uchwyt)
    monkeypatch.setattr(jedna_kopia, "pokaz_dzialajaca", lambda: pokazane.append(1))
    monkeypatch.setattr(main.motyw, "ostre_czcionki", start)
    monkeypatch.setattr(main.wx, "App", start)
    return pokazane


def test_p39_drugi_program_pokazuje_pierwszy_i_konczy(monkeypatch):
    pokazane = _p39_bez_okna(monkeypatch, None)
    main.main()
    assert pokazane == [1]


@pytest.mark.parametrize("uchwyt", [0, 5])
def test_p39_pierwszy_program_rusza(monkeypatch, uchwyt):
    pokazane = _p39_bez_okna(monkeypatch, uchwyt)
    with pytest.raises(_RuszylP39):
        main.main()
    assert pokazane == []
