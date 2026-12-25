"""Przebieg ćwiczenia bez okna, więc te testy działają też poza Windows."""

import pytest

import cwiczenie
from cwiczenie import Cwiczenie

TEKST = "ala ma kota"


@pytest.fixture
def zegar(monkeypatch):
    teraz = [1000.0]
    monkeypatch.setattr(cwiczenie.time, "monotonic", lambda: teraz[0])

    def mija(sekundy):
        teraz[0] += sekundy

    return mija


def pisz(c, tekst, ignoruj=False):
    """Znak po znaku od miejsca, w którym skończyło się poprzednie pisanie."""
    for koniec in range(len(c.tekst) + 1, len(tekst) + 1):
        zmiana = c.wpisz(tekst[:koniec], ignoruj)
    return zmiana


def test_dobrze_przepisany_tekst(zegar):
    c = Cwiczenie(TEKST)
    assert not pisz(c, TEKST[:-1]).gotowe
    zegar(6)
    zmiana = pisz(c, TEKST)
    assert zmiana.gotowe and zmiana.koniec_tekstu and zmiana.pozycja == -1
    assert c.zakoncz(len(TEKST), "Koty") == {
        "lekcja": "Koty", "czas_s": 6.0, "znaki": 11, "bledy": 0,
        "bledy_znaki": {}, "celnosc": 100.0, "znaki_na_minute": 110.0}
    assert c.ukonczone


def test_blad_jest_nowy_raz_a_poprawiony_zostaje_w_wyniku(zegar):
    c = Cwiczenie(TEKST)
    pisz(c, "ala")
    pierwszy = c.wpisz("alax")
    assert (pierwszy.pozycja, pierwszy.nowy_blad) == (3, True)
    assert not c.wpisz("alaxx").nowy_blad
    poprawka = c.wpisz("ala")
    assert (poprawka.pozycja, poprawka.przybylo) == (-1, False)
    assert c.bledy == {" ": 1}
    zegar(10)
    pisz(c, TEKST)
    assert c.zakoncz(len(TEKST), "")["celnosc"] == 90.9


def test_przypomina_o_bledzie_co_dziesiec_znakow():
    c = Cwiczenie("a" * 60)
    c.wpisz("x")
    kiedy = [n for n in range(2, 32) if c.wpisz("x" + "a" * (n - 1)).przypomnij]
    assert kiedy == [10, 20, 30]


def test_wielkosc_liter_na_zyczenie():
    c = Cwiczenie("Ala")
    assert c.wpisz("ala").pozycja == 0
    assert c.wpisz("ala", ignoruj=True).gotowe


def test_wklejenie_to_nie_cofniecie_przez_ctrl_z(zegar):
    tekst = "a" * 40
    c = Cwiczenie(tekst)
    pisz(c, tekst[:30])
    zegar(30)
    c.wpisz("")
    assert c.start is None
    c.wpisz(tekst[:30])
    assert c.czas() == 30 and not c.wklejono
    c.wpisz(tekst[:5])
    c.wpisz(tekst[:35])
    assert c.wklejono and c.zakoncz(35, "")["wklejony"]


def test_przerwa_nie_liczy_sie_do_czasu(zegar):
    c = Cwiczenie(TEKST)
    c.zatrzymaj()  # przed pierwszym znakiem nie ma czego zatrzymać
    assert c.przerwa_od is None and c.czas() == 0
    c.wpisz("a")
    zegar(5)
    c.zatrzymaj()
    zegar(60)
    assert c.czas() == 5 and not c.biegnie
    c.zatrzymaj()
    c.wznow()
    zegar(2)
    assert c.czas() == 7 and c.biegnie


def test_pisanie_wznawia_zegar(zegar):
    """Bez tego zgubione zdarzenie okna dałoby czas 0 i celność 0%."""
    c = Cwiczenie(TEKST)
    c.wpisz("a")
    zegar(5)
    c.zatrzymaj()
    zegar(60)
    c.wpisz("a")  # ten sam tekst, na przykład po zapisie ustawień
    assert not c.biegnie
    pisz(c, TEKST)
    zegar(1)
    assert c.czas() == 6 and c.zakoncz(len(TEKST), "")["celnosc"] == 100


def test_tryb_na_czas_odlicza_od_pierwszego_znaku(zegar):
    c = Cwiczenie(TEKST, limit=60)
    zegar(20)
    assert c.stan("") == "Wpisano 0 z 11 znaków. Czas: pozostało 60 s."
    c.wpisz("al")
    zegar(12.5)
    assert c.stan("al") == ("Wpisano 2 z 11 znaków. Bez błędu. "
                            "Czas: pozostało 48 s.")
    assert c.na_zywo() == ("Tryb na czas: pozostało 48 s | Celność: 100.0%, "
                           "prędkość: 9.6 znak/min | wpisano 2 z 11 znaków")
    c.zakoncz(2, "")
    assert (c.odliczanie, c.limit) == (0, 60)
    assert "Czas" not in c.stan("al")


def test_dyktando_nie_zdradza_tekstu(zegar):
    c = Cwiczenie(TEKST, dyktando=True)
    assert c.ze_sluchu
    c.wpisz("alx m")
    assert c.stan("alx m") == "Wpisano 5 z 11 znaków."
    assert c.nastepne_slowo("alx m") == "ma"
    assert c.nastepne_slowo("alx ma ") == "kota"
    assert c.nastepne_slowo("alx ma kota ") == ""
    c.wpisz("alx ma kota")
    zegar(30)
    porownanie, wpis = c.zakoncz_dyktando("alx ma kota", "Koty")
    assert (porownanie["zgodne"], porownanie["slowa"]) == (2, 3)
    assert (wpis["tryb"], wpis["czas_s"], wpis["znaki_na_minute"]) == (
        "dyktando", 30.0, 22.0)
    assert wpis["celnosc"] == porownanie["celnosc"] < 100
    assert wpis["bledy_znaki"] == {"a": 1}
    assert not c.ze_sluchu and c.dyktando


@pytest.mark.parametrize("tekst, opis, slowo", [
    ("", "", "ala"),
    ("al", "Bez błędu.", "a"),
    ("ala mx", "Ctrl+E cofa do błędu.", "a"),
    ("ala ma kotaa", "Za dużo znaków. Ctrl+E usuwa nadmiar.", ""),
])
def test_opis_bledu_i_nastepne_slowo(tekst, opis, slowo):
    c = Cwiczenie(TEKST)
    assert c.opis_bledu(tekst).endswith(opis)
    assert c.nastepne_slowo(tekst) == slowo
