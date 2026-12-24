import csv
import io
from datetime import datetime

import eksport


def wpis(**inne):
    return dict({"data": "2026-12-21T22:04:05", "lekcja": "Słowa",
                 "czas_s": 30.5, "znaki": 40, "bledy": 2, "celnosc": 95.0,
                 "znaki_na_minute": 78.7,
                 "bledy_znaki": {"ż": 1, " ": 3}}, **inne)


def wiersze(historia):
    return list(csv.reader(io.StringIO(eksport.do_csv(historia)),
                           delimiter=";"))


def test_csv_dla_polskiego_excela():
    naglowek, wiersz = wiersze([wpis()])
    assert naglowek == list(eksport.KOLUMNY)
    assert wiersz == ["2026-12-21", "22:04:05", "Słowa", "lekcja", "30,5",
                      "40", "2", "95", "78,7", "nie",
                      "spacja 3, z z kropką 1"]


def test_csv_nie_wpuszcza_formul():
    for nazwa in ("=1+1", "+cmd", "-2", "@x"):
        assert wiersze([wpis(lekcja=nazwa)])[1][2] == "'" + nazwa
    assert wiersze([wpis(lekcja="a;b\nc")])[1][2] == "a;b\nc"


def test_csv_pomija_smieci_i_oznacza_wklejone():
    dane = wiersze([None, {}, wpis(celnosc="x"), wpis(wklejony=True, data="?")])
    assert len(dane) == 2
    assert dane[1][0] == "" and dane[1][9] == "tak"


def test_txt_czytelny_bez_tabel():
    tekst = eksport.do_txt([wpis(), wpis(tryb="dyktando", wklejony=True)])
    assert tekst.startswith("Wyniki nauki pisania.")
    assert "1. 21 grudnia, 22:04, Słowa: celność 95%, " in tekst
    assert "78,7 znaku na minutę" in tekst
    assert "Tryb: dyktando. Tekst wklejony." in tekst
    assert not set(tekst) & set("|+=─│┌┐└┘\t")


def test_zapis_pliku_z_bom(tmp_path):
    ok, komunikat = eksport.zapisz([wpis()], tmp_path / "w.csv")
    assert ok and komunikat == "Zapisano 1 wynik do pliku w.csv."
    dane = (tmp_path / "w.csv").read_bytes()
    assert dane.startswith(b"\xef\xbb\xbf") and b"\r\r" not in dane
    ok, komunikat = eksport.zapisz([wpis(), wpis()], tmp_path / "W.TXT")
    assert ok and "2 wyniki" in komunikat
    assert b"\r\n" in (tmp_path / "W.TXT").read_bytes()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["W.TXT", "w.csv"]


def test_zapis_odmawia_z_jasnym_komunikatem(tmp_path):
    assert eksport.zapisz([], tmp_path / "w.csv") == (
        False, "Nie ma jeszcze wyników do zapisania.")
    assert not (tmp_path / "w.csv").exists()
    ok, komunikat = eksport.zapisz([wpis()], tmp_path / "w.pdf")
    assert not ok and "CSV albo TXT" in komunikat
    (tmp_path / "zajete.csv").mkdir()
    ok, komunikat = eksport.zapisz([wpis()], tmp_path / "zajete.csv")
    assert not ok and "Nie mogę zapisać pliku zajete.csv" in komunikat
    assert [p.name for p in tmp_path.iterdir()] == ["zajete.csv"]


def test_domyslna_nazwa():
    kiedy = datetime(2026, 12, 21, 22, 4)
    assert eksport.domyslna_nazwa("txt", kiedy) == "wyniki-2026-12-21-2204.txt"
    assert eksport.domyslna_nazwa().endswith(".csv")
