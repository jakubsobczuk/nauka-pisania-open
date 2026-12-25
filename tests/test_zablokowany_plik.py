"""Plik zablokowany na chwilę przez inny program nie traci zawartości.

Dawniej nieudany odczyt wyglądał jak pusty plik i następny zapis kasował
ustawienia, rekordy albo zakładki.
"""

from pathlib import Path

import pytest

import lekcje
import logika
import moje_lekcje
import odczyt
import profile_ucznia
import statystyki
import teksty_z_plikow
import ustawienia as ust

DLUGO = 10 ** 6


@pytest.fixture
def blokada(monkeypatch):
    """blokada(nazwa, ile): tyle odczytów pliku o tej nazwie się nie uda."""
    zostalo = {}
    prawdziwy = Path.read_bytes

    def read_bytes(self):
        if zostalo.get(self.name, 0) > 0:
            zostalo[self.name] -= 1
            raise PermissionError(13, "plik używany przez inny proces")
        return prawdziwy(self)

    monkeypatch.setattr(odczyt, "PRZERWA_S", 0)
    monkeypatch.setattr(Path, "read_bytes", read_bytes)
    return zostalo.__setitem__


@pytest.fixture
def dane(tmp_path):
    logika.ustaw_katalog_danych(tmp_path)
    yield tmp_path
    logika.ustaw_katalog_danych(None)


def test_krotka_blokada_konczy_sie_powodzeniem(tmp_path, blokada):
    plik = tmp_path / "a.txt"
    plik.write_text("treść", encoding="utf-8")
    blokada("a.txt", odczyt.PROBY - 1)
    assert odczyt.tekst(plik) == "treść"


def test_dluga_blokada_i_brak_pliku_to_co_innego(tmp_path, blokada):
    plik = tmp_path / "a.txt"
    with pytest.raises(FileNotFoundError):
        odczyt.tekst(plik)
    plik.write_text("treść", encoding="utf-8")
    blokada("a.txt", DLUGO)
    with pytest.raises(PermissionError):
        odczyt.tekst(plik)


def test_brak_pliku_nie_czeka(tmp_path, monkeypatch):
    monkeypatch.setattr(odczyt.time, "sleep", lambda s: pytest.fail("czekanie"))
    with pytest.raises(FileNotFoundError):
        odczyt.tekst(tmp_path / "nie_ma")


def test_ustawienia_przezywaja_blokade(dane, blokada):
    ust.zmien(logika.sciezka_ustawien(), motyw="ciemny", skala=200, cel_minut=30)
    przed = logika.sciezka_ustawien().read_text(encoding="utf-8")
    blokada("ustawienia.json", DLUGO)

    # Program pokazuje dalej to, co wczytał ostatnio, i niczego nie nadpisuje.
    u = logika.wczytaj_ustawienia()
    assert (u["motyw"], u["skala"], u["cel_minut"]) == ("ciemny", 200, 30)
    u["ostatnia_lekcja"] = 7
    assert logika.zapisz_ustawienia(u) is False
    _, problemy = ust.zmien(logika.sciezka_ustawien(), skala=300)
    assert ust.NIEDOSTEPNY in problemy
    assert "Nie udało się zapisać ustawień." in problemy
    assert logika.sciezka_ustawien().read_text(encoding="utf-8") == przed

    blokada("ustawienia.json", 0)
    nowe, problemy = ust.zmien(logika.sciezka_ustawien(), skala=300)
    assert problemy == []
    assert (nowe["motyw"], nowe["skala"], nowe["cel_minut"]) == ("ciemny", 300, 30)


def test_blokada_od_poczatku_nie_kasuje_ustawien(tmp_path, blokada):
    """Plik był zajęty już przy starcie, więc nie ma czego pamiętać."""
    plik = tmp_path / "ustawienia.json"
    plik.write_text('{"motyw": "zolty"}', encoding="utf-8")
    blokada("ustawienia.json", DLUGO)
    u, problemy = ust.wczytaj(plik)
    assert u == ust.domyslne() and problemy == [ust.NIEDOSTEPNY]
    assert ust.zapisz(u, plik) is False
    assert plik.read_text(encoding="utf-8") == '{"motyw": "zolty"}'


def test_uszkodzony_plik_nadal_mozna_zastapic(tmp_path):
    plik = tmp_path / "ustawienia.json"
    plik.write_text("{zle", encoding="utf-8")
    u, problemy = ust.wczytaj(plik)
    assert problemy == [ust.USZKODZONY]
    assert ust.zapisz(u, plik) is True


def test_rekordy_przezywaja_blokade(dane, blokada):
    for i in range(40):
        assert logika.zapisz_najlepszy_wynik("Lekcja {}".format(i), 98.0, 100.0 + i)
    blokada("wyniki.json", DLUGO)
    assert logika.zapisz_najlepszy_wynik("Nowa", 99.0, 120.0) is False
    assert logika.wczytaj_wyniki() == {}

    blokada("wyniki.json", 0)
    assert len(logika.wczytaj_wyniki()) == 40
    blokada("wyniki.json", 1)  # chwilowa blokada: rekord dochodzi do reszty
    assert logika.zapisz_najlepszy_wynik("Nowa", 99.0, 120.0) is True
    assert len(logika.wczytaj_wyniki()) == 41


def test_zakladki_przezywaja_blokade(tmp_path, blokada):
    zakladki = teksty_z_plikow.Zakladki(tmp_path)
    assert zakladki.zapisz("stary", "ksiazka.txt", 500) is True
    blokada("zakladki.json", DLUGO)
    assert zakladki.zapisz("nowy", "list.txt", 20) is False
    blokada("zakladki.json", 0)
    assert zakladki.przepisane("stary") == 500
    assert zakladki.przepisane("nowy") == 0


def test_krotka_blokada_nie_gubi_historii_ani_profili(dane, blokada):
    assert logika.dodaj_rekord_historii({"lekcja": "A"})
    for czytaj in (logika.wczytaj_historie,
                   lambda: statystyki.wczytaj(dane / "wyniki.jsonl")):
        blokada("wyniki.jsonl", 1)
        assert [w["lekcja"] for w in czytaj()] == ["A"]

    ident = profile_ucznia.Profile(dane).dodaj("Ola")
    blokada("profile_uczniow.json", 1)
    profile = profile_ucznia.Profile(dane)
    assert profile.blad is None and profile.nazwy[ident] == "Ola"


def test_krotka_blokada_nie_gubi_lekcji(tmp_path, blokada):
    (tmp_path / "10_rzedy.txt").write_text("Rząd|asdf jkl", encoding="utf-8")
    (tmp_path / "moje_lekcje.txt").write_text("Moja|ala ola", encoding="utf-8")
    blokada("10_rzedy.txt", 1)
    blokada("moje_lekcje.txt", 2)
    assert lekcje.wczytaj_lekcje_z_katalogu(tmp_path)[0] == ("Rząd", "asdf jkl")
    assert moje_lekcje.wczytaj(tmp_path / "moje_lekcje.txt") == [("Moja", "ala ola")]
