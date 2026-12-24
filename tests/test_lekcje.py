# -*- coding: utf-8 -*-
"""Testy modułu lekcje: wbudowany zapas + wczytywanie z plików."""
import lekcje
from lekcje import LEKCJE, nazwy_lekcji, tekst_lekcji


def test_liczba_lekcji_co_najmniej_30():
    # wymóg zadania: min. 30 lekcji (pliki + zapas)
    assert len(LEKCJE) >= 30


def test_nazwy_sa_unikalne():
    nazwy = nazwy_lekcji()
    assert len(nazwy) == len(set(nazwy))


def test_kazda_lekcja_ma_niepusty_tekst():
    for i in range(len(LEKCJE)):
        assert len(tekst_lekcji(i).strip()) > 0


def test_nowe_lekcje_sa_na_koncu():
    nazwy = nazwy_lekcji()
    assert nazwy[-3:] == ["Słowa z ogonkami", "Zdania z ogonkami",
                          "Cyfry w zdaniach"]


def test_tekst_lekcji_zawiera_polskie_znaki():
    tekst = tekst_lekcji(nazwy_lekcji().index("Słowa z ogonkami"))
    ogonki = set("ąćęłńóśźż")
    assert ogonki & set(tekst)


def test_lekcje_wiele_slow_rozdzielonych_pipe():
    # format lekcji: elementy oddzielone " | "
    tekst = dict(lekcje._ZAPAS)["Cyfry w zdaniach"]
    czesci = [c.strip() for c in tekst.split("|")]
    assert len(czesci) >= 3
    assert all(c for c in czesci)


def test_zapas_ma_dokladnie_12_lekcji():
    assert len(lekcje._ZAPAS) == 12
    nazwy = [n for n, _ in lekcje._ZAPAS]
    assert len(nazwy) == len(set(nazwy))


def test_brak_katalogu_uzywa_wylacznego_zapasu(tmp_path):
    lekcje_z_katalogu = lekcje.wczytaj_lekcje_z_katalogu(tmp_path / "nie")
    assert lekcje_z_katalogu == lekcje._ZAPAS


def test_wczytywanie_z_plikow_w_katalogu(tmp_path):
    plik = tmp_path / "a.txt"
    plik.write_text("Lekcja A|ala ma kota | ala ma kota\n"
                    "Lekcja B|kot sukę | 123\n", encoding="utf-8")
    wynik = lekcje.wczytaj_lekcje_z_katalogu(tmp_path)
    # lekcje z pliku pierwsze, potem zapas
    assert wynik[0] == ("Lekcja A", "ala ma kota | ala ma kota")
    assert wynik[1] == ("Lekcja B", "kot sukę | 123")
    assert wynik[-12:] == lekcje._ZAPAS


def test_uszkodzone_linie_sa_pomijane(tmp_path):
    plik = tmp_path / "a.txt"
    plik.write_text("dobra lekcja|tekst do wpisania\n"
                    "linia bez pionka\n"
                    "|pusta nazwa\n"
                    "pusta treść|\n", encoding="utf-8")
    wynik = lekcje.wczytaj_lekcje_z_katalogu(tmp_path)
    assert wynik[0] == ("dobra lekcja", "tekst do wpisania")
    assert len(wynik) == 1 + len(lekcje._ZAPAS)


def test_plik_w_cp1250_jest_czytany(tmp_path):
    # utf-8 nie rozkoduje tych bajtów; cp1250 tak
    plik = tmp_path / "b.txt"
    plik.write_bytes("Łódka|ł ó ę ż".encode("cp1250"))
    wynik = lekcje.wczytaj_lekcje_z_katalogu(tmp_path)
    assert wynik[0] == ("Łódka", "ł ó ę ż")


def test_nazwa_z_pliku_wygrywa_z_zapsem(tmp_path):
    nazwa_zapasowa = lekcje._ZAPAS[0][0]
    plik = tmp_path / "a.txt"
    plik.write_text(f"{nazwa_zapasowa}|tekst z pliku\n", encoding="utf-8")
    wynik = lekcje.wczytaj_lekcje_z_katalogu(tmp_path)
    pasujace = [p for p in wynik if p[0] == nazwa_zapasowa]
    assert len(pasujace) == 1
    assert pasujace[0] == (nazwa_zapasowa, "tekst z pliku")


def test_kilka_plikow_jest_laczone_posortowane_po_nazwie(tmp_path):
    (tmp_path / "b.txt").write_text("Lekcja Z|z\n", encoding="utf-8")
    (tmp_path / "a.txt").write_text("Lekcja A|a\n", encoding="utf-8")
    wynik = lekcje.wczytaj_lekcje_z_katalogu(tmp_path)
    assert wynik[0][0] == "Lekcja A"
    assert wynik[1][0] == "Lekcja Z"


def test_p9_bez_pionowej_kreski_i_podwojnych_spacji():
    for nazwa, tekst in LEKCJE:
        assert "|" not in tekst, nazwa
        assert "  " not in tekst, nazwa


def test_p9_kolejnosc_od_podstaw():
    assert nazwy_lekcji()[15:18] == ["Rząd podstawowy", "Górny rząd", "Dolny rząd"]


def test_p9_tekst_do_wpisania():
    assert lekcje.tekst_do_wpisania("aa bb | cc |  | dd") == "aa bb cc dd"


def test_p9_plik_z_bom(tmp_path):
    (tmp_path / "a.txt").write_text("Lekcja A|ala\n", encoding="utf-8-sig")
    assert lekcje.wczytaj_lekcje_z_katalogu(tmp_path)[0] == ("Lekcja A", "ala")


def test_p9_zestaw_lekcji_jest_pelny():
    nazwy = nazwy_lekcji()
    assert len(nazwy) >= 30
    assert len(set(nazwy)) == len(nazwy)
    assert len(lekcje._ZAPAS) == 12
    for nazwa, tekst in LEKCJE:
        assert 10 <= len(tekst) <= 400, nazwa
        assert tekst.isprintable(), nazwa


def _p11_exe(tmp_path, monkeypatch):
    import sys
    obok, paczka = tmp_path / "obok", tmp_path / "paczka"
    (paczka / "lekcje").mkdir(parents=True)
    obok.mkdir()
    (paczka / "lekcje" / "a.txt").write_text(
        "Pierwsza|aaa\nDruga|bbb\n", encoding="utf-8")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(obok / "NaukaPisania.exe"))
    monkeypatch.setattr(sys, "_MEIPASS", str(paczka), raising=False)
    return obok / "lekcje"


def test_p11_exe_bez_folderu_obok_ma_lekcje_z_paczki(tmp_path, monkeypatch):
    _p11_exe(tmp_path, monkeypatch)
    wynik = lekcje.wczytaj_lekcje_z_katalogu()
    assert wynik[:2] == [("Pierwsza", "aaa"), ("Druga", "bbb")]
    assert len(wynik) == 2 + len(lekcje._ZAPAS)


def test_p11_wlasna_lekcja_nie_ukrywa_lekcji_z_paczki(tmp_path, monkeypatch):
    obok = _p11_exe(tmp_path, monkeypatch)
    obok.mkdir()
    (obok / "moje.txt").write_text(
        "Moja|ccc\nPierwsza|ddd\n", encoding="utf-8")
    wynik = lekcje.wczytaj_lekcje_z_katalogu()
    assert wynik[:3] == [("Pierwsza", "ddd"), ("Druga", "bbb"), ("Moja", "ccc")]


def test_p11_bez_exe_jeden_folder_obok_modulu():
    from pathlib import Path
    assert lekcje._katalogi_lekcji() == [
        Path(lekcje.__file__).resolve().parents[1] / "lekcje"]


def test_p30_najwyzej_dwa_nowe_klawisze_naraz():
    import o_lekcji
    assert nazwy_lekcji()[0] == "Klawisze F i J"
    assert nazwy_lekcji()[14] == "Klawisz Z"
    znane = set()
    for i in range(15):
        nowe, wielkie = o_lekcji.nowe_znaki(LEKCJE, i)
        assert 1 <= len(nowe) <= 2, (nazwy_lekcji()[i], nowe)
        assert not wielkie
        znane.update(nowe)
    assert set("abcdefghijklmnopqrstuvwxyz;,.") == znane


def test_p30_nazwa_zapowiada_nowe_klawisze():
    import o_lekcji
    for i in range(15):
        nowe, _ = o_lekcji.nowe_znaki(LEKCJE, i)
        litery = {z for z in nowe if z.isalpha()}
        nazwa = nazwy_lekcji()[i].split(" ", 1)[1]
        z_nazwy = {s.lower() for s in nazwa.split() if len(s) == 1 and s.isupper()}
        assert litery == z_nazwy, nazwa


def test_p38_teksty_z_zycia_sa_po_zdaniach():
    nazwy = nazwy_lekcji()
    z_zycia = [i for i, n in enumerate(nazwy) if n.startswith("Z życia: ")]
    assert len(z_zycia) == 10
    assert z_zycia == list(range(z_zycia[0], z_zycia[0] + 10))
    assert z_zycia[0] > nazwy.index("Krótki tekst 3")


def test_p43_wielkie_litery_przed_zdaniami_a_znaki_po_nich():
    nazwy = nazwy_lekcji()
    wielkie = nazwy.index("Wielkie litery lewej ręki")
    assert nazwy.index("Polskie znaki pojedynczo") < wielkie
    assert wielkie < nazwy.index("Proste zdania")
    znaki = nazwy.index("Cudzysłów i apostrof")
    assert nazwy.index("Krótki tekst 4") < znaki
    assert znaki < nazwy.index("Z życia: list do urzędu")


def test_p56_wielkie_litery_przed_cyframi():
    nazwy = nazwy_lekcji()
    wielkie = nazwy.index("Wielkie litery lewej ręki")
    assert nazwy.index("Ogonki i kreski razem") < wielkie
    assert wielkie < nazwy.index("Cyfry parami")


def test_p56_zdanie_o_jazni_tylko_raz():
    """To samo zdanie w trzech lekcjach nudzi i niczego nowego nie uczy."""
    assert [n for n, t in LEKCJE if "Zażółć gęślą jaźń" in t] == [
        "Polskie znaki"]
    assert "oko oko" not in dict(LEKCJE)["Słowa"]
