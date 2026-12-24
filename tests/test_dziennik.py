import sys

import dziennik


def zlap():
    try:
        raise ValueError("tajny tekst uzytkownika")
    except ValueError:
        return sys.exc_info()


def test_k3_zapis_bez_tresci(tmp_path):
    assert dziennik.zapisz_wyjatek(*zlap(), tmp_path) is True
    tresc = (tmp_path / "dziennik.log").read_text(encoding="utf-8")
    assert "ValueError" in tresc and "zlap" in tresc
    assert "tajny" not in tresc
    assert str(tmp_path.parent) not in tresc


def test_k3_zly_katalog_nie_rzuca(tmp_path):
    przeszkoda = tmp_path / "plik"
    przeszkoda.write_text("x", encoding="utf-8")
    assert dziennik.zapisz_wyjatek(*zlap(), przeszkoda / "x") is False


def test_k3_rotacja(tmp_path):
    (tmp_path / "dziennik.log").write_text("x" * 210_000, encoding="utf-8")
    dziennik.zapisz_wyjatek(*zlap(), tmp_path)
    assert (tmp_path / "dziennik.old.log").exists()
    assert (tmp_path / "dziennik.log").stat().st_size < 10_000


def test_k3_instalacja_i_przywrocenie(tmp_path):
    poprzedni, wywolania = sys.excepthook, []

    def powiadom():
        wywolania.append(1)
        raise RuntimeError("awaria powiadomienia")

    przywroc = dziennik.zainstaluj(tmp_path, powiadom)
    try:
        sys.excepthook(*zlap())
    finally:
        przywroc()
    assert wywolania == [1]
    assert (tmp_path / "dziennik.log").exists()
    assert sys.excepthook is poprzedni


def test_przerwanie_z_klawiatury_idzie_do_poprzedniego_hooka(tmp_path, monkeypatch):
    odebrane = []
    monkeypatch.setattr(sys, "excepthook", lambda *a: odebrane.append(a[0]))
    przywroc = dziennik.zainstaluj(tmp_path)
    try:
        sys.excepthook(KeyboardInterrupt, KeyboardInterrupt(), None)
    finally:
        przywroc()
    assert odebrane == [KeyboardInterrupt]
    assert not (tmp_path / "dziennik.log").exists()


def test_nie_zapisuje_linii_kodu_zrodlowego(tmp_path):
    dziennik.zapisz_wyjatek(*zlap(), tmp_path)
    tresc = (tmp_path / "dziennik.log").read_text(encoding="utf-8")
    assert "raise" not in tresc
