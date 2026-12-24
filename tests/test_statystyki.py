import json
from datetime import date, datetime

import pytest

import statystyki as z


def wpis(data="2026-12-21T22:00:00", celnosc=90.0, predkosc=60.0, **inne):
    return dict({"data": data, "lekcja": "Cyfry", "czas_s": 30, "znaki": 30,
                 "bledy": 3, "celnosc": celnosc,
                 "znaki_na_minute": predkosc}, **inne)


@pytest.mark.parametrize("ile,forma", [
    (0, "lekcji"), (1, "lekcja"), (2, "lekcje"), (4, "lekcje"), (5, "lekcji"),
    (12, "lekcji"), (14, "lekcji"), (21, "lekcji"), (22, "lekcje"),
    (112, "lekcji")])
def test_odmiana(ile, forma):
    assert z.odmien(ile, "lekcja", "lekcje", "lekcji") == forma


def test_liczby_i_czas_po_polsku():
    assert z.liczba(95.55) in ("95,5", "95,6")
    assert z.liczba(80.0) == "80"
    assert z.liczba(-0.0) == "0"
    assert z.czas_po_polsku(0) == "0 sekund"
    assert z.czas_po_polsku(61) == "1 minuta 1 sekunda"
    assert z.czas_po_polsku(3900) == "1 godzina 5 minut"
    assert z.czas_po_polsku(120) == "2 minuty"


def test_data_po_polsku():
    assert z.data_po_polsku("2026-12-21T22:04:05") == "21 grudnia, 22:04"
    assert z.data_po_polsku(date(2026, 1, 3)) == "3 stycznia"
    for zla in (None, "?", "2026-13-45", 7):
        assert z.data_po_polsku(zla) == "brak daty"


def test_smieci_i_wklejone_sa_pomijane():
    historia = [None, 5, "x", {}, wpis(celnosc="abc"), wpis(celnosc=101),
                wpis(celnosc=float("nan")), wpis(predkosc=-1),
                wpis(celnosc=True), wpis(wklejony=True), wpis(celnosc=80)]
    assert [w["celnosc"] for w in z.poprawne_wpisy(historia)] == [80.0]
    assert len(z.poprawne_wpisy(historia, z_wklejonymi=True)) == 2
    assert z.podsumowanie(historia)["liczba"] == 1


def test_uszkodzone_pola_wpisu_nie_wywalaja():
    zly = wpis(data=5, lekcja=["x"], czas_s="?", znaki=None, bledy=-3,
               bledy_znaki={"a": "2", "bb": 4, "c": -1, "d": None}, tryb=1)
    w = z.poprawne_wpisy([zly])[0]
    assert (w["data"], w["lekcja"], w["czas_s"], w["znaki"], w["bledy"],
            w["tryb"]) == (None, "?", 0.0, 0, 0, "")
    assert w["bledy_znaki"] == {"a": 2}
    assert "brak daty" in dict(z.sekcje_raportu([zly]))["Celność"]


def test_podsumowanie_i_grupy():
    historia = [
        wpis("2026-12-19T10:00:00", 80, 40),
        wpis("2026-12-20T10:00:00", 90, 60, lekcja="Słowa"),
        wpis("2026-12-20T11:00:00", 100, 50),
    ]
    dane = z.podsumowanie(historia)
    assert dane["liczba"] == 3
    assert dane["celnosc_srednia"] == 90.0
    assert dane["celnosc_najlepsza"] == 100
    assert dane["czas_s"] == 90
    lekcje = z.wedlug_lekcji(historia)
    assert [(x["lekcja"], x["liczba"]) for x in lekcje] == [
        ("Cyfry", 2), ("Słowa", 1)]
    assert lekcje[0]["ostatnia"]["celnosc"] == 100
    assert [x["liczba"] for x in z.wedlug_dni(historia)] == [1, 2]


def test_dni_z_rzedu():
    historia = [wpis("2026-12-18T10:00:00"), wpis("2026-12-20T10:00:00"),
                wpis("2026-12-21T10:00:00")]
    assert z.dni_z_rzedu(historia, date(2026, 12, 21)) == 2
    assert z.dni_z_rzedu(historia, date(2026, 12, 22)) == 2
    assert z.dni_z_rzedu(historia, date(2026, 12, 23)) == 0
    assert z.dni_z_rzedu([], date(2026, 12, 21)) == 0


def test_trudne_znaki_i_ostatnie_sesje():
    historia = [wpis(bledy_znaki={"a": 5}), wpis(bledy_znaki={" ": 2}),
                wpis(bledy_znaki={" ": 1, "ż": 1})]
    assert z.trudne_znaki(historia) == [("a", 5), (" ", 3), ("ż", 1)]
    assert z.trudne_znaki(historia, ostatnie=2) == [(" ", 3), ("ż", 1)]
    assert z.trudne_znaki(historia, n=0) == []
    opis = z.opis_trudnych_znakow(z.trudne_znaki(historia))
    assert "spacja (3 błędy)" in opis and "z z kropką (1 błąd)" in opis
    assert "a (5 błędów)" in opis


def test_wykres_bez_rysowania_znakami():
    tekst = z.wykres_tekstowy([("pon", 80), ("wt", 90), ("śr", 85)],
                              "Celność", "%")
    linie = tekst.split("\n")
    assert linie[0] == "Celność, 3 wyniki."
    assert linie[1] == ("Najniżej 80%, najwyżej 90%. "
                        "Od pierwszego do ostatniego: wzrost o 5.")
    assert linie[2] == "1 z 3, pon: 80%."
    assert linie[3] == "2 z 3, wt: 90%, o 10 więcej."
    assert linie[4] == "3 z 3, śr: 85%, o 5 mniej."
    assert not set(tekst) & set("█▓▒░▁▂▃▅▇*#=|")


def test_wykres_pusty_i_jeden_punkt():
    assert z.wykres_tekstowy([], "Celność") == "Celność: brak danych."
    assert z.wykres_tekstowy([("dziś", 5)], "Czas").split("\n") == [
        "Czas, 1 wynik.", "1 z 1, dziś: 5."]


def test_raport_w_krotkich_czesciach():
    historia = [wpis("2026-12-21T10:{:02d}:00".format(i)) for i in range(50)]
    sekcje = z.sekcje_raportu(historia, date(2026, 12, 21))
    assert [t for t, _ in sekcje] == ["Podsumowanie", "Celność", "Prędkość",
                                     "Dni"]
    assert all(len(tekst) < 700 for _, tekst in sekcje)
    assert z.sekcje_raportu([])[0][1].startswith("Brak zapisanych")
    assert len(z.sekcje_raportu([])) == 1
    assert len(z.sekcje_raportu(historia, ostatnie=0)) == 1


def test_opis_lekcji():
    historia = [wpis(celnosc=80), wpis(celnosc=95.5)]
    opis = z.opis_lekcji(historia, "Cyfry")
    assert "2 podejścia" in opis and "Ostatnio celność 95,5%" in opis
    assert z.opis_lekcji(historia, "Nic") == "Lekcja Nic: brak wyników."


def test_wczytaj_pomija_zle_linie(tmp_path):
    plik = tmp_path / "wyniki.jsonl"
    plik.write_bytes(json.dumps(wpis()).encode() + b"\n42\n{zle\n\xff\xfe\n")
    assert len(z.wczytaj(plik)) == 1
    assert z.wczytaj(tmp_path / "brak") == []
    assert z.wczytaj(tmp_path) == []


def test_tempo_slowami_bez_skrotow():
    assert z.tempo(1) == "1 znak na minutę"
    assert z.tempo(22) == "22 znaki na minutę"
    assert z.tempo(60) == "60 znaków na minutę"
    assert z.tempo(60.5) == "60,5 znaku na minutę"
    historia = [wpis(predkosc=60)]
    for tekst in (z.opis_podsumowania(historia), z.opis_lekcji(historia, "Cyfry")):
        assert "zn/min" not in tekst and "60 znaków na minutę" in tekst

def test_gra_nie_zaniza_srednich_ale_uczy_znakow():
    lekcja = wpis(predkosc=100.0, celnosc=90.0)
    gra = wpis(predkosc=10.0, celnosc=50.0, tryb="klawiatura",
               bledy_znaki={"f": 3})
    dane = z.podsumowanie([lekcja, gra])
    assert (dane["liczba"], dane["predkosc_srednia"],
            dane["celnosc_srednia"]) == (1, 100.0, 90.0)
    assert z.trudne_znaki([lekcja, gra]) == [("f", 3)]
    dzien = date(2026, 12, 21)
    assert z.dni_z_rzedu([gra], dzien) == 1
    assert "Czas ćwiczeń dzisiaj: 1 minuta." in z.opis_podsumowania(
        [lekcja, gra], dzien)


def test_sama_gra_to_nie_brak_wynikow():
    dzien = date(2026, 12, 22)
    gra = {"data": "2026-12-22T10:00:00", "tryb": "klawiatura",
           "celnosc": 80, "znaki_na_minute": 12, "czas_s": 120}
    assert z.opis_podsumowania([gra], dzien).split("\n") == [
        "Nie ma jeszcze wyników lekcji.",
        "Czas ćwiczeń dzisiaj: 2 minuty.",
        "Dni z rzędu: 1."]


def test_gra_z_lekcja_i_brak_wpisow():
    dzien = date(2026, 12, 22)
    gra = {"data": "2026-12-22T10:00:00", "tryb": "klawiatura",
           "celnosc": 80, "znaki_na_minute": 12, "czas_s": 60}
    lekcja = {"data": "2026-12-22T11:00:00", "lekcja": "a", "celnosc": 100,
              "znaki_na_minute": 50, "czas_s": 60}
    linie = z.opis_podsumowania([gra, lekcja], dzien).split("\n")
    assert "Liczba sesji: 1." in linie
    assert "Czas ćwiczeń dzisiaj: 2 minuty." in linie
    assert z.opis_podsumowania([], dzien).startswith("Brak zapisanych wyników")


def _z_dnia(dzien, celnosc=90, predkosc=60, **inne):
    return dict({"data": "2026-12-{:02}T10:00:00".format(dzien),
                 "lekcja": "A", "celnosc": celnosc,
                 "znaki_na_minute": predkosc, "czas_s": 60}, **inne)


def test_tydzien_porownany_z_poprzednim():
    historia = [_z_dnia(10, 90, 60), _z_dnia(20, 96, 55), _z_dnia(22, 96, 55)]
    linie = z.opis_tygodnia(historia, date(2026, 12, 22)).split("\n")
    assert linie[0].startswith("Czas ćwiczeń: ")
    assert linie[1] == "Dni z ćwiczeniami: 2 z 7, tydzień wcześniej 1."
    assert linie[2] == ("Średnia celność: 96%, o 6 punktów lepiej "
                        "niż tydzień wcześniej.")
    assert linie[3].endswith(
        "o 5 znaków na minutę wolniej niż tydzień wcześniej.")


@pytest.mark.parametrize("o_ile, fraza", [
    (1, "o 1 znak na minutę"), (2, "o 2 znaki na minutę"),
    (5, "o 5 znaków na minutę"), (12, "o 12 znaków na minutę"),
    (22, "o 22 znaki na minutę"),
])
def test_tydzien_predkosc_w_znakach_na_minute(o_ile, fraza):
    for teraz, slowo in ((100 + o_ile, "szybciej"), (100 - o_ile, "wolniej")):
        historia = [_z_dnia(10, 90, 100), _z_dnia(22, 90, teraz)]
        linia = z.opis_tygodnia(historia, date(2026, 12, 22)).split("\n")[3]
        assert linia.endswith(
            "{} {} niż tydzień wcześniej.".format(fraza, slowo))
        assert "punkt" not in linia


def test_tydzien_bez_roznicy():
    historia = [_z_dnia(10, 90, 100), _z_dnia(22, 90, 100)]
    linie = z.opis_tygodnia(historia, date(2026, 12, 22)).split("\n")
    for linia in linie[2:]:
        assert linia.endswith("tyle samo co tydzień wcześniej.")


def test_tydzien_bez_porownania_bez_cwiczen_i_sama_gra():
    dzis = date(2026, 12, 22)
    sam = z.opis_tygodnia([_z_dnia(22)], dzis)
    assert "wcześniej" not in sam
    dawno = z.opis_tygodnia([_z_dnia(10)], dzis)
    assert dawno.startswith("W ostatnich 7 dniach bez ćwiczeń.")
    gra = z.opis_tygodnia([_z_dnia(22, tryb="klawiatura")], dzis)
    assert "celność" not in gra
    assert z.opis_tygodnia([_z_dnia(1)], dzis) is None
    assert z.opis_tygodnia([], dzis) is None


def test_podsumowanie_krotkie_i_od_dzisiaj():
    """Na słuch: dzisiaj na początku, najwyżej trzy trudne znaki."""
    dzien = date(2026, 12, 22)
    wpis = _z_dnia(22, bledy_znaki={"a": 5, "b": 4, "c": 3, "d": 2, "e": 1})
    linie = z.opis_podsumowania([wpis], dzien).split("\n")
    assert linie[0].startswith("Czas ćwiczeń dzisiaj: ")
    assert linie[1].startswith("Dni z rzędu: ")
    assert linie[-1].count("błęd") + linie[-1].count("błąd") == 3
    assert sum(len(x.split()) for x in linie) <= 48
