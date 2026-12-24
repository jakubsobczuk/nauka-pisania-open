"""Testy logiki nauki pisania (logika.py) i lekcji (lekcje.py).

Uruchom: python -m pytest
"""

import logika
import lekcje


def test_porownaj_wszystko_dobrze():
    assert logika.porownaj("ala", "ala") == (3, 0)


def test_porownaj_jeden_blad():
    assert logika.porownaj("alb", "ala") == (2, 1)


def test_porownaj_dodatkowe_znaki_sa_bledami():
    assert logika.porownaj("alaa", "ala") == (3, 1)


def test_porownaj_pusty_wpis():
    assert logika.porownaj("", "ala") == (0, 0)


def test_porownaj_ignoruje_wielkosc():
    assert logika.porownaj("ALA", "ala", ignoruj_wielkosc=True) == (3, 0)


def test_pierwszy_blad_zna_miejsce():
    assert logika.pierwszy_blad("alb", "ala") == 2


def test_pierwszy_blad_brak_bledow():
    assert logika.pierwszy_blad("ala", "ala") == -1


def test_pierwszy_blad_za_duzo_znakow():
    assert logika.pierwszy_blad("alaa", "ala") == 3


def test_statystyki_celnosc_i_prędkość():
    celnosc, na_minute = logika.statystyki(czas_s=60, znaki=100, bledy=10)
    assert celnosc == 90.0
    assert na_minute == 100.0


def test_statystyki_zero_czas():
    assert logika.statystyki(0, 10, 0) == (0.0, 0.0)


def test_statystyki_zero_znakow():
    assert logika.statystyki(10, 0, 0) == (0.0, 0.0)


def test_postepy_zapis_i_odczyt(tmp_path):
    sciezka = tmp_path / "postepy.jsonl"
    logika.dodaj_postep({"lekcja": "A", "celnosc": 90.0}, sciezka)
    logika.dodaj_postep({"lekcja": "B", "celnosc": 80.0}, sciezka)
    wpisy = logika.wczytaj_postepy(sciezka)
    assert len(wpisy) == 2
    assert wpisy[0]["lekcja"] == "A"
    assert "data" in wpisy[0]


def test_postepy_brak_pliku(tmp_path):
    assert logika.wczytaj_postepy(tmp_path / "brak.jsonl") == []


def test_podsumowanie_postepow():
    wpisy = [{"celnosc": 90.0, "znaki_na_minute": 100.0},
             {"celnosc": 70.0, "znaki_na_minute": 50.0}]
    assert logika.podsumowanie_postepow(wpisy) == (80.0, 75.0)


def test_podsumowanie_puste():
    assert logika.podsumowanie_postepow([]) == (0.0, 0.0)


def test_lekcje_maja_teksty():
    from lekcje import LEKCJE, nazwy_lekcji, tekst_lekcji
    assert len(LEKCJE) >= 7
    nazwy = nazwy_lekcji()
    assert len(nazwy) == len(set(nazwy))
    # lekcje z plików są pierwsze, zapasowe na końcu; wszystkie mają tekst
    assert tekst_lekcji(0) == LEKCJE[0][1]
    assert all(tekst_lekcji(i).strip() for i in range(len(LEKCJE)))


def test_komunikat_bledu():
    assert logika.komunikat_bledu(4, "f", "g") == (
        "Błąd na pozycji 5: ma być 'f', jest 'g'.")


def test_ustawienia_domyślne_brak_pliku(tmp_path):
    assert logika.wczytaj_ustawienia(tmp_path / "brak.json") == dict(
        logika.DOMYSLNE_USTAWIENIA)


def test_ustawienia_zapis_i_odczyt(tmp_path):
    sciezka = tmp_path / "ustawienia.json"
    logika.zapisz_ustawienia({"ostatnia_lekcja": 4}, sciezka)
    assert logika.wczytaj_ustawienia(sciezka)["ostatnia_lekcja"] == 4


def test_ustawienia_uszkodzony_plik(tmp_path):
    sciezka = tmp_path / "ustawienia.json"
    sciezka.write_text("nie json", encoding="utf-8")
    assert logika.wczytaj_ustawienia(sciezka)["ostatnia_lekcja"] == 0


def test_wyniki_brak_pliku(tmp_path):
    assert logika.wczytaj_wyniki(tmp_path / "brak.json") == {}


def test_najlepszy_wynik_pierwszy_i_drugi_rekord(tmp_path):
    sciezka = tmp_path / "wyniki.json"
    assert logika.zapisz_najlepszy_wynik("A", 90.0, 50.0, sciezka) is True
    assert logika.zapisz_najlepszy_wynik("A", 80.0, 99.0, sciezka) is False
    assert logika.zapisz_najlepszy_wynik("A", 95.0, 10.0, sciezka) is True
    assert logika.wczytaj_wyniki(sciezka)["A"] == (95.0, 10.0)


def test_najlepszy_wynik_rowna_celnosc_wyzsza_predkosc(tmp_path):
    sciezka = tmp_path / "wyniki.json"
    logika.zapisz_najlepszy_wynik("B", 90.0, 50.0, sciezka)
    assert logika.zapisz_najlepszy_wynik("B", 90.0, 60.0, sciezka) is True
    assert logika.wczytaj_wyniki(sciezka)["B"] == (90.0, 60.0)


def test_wyniki_uszkodzony_plik(tmp_path):
    sciezka = tmp_path / "wyniki.json"
    sciezka.write_text("nie json", encoding="utf-8")
    assert logika.wczytaj_wyniki(sciezka) == {}


def test_lekcje_maja_unikalne_nazwy():
    nazwy = lekcje.nazwy_lekcji()
    assert len(nazwy) == len(set(nazwy))


def test_lekcje_maja_tekst():
    for i in range(len(lekcje.LEKCJE)):
        assert len(lekcje.tekst_lekcji(i).strip()) > 0


def test_opis_najlepszych_wynikow_pusto():
    assert logika.opis_najlepszych_wynikow({}) == ""


def test_opis_najlepszych_wynikow_tekst():
    opis = logika.opis_najlepszych_wynikow({"A": (95.0, 60.0), "B": (80.5, 40.0)})
    assert "A: 95.0% celności, 60.0 znak/min" in opis
    assert "B: 80.5% celności, 40.0 znak/min" in opis


def test_najlepszy_wynik_zero_zero_nie_jest_rekordem(tmp_path):
    """Wynik 0%/0 (np. wklejony cały tekst) nie tworzy rekordu."""
    sciezka = tmp_path / "wyniki.json"
    assert logika.zapisz_najlepszy_wynik("A", 0.0, 0.0, sciezka) is False
    assert not sciezka.exists()
    assert logika.wczytaj_wyniki(sciezka) == {}


def test_katalog_danych_override(tmp_path):
    """ustaw_katalog_danych kieruje zapis wszystkich plików danych."""
    logika.ustaw_katalog_danych(tmp_path)
    try:
        assert logika.sciezka_wynikow() == tmp_path / "wyniki.json"
        assert logika.sciezka_postepow() == tmp_path / "postepy.jsonl"
        assert logika.sciezka_ustawien() == tmp_path / "ustawienia.json"
        logika.zapisz_ustawienia({"ostatnia_lekcja": 3})
        assert logika.wczytaj_ustawienia()["ostatnia_lekcja"] == 3
        logika.dodaj_postep({"lekcja": "X"})
        assert len(logika.wczytaj_postepy()) == 1
        assert logika.zapisz_najlepszy_wynik("L", 50.0, 10.0) is True
        assert logika.wczytaj_wyniki()["L"] == (50.0, 10.0)
        assert (tmp_path / "ustawienia.json").exists()
        assert (tmp_path / "postepy.jsonl").exists()
        assert (tmp_path / "wyniki.json").exists()
    finally:
        logika.ustaw_katalog_danych(None)


def test_katalog_danych_powrot_do_domyślnego():
    """Po zresetowaniu ścieżki wskazują katalog skryptu."""
    logika.ustaw_katalog_danych(None)
    from pathlib import Path
    baza = Path(logika.__file__).resolve().parent
    assert logika.sciezka_wynikow().parent == baza
    assert logika.sciezka_postepow().parent == baza
    assert logika.sciezka_ustawien().parent == baza


def test_postepy_jedna_uszkodzona_linia(tmp_path):
    """Uszkodzona linia jest pomijana; poprawne wpisy wracają bez wyjątku."""
    sciezka = tmp_path / "postepy.jsonl"
    sciezka.write_text(
        '{"lekcja": "A", "celnosc": 90.0}\nnie json\n'
        '{"lekcja": "B", "celnosc": 80.0}\n',
        encoding="utf-8")
    wpisy = logika.wczytaj_postepy(sciezka)
    assert len(wpisy) == 2
    assert wpisy[0]["lekcja"] == "A"
    assert wpisy[1]["lekcja"] == "B"


def test_postepy_wszystkie_linie_uszkodzone(tmp_path):
    """Gdy każda linia jest uszkodzona, wynik to pusta lista."""
    sciezka = tmp_path / "postepy.jsonl"
    sciezka.write_text("nie json\n{[}\n###\n", encoding="utf-8")
    assert logika.wczytaj_postepy(sciezka) == []


def test_ustawienia_plik_z_listem(tmp_path):
    """Poprawny JSON-lista zamiast obiektu daje ustawienia domyślne."""
    sciezka = tmp_path / "ustawienia.json"
    sciezka.write_text("[1, 2, 3]", encoding="utf-8")
    ustawienia = logika.wczytaj_ustawienia(sciezka)
    assert ustawienia == dict(logika.DOMYSLNE_USTAWIENIA)
    assert set(ustawienia) == set(logika.DOMYSLNE_USTAWIENIA)


def test_ustawienia_plik_z_stringiem(tmp_path):
    """Poprawny JSON-string zamiast obiektu daje ustawienia domyślne."""
    sciezka = tmp_path / "ustawienia.json"
    sciezka.write_text('"tekst"', encoding="utf-8")
    ustawienia = logika.wczytaj_ustawienia(sciezka)
    assert ustawienia == dict(logika.DOMYSLNE_USTAWIENIA)


def test_bledy_na_znak_podstawowe():
    assert logika.bledy_na_znak("kot", "kot") == {}
    assert logika.bledy_na_znak("abx", "abc") == {"c": 1}
    assert logika.bledy_na_znak("bba", "aaa") == {"a": 2}


def test_bledy_na_znak_ponad_wzorzec_ignorowane():
    assert logika.bledy_na_znak("abcx", "abc") == {}


def test_bledy_na_znak_ignoruj_wielkosc_ascii():
    assert logika.bledy_na_znak("a", "A") == {"A": 1}
    assert logika.bledy_na_znak("a", "A", ignoruj_wielkosc=True) == {}


def test_bledy_na_znak_ignoruj_wielkosc_polskie():
    assert logika.bledy_na_znak("ąb", "ĄB") == {"Ą": 1, "B": 1}
    assert logika.bledy_na_znak("ąb", "ĄB", ignoruj_wielkosc=True) == {}


def test_bledy_na_znak_puste_wejscia():
    assert logika.bledy_na_znak("", "") == {}
    assert logika.bledy_na_znak("", "ala") == {}


def test_bledy_na_znak_brak_bledow():
    assert logika.bledy_na_znak("ala ma kota", "ala ma kota") == {}


def test_najtrudniejsze_znaki_sortowanie():
    assert logika.najtrudniejsze_znaki({"a": 1, "b": 3, "c": 3, "d": 0}, n=4) == [
        ("b", 3), ("c", 3), ("a", 1)]


def test_najtrudniejsze_znaki_pomija_nie_dodatnie():
    assert logika.najtrudniejsze_znaki({"a": -2, "b": 0, "c": 1}) == [("c", 1)]


def test_najtrudniejsze_znaki_n_ogranicza():
    assert logika.najtrudniejsze_znaki({"a": 2, "b": 1, "c": 1}, n=2) == [
        ("a", 2), ("b", 1)]
    assert logika.najtrudniejsze_znaki({"a": 1}, n=0) == []
    assert logika.najtrudniejsze_znaki({"a": 1}, n=-1) == []
    assert logika.najtrudniejsze_znaki({}) == []


def test_bledy_na_znak_i_najtrudniejsze_znaki_spojne():
    bledy = logika.bledy_na_znak("cba", "abc")
    assert bledy == {"a": 1, "c": 1}
    wynik = logika.najtrudniejsze_znaki(bledy, n=2)
    assert wynik == [("a", 1), ("c", 1)]
    assert all(isinstance(w, str) and isinstance(l, int) for w, l in wynik)
    assert sum(bledy.values()) == sum(
        1 for i in range(len("cba")) if i < len("abc") and "cba"[i] != "abc"[i])


def test_opis_sesji_poprawne_liczby():
    tekst = logika.opis_sesji(czas_s=60, znaki=120, bledy=6)
    assert "Celność" in tekst
    assert "95%" in tekst
    assert "120 znak/min" in tekst
    assert "(czas: 60 s)" in tekst
    assert isinstance(tekst, str) and tekst


def test_opis_sesji_zera_nie_wyrzuca_bledu():
    tekst = logika.opis_sesji(0, 0, 0)
    assert isinstance(tekst, str) and tekst
    assert "0%" in tekst
    assert "0 znak/min" in tekst


def test_opis_sesji_ujemny_czas_nie_wyrzuca_bledu():
    tekst = logika.opis_sesji(-5, 10, 0)
    assert isinstance(tekst, str) and tekst
    assert "0%" in tekst


def test_opis_sesji_spojne_ze_statystykami():
    celnosc, na_minute = logika.statystyki(30, 90, 3)
    tekst = logika.opis_sesji(30, 90, 3)
    assert logika._liczba(celnosc) in tekst
    assert logika._liczba(na_minute) in tekst


def test_statystyki_historii_pusta():
    stat = logika.statystyki_historii([])
    assert stat["liczba_sesji"] == 0
    assert stat["trend"] == "brak danych"
    assert stat["trudne_znaki"] == []


def test_statystyki_historii_srednie_i_sesje():
    historia = [
        {"lekcja": "A", "celnosc": 100.0, "znaki_na_minute": 60.0,
         "bledy_znaki": {"q": 1}},
        {"lekcja": "B", "celnosc": 80.0, "znaki_na_minute": 40.0,
         "bledy_znaki": {"q": 2, "z": 1}},
    ]
    stat = logika.statystyki_historii(historia)
    assert stat["liczba_sesji"] == 2
    assert stat["celnosc_srednia"] == 90.0
    assert stat["predkosc_srednia"] == 50.0
    assert len(stat["sesje"]) == 2
    assert stat["trudne_znaki"][0][0] == "q"


def test_statystyki_historii_trend_rosnie_i_maleje():
    rosnaca = [{"celnosc": c} for c in (50, 60, 70, 80, 90, 100)]
    assert logika.statystyki_historii(rosnaca)["trend"] == "rosnie"
    malejaca = [{"celnosc": c} for c in (100, 90, 80, 70, 60, 50)]
    assert logika.statystyki_historii(malejaca)["trend"] == "maleje"
    stabilne = [{"celnosc": 80} for _ in range(4)]
    assert logika.statystyki_historii(stabilne)["trend"] == "stabilny"


def test_statystyki_historii_trend_dwie_sesje_bez_bledu():
    stat = logika.statystyki_historii([{"celnosc": 90}, {"celnosc": 70}])
    assert stat["trend"] == "maleje"


def test_statystyki_historii_trend_jedna_sesja():
    assert logika.statystyki_historii([{"celnosc": 90}])["trend"] == "brak danych"


def test_statystyki_historii_smieci_w_sesjach():
    historia = [None, "tekst", 42,
                {"celnosc": "nie liczbą", "znaki_na_minute": None}]
    stat = logika.statystyki_historii(historia)
    assert stat["liczba_sesji"] == 1
    assert stat["celnosc_srednia"] == 0.0


def test_historia_zapis_i_odczyt_jsonl(tmp_path):
    plik = tmp_path / "h.jsonl"
    logika.dodaj_rekord_historii({"lekcja": "A", "celnosc": 95}, sciezka=plik)
    logika.dodaj_rekord_historii({"lekcja": "B", "celnosc": 90}, sciezka=plik)
    historia = logika.wczytaj_historie(sciezka=plik)
    assert len(historia) == 2
    assert historia[0]["data"]
    assert historia[0]["lekcja"] == "A"


def test_historia_uszkodzone_linie_pomijane(tmp_path):
    plik = tmp_path / "h.jsonl"
    plik.write_text('{"lekcja": "A"}\nnie json\n{"lekcja": "B"}\n',
                    encoding="utf-8")
    assert len(logika.wczytaj_historie(sciezka=plik)) == 2


def test_zapisz_wynik_sesji_do_obu_plikow(tmp_path):
    logika.ustaw_katalog_danych(tmp_path)
    try:
        logika.zapisz_wynik_sesji({"lekcja": "A", "celnosc": 100.0})
        assert (tmp_path / "postepy.jsonl").exists()
        assert (tmp_path / "wyniki.jsonl").exists()
        assert len(logika.wczytaj_historie()) == 1
    finally:
        logika.ustaw_katalog_danych(None)


def test_opis_statystyk_dla_okna_pusta_i_pelna():
    pusty = logika.opis_statystyk_dla_okna(logika.statystyki_historii([]))
    assert "Brak zapisanych wyników" in pusty
    pelny = logika.opis_statystyk_dla_okna(logika.statystyki_historii(
        [{"lekcja": "A", "celnosc": 100.0, "znaki_na_minute": 60.0}]))
    assert "Liczba sesji: 1" in pelny


def test_p6_nowe_bledy():
    assert logika.nowe_bledy("", "x", "ala") == {"a": 1}
    assert logika.nowe_bledy("x", "xl", "ala") == {}
    assert logika.nowe_bledy("al", "ala", "ala") == {}
    assert logika.nowe_bledy("ax", "a", "ala") == {}
    assert logika.nowe_bledy("a", "ax", "ala") == {"l": 1}
    assert logika.nowe_bledy("ala", "alaz", "ala") == {}
    assert logika.nowe_bledy("", "A", "ala", ignoruj_wielkosc=True) == {}


def test_p7_statystyki_pomijaja_wklejone():
    historia = [{"celnosc": 100, "wklejony": True}, {"celnosc": 80}]
    stat = logika.statystyki_historii(historia)
    assert stat["liczba_sesji"] == 1
    assert stat["celnosc_srednia"] == 80.0
    assert logika.podsumowanie_postepow(historia) == (80.0, 0.0)


def test_p2_nastepne_slowo():
    wz = "ala ma kota"
    assert logika.nastepne_slowo("", wz) == "ala"
    assert logika.nastepne_slowo("al", wz) == "a"
    assert logika.nastepne_slowo("alx", wz) == "a"
    assert logika.nastepne_slowo("ala", wz) == " ma"
    assert logika.nastepne_slowo("ala ", wz) == "ma"
    assert logika.nastepne_slowo(wz, wz) == ""
    assert logika.nastepne_slowo("AL", wz) == "ala"
    assert logika.nastepne_slowo("AL", wz, ignoruj_wielkosc=True) == "a"


import pytest


@pytest.mark.parametrize("tresc", [
    '{"ostatnia_lekcja": "abc"}', '{"ostatnia_lekcja": null}',
    '{"ostatnia_lekcja": 2.5}', '{"ostatnia_lekcja": -3}',
    '{"ostatnia_lekcja": true}', '{"ignoruj_wielkosc": "tak"}'])
def test_p4_zle_typy_ustawien_daja_domyslne(tmp_path, tresc):
    plik = tmp_path / "u.json"
    plik.write_text(tresc, encoding="utf-8")
    u = logika.wczytaj_ustawienia(plik)
    assert type(u["ostatnia_lekcja"]) is int and u["ostatnia_lekcja"] == 0
    assert u["ignoruj_wielkosc"] is False


@pytest.mark.parametrize("tresc", [
    '[1, 2]', '{"A": ["x", "y"]}', '{"A": [5]}', '{"A": [1, 2, 3]}',
    '{"A": null}', '{"A": [NaN, 5]}'])
def test_p4_zle_wyniki_sa_pomijane(tmp_path, tresc):
    plik = tmp_path / "w.json"
    plik.write_text(tresc, encoding="utf-8")
    assert logika.wczytaj_wyniki(plik) == {}
    assert logika.zapisz_najlepszy_wynik("A", 90.0, 10.0, plik) is True


def test_p4_jsonl_zle_bajty_i_nie_slowniki(tmp_path):
    plik = tmp_path / "p.jsonl"
    plik.write_bytes(b'{"celnosc": 1}\n\xff\xfe\n5\n[1]\n{"celnosc": "x"}\n')
    wpisy = logika.wczytaj_postepy(plik)
    assert len(wpisy) == 2
    assert logika.podsumowanie_postepow(wpisy) == (0.5, 0.0)


def test_p4_nan_i_nieskonczonosc_w_historii():
    historia = [{"celnosc": float("nan"), "znaki_na_minute": float("inf"),
                 "bledy_znaki": {"a": float("inf"), "b": 2}}]
    stat = logika.statystyki_historii(historia)
    assert stat["celnosc_srednia"] == 0.0
    assert stat["trudne_znaki"] == [("b", 2)]
    assert "Liczba sesji: 1" in logika.opis_statystyk_dla_okna(stat)


def test_p5_zapis_niemozliwy_zwraca_false(tmp_path):
    przeszkoda = tmp_path / "plik"
    przeszkoda.write_text("x", encoding="utf-8")
    logika.ustaw_katalog_danych(przeszkoda / "dane")
    try:
        assert logika.zapisz_ustawienia({"ostatnia_lekcja": 1}) is False
        assert logika.zapisz_wynik_sesji({"lekcja": "A"}) is False
        assert logika.zapisz_najlepszy_wynik("A", 90.0, 10.0) is False
    finally:
        logika.ustaw_katalog_danych(None)


def test_p5_zapis_udany_zwraca_true_i_nie_zostawia_tmp(tmp_path):
    plik = tmp_path / "u.json"
    assert logika.zapisz_ustawienia({"ostatnia_lekcja": 1}, plik) is True
    assert [p.name for p in tmp_path.iterdir()] == ["u.json"]


def test_p10_komunikat_mowiony():
    assert logika.komunikat_bledu_mowiony(4, " ", "A") == (
        "Ma być spacja, jest duże a. Pozycja 5.")
    assert "spacja: 2 błędy" in logika.opis_trudnych_znakow([(" ", 2)])


def test_p13_tekst_na_czas():
    t = logika.tekst_na_czas("ala ma", 60, znaki_na_minute=30)
    assert t.startswith("ala ma ala ma")
    assert len(t) >= 30 and "  " not in t and t.endswith("ala ma")
    assert logika.tekst_na_czas("", 60) == ""


def test_p17_odmiana():
    formy = ("lekcja", "lekcje", "lekcji")
    pary = {1: "lekcja", 2: "lekcje", 4: "lekcje", 5: "lekcji", 0: "lekcji",
            12: "lekcji", 14: "lekcji", 22: "lekcje", 112: "lekcji", 21: "lekcji"}
    for liczba, forma in pary.items():
        assert logika.odmien(liczba, *formy) == forma, liczba


def test_p39_exe_pyta_o_folder_danych(tmp_path, monkeypatch):
    import sys

    import miejsce_danych
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(miejsce_danych, "katalog_programu", lambda: tmp_path)
    logika.ustaw_katalog_danych(None)
    for sciezka in (logika.sciezka_historii(), logika.sciezka_ustawien(),
                    logika.sciezka_wynikow(), logika.sciezka_postepow()):
        assert sciezka.parent == tmp_path


def test_p39_zwykle_uruchomienie_bez_zmian():
    from pathlib import Path
    logika.ustaw_katalog_danych(None)
    assert logika.sciezka_historii().parent == Path(logika.__file__).resolve().parent


def test_p48_spacja_w_bledzie_ma_nazwe():
    assert logika.komunikat_bledu(1, " ", "x") == (
        "Błąd na pozycji 2: ma być 'spacja', jest 'x'.")
    assert logika.opis_trudnych_znakow([("s", 1), (" ", 5)]).endswith(
        "s: 1 błąd, spacja: 5 błędów.")


def test_p53_urwana_linia_nie_polyka_nowego_wyniku(tmp_path):
    plik = tmp_path / "h.jsonl"
    plik.write_bytes('{"lekcja": "A"}\n{"lekcja": "Ż'.encode("utf-8")[:-1])
    assert logika.dodaj_rekord_historii({"lekcja": "Ć"}, plik)
    assert logika.dodaj_rekord_historii({"lekcja": "D"}, plik)
    assert [w["lekcja"] for w in logika.wczytaj_historie(plik)] == ["A", "Ć", "D"]
    assert plik.read_bytes().count(b"\n") == 4
